"""Download every image referenced by content/source.json (plus a few brand images)
and write optimized WebP versions into src/assets/media/. Writes content/media.json.
Usage: python3 scripts/images.py DOWNLOAD_CACHE_DIR
"""
import json, os, re, sys, subprocess, hashlib
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1]
OUT = os.path.join(ROOT, 'src/assets/media')
os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
src = json.load(open(os.path.join(ROOT, 'content/source.json'), encoding='utf-8'))
BASE = 'https://advokkat.com.ua'
EXTRA = [
    '/wp-content/uploads/2018/08/Screenshot_20180221-131825.png',
    '/wp-content/uploads/2019/07/profile-1h1.jpg',
    '/wp-content/uploads/2018/09/20180215_195319.png',
    '/wp-content/uploads/2023/05/CLukr.png',
    '/wp-content/uploads/2023/05/logo1.png',
    '/wp-content/uploads/2016/02/logo6-e1582794471670.png',
    '/wp-content/uploads/2019/09/main.jpg',
]
urls = set(EXTRA)
for v in src.values():
    for m in re.finditer(r'<img[^>]*src="([^"]+)"', v.get('html', '')): urls.add(m.group(1))
    if v.get('thumb'): urls.add(v['thumb'])
def norm(u):
    u = re.sub(r'^https?://(www\.)?advokkat\.com\.ua', '', u)
    return u
media = {}
for u in sorted(norm(x) for x in urls):
    if not u.startswith('/wp-content/'):
        print('skip external', u); continue
    name = re.sub(r'[^a-zA-Z0-9_-]+', '-', os.path.splitext(u.split('/uploads/')[-1])[0]).strip('-').lower()
    if len(name) > 60: name = name[:44] + '-' + hashlib.md5(name.encode()).hexdigest()[:8]
    raw = os.path.join(CACHE, name + os.path.splitext(u)[1].lower())
    if not os.path.exists(raw) or os.path.getsize(raw) < 200:
        subprocess.run(['curl', '-sL', '--max-time', '60', '-o', raw, BASE + u])
    try:
        im = Image.open(raw); im.load()
    except Exception as e:
        print('FAILED', u, e); continue
    if im.mode in ('P', 'LA'): im = im.convert('RGBA')
    if im.mode not in ('RGB', 'RGBA'): im = im.convert('RGB')
    w, h = im.size
    sizes = {}
    for tw in (1600, 800, 400):
        if w < tw and tw != 400 and sizes: continue
        nw = min(w, tw)
        out = f'{name}-{nw}.webp'
        if nw not in sizes.values():
            rim = im if nw == w else im.resize((nw, round(h * nw / w)), Image.LANCZOS)
            rim.save(os.path.join(OUT, out), 'WEBP', quality=80, method=6)
            sizes[out] = nw
    media[u] = {'w': w, 'h': h, 'files': [[f, sw] for f, sw in sorted(sizes.items(), key=lambda x: x[1])]}
json.dump(media, open(os.path.join(ROOT, 'content/media.json'), 'w'), indent=1)
print(len(media), 'images')
