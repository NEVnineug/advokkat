"""Generate brand assets: cropped hero portrait, favicons, OG image.
Usage: python3 scripts/brand_assets.py DOWNLOAD_CACHE_DIR   (needs playwright for PNG rendering)
"""
import json, os, re, subprocess, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1]
MEDIA_DIR = os.path.join(ROOT, 'src/assets/media'); IMG_DIR = os.path.join(ROOT, 'src/assets/img')
media = json.load(open(os.path.join(ROOT, 'content/media.json')))

# 1) hero portrait: crop black phone-screenshot bars
raw = [f for f in os.listdir(CACHE) if f.startswith('2018-08-screenshot_20180221-131825') and f.endswith('.png')][0]
im = Image.open(os.path.join(CACHE, raw)).convert('RGB').crop((0, 153, 1080, 1806))
w, h = im.size
files = []
for tw in (480, 800, 1080):
    out = f'hero-portrait-{tw}.webp'
    im.resize((tw, round(h * tw / w)), Image.LANCZOS).save(os.path.join(MEDIA_DIR, out), 'WEBP', quality=82, method=6)
    files.append([out, tw])
media['/wp-content/uploads/2018/08/Screenshot_20180221-131825.png'] = {'w': w, 'h': h, 'files': files}
json.dump(media, open(os.path.join(ROOT, 'content/media.json'), 'w'), indent=1)
og_src = os.path.join(CACHE, 'hero-crop.jpg'); im.save(og_src, quality=90)

# 2) favicon svg
emb = open(os.path.join(IMG_DIR, 'emblem.svg')).read()
inner = re.search(r'<g transform.*</g>', emb, re.S).group(0)
fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#8C0126"/>'
       '<svg x="9" y="8" width="46" height="49" viewBox="0 0 688 736" fill="#E6C95A">' + inner + '</svg></svg>')
open(os.path.join(IMG_DIR, 'favicon.svg'), 'w').write(fav)

# 3) PNG renders via playwright
html_og = f'''<html><head><style>
@font-face{{font-family:C;src:url(file://{ROOT}/src/assets/fonts/cormorant-garamond-cyrillic-600-normal.woff2)}}
@font-face{{font-family:CI;font-style:italic;src:url(file://{ROOT}/src/assets/fonts/cormorant-garamond-cyrillic-500-italic.woff2)}}
@font-face{{font-family:M;src:url(file://{ROOT}/src/assets/fonts/manrope-cyrillic-wght-normal.woff2);unicode-range:U+0400-04FF}}@font-face{{font-family:M;src:url(file://{ROOT}/src/assets/fonts/manrope-latin-wght-normal.woff2);unicode-range:U+0000-00FF}}
body{{margin:0;width:1200px;height:630px;background:#121012;color:#F4EFE8;font-family:M;position:relative;overflow:hidden}}
.p{{position:absolute;right:0;top:0;width:520px;height:630px;background:url(file://{og_src}) center 15%/cover}}
.p:after{{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#121012 0,rgba(18,16,18,0) 45%)}}
.t{{position:absolute;left:72px;top:96px;width:640px}}
.e{{color:#D2B83A;font-weight:700;letter-spacing:.2em;font-size:18px;text-transform:uppercase}}
h1{{font-family:C;font-size:104px;line-height:.95;margin:28px 0 0;font-weight:600}} h1 i{{font-family:CI;color:#D2B83A;font-size:64px;display:block;font-weight:500}}
p{{font-size:26px;color:#B8B2BA;margin-top:32px;line-height:1.4}} .ph{{position:absolute;left:72px;bottom:64px;font-size:30px;font-weight:700}}
.m{{position:absolute;left:72px;top:0;width:1px;height:70px;background:#D2B83A}}
</style></head><body><div class="p"></div><div class="m"></div><div class="t"><div class="e">Адвокат у Дніпрі</div><h1><i>Адвокат</i>Ірина Одинцова</h1><p>Сімейні, міжнародні, кримінальні, цивільні та господарські справи</p></div><div class="ph">096 234 05 90</div></body></html>'''
open(os.path.join(CACHE, 'og.html'), 'w').write(html_og)
open(os.path.join(CACHE, 'fav.html'), 'w').write(f'<html><body style="margin:0">{fav.replace("<svg xmlns", "<svg style=\'width:100vw;height:100vh;display:block\' xmlns", 1)}</body></html>')
js = f'''const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
let p=await b.newPage({{viewport:{{width:1200,height:630}}}});await p.goto('file://{CACHE}/og.html');await p.waitForTimeout(400);await p.screenshot({{path:'{IMG_DIR}/og.png'}});
for (const s of [32,180,192,512]){{p=await b.newPage({{viewport:{{width:s,height:s}}}});await p.goto('file://{CACHE}/fav.html');await p.screenshot({{path:'{IMG_DIR}/fav-'+s+'.png',omitBackground:true}});}}
await b.close()}})()'''
subprocess.run(['node', '-e', js], check=True)
Image.open(os.path.join(IMG_DIR, 'og.png')).convert('RGB').save(os.path.join(IMG_DIR, 'og.jpg'), quality=86); os.remove(os.path.join(IMG_DIR, 'og.png'))
os.replace(os.path.join(IMG_DIR, 'fav-32.png'), os.path.join(IMG_DIR, 'favicon-32.png'))
os.replace(os.path.join(IMG_DIR, 'fav-180.png'), os.path.join(IMG_DIR, 'apple-touch-icon.png'))
os.replace(os.path.join(IMG_DIR, 'fav-192.png'), os.path.join(IMG_DIR, 'icon-192.png'))
os.replace(os.path.join(IMG_DIR, 'fav-512.png'), os.path.join(IMG_DIR, 'icon-512.png'))
print('ok')
