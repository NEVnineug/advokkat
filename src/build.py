# -*- coding: utf-8 -*-
"""Static site generator for the redesigned advokkat.com.ua (Ukrainian version).

    python3 src/build.py            -> builds ./docs

Inputs:  content/source.json (clean HTML extracted from the original site),
         content/media.json  (optimized images in src/assets/media),
         src/data.py         (structure, contacts, taxonomy).
All internal links are written relative, so docs/ works at any base path.
"""
import hashlib, html, json, math, os, re, shutil, sys
from datetime import date
from bs4 import BeautifulSoup, NavigableString, Tag

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D
from icons import ic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
DIST = os.path.join(ROOT, 'docs')  # docs/ so GitHub Pages can serve it straight from the branch
R = '{{R}}'  # root token, replaced by a relative prefix per page

SOURCE = json.load(open(os.path.join(ROOT, 'content/source.json'), encoding='utf-8'))
MEDIA = json.load(open(os.path.join(ROOT, 'content/media.json'), encoding='utf-8'))
C = D.CONTACT
WARN = []

def esc(s): return html.escape(s or '', quote=True)

# ------------------------------------------------------------------ helpers
TRANS = dict(zip('абвгґдеєжзиіїйклмнопрстуфхцчшщьюя', ['a','b','v','h','g','d','e','ie','zh','z','y','i','i','i','k','l','m','n','o','p','r','s','t','u','f','kh','ts','ch','sh','shch','','iu','ia']))
TRANS.update({'ы': 'y', 'э': 'e', 'ё': 'e', 'ъ': ''})
def slugify(s, maxlen=60):
    s = (s or '').lower()
    s = ''.join(TRANS.get(ch, ch) for ch in s)
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s[:maxlen].rstrip('-') or 'section'

MONTHS = ['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня']
def fmt_date(iso):
    if not iso: return ''
    y, m, d_ = iso.split('-')
    return f'{int(d_)} {MONTHS[int(m)-1]} {y}'

def norm_src(u):
    return re.sub(r'^(https?:)?//(www\.)?advokkat\.com\.ua', '', u or '')

def media_for(url):
    u = norm_src(url)
    if u in MEDIA: return MEDIA[u]
    # resized variant like name-300x200.jpg -> original
    base = re.sub(r'-\d+x\d+(\.\w+)$', r'\1', u)
    return MEDIA.get(base)

def img(url, alt='', sizes='100vw', cls='', eager=False, attrs=''):
    m = media_for(url)
    if not m:
        WARN.append('missing media ' + url)
        return ''
    files = m['files']
    src = files[-1][0] if files[-1][1] <= 1600 else files[-1][0]
    mid = [f for f in files if f[1] >= 700] or files
    srcset = ', '.join(f'{R}assets/media/{f} {w}w' for f, w in files)
    w, h = m['w'], m['h']
    return (f'<img src="{R}assets/media/{mid[0][0]}" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" alt="{esc(alt)}"'
            f'{" class=" + chr(34) + cls + chr(34) if cls else ""} {"fetchpriority=\"high\"" if eager else "loading=\"lazy\""} decoding="async" {attrs}>')

def read_minutes(htmltext):
    words = len(re.sub(r'<[^>]+>', ' ', htmltext).split())
    return max(1, round(words / 180))

def text_of(htmltext):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', htmltext))).strip()

def excerpt(htmltext, n=170):
    t = re.sub(r'\s*\S*https?://\S+', '', text_of(htmltext))
    t = re.sub(r'\s+', ' ', re.sub(r'(Посилання|Джерело|Links?)\s*:', '', t)).strip()
    if len(t) < 40: return ''  # nothing meaningful left (e.g. a post made of links only)
    if len(t) <= n: return t
    cut = t[:n].rsplit(' ', 1)[0].rstrip(',.;:–—-')
    return cut + '…'

# ------------------------------------------------------------------ page registry
PAGES = {}       # path -> page dict
SRC2PATH = {}    # source key -> path

def src_to_path(key):
    if key == 'uk': return ''
    if key.startswith('uk/'): return key[3:] + '/'
    return None

for key, rec in SOURCE.items():
    p = src_to_path(key)
    if p is None or p.startswith('personnel/'): continue
    SRC2PATH[key] = p

SERVICE_BY_PATH = {s['path']: s for s in D.SERVICES}
CHILD_PARENT = {}
for s in D.SERVICES:
    for cp, cn in s.get('children', []):
        CHILD_PARENT[cp] = s
NAV_NAME = {s['path']: s['nav'] for s in D.SERVICES}
for s in D.SERVICES:
    for cp, cn in s.get('children', []): NAV_NAME[cp] = cn

ALL_PATHS = set(SRC2PATH.values()) | {'pro-nas/'}
LAST_SEG = {}
for p in ALL_PATHS:
    if p: LAST_SEG.setdefault(p.rstrip('/').split('/')[-1], p)

def resolve_link(href):
    """Map an original/legacy internal href to a new path token. Returns None if external."""
    if not href: return None
    h = href.strip()
    if h.startswith(('mailto:', 'tel:', 'viber:', '#')): return h
    h = re.sub(r'^(https?:)?//(www\.)?advokkat\.com\.ua', '', h)
    if re.match(r'^[a-z]+:', h) or h.startswith('//'): return None  # external
    h = h.split('#')[0].split('?')[0]
    if h.startswith('/wp-content/'):
        if h.endswith('.pdf'): return R + 'assets/' + os.path.basename(h)
        return 'IMAGE'
    seg = [x for x in h.strip('/').split('/') if x]
    if seg and seg[0] in ('uk', 'ru'): seg = seg[1:]
    if seg and seg[0] in ('category',):
        return R + 'novini/'
    if re.match(r'^\d{4}$', seg[0] if seg else ''):
        return R + 'novini/'
    if not seg: return R
    path = '/'.join(seg) + '/'
    if path in ALL_PATHS: return R + path
    last = seg[-1]
    if last in D.LEGACY_LINKS: return R + D.LEGACY_LINKS[last]
    if last in LAST_SEG: return R + LAST_SEG[last]
    WARN.append('unresolved link ' + href)
    return 'https://advokkat.com.ua' + (href if href.startswith('/') else '/' + href)

# ------------------------------------------------------------------ content transforms
BOILER = [
    r'Кваліфікована юридична допомога в судових справах, швидке і ефективне рішення ваших правових питань\. Ми націлені на досягнення максимального результату в захисті прав та інтересів своїх клієнтів!',
    r'Квалифицированная юридическая помощь в судебных делах, быстрое и эффективное решение ваших правовых вопросов\. Мы нацелены на достижение максимального результата в защите прав и интересов своих клиентов!',
]
ORPHAN_LABELS = {'Запит на консультацію', 'Запрос на консультацию', 'Подробнее', 'Детальніше', 'Докладніше', 'Консультація',
                 'Консультация', 'Забронировать встречу', 'Забронювати зустріч', 'Замовити послугу', 'Задати питання', 'Показати на мапі',
                 'Prev', 'Next', 'Related Posts', 'Читати далі'}
CAPS_KEEP = ['ТОВ', 'ПП', 'СПД', 'ФОП', 'ЗМІ', 'ДТП', 'РДА', 'РАЦС', 'ЗАГС', 'ЦНАП', 'ЄСПЛ', 'ПАТ', 'ОСББ', 'АТО', 'ООС', 'COVID']

def fix_caps(t):
    letters = [c for c in t if c.isalpha()]
    if len(letters) > 8 and sum(1 for c in letters if c.isupper()) / len(letters) > .85:
        low = t.lower()
        low = low[:1].upper() + low[1:]
        for k in CAPS_KEEP:
            low = re.sub(r'\b' + k.lower() + r'\b', k, low)
        low = re.sub(r'\bукраїн', 'Україн', low)
        low = re.sub(r'\bдніпр', 'Дніпр', low)
        return low
    return t

def is_inline(node):
    return isinstance(node, NavigableString) or (isinstance(node, Tag) and node.name in ('a', 'strong', 'em', 'b', 'i', 'br', 'span', 'sup', 'sub'))

def transform(html_in, page, opts=None):
    """Clean + enhance original content HTML. Returns (html, toc, faq)."""
    opts = opts or {}
    s = html_in
    for b in BOILER: s = re.sub(b, '', s)
    # contact strip (Телефонуйте … Показати на мапі)
    s = re.sub(r'<h5>Телефонуйте</h5>.*?Показати на мапі</a>', '', s, flags=re.S)
    if opts.get('strip_before'):
        i = s.find(opts['strip_before'])
        if i > 0:
            j = s.rfind('<', 0, i)
            s = s[j:] if j >= 0 and s[j:i].startswith('<p') else s[i:]
    if opts.get('strip_after'):
        i = s.find(opts['strip_after'])
        if i > 0: s = s[:i]
    soup = BeautifulSoup('<div id="x">' + s + '</div>', 'lxml')
    root = soup.find(id='x')

    # remove orphan button labels (text nodes / lone links)
    for t in list(root.find_all(string=True)):
        if t.strip() in ORPHAN_LABELS:
            par = t.parent
            if par.name == 'a' and par.get_text(strip=True) == t.strip(): par.decompose()
            elif par.name in ('p', 'h5', 'h6', 'strong') and par.get_text(strip=True) == t.strip(): par.decompose()
            else: t.replace_with('')
    # first heading duplicates the page title
    first = root.find(True)
    if first is not None and first.name in ('h2', 'h3'):
        ft = first.get_text(' ', strip=True).lower()
        if ft in (page.get('h1', '').lower(), (page.get('src_h1') or '').lower(), 'адвокат ірина одинцова') or opts.get('drop_first_heading'):
            first.decompose()
    # author block (rendered as component instead)
    for im in root.find_all('img'):
        if 'profile-1h1' in (im.get('src') or ''):
            prev = im.find_previous_sibling()
            nxt = im.find_next_sibling()
            if prev is not None and prev.name in ('h3', 'h2') and 'Одинцова' in prev.get_text(): prev.decompose()
            if nxt is not None and nxt.name == 'p' and len(nxt.get_text()) > 200: nxt.decompose()
            im.decompose()
    for p in root.find_all('p'):
        if p.get_text(strip=True).startswith('Ірина Одинцова, адвокат спеціалізується'): p.decompose()
    # "Наші ціни" model block -> component marker
    for h in root.find_all(['h3', 'h2']):
        if h.get_text(strip=True).lower() == 'наші ціни':
            n = h.find_next_sibling()
            while n is not None and (n.name in ('h4', 'p')) and not (n.name == 'h4' and 'питан' in n.get_text().lower()):
                nn = n.find_next_sibling();
                if n.name == 'h4' or n.get_text(strip=True).startswith(('Цей вид', 'За попередньою', 'У ряді')):
                    n.decompose(); n = nn
                else: break
            marker = soup.new_tag('div'); marker['data-component'] = 'pricing-models'
            h.replace_with(marker)
    # images: unwrap lightbox anchors; build figures
    for a in root.find_all('a'):
        if a.find('img') and (resolve_link(a.get('href')) == 'IMAGE'): a.unwrap()
    imgs = root.find_all('img')
    for im in imgs:
        src = im.get('src'); alt = im.get('alt') or page.get('h1', '')
        tag = img(src, alt, sizes='(min-width: 1100px) 760px, 100vw')
        if not tag: im.decompose(); continue
        new = BeautifulSoup(tag, 'lxml').find('img')
        par = im.parent
        if par is not None and par.name == 'figure':
            im.replace_with(new)
        else:
            fig = soup.new_tag('figure'); fig.append(new)
            if par is not None and par.name == 'p' and par.get_text(strip=True) == '':
                par.replace_with(fig)
            else:
                im.replace_with(fig)
    # consecutive figures -> gallery
    for fig in root.find_all('figure'):
        if fig.parent is None or (fig.parent.get('class') or []) == ['gallery']: continue
        run = [fig]; n = fig.next_sibling
        while n is not None and (isinstance(n, NavigableString) and not n.strip() or (isinstance(n, Tag) and n.name == 'figure')):
            if isinstance(n, Tag): run.append(n)
            n = n.next_sibling
        if len(run) > 1:
            g = soup.new_tag('div'); g['class'] = 'gallery'
            fig.insert_before(g)
            for f in run: g.append(f.extract())
    # links
    for a in root.find_all('a'):
        r = resolve_link(a.get('href'))
        if r is None:
            a['target'] = '_blank'; a['rel'] = 'noopener'
        elif r == 'IMAGE':
            a.unwrap()
        else:
            a['href'] = r
    # h5/h6 runs -> check list; single h6 -> h4
    for h in root.find_all(['h5', 'h6']):
        if h.parent is None: continue
        run = [h]; n = h.next_sibling
        while n is not None and (isinstance(n, NavigableString) and not n.strip() or (isinstance(n, Tag) and n.name in ('h5', 'h6'))):
            if isinstance(n, Tag): run.append(n)
            n = n.next_sibling
        if len(run) >= 2 and all(len(x.get_text()) < 120 for x in run):
            ul = soup.new_tag('ul'); ul['class'] = 'checks'
            h.insert_before(ul)
            for x in run:
                li = soup.new_tag('li'); li.string = x.get_text(' ', strip=True); ul.append(li); x.decompose()
        else:
            h.name = 'h4'
    # heading caps + unwrap strong in headings
    for h in root.find_all(['h2', 'h3', 'h4']):
        for st in h.find_all(['strong', 'em']): st.unwrap()
        t = h.get_text(' ', strip=True)
        if not t: h.decompose(); continue
        nt = fix_caps(t)
        if nt != t: h.string = nt
    # wrap orphan inline runs into <p>
    def wrap_inline(container):
        kids = list(container.children); run = []
        def flush():
            if not run: return
            txt = ''.join(str(x) for x in run).strip()
            if re.sub(r'<br\s*/?>', '', txt).strip():
                p = soup.new_tag('p'); run[0].insert_before(p)
                for x in run: p.append(x.extract())
            else:
                for x in run: x.extract()
            run.clear()
        for k in kids:
            if is_inline(k): run.append(k)
            else: flush()
        flush()
    wrap_inline(root)
    # strip leading/trailing <br> in paragraphs, empty paragraphs
    for p in root.find_all('p'):
        while p.contents and isinstance(p.contents[0], Tag) and p.contents[0].name == 'br': p.contents[0].decompose()
        while p.contents and isinstance(p.contents[-1], Tag) and p.contents[-1].name == 'br': p.contents[-1].decompose()
        if not p.get_text(strip=True) and not p.find(['img', 'figure']): p.decompose()
    # paragraphs that are only bold text and look like headings -> h3
    for p in root.find_all('p'):
        if p.parent is not root: continue
        kids = [k for k in p.contents if not (isinstance(k, NavigableString) and not k.strip())]
        if len(kids) == 1 and isinstance(kids[0], Tag) and kids[0].name == 'strong':
            t = p.get_text(' ', strip=True)
            if 3 < len(t) < 110 and not t.endswith(('.', ';', ',')):
                h = soup.new_tag('h3'); h.string = fix_caps(t.rstrip(':')); p.replace_with(h)
    # FAQ: h2 with "питання"/"FAQ", followed by h3/h4 + answer blocks
    faq = []
    for h2 in root.find_all('h2'):
        t = h2.get_text().lower()
        if not ('часто' in t and 'питання' in t) and 'faq' not in t: continue
        qtag = None; items = []; n = h2.find_next_sibling()
        while n is not None and n.name != 'h2':
            nxt = n.find_next_sibling()
            if n.name in ('h3', 'h4'):
                items.append([n, []])
            elif items:
                items[-1][1].append(n)
            n = nxt
        if len(items) < 2: continue
        box = soup.new_tag('div'); box['class'] = 'faq'
        for q, ans in items:
            det = soup.new_tag('details'); summ = soup.new_tag('summary')
            summ.append(q.get_text(' ', strip=True))
            ico = soup.new_tag('span'); ico['class'] = 'faq__icon'; ico['aria-hidden'] = 'true'; summ.append(ico)
            det.append(summ)
            body = soup.new_tag('div'); body['class'] = 'faq__a'
            for a_ in ans: body.append(a_.extract())
            det.append(body); box.append(det)
            faq.append((q.get_text(' ', strip=True), text_of(str(body))))
            q.decompose()
        h2.insert_after(box)
    # tables
    for t in root.find_all('table'):
        wrap = soup.new_tag('div'); wrap['class'] = 'table-wrap'; wrap['role'] = 'region'; wrap['tabindex'] = '0'
        cap = t.find_previous_sibling()
        wrap['aria-label'] = cap.get_text(' ', strip=True)[:80] if cap is not None and cap.name in ('h2', 'h3', 'p') else 'Таблиця'
        t.wrap(wrap)
        for td in t.find_all('td'):
            if re.search(r'(від|до)\s[\d\s]+(грн|₴)|\d\s?грн', td.get_text()): td['class'] = 'price'
        hint = soup.new_tag('p'); hint['class'] = 'table-scroll-hint'; hint.string = '← Гортайте таблицю горизонтально →'
        wrap.insert_after(hint)
    # normalise heading levels: content sits under the page h1, never skip a level
    last = 1
    for h in root.find_all(['h2', 'h3', 'h4', 'h5', 'h6']):
        lv = int(h.name[1])
        if lv > last + 1: lv = last + 1; h.name = f'h{lv}'
        last = lv
    # heading ids + toc
    toc = []; seen = set()
    for h in root.find_all('h2'):
        hid = slugify(h.get_text(' ', strip=True), 48)
        base, i = hid, 2
        while hid in seen: hid = f'{base}-{i}'; i += 1
        seen.add(hid); h['id'] = hid
        toc.append((hid, h.get_text(' ', strip=True)))
    # remove attributes left from WP
    for tag in root.find_all(True):
        for a in list(tag.attrs):
            if a not in ('href', 'src', 'srcset', 'sizes', 'width', 'height', 'alt', 'loading', 'decoding', 'fetchpriority', 'class', 'id', 'colspan', 'rowspan', 'target', 'rel', 'role', 'tabindex', 'aria-label', 'aria-hidden', 'data-component'):
                del tag[a]
    out = ''.join(str(c) for c in root.contents)
    out = out.replace('<br/>', '<br>')
    return out, toc, faq

# ------------------------------------------------------------------ shared UI fragments
def phone_link(cls=''):
    return f'<a href="tel:{C["phone_href"]}" class="{cls}">{C["phone"]}</a>'

def messengers(variant=''):
    items = [('viber', 'Viber', C['viber']), ('telegram', 'Telegram', C['telegram']), ('whatsapp', 'WhatsApp', C['whatsapp'])]
    out = []
    for k, name, href in items:
        ext = '' if href.startswith('viber') else ' target="_blank" rel="noopener"'
        label = '' if variant == 'icons' else f'<span>{name}</span>'
        out.append(f'<a class="messenger messenger--{k}" href="{href}"{ext} aria-label="Написати у {name}">{ic(k)}{label}</a>')
    return f'<div class="messengers{" messengers--icons" if variant == "icons" else ""}">{"".join(out)}</div>'

def brand(light=False):
    return (f'<a class="brand{" brand--light" if light else ""}" href="{R}" aria-label="{D.SITE_NAME} — на головну">'
            f'<span class="brand__mark" aria-hidden="true">{EMBLEM}</span>'
            f'<span class="brand__text"><span class="brand__small">Адвокат</span><span class="brand__name">Одинцова</span><span class="brand__sub">і колеги</span></span></a>')

def btn_consult(label='Записатися на консультацію', cls='btn', topic='', icon=True):
    t = f' data-consult="{esc(topic)}"' if topic is not None else ''
    return f'<a href="{R}konsultatsiyi/" class="{cls}"{t}>{label}{ic("arrow") if icon else ""}</a>'

def form_html(fid, variant='full', topic='', submit='Надіслати запит', night=False):
    f_email = '' if variant == 'short' else f'''
      <div class="field"><label for="{fid}-email">Email</label><input id="{fid}-email" name="email" type="email" autocomplete="email" placeholder="name@example.com"><span class="field__error" role="alert">Перевірте формат email</span></div>'''
    f_msg = '' if variant == 'short' else f'''
      <div class="field"><label for="{fid}-msg">Коротко опишіть ситуацію</label><textarea id="{fid}-msg" name="message" rows="4" placeholder="Наприклад: потрібна допомога з розлученням, у нас двоє дітей…"></textarea></div>'''
    row_cls = 'form__row form__row--2'
    return f'''<div class="form-wrap">
    <form class="form" data-form action="{R}send.php" method="post" novalidate>
      <input type="hidden" name="topic" value="{esc(topic)}">
      <div class="form__hp" aria-hidden="true"><label>Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
      <div class="{row_cls}">
        <div class="field"><label for="{fid}-name">Ваше ім’я <span class="req" aria-hidden="true">*</span></label><input id="{fid}-name" name="name" type="text" autocomplete="name" required placeholder="Ім’я"><span class="field__error" role="alert">Вкажіть, як до вас звертатися</span></div>
        <div class="field"><label for="{fid}-phone">Телефон <span class="req" aria-hidden="true">*</span></label><input id="{fid}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="+38 (0__) ___ __ __"><span class="field__error" role="alert">Вкажіть коректний номер телефону</span></div>
      </div>{f_email}{f_msg}
      <div class="form__status" role="status" aria-live="polite"></div>
      <button type="submit" class="btn btn--block">{submit}{ic("arrow")}</button>
      <p class="form__consent">Надсилаючи форму, ви погоджуєтеся на обробку персональних даних для зв’язку з вами. Інформація конфіденційна та захищена адвокатською таємницею.</p>
    </form>
    <div class="form-success" tabindex="-1">
      <div class="form-success__icon">{ic("check")}</div>
      <p class="h3">Дякуємо, запит отримано</p>
      <p class="muted">Ми зв’яжемося з вами найближчим часом у робочі години ({C["hours"]}).</p>
      <button type="button" class="btn btn--ghost btn--sm" data-form-again>Надіслати ще один запит</button>
    </div>
  </div>'''

def contact_card(topic=''):
    return f'''<aside class="contact-card" aria-label="Швидкий зв’язок">
  <p class="contact-card__title">Обговоримо вашу ситуацію</p>
  <p>Розкажіть про справу — адвокат оцінить перспективи та запропонує план дій.</p>
  <a class="contact-card__phone" href="tel:{C["phone_href"]}">{C["phone"]}</a>
  <div class="contact-card__hours" data-hours><span class="dot-live" aria-hidden="true"></span><span data-hours-text>{C["hours"]}</span></div>
  {btn_consult('Записатися на консультацію', 'btn btn--block', topic)}
  {messengers('icons')}
</aside>'''

def cta_inline(title='Потрібна консультація щодо вашої справи?', text='Опишіть ситуацію — адвокат оцінить ризики, перспективи і терміни, а також підкаже, які документи знадобляться.', topic=''):
    return f'''<div class="cta-inline">
  <span class="cta-inline__emblem" aria-hidden="true">{EMBLEM}</span>
  <div class="cta-inline__text"><p class="cta-inline__title">{title}</p><p>{text}</p></div>
  <div class="btn-row">{btn_consult('Отримати консультацію', 'btn btn--gold', topic)}<a class="btn btn--ghost-light" href="tel:{C["phone_href"]}">{ic("phone")}{C["phone"]}</a></div>
</div>'''

PRICING_MODELS = [
    ('clock', 'Погодинна ставка', 'Найпоширеніший вид винагороди. Кінцева сума фіксується, виходячи з підрахунку всього часу, витраченого на справу. Сама погодинна ставка обговорюється з клієнтом під час першого прийому.'),
    ('doc', 'Фіксована оплата', 'За попередньою домовленістю з клієнтом, а також залежно від складності справи, можлива фіксована оплата.'),
    ('percent', 'Ставка плюс відсоток', 'У ряді випадків можлива угода, за якої, крім погодинної ставки або фіксованої оплати, встановлюється додаткова винагорода залежно від результату справи.'),
]
def pricing_models(note=True):
    cells = ''.join(f'<article class="model reveal" style="--d:{i*0.08}s"><span class="model__icon" aria-hidden="true">{ic(k)}</span><h3>{t}</h3><p>{d}</p></article>' for i, (k, t, d) in enumerate(PRICING_MODELS))
    n = (f'<p class="models-note">{ic("info")}<span>Вартість у кожному випадку розраховується індивідуально — після консультації та ознайомлення з ситуацією і документами. '
         f'За умови правильно складеного договору витрати на правову допомогу можна вимагати відшкодувати зі сторони, яка програла суд.</span></p>') if note else ''
    return f'<div class="models">{cells}</div>{n}'

def author_card():
    return f'''<aside class="author-card">
  {img('/wp-content/uploads/2019/07/profile-1h1.jpg', 'Адвокат Ірина Одинцова', '88px')}
  <div>
    <p class="author-card__name">Ірина Одинцова</p>
    <p class="author-card__role">Адвокат, кандидат юридичних наук</p>
    <p>Спеціалізується на міжнародному приватному (сімейному) праві і захисті прав людини в міжнародних організаціях.</p>
    <a class="link" href="{R}pro-nas/">Про адвоката {ic("arrow")}</a>
  </div>
</aside>'''

def breadcrumbs(items):
    lis = []
    for i, (name, path) in enumerate(items):
        if path is None or i == len(items) - 1:
            lis.append(f'<li><span aria-current="page">{esc(name)}</span></li>')
        else:
            lis.append(f'<li><a href="{R}{path}">{esc(name)}</a></li>')
    return f'<nav class="breadcrumbs" aria-label="Навігаційний ланцюжок"><ol>{"".join(lis)}</ol></nav>'

def page_hero(title, crumbs, lead='', eyebrow='', aside='', actions=True, extra='', night=False, topic=''):
    act = ''
    if actions:
        act = f'<div class="btn-row">{btn_consult("Записатися на консультацію", "btn", topic)}<a class="btn btn--ghost" href="tel:{C["phone_href"]}">{ic("phone")}{C["phone"]}</a></div>'
    eb = f'<span class="eyebrow">{esc(eyebrow)}</span><br>' if eyebrow else ''
    grid_cls = 'page-hero__grid page-hero__grid--aside' if aside else 'page-hero__grid'
    return f'''<section class="page-hero{" page-hero--night night" if night else ""}">
  <span class="page-hero__emblem" aria-hidden="true">{EMBLEM}</span>
  <div class="container">
    {breadcrumbs(crumbs)}
    <div class="{grid_cls}">
      <div>
        <div style="margin-top:28px">{eb}</div>
        <h1 class="h1">{title}</h1>
        {f'<p class="lead">{lead}</p>' if lead else ''}
        {extra}
        {act}
      </div>
      {aside}
    </div>
  </div>
</section>'''

def contact_section(title='Розкажіть про вашу ситуацію', lead='Залиште контакти — адвокат зв’яжеться з вами, уточнить деталі та запропонує зручний час консультації. Первинну консультацію можна отримати також по телефону.', topic='', fid='contact'):
    return f'''<section class="section night" id="contact" aria-labelledby="{fid}-title">
  <div class="container contact-sec">
    <div class="reveal">
      <span class="eyebrow">Консультація</span>
      <h2 class="h2" id="{fid}-title" style="margin-top:18px">{title}</h2>
      <p class="lead" style="margin-top:20px">{lead}</p>
      <ul class="contact-list">
        <li><span class="strip__icon" aria-hidden="true">{ic("phone")}</span><div><span class="contact-list__label">Телефони</span><span class="contact-list__value"><a href="tel:{C["phone_href"]}">{C["phone"]}</a> · <a href="tel:{C["phone2_href"]}">{C["phone2"]}</a></span></div></li>
        <li><span class="strip__icon" aria-hidden="true">{ic("mail")}</span><div><span class="contact-list__label">Email</span><span class="contact-list__value"><a href="mailto:{C["email"]}">{C["email"]}</a></span></div></li>
        <li><span class="strip__icon" aria-hidden="true">{ic("pin")}</span><div><span class="contact-list__label">Офіс · {C["hours"]}</span><span class="contact-list__value">{C["city"]}, {C["street"]}</span></div></li>
      </ul>
      <div style="margin-top:28px">{messengers()}</div>
    </div>
    <div class="form-panel reveal" style="--d:.1s">
      {form_html(fid, 'full', topic, 'Надіслати запит', True)}
    </div>
  </div>
</section>'''

def svc_card(path, i=None, show_children=True):
    s = SERVICE_BY_PATH[path]
    subs = ''
    if show_children and s.get('children'):
        names = [n for _, n in s['children']][:4]
        more = len(s['children']) - len(names)
        subs = '<div class="svc__subs">' + ''.join(f'<span>{esc(n)}</span>' for n in names) + (f'<span>+{more}</span>' if more > 0 else '') + '</div>'
    num = f'<span class="svc__num">{i:02d}</span>' if i else ''
    return f'''<a class="svc reveal" href="{R}{path}">{num}<h3 class="svc__title">{esc(s["nav"])}</h3><p class="svc__desc">{esc(s["short"])}</p>{subs}<span class="svc__more">Детальніше{ic("arrow")}</span></a>'''

def sublinks(items):
    return '<nav class="sublinks" aria-label="Послуги">' + ''.join(f'<a href="{R}{p}">{esc(n)}{ic("arrow")}</a>' for p, n in items) + '</nav>'

# ------------------------------------------------------------------ header / footer / layout
def nav_html(current):
    groups = [g for g in ('advocate', 'legal', 'business')]
    cols = []
    for g in groups:
        G = D.GROUPS[g]
        items = ''.join(f'<li><a href="{R}{s["path"]}">{esc(s["nav"])}</a></li>' for s in D.SERVICES if s['group'] == g)
        cols.append(f'<div><a class="mega__title" href="{R}{G["hub"]}">{G["title"]}</a><ul class="mega__list">{items}</ul></div>')
    aside = f'''<div class="mega__aside"><p class="h3">Не знаєте, з чого почати?</p><p>Опишіть ситуацію — адвокат визначить, який напрям права і які дії потрібні саме вам.</p>{btn_consult("Консультація", "btn btn--gold btn--sm", "")}</div>'''
    def cur(paths):
        return ' is-active' if any(current == p or (p and current.startswith(p)) for p in paths) else ''
    svc_paths = [s['path'] for s in D.SERVICES] + ['poslugi-advokata/', 'yuridichni-poslugi/'] + list(CHILD_PARENT.keys())
    info_paths = ['korisna-informatsiya/', 'stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/']
    def link(path, label):
        ac = ' aria-current="page"' if current == path else ''
        cl = ' is-active' if current.startswith(path) and current != path and path else ''
        return f'<li class="nav__item"><a class="nav__link{cl}" href="{R}{path}"{ac}>{label}</a></li>'
    return f'''<nav class="nav" aria-label="Головне меню"><ul class="nav__list">
  <li class="nav__item nav__item--has-menu"><button class="nav__link{cur(svc_paths)}" aria-expanded="false" aria-controls="mega-services">Послуги{ic("chev")}</button>
    <div class="mega" id="mega-services">{"".join(cols)}{aside}</div></li>
  {link('nashi-tsini/', 'Ціни')}
  {link('pro-nas/', 'Про адвоката')}
  {link('novini/', 'Статті')}
  <li class="nav__item nav__item--has-menu"><button class="nav__link{cur(info_paths)}" aria-expanded="false" aria-controls="dd-info">Корисне{ic("chev")}</button>
    <div class="dropdown" id="dd-info"><a href="{R}korisna-informatsiya/">Корисна інформація</a><a href="{R}korisna-informatsiya/rozmir-sudovih-stavok/">Розмір судових ставок</a><a href="{R}korisna-informatsiya/sudi-m-dnipro/">Суди м. Дніпро</a><a href="{R}stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/">Стажування для адвокатів</a></div></li>
  {link('kontakty/', 'Контакти')}
</ul></nav>'''

def header_html(current):
    return f'''<header class="site-header">
  <div class="container site-header__bar">
    {brand()}
    {nav_html(current)}
    <div class="header-actions">
      <a class="header-phone" href="tel:{C["phone_href"]}"><span>{C["hours_short"]}</span>{C["phone"]}</a>
      {btn_consult('Консультація', 'btn btn--sm header-cta', '', False)}
      <button class="burger" type="button" aria-label="Відкрити меню" aria-controls="drawer" aria-expanded="false" data-drawer-open><span></span></button>
    </div>
  </div>
</header>'''

def drawer_html():
    groups = ''
    for g in ('advocate', 'legal', 'business'):
        G = D.GROUPS[g]
        groups += f'<p class="drawer__label">{G["title"]}</p>' + ''.join(f'<a href="{R}{s["path"]}">{esc(s["nav"])}</a>' for s in D.SERVICES if s['group'] == g)
    return f'''<div class="drawer" id="drawer" aria-hidden="true">
  <div class="drawer__backdrop" data-drawer-close></div>
  <div class="drawer__panel" role="dialog" aria-modal="true" aria-label="Меню">
    <div class="drawer__head">{brand()}<button class="drawer__close" type="button" aria-label="Закрити меню" data-drawer-close>{ic("close")}</button></div>
    <div class="drawer__body">
      <div class="drawer__group"><button type="button" aria-expanded="false">Послуги{ic("plus")}</button><div class="drawer__sub"><div><a href="{R}poslugi-advokata/"><strong>Усі послуги адвоката</strong></a>{groups}</div></div></div>
      <div class="drawer__group"><a href="{R}nashi-tsini/">Ціни</a></div>
      <div class="drawer__group"><a href="{R}pro-nas/">Про адвоката</a></div>
      <div class="drawer__group"><a href="{R}novini/">Статті</a></div>
      <div class="drawer__group"><button type="button" aria-expanded="false">Корисне{ic("plus")}</button><div class="drawer__sub"><div><a href="{R}korisna-informatsiya/">Корисна інформація</a><a href="{R}korisna-informatsiya/rozmir-sudovih-stavok/">Розмір судових ставок</a><a href="{R}korisna-informatsiya/sudi-m-dnipro/">Суди м. Дніпро</a><a href="{R}stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/">Стажування для адвокатів</a></div></div></div>
      <div class="drawer__group"><a href="{R}kontakty/">Контакти</a></div>
    </div>
    <div class="drawer__foot">
      <div class="drawer__contacts"><a href="tel:{C["phone_href"]}">{C["phone"]}</a><span class="muted small">{C["hours"]}</span></div>
      {btn_consult('Записатися на консультацію', 'btn btn--block', '')}
      {messengers('icons')}
    </div>
  </div>
</div>'''

def footer_html():
    adv = ''.join(f'<li><a href="{R}{s["path"]}">{esc(s["nav"])}</a></li>' for s in D.SERVICES if s['group'] == 'advocate')
    leg = ''.join(f'<li><a href="{R}{s["path"]}">{esc(s["nav"])}</a></li>' for s in D.SERVICES if s['group'] in ('legal', 'business'))
    return f'''<footer class="site-footer night">
  <div class="container footer__top">
    <div class="footer__about">
      {brand(True)}
      <p>Кваліфікована юридична допомога в судових справах, швидке й ефективне рішення ваших правових питань у Дніпрі та за його межами.</p>
      <div class="footer__social">
        <a href="{C["instagram"]}" target="_blank" rel="noopener" aria-label="Instagram">{ic("instagram")}</a>
        <a href="{C["facebook"]}" target="_blank" rel="noopener" aria-label="Facebook">{ic("facebook")}</a>
        <a href="{C["telegram"]}" target="_blank" rel="noopener" aria-label="Telegram">{ic("telegram")}</a>
        <a href="{C["viber"]}" aria-label="Viber">{ic("viber")}</a>
        <a href="{C["whatsapp"]}" target="_blank" rel="noopener" aria-label="WhatsApp">{ic("whatsapp")}</a>
      </div>
    </div>
    <div><p class="footer__title">Послуги адвоката</p><ul class="footer__list">{adv}</ul></div>
    <div><p class="footer__title">Юридичні послуги</p><ul class="footer__list">{leg}</ul></div>
    <div class="footer__contact">
      <p class="footer__title">Контакти</p>
      <ul class="footer__list">
        <li><a href="tel:{C["phone_href"]}">{C["phone"]}</a></li>
        <li><a href="tel:{C["phone2_href"]}">{C["phone2"]}</a></li>
        <li><a href="mailto:{C["email"]}">{C["email"]}</a></li>
        <li>{C["zip"]}, {C["city"]},<br>{C["street"]}</li>
        <li>{C["hours"]}</li>
      </ul>
      <p class="footer__title" style="margin-top:28px">Сайт</p>
      <ul class="footer__list"><li><a href="{R}nashi-tsini/">Ціни</a></li><li><a href="{R}novini/">Статті</a></li><li><a href="{R}kontakty/">Контакти</a></li></ul>
    </div>
  </div>
  <div class="container footer__bottom">
    <span>© <span data-year>{date.today().year}</span> {D.SITE_NAME}. Усі права захищено.</span>
    <span><a href="{R}karta-sajtu/">Карта сайту</a> · <a href="{R}assets/content_use_rules_ua.pdf" target="_blank" rel="noopener">Правила використання контенту сайту</a></span>
  </div>
</footer>'''

def dialog_html():
    return f'''<dialog class="dialog" id="consult-dialog" aria-labelledby="consult-dialog-title">
  <div class="dialog__head">
    <div><p class="h3" id="consult-dialog-title">Запис на консультацію</p><p>Залиште номер — адвокат передзвонить у робочий час. <span id="consult-dialog-topic" hidden></span></p></div>
    <button class="dialog__close" type="button" aria-label="Закрити" data-dialog-close>{ic("close")}</button>
  </div>
  <div class="dialog__body">
    {form_html('dlg', 'dialog', '', 'Замовити дзвінок')}
    <div class="dialog__or">або напишіть у месенджер</div>
    {messengers()}
  </div>
</dialog>'''

def action_bar():
    return f'''<div class="action-bar" aria-label="Швидкі дії">
  <a class="btn btn--ghost" href="tel:{C["phone_href"]}">{ic("phone")}Зателефонувати</a>
  {btn_consult('Консультація', 'btn', '', False)}
</div>'''

def jsonld_org():
    return {
        '@context': 'https://schema.org', '@type': ['LegalService', 'Attorney'], '@id': D.SITE_URL + '#org',
        'name': D.SITE_NAME, 'url': D.SITE_URL, 'telephone': '+38 ' + C['phone'], 'email': C['email'],
        'image': D.SITE_URL + 'assets/img/og.jpg', 'logo': D.SITE_URL + 'assets/img/emblem.svg', 'priceRange': '₴₴',
        'address': {'@type': 'PostalAddress', 'streetAddress': C['street'], 'addressLocality': 'Дніпро', 'postalCode': C['zip'], 'addressCountry': 'UA'},
        'geo': {'@type': 'GeoCoordinates', 'latitude': C['geo'][0], 'longitude': C['geo'][1]},
        'openingHoursSpecification': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': '10:00', 'closes': '19:00'}],
        'sameAs': [C['instagram'], C['facebook']],
        'founder': {'@type': 'Person', 'name': 'Ірина Одинцова', 'jobTitle': 'Адвокат', 'honorificSuffix': 'кандидат юридичних наук'},
    }

ASSET_V = {}
def asset(path):
    if path not in ASSET_V:
        ASSET_V[path] = hashlib.md5(open(os.path.join(SRC, 'assets', path), 'rb').read()).hexdigest()[:8]
    return f'{R}assets/{path}?v={ASSET_V[path]}'

def layout(page, body):
    path = page['path']
    title = page['meta_title']
    desc = page.get('meta_desc', '')
    canonical = D.SITE_URL + path
    ld = [jsonld_org()] + page.get('jsonld', [])
    if page.get('crumbs') and len(page['crumbs']) > 1:
        ld.append({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': D.SITE_URL + (p or '')} for i, (n, p) in enumerate(page['crumbs']) if p is not None]})
    og_img = page.get('og_image') or (D.SITE_URL + 'assets/img/og.jpg')
    robots = '<meta name="robots" content="noindex, follow">' if page.get('noindex') else ''
    ldjson = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    cfg = json.dumps({'email': C['email'], 'phone': C['phone'], 'phoneHref': C['phone_href'], 'formEndpoint': ''}, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
{page.get("head_extra", "")}
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#121012">
<meta property="og:type" content="{page.get("og_type", "website")}">
<meta property="og:locale" content="uk_UA">
<meta property="og:site_name" content="{D.SITE_NAME}">
<meta property="og:title" content="{esc(page.get("og_title") or title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{R}assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{R}assets/img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{R}assets/img/apple-touch-icon.png">
<link rel="manifest" href="{R}site.webmanifest">
<link rel="preload" href="{R}assets/fonts/manrope-cyrillic-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{R}assets/fonts/cormorant-garamond-cyrillic-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset("css/main.css")}">
<script>window.SITE_CONFIG={cfg};</script>
<script src="{asset("js/main.js")}" defer></script>
{ldjson}
</head>
<body class="page-{page.get("kind", "page")}">
<a class="skip-link" href="#main">Перейти до вмісту</a>
{header_html(path)}
<main id="main">
{body}
</main>
{footer_html()}
{action_bar()}
{drawer_html()}
{dialog_html()}
</body>
</html>
'''

EMBLEM = open(os.path.join(SRC, 'assets/img/emblem.svg'), encoding='utf-8').read().replace('<svg ', '<svg aria-hidden="true" focusable="false" ', 1)

# ------------------------------------------------------------------ output
def rel_prefix(path):
    depth = len([x for x in path.split('/') if x])
    return '../' * depth if depth else './'

def write_page(path, html_out):
    pref = rel_prefix(path)
    out = html_out.replace(R, pref)
    # './' + '' for home links -> './'
    out = out.replace('href="./"', 'href="./"')
    dest = os.path.join(DIST, path, 'index.html') if not path.endswith('.html') else os.path.join(DIST, path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(out)

from pages import build_all  # noqa: E402  (page renderers live in pages.py)

if __name__ == '__main__':
    if os.path.exists(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(DIST, 'assets'))
    open(os.path.join(DIST, '.nojekyll'), 'w').close()  # GitHub Pages: serve files as-is
    build_all(sys.modules[__name__])
    for f in ('send.php', 'robots.txt', 'site.webmanifest', '.htaccess'):
        fp = os.path.join(SRC, 'static', f)
        if os.path.exists(fp): shutil.copy(fp, os.path.join(DIST, f))
    uniq = sorted(set(WARN))
    for w in uniq: print('WARN', w)
    print('built', len(os.listdir(DIST)), 'top-level entries')
