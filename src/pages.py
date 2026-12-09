# -*- coding: utf-8 -*-
"""Page renderers. Called from build.py with the build module as `B`."""
import json, os, re
from urllib.parse import urlparse
from icons import ic

H1_OVERRIDE = {
    'korisna-informatsiya/sudi-m-dnipro/': 'Суди м. Дніпро',
    'korisna-informatsiya/rozmir-sudovih-stavok/': 'Розмір судових ставок',
    'mizhnarodne-pravo/': 'Адвокат з міжнародного права',
    'poslugi-advokata/advokat-po-simejnih-spravah/': 'Адвокат у сімейних справах',
    'bankrutstvo-pidpriyemstv/': 'Юридичні послуги з ліквідації підприємств через банкрутство',
    'yuridichni-poslugi/vstanovlennya-faktiv/': 'Встановлення фактів, що мають юридичне значення',
    'stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/': 'Стажування для майбутніх адвокатів у Дніпрі',
    'poslugi-advokata/advokat-po-simejnih-spravah/viznannya-i-osporyuvannya-batkivstva/': 'Послуги адвоката з визнання або оспорювання батьківства',
}
PAGE_OPTS = {
    'poslugi-advokata/advokat-po-simejnih-spravah/': {'strip_before': 'Сімейний адвокат — це фахівець'},
    'poslugi-advokata/advokat-po-simejnih-spravah/rozirvannya-shlyubu/': {'strip_before': '<h2>Допомога адвоката при розірванні шлюбу'},
    'poslugi-advokata/': {'strip_before': '<h2>Послуги адвоката у цивільних справах'},
    'likvidatsiya-pidpriyemstv/': {},
}
HERO_POINTS = {
    'poslugi-advokata/advokat-po-simejnih-spravah/': ['Повний супровід — від договору до перемоги', 'Гарантовано повна конфіденційність', 'Тільки чесні перспективи справи', 'Гнучкі умови оплати послуг'],
    'poslugi-advokata/advokat-po-simejnih-spravah/rozirvannya-shlyubu/': ['Без особистої присутності', 'Без згоди одного з подружжя', 'Якщо місцезнаходження одного з подружжя невідоме', 'Розлучення з іноземцем'],
}
HERO_POINTS_TITLE = {
    'poslugi-advokata/advokat-po-simejnih-spravah/rozirvannya-shlyubu/': 'Допомагаємо в найскладніших випадках розлучення:',
}
EMOJI_RE = re.compile('[←-⇿⌀-➿⬀-⯿\U0001F000-\U0001FAFF️‍≡]')

def clean_meta(s):
    s = EMOJI_RE.sub('', s or '')
    s = re.sub(r'\s+', ' ', s).strip(' "\'')
    s = s.replace('Днепре', 'Дніпрі')
    return s

def cap1(s):
    s = (s or '').strip()
    return s[:1].upper() + s[1:]

def build_all(B):
    D = B.D; C = D.CONTACT; R = B.R
    SOURCE = B.SOURCE
    built = []   # (path, title, section)

    def src(path):
        key = 'uk' if path == '' else 'uk/' + path.rstrip('/')
        return SOURCE.get(key)

    seen_titles = set()
    def meta_title(rec, fallback):
        t = clean_meta(rec.get('title') if rec else '') or fallback
        if t in seen_titles and fallback: t = fallback  # WP gave several pages the parent's title
        if len(t) < 34 and 'Дніпр' not in t: t += ' — адвокат у Дніпрі'
        seen_titles.add(t)
        return t

    def meta_desc(rec, body_html=''):
        d = clean_meta(rec.get('description') if rec else '')
        d = re.sub(r'\s*(Заходьте на наш сайт|Або телефонуйте нам[^.!]*|телефонуйте нам[^.!]*)\s*', ' ', d).strip(' .,') if d else ''
        if len(d) < 70 and body_html:
            d = (d + '. ' if d else '') + B.excerpt(body_html, 150)
        if len(d) > 160:  # keep snippets readable: end on a sentence, else on a word
            cut = d[:158]; dot = max(cut.rfind('. '), cut.rfind('? '), cut.rfind('! '))
            d = cut[:dot + 1] if dot > 90 else cut.rsplit(' ', 1)[0].rstrip(',.;:–—-') + '…'
        if len(d) < 40 and rec: d = (d.strip(' .') + '. ' if d.strip(' .') else '') + f"{rec.get('h1') or ''}. Статті та коментарі адвоката Ірини Одинцової, Дніпро"
        if '096 234 05 90' not in d and len(d) < 130:
            d = d.strip(' .…') + '. Консультація: 096 234 05 90.'
        return d.strip()

    def emit(page, body, section='Інше'):
        B.write_page(page['path'], B.layout(page, body))
        built.append((page['path'], page.get('h1') or page['meta_title'], section))

    # ------------------------------------------------------------ posts data
    posts = []
    for key, rec in SOURCE.items():
        if not rec.get('is_post') or not key.startswith('uk/'): continue
        if len(B.text_of(rec['html'])) < 120 and '<img' not in rec['html']: continue
        path = key[3:] + '/'
        cats = [D.POST_CATS[c] for c in rec.get('categories', []) if c in D.POST_CATS]
        cats = list(dict.fromkeys(cats)) or ['Юридичні аспекти']
        posts.append(dict(path=path, rec=rec, title=cap1(rec['h1']), date=rec.get('date', ''), cats=cats, thumb=rec.get('thumb', '')))
    posts.sort(key=lambda p: (p['date'] or '0000'), reverse=True)
    POST_BY_PATH = {p['path']: p for p in posts}

    def post_card(p, feature=False, eager=False):
        media = B.img(p['thumb'], p['title'], '(min-width: 1040px) 400px, (min-width: 700px) 50vw, 100vw', '', eager) if p['thumb'] else ''
        if not media:
            media = f'<span class="post-card__ph">{B.EMBLEM}</span>'
        meta = f'<span class="post-card__cat">{B.esc(p["cats"][0])}</span>' + (f'<time datetime="{p["date"]}">{B.fmt_date(p["date"])}</time>' if p['date'] else '')
        exc = B.excerpt(p['rec']['html'], 190 if feature else 140)
        cat_slugs = ' '.join(B.slugify(c) for c in p['cats'])
        if feature:
            return f'''<a class="post-card post-card--feature reveal" href="{R}{p["path"]}" data-cat="{cat_slugs}"><div class="post-card__media">{media}</div><div class="post-card__body"><div class="post-card__meta">{meta}</div><h2 class="post-card__title">{B.esc(p["title"])}</h2>{f'<p class="post-card__excerpt">{B.esc(exc)}</p>' if exc else ''}<span class="link">Читати статтю{ic("arrow")}</span></div></a>'''
        return f'''<a class="post-card reveal" href="{R}{p["path"]}" data-cat="{cat_slugs}"><div class="post-card__media">{media}</div><div class="post-card__meta">{meta}</div><h3 class="post-card__title">{B.esc(p["title"])}</h3>{f'<p class="post-card__excerpt">{B.esc(exc)}</p>' if exc else ''}</a>'''

    # ------------------------------------------------------------ doc layout helper
    def doc_layout(prose_html, toc, aside_extra='', toc_title='Зміст'):
        toc_items = ''.join(f'<li><a href="#{i}">{B.esc(t)}</a></li>' for i, t in toc)
        toc_desktop = f'<nav class="toc" aria-label="Зміст сторінки"><p class="toc__title">{toc_title}</p><ol>{toc_items}</ol></nav>' if len(toc) >= 3 else ''
        toc_mobile = f'<details class="toc-mobile"><summary>{toc_title} · {len(toc)} розділів{ic("chev")}</summary><ol>{toc_items}</ol></details>' if len(toc) >= 3 else ''
        return f'''<div class="container"><div class="doc">
  <article class="prose">{toc_mobile}{prose_html}</article>
  <aside class="doc__aside">{toc_desktop}{aside_extra}</aside>
</div></div>'''

    def inject(html_text, page_path, topic):
        # component markers
        html_text = html_text.replace('<div data-component="pricing-models"></div>', '<h3>Моделі оплати</h3>' + B.pricing_models(False))
        # inline CTA after the 2nd h2 (long pages) or at the end
        parts = re.split(r'(?=<h2 )', html_text)
        if len(parts) >= 4:
            parts.insert(3, B.cta_inline(topic=topic))
            html_text = ''.join(parts)
        else:
            html_text += B.cta_inline(topic=topic)
        return html_text

    def mini_aside(topic):
        return f'''<div class="contact-card" style="padding:24px"><p class="contact-card__title" style="font-size:1.35rem">Маєте запитання?</p><p>Первинна консультація можлива також по телефону.</p><a class="contact-card__phone" style="font-size:1.25rem" href="tel:{C["phone_href"]}">{C["phone"]}</a>{B.btn_consult("Записатися", "btn btn--block btn--sm", topic)}</div>'''

    # ------------------------------------------------------------ generic content page (services, info)
    def render_content(path, kind='service'):
        rec = src(path)
        if not rec: B.WARN.append('no source for ' + path); return
        svc = B.SERVICE_BY_PATH.get(path)
        parent = B.CHILD_PARENT.get(path)
        group_key = (svc or parent or {}).get('group')
        name = B.NAV_NAME.get(path)
        h1 = H1_OVERRIDE.get(path) or cap1(B.fix_caps(rec['h1']))
        page = dict(path=path, kind=kind, h1=h1, src_h1=rec['h1'])
        html_body, toc, faq = B.transform(rec['html'], page, PAGE_OPTS.get(path))
        topic = name or h1
        # crumbs
        crumbs = [('Головна', '')]
        if group_key:
            G = D.GROUPS[group_key]
            crumbs.append((G['title'] if group_key != 'business' else 'Юридичні послуги', G['hub']))
        elif path.startswith('korisna-informatsiya/'):
            crumbs.append(('Корисна інформація', 'korisna-informatsiya/'))
        if parent: crumbs.append((parent['nav'], parent['path']))
        crumbs.append((name or h1, path))
        page['crumbs'] = crumbs
        page['meta_title'] = meta_title(rec, h1)
        page['meta_desc'] = meta_desc(rec, html_body)
        # hero
        lead = (svc or {}).get('short', '')
        if not lead:
            first_p = re.search(r'<p>(.*?)</p>', html_body, re.S)
            if first_p and len(B.text_of(first_p.group(1))) < 300 and kind == 'service':
                lead = ''
        extra = ''
        pts = HERO_POINTS.get(path)
        if pts:
            extra = (f'<p style="margin-top:28px;font-weight:700">{HERO_POINTS_TITLE[path]}</p>' if path in HERO_POINTS_TITLE else '') + \
                    '<ul class="hero-points">' + ''.join(f'<li>{ic("check")}<span>{B.esc(p)}</span></li>' for p in pts) + '</ul>'
        eyebrow = (D.GROUPS[group_key]['title'] if group_key else ('Корисна інформація' if kind == 'info' else ''))
        if parent: eyebrow = parent['nav']
        hero = B.page_hero(h1, crumbs, lead, eyebrow, B.contact_card(topic), True, extra, topic=topic)
        # children links
        children_block = ''
        kids = (svc or {}).get('children') or []
        if kids:
            children_block = f'''<section class="section--tight section section--white" aria-labelledby="sub-title"><div class="container">
  <div class="group-title"><h2 class="h3" id="sub-title">Напрямки за темою «{B.esc(name)}»</h2><span class="muted small">{len(kids)} {plural(len(kids), "послуга", "послуги", "послуг")}</span></div>
  {B.sublinks(kids)}</div></section>'''
        notice = ''
        if path == 'korisna-informatsiya/rozmir-sudovih-stavok/':
            notice = f'<div class="notice">{ic("info")}<span>Ставки в таблиці наведені станом на 2016 рік, як в оригінальній публікації. Актуальні ставки та реквізити для сплати судового збору уточнюйте на офіційному сайті <a href="https://court.gov.ua/" target="_blank" rel="noopener">court.gov.ua</a> або на консультації.</span></div>'
        prose = notice + inject(html_body, path, topic) + B.author_card()
        if faq:
            page['jsonld'] = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]
        if kind == 'service':
            page.setdefault('jsonld', []).append({'@context': 'https://schema.org', '@type': 'Service', 'name': h1, 'serviceType': name or h1,
                'provider': {'@id': D.SITE_URL + '#org'}, 'areaServed': {'@type': 'City', 'name': 'Дніпро'}, 'url': D.SITE_URL + path})
        body = hero + children_block + doc_layout(prose, toc, mini_aside(topic))
        # related
        rel = []
        if parent:
            rel = [(p, n) for p, n in parent['children'] if p != path]
            rel = [(parent['path'], parent['nav'])] + rel
        elif group_key:
            rel = [(s['path'], s['nav']) for s in D.SERVICES if s['group'] == group_key and s['path'] != path]
        if rel:
            body += f'''<section class="section section--alt" aria-labelledby="rel-title"><div class="container">
  <div class="section-head"><span class="eyebrow">Також може знадобитися</span><h2 class="h2" id="rel-title">Суміжні послуги</h2></div>
  {B.sublinks(rel[:8])}</div></section>'''
        body += B.contact_section(topic=topic)
        emit(page, body, eyebrow or 'Інше')

    def plural(n, one, few, many):
        if n % 10 == 1 and n % 100 != 11: return one
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14: return few
        return many

    # ------------------------------------------------------------ HOME
    def render_home():
        rec = src('')
        page = dict(path='', kind='home', h1=D.SITE_NAME, crumbs=None,
                    meta_title='Адвокат у Дніпрі Ірина Одинцова — консультація, ціни на послуги',
                    meta_desc='Адвокат Ірина Одинцова у Дніпрі: сімейні, міжнародні, кримінальні, цивільні, спадкові та господарські справи. Консультація адвоката: 096 234 05 90.',
                    head_extra=f'<link rel="preload" as="image" href="{R}assets/media/{hero_file(B)}" fetchpriority="high">')
        hero = f'''<section class="hero night" aria-labelledby="hero-title">
  <div class="container hero__grid">
    <div class="hero__content">
      <span class="eyebrow">Адвокат у Дніпрі · кандидат юридичних наук</span>
      <h1 class="display hero__title" id="hero-title"><span class="serif-italic">Адвокат</span>Ірина Одинцова</h1>
      <p class="lead hero__lead">Кваліфікована юридична допомога в судових справах, швидке й ефективне рішення ваших правових питань. Ми націлені на максимальний результат у захисті прав та інтересів наших клієнтів.</p>
      <div class="btn-row">{B.btn_consult('Записатися на консультацію', 'btn btn--gold', '')}<a class="btn btn--ghost" href="{R}poslugi-advokata/">Напрямки практики</a></div>
      <div class="hero__meta"><span>Пишіть у месенджер:</span>{B.messengers('icons')}</div>
    </div>
    <div class="hero__visual">
      <span class="hero__frame" aria-hidden="true"></span>
      {B.img('/wp-content/uploads/2018/08/Screenshot_20180221-131825.png', 'Адвокат Ірина Одинцова', '(min-width: 900px) 46vw, 100vw', '', True)}
      <p class="hero__badge"><b>Ірина Одинцова</b><span>Міжнародне приватне (сімейне) право, захист прав людини</span></p>
    </div>
  </div>
  <div class="hero__strip"><div class="container strip">
    <a class="strip__item" href="tel:{C["phone_href"]}"><span class="strip__icon">{ic("phone")}</span><span><span class="strip__label">Телефонуйте</span><span class="strip__value">{C["phone"]}</span><span class="strip__note">або {C["phone2"]}</span></span></a>
    <a class="strip__item" href="mailto:{C["email"]}"><span class="strip__icon">{ic("mail")}</span><span><span class="strip__label">Пишіть</span><span class="strip__value">{C["email"]}</span><span class="strip__note">Відповімо в робочий день</span></span></a>
    <a class="strip__item" href="{R}kontakty/"><span class="strip__icon">{ic("pin")}</span><span><span class="strip__label">Приїжджайте</span><span class="strip__value">{C["street"]}</span><span class="strip__note">{C["hours"]}</span></span></a>
  </div></div>
</section>'''
        # practice areas
        def rows(group):
            out = ''
            for i, s in enumerate([s for s in D.SERVICES if s['group'] == group], 1):
                out += f'<a class="practice-row" href="{R}{s["path"]}"><span class="practice-row__num">{i:02d}</span><span class="practice-row__title">{B.esc(s["nav"])}<span class="practice-row__desc">{B.esc(s["short"])}</span></span><span class="practice-row__arrow">{ic("arrow")}</span></a>'
            return out
        legal_rows = ''
        legal_list = [s for s in D.SERVICES if s['group'] in ('legal', 'business')]
        for i, s in enumerate(legal_list, 1):
            legal_rows += f'<a class="practice-row" href="{R}{s["path"]}"><span class="practice-row__num">{i:02d}</span><span class="practice-row__title">{B.esc(s["nav"])}</span><span class="practice-row__arrow">{ic("arrow")}</span></a>'
        practice = f'''<section class="section" aria-labelledby="practice-title"><div class="container">
  <div class="section-head section-head--split reveal">
    <div><span class="eyebrow">Напрямки практики</span><h2 class="h2" id="practice-title" style="margin-top:18px">Наші основні напрямки</h2></div>
    <p class="lead">Адвокати нашої компанії допомагають у судових справах і в повсякденних правових питаннях — для приватних осіб і бізнесу.</p>
  </div>
  <div class="practice">
    <div class="reveal"><div class="practice__head"><div><h3 class="h3">Послуги адвоката</h3><p>Ми допомагаємо вирішувати найскладніші судові справи</p></div><a class="link" href="{R}poslugi-advokata/">Усі{ic("arrow")}</a></div><div class="practice__list">{rows("advocate")}</div></div>
    <div class="reveal" style="--d:.1s"><div class="practice__head"><div><h3 class="h3">Юридичні послуги</h3><p>Юридична допомога у всіх життєвих ситуаціях</p></div><a class="link" href="{R}yuridichni-poslugi/">Усі{ic("arrow")}</a></div><div class="practice__list">{legal_rows}</div></div>
  </div>
</div></section>'''
        fam = B.SERVICE_BY_PATH[D.FAMILY]
        fam_links = ''.join(f'<a href="{R}{p}">{B.esc(n)}{ic("arrow")}</a>' for p, n in fam['children'])
        focus = f'''<section class="section section--tight" aria-labelledby="focus-title" style="padding-top:0"><div class="container">
  <div class="focus reveal">
    <div class="focus__main">
      <span class="focus__emblem" aria-hidden="true">{B.EMBLEM}</span>
      <span class="eyebrow">Ключова спеціалізація</span>
      <h2 class="h2" id="focus-title">Сімейні справи — від розлучення до спорів про дітей</h2>
      <p>Сімейні спори — одна з найскладніших сфер права. Перш ніж залишити минуле сімейне життя позаду, доведеться вирішити низку правових питань: розлучення, поділ майна, аліменти, місце проживання дитини.</p>
      <ul class="check-list">{''.join(f'<li>{ic("check")}<span>{t}</span></li>' for t in HERO_POINTS[D.FAMILY])}</ul>
      <div class="btn-row"><a class="btn btn--gold" href="{R}{D.FAMILY}">Сімейний адвокат{ic("arrow")}</a></div>
    </div>
    <nav class="focus__links" aria-label="Сімейні справи">{fam_links}</nav>
  </div>
</div></section>'''
        stats = ''.join(f'<div class="stat"><div class="stat__value"><span data-count="{v}">{v:,}</span><sup>{suf}</sup></div><p class="stat__label">{lbl}</p></div>'.replace(',', ' ') for v, suf, lbl in D.STATS)
        statement = f'''<section class="section night" aria-label="Наш підхід"><div class="container statement">
  <p class="statement__quote reveal">Ми не пропонуємо дешеві послуги. Ми пропонуємо адвокатів і фахівців, які швидко й ефективно проведуть вас до <em>цінної перемоги.</em></p>
  <div class="stats reveal" data-count-group style="--d:.1s">{stats}</div>
</div></section>'''
        about = f'''<section class="section" aria-labelledby="about-title"><div class="container about">
  <div class="portrait reveal">
    <div class="portrait__img">{B.img('/wp-content/uploads/2018/09/20180215_195319.png', 'Адвокат Ірина Одинцова', '(min-width: 960px) 40vw, 100vw')}</div>
    <p class="portrait__caption"><b>Ірина Одинцова</b>Адвокат, кандидат юридичних наук</p>
  </div>
  <div class="about__body reveal" style="--d:.1s">
    <span class="eyebrow">Про адвоката</span>
    <h2 class="h2" id="about-title">Наука, практика і особистий підхід до кожної справи</h2>
    <p class="lead">Ірина Одинцова спеціалізується на міжнародному приватному (сімейному) праві і захисті прав людини в міжнародних організаціях.</p>
    <ul class="facts">
      <li>{ic("award")}<span><strong>Кандидат юридичних наук.</strong> Результатом багаторічних наукових пошуків стала кандидатська дисертація — наукові знання допомагають у вирішенні правових спорів.</span></li>
      <li>{ic("book")}<span><strong>Авторка науково-практичних робіт</strong> з проблем захисту прав людини і кримінальної спеціалізації; статті видаються в Україні та за кордоном.</span></li>
      <li>{ic("shield")}<span><strong>Голова ДОГП громадської організації</strong> «По боротьбі з корупцією та незаконною діяльністю».</span></li>
      <li>{ic("users")}<span><strong>Керівник стажування</strong> — включена до Реєстру керівників стажування майбутніх адвокатів.</span></li>
    </ul>
    <div class="btn-row"><a class="btn btn--ghost" href="{R}pro-nas/">Детальніше про адвоката{ic("arrow")}</a></div>
  </div>
</div></section>'''
        privileges = [
            ('Безперешкодно відстоювати права клієнта', 'включаючи адвокатські запити та розслідування.'),
            ('Доступ до реєстрів та інформації', 'необхідної для ведення справи.'),
            ('Обов’язкове підвищення кваліфікації', 'що підтримує високий рівень професіоналізму.'),
            ('Відповідальність перед законом', 'та дисциплінарні заходи у разі порушень.'),
        ]
        priv = ''.join(f'<div class="privilege"><span class="index-num">{i:02d}</span><h3>{t}</h3><p class="muted small">{d}</p></div>' for i, (t, d) in enumerate(privileges, 1))
        compare = f'''<section class="section section--alt" aria-labelledby="cmp-title"><div class="container compare">
  <div class="reveal">
    <span class="eyebrow">Адвокат чи юрист?</span>
    <h2 class="h2" id="cmp-title" style="margin-top:18px">У чому адвокат перевершує юриста</h2>
    <p class="lead" style="margin-top:20px">Для отримання кваліфікованих юридичних послуг із гарантіями важливо звертатися саме до адвоката.</p>
    <div class="compare__note"><strong>Адвокатська таємниця</strong> — найцінніша гарантія: вона забезпечує повну конфіденційність і збереження персональної інформації клієнта. Адвокат захищений від обшуків, допитів, вилучення документів та інших оперативних дій без рішення суду, прийнятого за клопотанням Генерального прокурора.</div>
  </div>
  <div class="reveal" style="--d:.1s"><p class="h4" style="margin-bottom:16px">Правовий статус адвоката передбачає:</p><div class="privileges">{priv}</div></div>
</div></section>'''
        steps_list = ['Детальний юридичний аналіз ситуації', 'Підготовка списку необхідних документів', 'Визначення претензій сторін справи', 'Пошук шляхів вирішення справи в правовому аспекті', 'Визначення можливих ризиків і підводних каменів', 'Оцінка ймовірності успіху справи і термінів її вирішення']
        steps = ''.join(f'<div class="step reveal" style="--d:{(i % 3) * .08}s"><span class="step__num">{i}</span><h3>{t}</h3></div>' for i, t in enumerate(steps_list, 1))
        process = f'''<section class="section" aria-labelledby="steps-title"><div class="container">
  <div class="section-head section-head--split reveal">
    <div><span class="eyebrow">Чому варто звернутися саме до нас</span><h2 class="h2" id="steps-title" style="margin-top:18px">Що ви отримуєте, звертаючись до нас</h2></div>
    <p class="lead">Наші адвокати мають багаторічний досвід і допоможуть вирішити навіть найзаплутаніші справи. Кожен випадок вимагає індивідуального підходу.</p>
  </div>
  <div class="steps">{steps}</div>
</div></section>'''
        pricing = f'''<section class="section section--alt" aria-labelledby="price-title"><div class="container">
  <div class="section-head section-head--split reveal">
    <div><span class="eyebrow">Вартість</span><h2 class="h2" id="price-title" style="margin-top:18px">Як формується вартість послуг</h2></div>
    <div><p class="lead">Ціна залежить від суті спору, обсягу робіт і часу. Найбільш трудомістке — ведення судових справ, які можуть тривати довго й вимагати збору додаткових доказів.</p><p style="margin-top:20px"><a class="link" href="{R}nashi-tsini/">Орієнтовні ціни на послуги{ic("arrow")}</a></p></div>
  </div>
  {B.pricing_models()}
</div></section>'''
        press = f'''<section class="section" aria-labelledby="press-title"><div class="container press">
  <div class="reveal">
    <span class="eyebrow">Ми у ЗМІ</span>
    <h2 class="h2" id="press-title" style="margin-top:18px">Публікації та ефіри</h2>
    <p class="muted" style="margin-top:16px">Ірина Одинцова коментує правові питання для медіа й бере участь у телевізійних програмах.</p>
    <div class="press__links">
      <a class="link" href="{R}publikatsiya-v-zhurnali-millennium-club/">Публікація в журналі MILLENNIUM CLUB{ic("arrow")}</a>
      <a class="link" href="{R}pravo-zavzhdi-buti-zdatnim-na-bilshe/">Інтерв’ю «Право завжди бути здатним на більше»{ic("arrow")}</a>
      <a class="link" href="{R}uchast-irini-odintsovoyi-u-televizijnomu-shou/">Участь у телевізійному шоу{ic("arrow")}</a>
    </div>
  </div>
  <div class="press__logos reveal" style="--d:.1s">
    <div class="press__logo">{B.img('/wp-content/uploads/2023/05/CLukr.png', 'CosmoLady', '300px')}</div>
    <div class="press__logo">{B.img('/wp-content/uploads/2023/05/logo1.png', 'Медіа Мілленіум холдинг', '300px')}</div>
  </div>
</div></section>'''
        latest = ''.join(post_card(p) for p in posts[:3])
        articles = f'''<section class="section section--white" aria-labelledby="art-title"><div class="container">
  <div class="section-head section-head--split reveal">
    <div><span class="eyebrow">Статті</span><h2 class="h2" id="art-title" style="margin-top:18px">Поради юристів і важливі новини законодавства</h2></div>
    <p style="justify-self:start"><a class="btn btn--ghost" href="{R}novini/">Усі статті{ic("arrow")}</a></p>
  </div>
  <div class="cards cards--3">{latest}</div>
</div></section>'''
        # long SEO text from original homepage
        seo_html = rec['html']
        i = seo_html.find('У разі виникнення юридичних суперечок')
        seo_html = seo_html[seo_html.rfind('<', 0, i):] if i > 0 else ''
        seo_html, seo_toc, _ = B.transform(seo_html, {'h1': '', 'path': ''})
        seo = f'''<section class="section section--alt" aria-labelledby="seo-title"><div class="container">
  <div class="compare">
    <div class="sticky-col reveal"><span class="eyebrow">Довідник</span><h2 class="h2" id="seo-title" style="margin-top:18px">Адвокат у Дніпрі: коли і чому звертатися</h2><p class="muted" style="margin-top:16px">Відповіді на часті запитання: у яких випадках потрібен адвокат, які послуги він надає, чому своєчасна консультація важлива і як формується вартість.</p></div>
    <div class="expander" data-expander style="--collapsed:520px"><div class="expander__body prose">{seo_html}</div><button class="btn btn--ghost expander__toggle" type="button" aria-expanded="false" data-more="Читати повністю" data-less="Згорнути"><span>Читати повністю</span>{ic("chev")}</button></div>
  </div>
</div></section>'''
        body = hero + practice + focus + statement + about + compare + process + pricing + press + articles + seo + B.contact_section()
        emit(page, body, 'Головна')

    # ------------------------------------------------------------ hubs
    def render_hub(path, groups, title, lead, eyebrow):
        rec = src(path)
        page = dict(path=path, kind='hub', h1=title, src_h1=rec['h1'])
        opts = dict(PAGE_OPTS.get(path, {}))
        h = rec['html']
        if not opts.get('strip_before'):
            last = h.rfind('</a></h3>')
            nxt = [x for x in (h.find('<h2', last), h.find('<p', last)) if x > 0]
            if last > 0 and nxt: h = h[min(nxt):]
        html_body, toc, faq = B.transform(h, page, opts)
        crumbs = [('Головна', ''), (title, path)]
        page.update(crumbs=crumbs, meta_title=meta_title(rec, title), meta_desc=meta_desc(rec, html_body))
        hero = B.page_hero(title, crumbs, lead, eyebrow, '', True)
        blocks = ''
        for g in groups:
            G = D.GROUPS[g]
            items = [s for s in D.SERVICES if s['group'] == g]
            cards = ''.join(B.svc_card(s['path'], i) for i, s in enumerate(items, 1))
            gt, gl = (G["title"], G["tagline"]) if G["title"] != title else ('Напрями практики', 'Оберіть свою ситуацію — і перейдіть до детального опису')
            blocks += f'''<div class="group-block"><div class="group-title"><h2 class="h2">{gt}</h2><p class="muted">{gl}</p></div><div class="svc-grid svc-grid--3">{cards}</div></div>'''
        other = 'yuridichni-poslugi/' if 'advocate' in groups else 'poslugi-advokata/'
        other_t = 'Юридичні послуги для приватних осіб і бізнесу' if 'advocate' in groups else 'Послуги адвоката: судовий захист'
        blocks += f'<p style="margin-top:40px"><a class="link" href="{R}{other}">{other_t}{ic("arrow")}</a></p>'
        body = hero + f'<section class="section"><div class="container">{blocks}</div></section>'
        if B.text_of(html_body):
            body += f'<div class="section--alt">{doc_layout(html_body + B.cta_inline(), toc, mini_aside(title))}</div>'
        body += B.contact_section()
        emit(page, body, 'Послуги')

    # ------------------------------------------------------------ prices
    def extract_table(path, after_text):
        rec = src(path)
        h = rec['html']; i = h.find(after_text)
        if i < 0: return ''
        j = h.find('<table', i); k = h.find('</table>', j)
        if j < 0: return ''
        out, _, _ = B.transform(h[j:k + 8], {'h1': '', 'path': path})
        return out

    def render_prices():
        rec = src('nashi-tsini/')
        path = 'nashi-tsini/'
        crumbs = [('Головна', ''), ('Ціни', path)]
        page = dict(path=path, kind='prices', h1='Ціни адвокатських послуг', crumbs=crumbs, meta_title=meta_title(rec, 'Ціни'),
                    meta_desc='Ціни на послуги адвоката у Дніпрі: погодинна ставка, фіксована оплата, ставка плюс відсоток. Орієнтовна вартість сімейних справ і витребування документів.')
        hero = B.page_hero('Ціни адвокатських послуг', crumbs, 'Вартість у кожному випадку розраховується індивідуально — після консультації та ознайомлення з ситуацією. Нижче — моделі оплати й орієнтовні ціни на популярні послуги.', 'Вартість', B.contact_card('Вартість послуг'))
        fam_table = extract_table(D.FAMILY, 'Орієнтовна вартість послуг сімейного адвоката')
        doc_table = extract_table('vitrebuvannya-povtornih-dokumentiv/', 'Вартість витребування документів</h2>')
        home = src('')['html']
        i = home.find('Щоб дізнатися, якою буде вартість'); j = home.find('</p>', home.find('У кожному випадку вартість розраховується'))
        how, _, _ = B.transform(home[home.rfind('<', 0, i):j + 4], {'h1': '', 'path': ''}) if i > 0 else ('', 0, 0)
        body = hero + f'''<section class="section"><div class="container">
  <div class="section-head reveal"><span class="eyebrow">Моделі оплати</span><h2 class="h2">Як ми домовляємося про оплату</h2></div>
  {B.pricing_models()}
</div></section>
<section class="section section--alt" aria-labelledby="fam-p"><div class="container">
  <div class="section-head section-head--split reveal"><div><span class="eyebrow">Сімейні справи</span><h2 class="h2" id="fam-p" style="margin-top:18px">Орієнтовна вартість послуг сімейного адвоката</h2></div><p class="lead">Залежить від характеру спору, обсягу роботи та стадії розгляду справи: від консультації до комплексного судового супроводу.</p></div>
  <div class="prose" style="max-width:none">{fam_table}</div>
  <p style="margin-top:24px"><a class="link" href="{R}{D.FAMILY}">Послуги сімейного адвоката{ic("arrow")}</a></p>
</div></section>
<section class="section" aria-labelledby="doc-p"><div class="container">
  <div class="section-head section-head--split reveal"><div><span class="eyebrow">Документи</span><h2 class="h2" id="doc-p" style="margin-top:18px">Вартість витребування документів</h2></div><p class="lead">Отримання дублікатів документів з органів РАЦС, архівів, судів та інших установ — у тому числі без вашого особистого візиту.</p></div>
  <div class="prose" style="max-width:none">{doc_table}</div>
  <p style="margin-top:24px"><a class="link" href="{R}vitrebuvannya-povtornih-dokumentiv/">Витребування повторних документів{ic("arrow")}</a></p>
</div></section>
<section class="section section--alt" aria-labelledby="how-p"><div class="container compare">
  <div><span class="eyebrow">Прозорість</span><h2 class="h2" id="how-p" style="margin-top:18px">Від чого залежить ціна</h2></div>
  <div class="prose">{how}</div>
</div></section>''' + B.contact_section('Дізнайтеся вартість вашої справи', 'Опишіть ситуацію — адвокат оцінить обсяг роботи й назве вартість після ознайомлення з документами.', 'Вартість послуг')
        emit(page, body, 'Інформація')

    # ------------------------------------------------------------ consultations
    def render_consult():
        rec = src('konsultatsiyi/')
        path = 'konsultatsiyi/'
        crumbs = [('Головна', ''), ('Консультації', path)]
        page = dict(path=path, kind='consult', h1='Консультація адвоката', crumbs=crumbs, meta_title=meta_title(rec, 'Консультації адвоката'),
                    meta_desc='Консультація адвоката у Дніпрі: залиште питання онлайн, напишіть у месенджер або зателефонуйте 096 234 05 90. Первинна консультація можлива по телефону.')
        home = src('')['html']
        i = home.find('У разі виникнення будь-яких правових питань необхідна консультація')
        j = home.find('<h2', i)
        timely, _, _ = B.transform(home[home.rfind('<', 0, i):j], {'h1': '', 'path': ''}) if i > 0 else ('', 0, 0)
        steps_list = ['Детальний юридичний аналіз ситуації', 'Підготовка списку необхідних документів', 'Визначення претензій сторін справи', 'Пошук шляхів вирішення справи в правовому аспекті', 'Визначення можливих ризиків і підводних каменів', 'Оцінка ймовірності успіху справи і термінів її вирішення']
        steps = ''.join(f'<div class="step"><span class="step__num">{i}</span><h3>{t}</h3></div>' for i, t in enumerate(steps_list, 1))
        body = f'''<section class="page-hero page-hero--night night">
  <span class="page-hero__emblem" aria-hidden="true">{B.EMBLEM}</span>
  <div class="container">
    {B.breadcrumbs(crumbs)}
    <div class="contact-sec" style="margin-top:40px">
      <div>
        <span class="eyebrow">Безкоштовна консультація адвоката</span>
        <h1 class="h1" style="margin-top:20px">Залиште своє питання</h1>
        <p class="lead" style="margin-top:22px">Опишіть ситуацію у формі — адвокат зв’яжеться з вами, уточнить деталі та запропонує час зустрічі. Можлива первинна безкоштовна консультація по телефону.</p>
        <ul class="contact-list">
          <li><span class="strip__icon" aria-hidden="true">{ic("phone")}</span><div><span class="contact-list__label">Зателефонуйте</span><span class="contact-list__value"><a href="tel:{C["phone_href"]}">{C["phone"]}</a> · <a href="tel:{C["phone2_href"]}">{C["phone2"]}</a></span></div></li>
          <li><span class="strip__icon" aria-hidden="true">{ic("clock")}</span><div><span class="contact-list__label">Графік</span><span class="contact-list__value">{C["hours"]}</span></div></li>
        </ul>
        <div style="margin-top:28px">{B.messengers()}</div>
      </div>
      <div class="form-panel">{B.form_html('consult', 'full', 'Консультація', 'Надіслати питання')}</div>
    </div>
  </div>
</section>
<section class="section" aria-labelledby="c-what"><div class="container">
  <div class="section-head section-head--split reveal"><div><span class="eyebrow">Що буде на консультації</span><h2 class="h2" id="c-what" style="margin-top:18px">Від аналізу ситуації — до чіткого плану дій</h2></div><p class="lead">Під час консультації адвокат ознайомлюється зі справою, наявними документами та поточним станом питання.</p></div>
  <div class="steps">{steps}</div>
</div></section>
<section class="section section--alt" aria-labelledby="c-prep"><div class="container compare">
  <div class="reveal"><span class="eyebrow">Підготовка</span><h2 class="h2" id="c-prep" style="margin-top:18px">Як підготуватися до зустрічі</h2></div>
  <div class="prose reveal">
    <p>Запис на консультацію обов’язковий. Крім цього, необхідно мати при собі документи, які можуть знадобитися на прийомі в адвоката, — їх перелік можна дізнатися, зателефонувавши адвокату.</p>
    <p>Важливо детально пояснити ситуацію і надати всю необхідну інформацію, щоб фахівець зміг дати повну відповідь і рекомендації щодо подальших дій. Адвокату необхідно надавати всю наявну інформацію щодо справи й нічого не приховувати — вона залишається під захистом адвокатської таємниці.</p>
    <h2 id="timely">Своєчасна консультація: наскільки це важливо</h2>
    {timely}
  </div>
</div></section>''' + f'<section class="section"><div class="container container--narrow">{B.author_card()}</div></section>'
        emit(page, body, 'Інформація')

    # ------------------------------------------------------------ contacts
    def render_contacts():
        rec = src('kontakty/')
        path = 'kontakty/'
        crumbs = [('Головна', ''), ('Контакти', path)]
        page = dict(path=path, kind='contacts', h1='Контакти', crumbs=crumbs, meta_title='Контакти адвоката Ірини Одинцової у Дніпрі — адреса, телефони, email',
                    meta_desc='Адреса офісу адвоката у Дніпрі: пр. Богдана Хмельницького, 7. Телефони 096 234 05 90, 063 201 86 69, email info@advokkat.com.ua. Пн–Пт 10:00–19:00.')
        body = B.page_hero('Контакти', crumbs, 'Зателефонуйте, напишіть у месенджер або приїжджайте до офісу в центрі Дніпра. Запис на консультацію обов’язковий.', 'Зв’язок з нами', '', False) + f'''
<section class="section"><div class="container contact-sec">
  <div class="reveal">
    <ul class="big-contact">
      <li><span class="big-contact__label">Телефони</span><span class="big-contact__value"><a href="tel:{C["phone_href"]}">{C["phone"]}</a><br><a href="tel:{C["phone2_href"]}">{C["phone2"]}</a></span></li>
      <li><span class="big-contact__label">Email</span><span class="big-contact__value"><a href="mailto:{C["email"]}">{C["email"]}</a></span></li>
      <li><span class="big-contact__label">Адреса</span><span class="big-contact__value">{C["street"]}<small>{C["zip"]}, {C["city"]} ({C["street_note"]})</small></span></li>
      <li><span class="big-contact__label">Графік роботи</span><span class="big-contact__value">{C["hours"]}<small data-hours><span class="contact-card__hours"><span class="dot-live" aria-hidden="true"></span><span data-hours-text>Сб–Нд — вихідні</span></span></small></span></li>
      <li><span class="big-contact__label">Месенджери</span><span>{B.messengers()}</span></li>
      <li><span class="big-contact__label">Соцмережі</span><span class="btn-row"><a class="messenger" href="{C["instagram"]}" target="_blank" rel="noopener">{ic("instagram")}<span>Instagram</span></a><a class="messenger" href="{C["facebook"]}" target="_blank" rel="noopener">{ic("facebook")}<span>Facebook</span></a></span></li>
    </ul>
  </div>
  <div class="reveal" style="--d:.1s">
    <div class="map" data-map="{B.esc(C["map_embed"])}">
      <div class="map__facade"><span class="map__pin" aria-hidden="true"><span></span></span><p>{C["street"]}</p><small>{C["city"]}, {C["zip"]}</small><div class="btn-row" style="justify-content:center;margin-top:8px"><button class="btn btn--sm" type="button">{ic("pin")}Показати карту</button><a class="btn btn--sm btn--ghost" href="{C["map_link"]}" target="_blank" rel="noopener">{ic("route")}Маршрут</a></div></div>
    </div>
    <p class="muted small" style="margin-top:14px">Карта Google завантажується лише після натискання — так сторінка відкривається швидше.</p>
    <div class="info-grid" style="margin-top:32px">
      <div class="info-cell"><h2 class="info-cell__title">Суди м. Дніпро</h2><p>Адреси й телефони судів міста та області.</p><p style="margin-top:10px"><a class="link" href="{R}korisna-informatsiya/sudi-m-dnipro/">Переглянути{ic("arrow")}</a></p></div>
      <div class="info-cell"><h2 class="info-cell__title">Ціни на послуги</h2><p>Моделі оплати та орієнтовна вартість.</p><p style="margin-top:10px"><a class="link" href="{R}nashi-tsini/">Переглянути{ic("arrow")}</a></p></div>
    </div>
  </div>
</div></section>''' + B.contact_section('Напишіть нам', 'Залиште контакти та коротко опишіть питання — ми зв’яжемося з вами в робочий час.', 'Контакти', 'contacts-form')
        emit(page, body, 'Інформація')

    # ------------------------------------------------------------ about
    def render_about():
        path = 'pro-nas/'
        crumbs = [('Головна', ''), ('Про адвоката', path)]
        page = dict(path=path, kind='about', h1='Адвокат Ірина Одинцова', crumbs=crumbs, meta_title='Про адвоката Ірину Одинцову — кандидат юридичних наук, Дніпро',
                    meta_desc='Ірина Одинцова — адвокат у Дніпрі, кандидат юридичних наук. Міжнародне приватне (сімейне) право, захист прав людини. Публікації, ЗМІ, стажування.')
        home = src('')['html']
        i = home.find('Ви зможете мати можливість'); j = home.find('заощадить час і гроші', i)
        trust_i = home.find('Незалежно від сфери діяльності'); trust_j = home.find('<h2', trust_i)
        trust, _, _ = B.transform(home[home.rfind('<', 0, trust_i):trust_j], {'h1': '', 'path': ''})
        media_links = [('publikatsiya-v-zhurnali-millennium-club/', 'Публікація в журналі MILLENNIUM CLUB'), ('pravo-zavzhdi-buti-zdatnim-na-bilshe/', 'Інтерв’ю «Право завжди бути здатним на більше» (журнал Millennium club)'), ('uchast-irini-odintsovoyi-u-televizijnomu-shou/', 'Участь Ірини Одинцової у телевізійному шоу')]
        ml = ''.join(f'<a href="{R}{p}">{B.esc(t)}{ic("arrow")}</a>' for p, t in media_links if p in POST_BY_PATH)
        ml += f'<a href="https://issuu.com/stylish-city/docs/gorod__6/18" target="_blank" rel="noopener">Журнал «Модне місто» (issuu.com){ic("external")}</a>'
        body = f'''<section class="hero night" aria-labelledby="about-h1">
  <div class="container hero__grid">
    <div class="hero__content">
      {B.breadcrumbs(crumbs)}
      <span class="eyebrow" style="margin-top:28px">Про адвоката</span>
      <h1 class="display hero__title" id="about-h1"><span class="serif-italic">Адвокат</span>Ірина Одинцова</h1>
      <p class="lead hero__lead">Сімейний адвокат, міжнародне право, господарські спори. Кандидат юридичних наук.</p>
      <div class="btn-row">{B.btn_consult('Записатися на консультацію', 'btn btn--gold', '')}<a class="btn btn--ghost" href="tel:{C["phone_href"]}">{ic("phone")}{C["phone"]}</a></div>
    </div>
    <div class="hero__visual"><span class="hero__frame" aria-hidden="true"></span>{B.img('/wp-content/uploads/2018/08/Screenshot_20180221-131825.png', 'Адвокат Ірина Одинцова', '(min-width: 900px) 46vw, 100vw', '', True)}</div>
  </div>
</section>
<section class="section" aria-labelledby="bio-t"><div class="container about">
  <div class="portrait reveal"><div class="portrait__img">{B.img('/wp-content/uploads/2019/07/profile-1h1.jpg', 'Ірина Одинцова', '(min-width: 960px) 40vw, 100vw')}</div></div>
  <div class="about__body reveal" style="--d:.1s">
    <span class="eyebrow">Сфери діяльності</span>
    <h2 class="h2" id="bio-t">Міжнародне приватне право, сім’я і захист прав людини</h2>
    <p>{D.BIO}</p>
    <ul class="facts">
      <li>{ic("award")}<span><strong>Кандидат юридичних наук</strong></span></li>
      <li>{ic("globe")}<span><strong>Міжнародне приватне (сімейне) право</strong> і захист прав людини в міжнародних організаціях</span></li>
      <li>{ic("book")}<span><strong>Наукові публікації</strong> в українських і зарубіжних юридичних виданнях: «Наше право», «Право і суспільство», «Судова влада та кримінальний процес», «Актуальні проблеми вітчизняної юриспруденції», «Priority a strategie pre rozvoj pravnej vedy vo svete vedy»</span></li>
      <li>{ic("users")}<span><strong>Керівник стажування</strong> — включена до Реєстру керівників стажування, проводить стажування майбутніх адвокатів у Дніпрі та області</span></li>
      <li>{ic("shield")}<span><strong>Голова ДОГП ГО</strong> «По боротьбі з корупцією та незаконною діяльністю»</span></li>
    </ul>
  </div>
</div></section>
<section class="section night" aria-labelledby="office-t"><div class="container statement">
  <div class="reveal"><span class="eyebrow">Про нас</span><p class="statement__quote" id="office-t" style="margin-top:24px">Своєчасна допомога адвоката заощадить <em>час і гроші.</em></p></div>
  <div class="reveal" style="--d:.1s"><p class="lead">З нашою допомогою ви зможете з комфортом, обдумано і не поспішаючи знайти вихід з будь-якої складної ситуації. Зручне розташування офісу та комфортна обстановка допомагають згладити враження від судових розглядів і позовів.</p><p class="lead" style="margin-top:18px">У певних обставинах допомога кваліфікованого адвоката може стати вирішальним кроком — і саме від адвоката може залежати благополучний результат справи і навіть подальша доля людини.</p></div>
</div></section>
<section class="section" aria-labelledby="trust-t"><div class="container compare">
  <div class="reveal"><span class="eyebrow">Довіра</span><h2 class="h2" id="trust-t" style="margin-top:18px">Чому нам варто довіряти</h2></div>
  <div class="prose reveal">{trust}</div>
</div></section>
<section class="section section--alt" aria-labelledby="media-t"><div class="container press">
  <div class="reveal"><span class="eyebrow">Ми у ЗМІ</span><h2 class="h2" id="media-t" style="margin-top:18px">Публікації та ефіри</h2><nav class="sublinks" style="margin-top:28px;grid-template-columns:1fr" aria-label="Публікації">{ml}</nav></div>
  <div class="press__logos reveal" style="--d:.1s"><div class="press__logo">{B.img('/wp-content/uploads/2023/05/CLukr.png', 'CosmoLady', '300px')}</div><div class="press__logo">{B.img('/wp-content/uploads/2023/05/logo1.png', 'Медіа Мілленіум холдинг', '300px')}</div></div>
</div></section>
<section class="section" aria-labelledby="dir-t"><div class="container">
  <div class="section-head reveal"><span class="eyebrow">Практика</span><h2 class="h2" id="dir-t">Основні напрямки</h2></div>
  <div class="svc-grid svc-grid--3">{''.join(B.svc_card(s["path"], i, False) for i, s in enumerate([s for s in D.SERVICES if s["group"] == "advocate"], 1))}</div>
</div></section>''' + B.contact_section()
        page['jsonld'] = [{'@context': 'https://schema.org', '@type': 'Person', 'name': 'Ірина Одинцова', 'jobTitle': 'Адвокат', 'honorificSuffix': 'кандидат юридичних наук',
                           'worksFor': {'@id': D.SITE_URL + '#org'}, 'url': D.SITE_URL + path, 'sameAs': [C['instagram'], C['facebook']]}]
        emit(page, body, 'Інформація')

    # ------------------------------------------------------------ news
    def render_news():
        path = 'novini/'
        crumbs = [('Головна', ''), ('Статті', path)]
        page = dict(path=path, kind='news', h1='Статті та новини', crumbs=crumbs, meta_title='Статті та новини законодавства — адвокат Ірина Одинцова, Дніпро',
                    meta_desc='Новини законодавства, корисна інформація, юридичні аспекти: розлучення, аліменти, спадщина, кредити, трудові спори. Поради адвоката Ірини Одинцової.')
        cats = {}
        for p in posts:
            for c in p['cats']: cats[c] = cats.get(c, 0) + 1
        chips = f'<button class="chip" type="button" data-filter="all" aria-pressed="true">Усі <small>{len(posts)}</small></button>' + ''.join(
            f'<button class="chip" type="button" data-filter="{B.slugify(c)}" aria-pressed="false">{B.esc(c)} <small>{n}</small></button>' for c, n in sorted(cats.items(), key=lambda x: -x[1]))
        feature = post_card(posts[0], True, True)
        grid = ''.join(post_card(p) for p in posts[1:])
        body = B.page_hero('Статті та новини', crumbs, 'Поради юристів і важливі новини законодавства: розлучення, аліменти, спадщина, кредити, трудові та кримінальні справи.', 'Блог адвоката', '', False) + f'''
<section class="section"><div class="container">
  <div style="margin-bottom:72px">{feature}</div>
  <div class="filters" role="group" aria-label="Фільтр за темою">{chips}</div>
  <div class="cards cards--3" data-posts>{grid}</div>
  <div class="load-more"><button class="btn btn--ghost" type="button" data-more-posts>Показати ще{ic("chev")}</button></div>
</div></section>''' + B.contact_section()
        emit(page, body, 'Статті')

    def render_post(p):
        rec = p['rec']; path = p['path']
        page = dict(path=path, kind='post', h1=p['title'], src_h1=rec['h1'], og_type='article')
        html_body, toc, faq = B.transform(rec['html'], page, {})
        crumbs = [('Головна', ''), ('Статті', 'novini/'), (p['title'], path)]
        page.update(crumbs=crumbs, meta_title=clean_meta(rec['title']) or p['title'], meta_desc=meta_desc(rec, html_body))
        thumb_html = ''
        if p['thumb'] and B.norm_src(p['thumb']).rsplit('.', 1)[0] not in html_body:
            t = B.img(p['thumb'], p['title'], '(min-width: 1100px) 760px, 100vw', '', True)
            if t: thumb_html = f'<figure>{t}</figure>'
            m = B.media_for(p['thumb'])
            if m: page['og_image'] = D.SITE_URL + 'assets/media/' + m['files'][-1][0]
        mins = B.read_minutes(rec['html'])
        meta = f'<div class="post-card__meta" style="margin-top:24px;font-size:.875rem"><span class="post-card__cat">{B.esc(p["cats"][0])}</span>' + \
               (f'<time datetime="{p["date"]}">{B.fmt_date(p["date"])}</time>' if p['date'] else '') + f'<span>{mins} хв читання</span></div>'
        hero = f'''<section class="page-hero"><span class="page-hero__emblem" aria-hidden="true">{B.EMBLEM}</span><div class="container container--narrow" style="max-width:calc(1000px + var(--gutter)*2)">
  {B.breadcrumbs(crumbs)}
  <h1 class="h1" style="margin-top:32px;max-width:22ch">{B.esc(p["title"])}</h1>{meta}
</div></section>'''
        related = [q for q in posts if q['path'] != path and set(q['cats']) & set(p['cats'])][:3]
        rel_html = ''.join(post_card(q) for q in related)
        prose = thumb_html + html_body + B.cta_inline(topic=p['title']) + B.author_card()
        body = hero + doc_layout(prose, toc, mini_aside(p['title']), 'У статті')
        if rel_html:
            body += f'<section class="section section--alt"><div class="container"><div class="section-head reveal"><span class="eyebrow">Читайте також</span><h2 class="h2">Схожі статті</h2></div><div class="cards cards--3">{rel_html}</div></div></section>'
        page['jsonld'] = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'][:110], 'datePublished': p['date'] or None,
                           'author': {'@type': 'Person', 'name': 'Ірина Одинцова'}, 'publisher': {'@id': D.SITE_URL + '#org'}, 'mainEntityOfPage': D.SITE_URL + path,
                           'image': page.get('og_image')}]
        page['jsonld'][0] = {k: v for k, v in page['jsonld'][0].items() if v}
        emit(page, body, 'Статті')

    # ------------------------------------------------------------ useful info hub
    def render_info_hub():
        path = 'korisna-informatsiya/'
        rec = src(path)
        crumbs = [('Головна', ''), ('Корисна інформація', path)]
        page = dict(path=path, kind='info', h1='Корисна юридична інформація', crumbs=crumbs, meta_title='Корисна юридична інформація — судові ставки, суди Дніпра',
                    meta_desc='Корисна юридична інформація: розмір судових ставок, адреси й телефони судів м. Дніпро, стажування для майбутніх адвокатів, статті адвоката.')
        items = [('korisna-informatsiya/rozmir-sudovih-stavok/', 'Розмір судових ставок', 'Як не помилитися з реквізитами для сплати судового збору та ставки збору.', 'percent'),
                 ('korisna-informatsiya/sudi-m-dnipro/', 'Суди м. Дніпро', 'Адреси та телефони господарських, адміністративних, апеляційних і районних судів.', 'scale'),
                 ('stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/', 'Стажування для майбутніх адвокатів', 'Як проходить шестимісячне стажування у керівника стажування в Дніпрі.', 'users'),
                 ('novini/', 'Статті та новини', 'Поради юристів і новини законодавства: розлучення, спадщина, кредити та інше.', 'book')]
        cards = ''.join(f'<a class="svc reveal" href="{R}{p}"><span class="model__icon" aria-hidden="true">{ic(i)}</span><h2 class="svc__title">{t}</h2><p class="svc__desc">{d}</p><span class="svc__more">Відкрити{ic("arrow")}</span></a>' for p, t, d, i in items)
        latest = ''.join(post_card(p) for p in posts[:3])
        body = B.page_hero('Корисна юридична інформація', crumbs, 'Довідкові матеріали, які допоможуть підготуватися до звернення до суду, та добірка статей адвоката.', 'Довідник', '', False) + \
            f'<section class="section"><div class="container"><div class="svc-grid">{cards}</div></div></section>' + \
            f'<section class="section section--alt"><div class="container"><div class="section-head section-head--split reveal"><div><span class="eyebrow">Статті</span><h2 class="h2" style="margin-top:18px">Нові публікації</h2></div><p><a class="btn btn--ghost" href="{R}novini/">Усі статті{ic("arrow")}</a></p></div><div class="cards cards--3">{latest}</div></div></section>' + B.contact_section()
        emit(page, body, 'Інформація')

    # ------------------------------------------------------------ thank you / sitemap / 404
    def render_thanks():
        path = 'storinka-podyaki/'
        page = dict(path=path, kind='thanks', h1='Ваша заявка прийнята', crumbs=[('Головна', ''), ('Дякуємо', path)], noindex=True,
                    meta_title='Дякуємо! Вашу заявку прийнято', meta_desc='Ми передзвонимо вам найближчим часом.')
        body = f'''<section class="not-found"><div class="container container--narrow">
  <div class="form-success is-visible"><div class="form-success__icon">{ic("check")}</div>
  <h1 class="h1">Ваша заявка прийнята</h1><p class="lead">Ми передзвонимо вам найближчим часом. Якщо у вас залишилися питання — надішліть запит або зателефонуйте нам.</p>
  <div class="btn-row" style="justify-content:center;margin-top:12px"><a class="btn" href="{R}">На головну</a><a class="btn btn--ghost" href="{R}kontakty/">Контакти</a></div></div>
</div></section>'''
        emit(page, body, 'Службові')

    def render_sitemap_page():
        path = 'karta-sajtu/'
        crumbs = [('Головна', ''), ('Карта сайту', path)]
        page = dict(path=path, kind='sitemap', h1='Карта сайту', crumbs=crumbs, meta_title='Карта сайту — адвокат Ірина Одинцова', meta_desc='Усі сторінки сайту адвоката Ірини Одинцової: послуги, ціни, статті, контакти.')
        secs = ''
        main = [('', 'Головна'), ('poslugi-advokata/', 'Послуги адвоката'), ('yuridichni-poslugi/', 'Юридичні послуги'), ('nashi-tsini/', 'Ціни'), ('konsultatsiyi/', 'Консультації'), ('pro-nas/', 'Про адвоката'), ('novini/', 'Статті'), ('kontakty/', 'Контакти'), ('korisna-informatsiya/', 'Корисна інформація')] + D.INFO_PAGES + [('stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/', 'Стажування')]
        secs += '<section><h2>Основні сторінки</h2><ul>' + ''.join(f'<li><a href="{R}{p}">{B.esc(t)}</a></li>' for p, t in main) + '</ul></section>'
        for s in D.SERVICES:
            secs += f'<section><h2><a href="{R}{s["path"]}">{B.esc(s["nav"])}</a></h2>' + ('<ul>' + ''.join(f'<li><a href="{R}{p}">{B.esc(n)}</a></li>' for p, n in s.get('children', [])) + '</ul>' if s.get('children') else '') + '</section>'
        secs += '<section><h2>Статті</h2><ul>' + ''.join(f'<li><a href="{R}{p["path"]}">{B.esc(p["title"])}</a></li>' for p in posts) + '</ul></section>'
        body = B.page_hero('Карта сайту', crumbs, '', '', '', False) + f'<section class="section"><div class="container sitemap-cols">{secs}</div></section>'
        emit(page, body, 'Службові')

    def render_404():
        # 404.html is served for any missing URL, so relative links need a <base>.
        # BASE_PATH pins it; otherwise it is detected at runtime (/uk/ on the main
        # site, /<repo>/ on GitHub Pages, / elsewhere).
        base = os.environ.get('BASE_PATH')
        site_base = urlparse(D.SITE_URL).path
        head = f'<base href="{base}">' if base else ("<script>(function(){var p=location.pathname,b='/';"
            f"if(p.indexOf('{site_base}')===0)b='{site_base}';"
            "else if(/\\.github\\.io$/.test(location.hostname)){var s=p.split('/')[1];if(s)b='/'+s+'/';}"
            "var e=document.createElement('base');e.href=b;document.head.appendChild(e);})();</script>")
        page = dict(path='404.html', kind='404', h1='Сторінку не знайдено', crumbs=None, noindex=True, meta_title='Сторінку не знайдено — адвокат Ірина Одинцова', meta_desc='Сторінку не знайдено.',
                    head_extra=head)
        # styles and artwork are plain strings (no f-string brace escaping)
        css404 = """<style>
.ad404 { position: relative; isolation: isolate; overflow: hidden; text-align: center; padding-block: clamp(40px, 5vw, 80px) clamp(64px, 8vw, 120px); background: radial-gradient(60% 50% at 50% 26%, var(--c-white) 0%, transparent 72%); }
.ad404__in { display: grid; justify-items: center; gap: 18px; }
.ad404__stage { width: min(560px, 100%); margin-bottom: 4px; }
.ad404__stage svg { display: block; width: 100%; height: auto; overflow: visible; }
.ad404__folder { transform-box: view-box; transform-origin: 280px 300px; animation: ad404Thud 1.8s .2s var(--ease) both; }
.ad404__seal { transform-box: view-box; transform-origin: 388px 214px; animation: ad404Stamp 1.8s .2s var(--ease) both; }
.ad404__pen { animation: ad404Pen 5s ease-in-out infinite; }
.ad404 h1 em { font-style: italic; font-weight: 500; color: var(--c-primary); }
.ad404 .lead { margin-inline: auto; }
.ad404__cta { justify-content: center; margin-top: 8px; }
.ad404__label { margin-top: 26px; }
.ad404__chips { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; max-width: 780px; }
.ad404__chips .chip { text-decoration: none; background: var(--c-white); }
.ad404__call { display: flex; align-items: center; gap: 16px; margin-top: 26px; padding: 16px 22px 16px 16px; text-align: left; text-decoration: none; background: var(--c-white); border: 1px solid var(--c-line); border-radius: var(--radius-lg); box-shadow: var(--shadow-1); transition: box-shadow .25s var(--ease), transform .25s var(--ease); }
.ad404__call:hover { box-shadow: var(--shadow-2); transform: translateY(-2px); }
.ad404__call-ic { display: grid; place-items: center; flex: none; width: 48px; height: 48px; border-radius: 50%; background: var(--c-primary-tint); color: var(--c-primary); }
.ad404__call-ic svg { width: 22px; height: 22px; }
.ad404__call strong { display: block; font-size: 1.2rem; letter-spacing: .01em; }
.ad404__call small { display: block; color: var(--c-ink-2); font-size: var(--fs-sm); }
@keyframes ad404Stamp { 0%, 30% { opacity: 0; transform: translateY(-40px) scale(1.5) rotate(-4deg); } 44% { opacity: 1; transform: translateY(0) scale(.96) rotate(-14deg); } 52%, 100% { opacity: 1; transform: translateY(0) scale(1) rotate(-12deg); } }
@keyframes ad404Thud { 0%, 42% { transform: none; } 46% { transform: translateY(2px) scaleY(.995); } 54%, 100% { transform: none; } }
@keyframes ad404Pen { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(-3px, -4px); } }
@media (max-width: 560px) { .ad404__cta .btn { flex: 1 1 100%; } .ad404__call { width: 100%; } }
@media (prefers-reduced-motion: reduce) { .ad404 * { animation: none !important; transition: none !important; } .ad404__seal { transform: rotate(-12deg); opacity: 1; } }
</style>
"""
        art404 = """<svg viewBox="0 0 560 340" aria-hidden="true" focusable="false">
  <defs>
    <path id="ad404Ring" d="M388 214m-47 0a47 47 0 1 1 94 0a47 47 0 1 1 -94 0"/>
    <filter id="ad404Ink" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.25"/><feComposite in="SourceGraphic" operator="in"/></filter>
  </defs>
  <ellipse cx="280" cy="320" rx="220" ry="10" fill="#1B181C" opacity=".07"/>
  <g class="ad404__folder">
    <g transform="rotate(-3 280 180)">
      <path d="M118 44h110l14 14h196a6 6 0 0 1 6 6v246a6 6 0 0 1-6 6H118a6 6 0 0 1-6-6V50a6 6 0 0 1 6-6z" fill="#D9C7A3"/>
      <rect x="120" y="60" width="322" height="250" rx="4" fill="#fff" stroke="#E5DFD5"/>
      <rect x="128" y="54" width="322" height="262" rx="5" fill="#EADCBF" stroke="#C9B48C"/>
      <path d="M146 72h286" stroke="#B0063A" stroke-opacity=".55" stroke-width="1.5"/>
      <text x="289" y="108" text-anchor="middle" style="font-family:var(--f-serif);font-weight:600;font-size:34px;letter-spacing:.06em;fill:#1B181C">СПРАВА № 404</text>
      <text x="289" y="130" text-anchor="middle" style="font-family:var(--f-sans);font-weight:700;font-size:10px;letter-spacing:.24em;fill:#7A5F10">АДВОКАТ ІРИНА ОДИНЦОВА · ДНІПРО</text>
      <g style="font-family:var(--f-sans);font-size:12px;fill:#5C5862">
        <text x="150" y="172">Предмет:</text><text x="150" y="204">Адреса:</text><text x="150" y="236">Розпочато:</text><text x="150" y="268">Статус:</text>
      </g>
      <path d="M216 174h200M210 206h206M228 238h188M206 270h80" stroke="#C9B48C" stroke-width="1" stroke-dasharray="2 3"/>
      <g style="font-family:var(--f-serif);font-style:italic;font-weight:500;font-size:17px;fill:#355560">
        <text x="222" y="170">сторінка сайту</text><text x="216" y="202">невідома</text><text x="234" y="234">щойно</text>
      </g>
      <path d="M128 150h-10M128 240h-10" stroke="#355560" stroke-width="3" stroke-linecap="round"/>
    </g>
  </g>
  <g class="ad404__seal">
    <g filter="url(#ad404Ink)" fill="none" stroke="#B0063A">
      <circle cx="388" cy="214" r="60" stroke-width="3.5"/>
      <circle cx="388" cy="214" r="36" stroke-width="1.5"/>
      <text style="font-family:var(--f-sans);font-weight:800;font-size:10.5px;letter-spacing:.18em;fill:#B0063A;stroke:none"><textPath href="#ad404Ring" startOffset="0" textLength="290">СТОРІНКУ НЕ ЗНАЙДЕНО · ПОМИЛКА 404 ·</textPath></text>
      <text x="388" y="226" text-anchor="middle" style="font-family:var(--f-serif);font-weight:600;font-size:34px;fill:#B0063A;stroke:none">404</text>
    </g>
  </g>
  <g class="ad404__pen">
    <g transform="translate(150 318) rotate(-9)">
      <rect x="0" y="-6" width="118" height="12" rx="6" fill="#1B181C"/>
      <rect x="76" y="-6.5" width="8" height="13" fill="#D2B83A"/>
      <rect x="18" y="-8" width="40" height="3" rx="1.5" fill="#D2B83A"/>
      <path d="M118-5l26 5-26 5z" fill="#D2B83A"/><path d="M126 0h16" stroke="#7A5F10" stroke-width="1"/>
    </g>
  </g>
  <g fill="#D2B83A" opacity=".55"><circle cx="70" cy="80" r="2"/><circle cx="492" cy="54" r="1.6"/><circle cx="512" cy="132" r="1.3"/><circle cx="58" cy="176" r="1.3"/></g>
</svg>"""
        links404 = [(s['path'], s['nav']) for s in D.SERVICES if s['group'] == 'advocate'][:5] + [('gospodarski-spori/', 'Господарські спори'), ('nashi-tsini/', 'Ціни'), ('novini/', 'Статті'), ('karta-sajtu/', 'Карта сайту')]
        chips404 = ''.join(f'<a class="chip" href="{R}{p}">{B.esc(t)}</a>' for p, t in links404)
        body = css404 + f'''<section class="ad404" aria-labelledby="ad404-title"><div class="container ad404__in">
<div class="ad404__stage">{art404}</div>
<span class="eyebrow">Помилка 404</span>
<h1 class="h1" id="ad404-title">Справу <em>№ 404</em> не знайдено</h1>
<p class="lead">За цією адресою документа немає — можливо, сторінку перенесли під час оновлення сайту або в посиланні є помилка. Оберіть потрібний розділ або зателефонуйте: підкажемо, з чого почати.</p>
<div class="btn-row ad404__cta"><a class="btn" href="{R}">На головну{ic("arrow")}</a><a class="btn btn--ghost" href="{R}konsultatsiyi/">Записатися на консультацію</a></div>
<span class="eyebrow ad404__label">Розділи сайту</span>
<nav class="ad404__chips" aria-label="Розділи сайту">{chips404}</nav>
<a class="ad404__call" href="tel:{C["phone_href"]}"><span class="ad404__call-ic">{ic("phone")}</span><span><strong>{C["phone"]}</strong><small>Консультація адвоката · {C["hours"]}</small></span></a>
</div></section>'''
        html_out = B.layout(page, body).replace(R, '')
        open(os.path.join(B.DIST, '404.html'), 'w', encoding='utf-8').write(html_out)

    # ------------------------------------------------------------ run
    render_home()
    render_hub('poslugi-advokata/', ['advocate'], 'Послуги адвоката', 'Ми допомагаємо вирішувати найскладніші судові справи: сімейні, міжнародні, кримінальні, цивільні, спадкові та адміністративні.', 'Судовий захист')
    render_hub('yuridichni-poslugi/', ['legal', 'business'], 'Юридичні послуги', 'Юридична допомога у всіх життєвих ситуаціях — для приватних осіб, підприємців і компаній.', 'Для людей і бізнесу')
    done = {'', 'poslugi-advokata/', 'yuridichni-poslugi/', 'nashi-tsini/', 'konsultatsiyi/', 'kontakty/', 'pro-nas/', 'novini/', 'karta-sajtu/', 'storinka-podyaki/', 'korisna-informatsiya/'}
    for s in D.SERVICES:
        render_content(s['path']); done.add(s['path'])
        for cp, _ in s.get('children', []):
            render_content(cp); done.add(cp)
    for p_, _ in D.INFO_PAGES:
        render_content(p_, 'info'); done.add(p_)
    render_content('stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/', 'info'); done.add('stazhuvannya-dlya-majbutnih-advokativ-u-m-dnipro/')
    render_prices(); render_consult(); render_contacts(); render_about(); render_news(); render_info_hub(); render_thanks()
    for p in posts:
        render_post(p); done.add(p['path'])
    render_sitemap_page(); render_404()
    # any original UK page not rendered?
    for key, path in B.SRC2PATH.items():
        if path not in done and not SOURCE[key].get('is_post'):
            B.WARN.append('page not rendered: ' + path)
    # sitemap.xml
    urls = ''.join(f'<url><loc>{D.SITE_URL}{p}</loc></url>' for p, _, sec in built if sec != 'Службові')
    open(os.path.join(B.DIST, 'sitemap.xml'), 'w', encoding='utf-8').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    print('pages:', len(built), 'posts:', len(posts))

def hero_file(B):
    m = B.media_for('/wp-content/uploads/2018/08/Screenshot_20180221-131825.png')
    return [f for f, w in m['files'] if w >= 700][0]
