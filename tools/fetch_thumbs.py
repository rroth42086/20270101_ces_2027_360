#!/usr/bin/env python3
"""Fill hotspots.csv `thumbnail` from each hotspot's first link (thumbs/<id>.webp, 640x360).

Image choice per page: its Open Graph share image, unless that's aptiv.com's generic logo card
(open-graph/default/...), then the page's masthead/hero image. Hotspots that already have a
thumbnail are skipped unless their id is passed on the command line (to re-fetch).
Needs Pillow + cwebp:  ~/workspace/prism_tmp/ocio_venv/bin/python tools/fetch_thumbs.py [ids]
"""
import csv, html, io, os, re, subprocess, sys, tempfile, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {'User-Agent': 'Mozilla/5.0'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def pick_image(page_url):
    page = get(page_url).decode('utf-8', 'replace')
    og = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page)
    if og and '/open-graph/default/' not in og.group(1):
        return html.unescape(og.group(1)), 'og:image'
    imgs = [html.unescape(u) for u in re.findall(r'https?://[^"\' )]+?\.(?:webp|jpe?g|png)(?:\?[^"\' )]*)?', page)]
    imgs = [u for u in imgs if not re.search(r'icon|logo|favicon|open-graph|\.tmb-', u, re.I)]
    for key in ('masthead', 'hero', 'banner', 'header'):
        hit = next((u for u in imgs if key in u.lower()), None)
        if hit:
            return hit, key
    return (imgs[0], 'first image') if imgs else (None, 'no image')


def save_thumb(img_url, out):
    im = Image.open(io.BytesIO(get(img_url))).convert('RGB')
    w, h = im.size
    if w / h > 16 / 9:                                # wide masthead: keep the right side (text sits left)
        cw = round(h * 16 / 9); im = im.crop((w - cw, 0, w, h))
    else:
        ch = round(w * 9 / 16); top = (h - ch) // 2; im = im.crop((0, top, w, top + ch))
    with tempfile.TemporaryDirectory() as tmp:
        png = os.path.join(tmp, 't.png'); im.resize((640, 360), Image.LANCZOS).save(png)
        subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-q', '82', '-sharp_yuv', '-metadata', 'none', png, '-o', out], check=True)


if __name__ == '__main__':
    force = set(sys.argv[1:])
    path = os.path.join(ROOT, 'hotspots.csv')
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig'))); cols = list(rows[0].keys())
    os.makedirs(os.path.join(ROOT, 'thumbs'), exist_ok=True)
    for r in rows:
        url = next((r[f'cta{n}_url'] for n in (1, 2, 3) if r[f'cta{n}_url'].startswith('http')), '')
        if not url or (r['thumbnail'] and r['id'] not in force):
            continue
        try:
            img, how = pick_image(url)
            if not img:
                print(f"{r['id']:>3}  no image found on {url}"); continue
            rel = f"thumbs/{int(r['id']):02d}.webp"
            save_thumb(img, os.path.join(ROOT, rel)); r['thumbnail'] = rel
            print(f"{r['id']:>3}  {rel}  ({how})  {img.split('?')[0].rsplit('/', 1)[-1]}")
        except Exception as e:
            print(f"{r['id']:>3}  FAILED {url}: {e}")
    tmp = path + '.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    os.replace(tmp, path)
