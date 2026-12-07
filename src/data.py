# -*- coding: utf-8 -*-
"""Structured site data. All facts come from the original advokkat.com.ua (UK version)."""

SITE_URL = 'https://advokkat.com.ua/uk/'   # canonical base of the Ukrainian site
SITE_NAME = 'Адвокат Ірина Одинцова'

CONTACT = {
    'phone': '096 234 05 90', 'phone_href': '+380962340590',
    'phone2': '063 201 86 69', 'phone2_href': '+380632018669',
    'email': 'info@advokkat.com.ua',
    'zip': '49069', 'city': 'м. Дніпро',
    'street': 'пр. Богдана Хмельницького, 7',
    'street_note': 'колишня вул. Героїв Сталінграда',
    'hours': 'Пн–Пт, 10:00–19:00', 'hours_short': 'Пн–Пт 10–19',
    'viber': 'viber://chat?number=%2B380962340590',
    'telegram': 'https://t.me/IOrinn',
    'whatsapp': 'https://wa.me/380962340590',
    'instagram': 'https://www.instagram.com/advocates_coldman/',
    'facebook': 'https://www.facebook.com/profile.php?id=100066394245343',
    'map_embed': 'https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2646.5673524207946!2d35.02536341565979!3d48.44564287924925!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x40dbe33c22f8c1d7%3A0x7ab4ff66589b1ed0!2z0JDQtNCy0L7QutCw0YIg0LIg0JTQvdC10L_RgNC-0L_QtdGC0YDQvtCy0YHQutC1INCY0YDQuNC90LAg0J7QtNC40L3RhtC-0LLQsA!5e0!3m2!1suk!2sua!4v1580288515245!5m2!1suk!2sua',
    'map_link': 'https://www.google.com/maps/search/?api=1&query=48.44564,35.02536',
    'geo': (48.44564, 35.02536),
}

# Original counters (homepage, data-counter-end)
STATS = [
    (100, '%', 'задоволених клієнтів'),
    (25, '+', 'звернень щомісяця'),
    (1273, '+', 'справ'),
    (3781, '+', 'консультацій'),
]

# Facts about Iryna Odyntsova taken from the original bio blocks / pages
BIO = ('Ірина Одинцова — адвокат, що спеціалізується на міжнародному приватному (сімейному) праві '
       'і захисті прав людини в міжнародних організаціях, кандидат юридичних наук, голова ДОГП громадської '
       'організації «По боротьбі з корупцією та незаконною діяльністю». Авторка науково-практичних робіт з проблем '
       'захисту прав людини і кримінальної спеціалізації; її статті видаються як у зарубіжних, так і у вітчизняних виданнях. '
       'Результатом багаторічних наукових пошуків стала кандидатська дисертація. Застосування наукових знань істотно '
       'допомагає у вдосконаленні юридичної практики і вирішенні правових спорів.')

# ---------------------------------------------------------------------------
# Practice taxonomy. path = new URL path (same slug as the original /uk/ page)
# ---------------------------------------------------------------------------
FAMILY = 'poslugi-advokata/advokat-po-simejnih-spravah/'
INHERIT = 'advokat-po-spadkovim-spravam/'

SERVICES = [
    # ---- Послуги адвоката (судовий захист)
    dict(path=FAMILY, group='advocate', nav='Сімейний адвокат', short='Розлучення, поділ майна, аліменти, місце проживання дитини, батьківські права, усиновлення — повний супровід від договору до рішення суду.', children=[
        (FAMILY + 'rozirvannya-shlyubu/', 'Розірвання шлюбу'),
        (FAMILY + 'rozpodil-majna/', 'Поділ майна подружжя'),
        (FAMILY + 'rozdil-majna-v-tsivilnomu-shlyubi/', 'Розділ майна в цивільному шлюбі'),
        (FAMILY + 'ctyagnennya-alimentiv/', 'Стягнення аліментів'),
        (FAMILY + 'viznachennya-mistsya-prozhivannya-ditini-pri-rozluchenni/', 'Місце проживання дитини'),
        (FAMILY + 'pozbavlennya-batkivskih-prav/', 'Позбавлення батьківських прав'),
        (FAMILY + 'otrimannya-dozvolu-ditini-na-viyizd-za-kordon/', 'Дозвіл на виїзд дитини за кордон'),
        (FAMILY + 'viznannya-i-osporyuvannya-batkivstva/', 'Визнання та оспорювання батьківства'),
        (FAMILY + 'usinovlennya/', 'Усиновлення'),
    ]),
    dict(path='mizhnarodne-pravo/', group='advocate', nav='Міжнародне право', short='Допомога адвоката у веденні справ з іноземними контрагентами на території України і за її межами.', children=[
        ('predstavnitstvo-kliyenta-v-gruziyi/', 'Представництво клієнта в Грузії'),
        ('predstavlennya-virmen-v-dnipropetrovsku/', 'Представлення вірмен у м. Дніпро'),
        ('predstavnitstvo-kliyentiv-v-krimu/', 'Представництво клієнтів у Криму'),
    ]),
    dict(path='kriminalnij-advokat/', group='advocate', nav='Кримінальний адвокат', short='Допомога адвоката у кримінальному провадженні, захист прав підозрюваних, потерпілих і свідків у судочинстві.'),
    dict(path='tsivilnij-advokat/', group='advocate', nav='Цивільні справи', short='Правова допомога в цивільних спорах і захист інтересів на всіх стадіях судового процесу.'),
    dict(path=INHERIT, group='advocate', nav='Спадкові справи', short='Консультації при отриманні спадщини, реєстрація прав на спадкове майно, спадкові спори в суді.', children=[
        (INHERIT + 'termini-vstupu-v-spadshhinu-i-vidnovlennya-terminu-jogo-prijnyattya/', 'Терміни вступу у спадщину'),
        (INHERIT + 'prijnyattya-spadshhini-pislya-zakinchennya-vstanovlenogo-terminu/', 'Прийняття спадщини після строку'),
        (INHERIT + 'vstanovlennya-faktu-prijnyattya-spadshhini/', 'Встановлення факту прийняття спадщини'),
        (INHERIT + 'vidilennya-obov-yazkovoyi-chastki-v-majni-spadshhini/', 'Обов’язкова частка у спадщині'),
        (INHERIT + 'viluchennya-z-chisla-spadkoyemtsiv/', 'Вилучення з числа спадкоємців'),
        (INHERIT + 'oskarzhennya-zapovitu/', 'Оскарження заповіту'),
    ]),
    dict(path='administrativnij-advokat/', group='advocate', nav='Адміністративні справи', short='Спори з державними органами, органами місцевого самоврядування та їх посадовими особами.', children=[
        ('konsultatsiyi-advokata-po-dtp/', 'Консультації адвоката по ДТП'),
    ]),
    # ---- Юридичні послуги (для приватних осіб)
    dict(path='trudovi-spori/', group='legal', nav='Трудові спори', short='Захист прав працівників у спорах з роботодавцем, зокрема щодо звільнення.'),
    dict(path='zhitlovi-spori/', group='legal', nav='Житлові спори', short='Захист прав власників, наймачів і орендодавців житла, продавців нерухомості, житлові питання між родичами.'),
    dict(path='spori-po-kreditam-i-depozitam/', group='legal', nav='Кредити і депозити', short='Юридичний супровід кредитів і депозитів, розв’язання фінансових спорів з банками.'),
    dict(path='vitrebuvannya-povtornih-dokumentiv/', group='legal', nav='Витребування документів', short='Отримання офіційних дублікатів документів з органів РАЦС, архівів, судів та інших установ.'),
    dict(path='yuridichni-poslugi/vstanovlennya-faktiv/', group='legal', nav='Встановлення фактів', short='Встановлення в суді фактів, що мають юридичне значення, — зокрема для тих, хто втратив документи.'),
    dict(path='zahist-chesti-ta-gidnosti-v-zmi/', group='legal', nav='Захист честі та гідності', short='Допомога адвоката при захисті честі і гідності, порушених у засобах масової інформації.'),
    # ---- Для бізнесу
    dict(path='gospodarski-spori/', group='business', nav='Господарські спори', short='Спори між юридичними особами, ФОП та з державними органами в господарських судах.', children=[
        ('gospodarski-spori/zdijsnennya-advokatami-fidutsiarnoyi-diyalnosti/', 'Фідуціарна діяльність адвокатів'),
    ]),
    dict(path='podatkove-pravo/', group='business', nav='Податкове право', short='Податковий консалтинг, оцінка податкових ризиків угод і діяльності, податкові спори.'),
    dict(path='reyestratsiya-pidpriyemstv/', group='business', nav='Реєстрація підприємств', short='Реєстрація ПП (ФОП) і ТОВ, відкриття підприємств з іноземними інвестиціями.', children=[
        ('reyestratsiya-pp/', 'Реєстрація ПП (ФОП)'),
        ('reyestratsiya-tov/', 'Реєстрація ТОВ'),
    ]),
    dict(path='likvidatsiya-pidpriyemstv/', group='business', nav='Ліквідація підприємств', short='Ліквідація ФОП (СПД) і ТОВ, припинення діяльності юридичних осіб.', children=[
        ('likvidatsiya-spd/', 'Ліквідація СПД (ФОП)'),
        ('likvidatsiya-tov/', 'Ліквідація ТОВ'),
    ]),
    dict(path='bankrutstvo-pidpriyemstv/', group='business', nav='Банкрутство підприємств', short='Ліквідація юридичної особи через процедуру банкрутства: документи, суд, супровід на всіх стадіях.'),
]

GROUPS = {
    'advocate': dict(title='Послуги адвоката', hub='poslugi-advokata/', tagline='Ми допомагаємо вирішувати найскладніші судові справи'),
    'legal': dict(title='Юридичні послуги', hub='yuridichni-poslugi/', tagline='Юридична допомога у всіх життєвих ситуаціях'),
    'business': dict(title='Для бізнесу', hub='yuridichni-poslugi/', tagline='Супровід підприємців і компаній'),
}

# Info / other content pages
INFO_PAGES = [
    ('korisna-informatsiya/rozmir-sudovih-stavok/', 'Розмір судових ставок'),
    ('korisna-informatsiya/sudi-m-dnipro/', 'Суди м. Дніпро'),
]

POST_CATS = {
    'korisno-pri-rozvodi': 'Розлучення: корисно знати',
    'zakoni-uk': 'Закони',
    'zakoni': 'Закони',
    'yuridichni-aspekty': 'Юридичні аспекти',
    'noviny': 'Новини',
}

# Old (Russian-version / legacy) URLs that appear inside original texts -> new path
LEGACY_LINKS = {
    'uslugi-advokata': 'poslugi-advokata/',
    'juridicheskie-uslugi': 'yuridichni-poslugi/',
    'yuridicheskie-uslugi': 'yuridichni-poslugi/',
    'konsultacii': 'konsultatsiyi/',
    'mezhdunarodnoe-pravo': 'mizhnarodne-pravo/',
    'advokat-po-nasledstvennym-delam': INHERIT,
    'advokat-po-semejnym-delam': FAMILY,
    'advokat-po-simejnih-spravah': FAMILY,
    'ugolovnyj-advokat': 'kriminalnij-advokat/',
    'grazhdanskij-advokat': 'tsivilnij-advokat/',
    'administrativnyj-advokat': 'administrativnij-advokat/',
    'ustanovlenie-faktov': 'yuridichni-poslugi/vstanovlennya-faktiv/',
    'golovna': '',
    'kontakty': 'kontakty/',
    'novini': 'novini/',
    'novosti': 'novini/',
    'nashi-ceny': 'nashi-tsini/',
    'trudovye-spory': 'trudovi-spori/',
    'zhilishhnye-spory': 'zhitlovi-spori/',
    'hozyajstvennye-spory': 'gospodarski-spori/',
    'nalogovoe-pravo': 'podatkove-pravo/',
    'rastorzhenie-braka': FAMILY + 'rozirvannya-shlyubu/',
    'razdel-imushhestva': FAMILY + 'rozpodil-majna/',
    'vzyskanie-alimentov': FAMILY + 'ctyagnennya-alimentiv/',
    'lishenie-roditelskih-prav': FAMILY + 'pozbavlennya-batkivskih-prav/',
    'usynovlenie': FAMILY + 'usinovlennya/',
    'irina-odintsova': 'pro-nas/',
    'vzyskani-alimentov': FAMILY + 'ctyagnennya-alimentiv/',
    'kontakti': 'kontakty/',
}
