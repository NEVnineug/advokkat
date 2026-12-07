"""Extract clean content from the scraped original advokkat.com.ua (UK) HTML.
Usage: python3 -I extract.py RAW_DIR OUT_JSON
"""
import sys, json, re, os
from bs4 import BeautifulSoup, NavigableString, Comment

RAW, OUT = sys.argv[1], sys.argv[2]
KEEP = {'h2','h3','h4','h5','h6','p','ul','ol','li','a','strong','b','em','i','table','thead','tbody','tr','td','th','img','blockquote','br','figure','figcaption','iframe'}
DROP = {'script','style','noscript','form','svg','button','input','textarea','select','label','iframe'}

def clean_text(s):
    return re.sub(r'\s+', ' ', s or '').strip()

def norm_href(h):
    if not h: return h
    h = h.strip()
    h = re.sub(r'^https?://(www\.)?advokkat\.com\.ua', '', h)
    return h

def clean_node(root):
    for c in root.find_all(string=lambda t: isinstance(t, Comment)): c.extract()
    for t in root.find_all(list(DROP)): t.decompose()
    for t in list(root.find_all(True)):
        if t.name in ('h1',):
            t.name = 'h2'
        if t.name not in KEEP:
            t.unwrap(); continue
        attrs = {}
        if t.name == 'a' and t.get('href'): attrs['href'] = norm_href(t['href'])
        if t.name == 'img':
            src = t.get('data-src') or t.get('data-lazy-src') or t.get('src')
            if not src or src.startswith('data:'): t.decompose(); continue
            attrs['src'] = src; attrs['alt'] = t.get('alt','')
        if t.name in ('td','th') and t.get('colspan'): attrs['colspan'] = t['colspan']
        t.attrs = attrs
    # b->strong, i->em
    for t in root.find_all('b'): t.name = 'strong'
    for t in root.find_all('i'): t.name = 'em'
    # remove empty
    changed = True
    while changed:
        changed = False
        for t in root.find_all(['p','strong','em','li','h2','h3','h4','h5','a','ul','ol','blockquote']):
            if not clean_text(t.get_text()) and not t.find('img'):
                t.decompose(); changed = True
    return root

def to_html(root):
    html = ''.join(str(c) for c in root.contents)
    html = re.sub(r'(<br/?>\s*){2,}', '<br/>', html)
    html = re.sub(r'\n\s*\n+', '\n', html)
    html = html.replace('\xa0', ' ')
    return html.strip()

out = {}
for fn in sorted(os.listdir(RAW)):
    path = os.path.join(RAW, fn)
    soup = BeautifulSoup(open(path, encoding='utf-8', errors='ignore').read(), 'lxml')
    key = fn[:-5].replace('__', '/')
    rec = {'key': key}
    rec['title'] = clean_text(soup.title.get_text()) if soup.title else ''
    m = soup.find('meta', attrs={'name': 'description'})
    rec['description'] = clean_text(m['content']) if m and m.get('content') else ''
    h1 = soup.find('h1')
    rec['h1'] = clean_text(h1.get_text()) if h1 else ''
    body = soup.find('body')
    rec['is_post'] = bool(body and 'single-post' in (body.get('class') or []))
    og = soup.find('meta', attrs={'property': 'og:image'})
    rec['og_image'] = og['content'] if og and og.get('content') else ''
    if rec['is_post']:
        art = soup.select_one('.infinite-single-article-content') or soup.select_one('.gdlr-core-page-builder-body')
        d = soup.find('meta', attrs={'property': 'article:published_time'})
        rec['date'] = d['content'][:10] if d and d.get('content') else ''
        a_el = soup.find('article')
        rec['categories'] = [c[9:] for c in (a_el.get('class') or []) if c.startswith('category-')] if a_el else []
        if not rec['date']:
            mm = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})', str(soup))
            rec['date'] = mm.group(1) if mm else ''
        th = soup.select_one('.infinite-single-article-thumbnail img')
        rec['thumb'] = (th.get('data-src') or th.get('src')) if th else ''
        if rec['thumb'] and rec['thumb'].startswith('data:'): rec['thumb'] = ''
        node = art
        if node:
            for t in node.select('[class*="eeat-"]'):
                if t.parent is not None and t.decomposed is False: t.decompose()
    else:
        node = soup.select_one('.gdlr-core-page-builder-body')
        if node:
            # remove the contact strip block (Телефонуйте / Замовляйте / Приїжджайте) & hero title
            for h5 in node.find_all('h5'):
                if clean_text(h5.get_text()) in ('Телефонуйте','Замовляйте','Приїжджайте'):
                    w = h5.find_parent(class_='gdlr-core-pbf-wrapper')
                    if w: w.decompose()
            for bc in node.select('.breadcrumbs, .gdlr-core-breadcrumbs, [class*=breadcrumb]'): bc.decompose()
            for t in node.select('.gdlr-core-title-item, .gdlr-core-blog-item, .gdlr-core-counter-item, .gdlr-core-port-info'):
                pass
        else:
            node = soup.select_one('.infinite-content-area') or soup.select_one('.infinite-page-wrapper')
    rec['raw_len'] = len(str(node)) if node else 0
    if node:
        # collect images before cleaning
        node = clean_node(node)
        rec['html'] = to_html(node)
    else:
        rec['html'] = ''
    out[key] = rec
THUMBS = os.environ.get('THUMBS')
if THUMBS:
    tm = json.load(open(THUMBS, encoding='utf-8'))
    for k, v in out.items():
        t = tm.get('/' + k)
        if v['is_post'] and t and t.get('thumb') and not t['thumb'].startswith('data:'):
            v['thumb'] = re.sub(r'-\d+x\d+(\.\w+)$', r'\1', t['thumb'])
for v in out.values(): v.pop('raw_len', None); v.pop('og_image', None)
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'records')
