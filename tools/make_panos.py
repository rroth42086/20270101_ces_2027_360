#!/usr/bin/env python3
"""Build each scene's photo.webp (6144x3072) + photo-preview.webp (2048x1024) from scenes.csv.

scenes.csv columns used:
  source  stitched equirectangular JPG (relative to the project root); blank = skip the scene
  draft   'yes' = placeholder: saturation cut to 20% and a 'DRAFT' watermark at 8% opacity,
          repeated 4x around the horizon (yaw 0/90/180/-90) so it shows from any direction

The source JPG is never modified, so turning draft off and re-running restores the clean image.
Needs Pillow + cwebp:  ~/workspace/prism_tmp/ocio_venv/bin/python tools/make_panos.py [scene ids]
"""
import csv, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CWEBP = '/opt/homebrew/bin/cwebp'
FONT = os.path.expanduser('~/Library/Fonts/formular-black.otf')
SATURATION = 0.20      # 20% of the original colour
TEXT_OPACITY = 0.08    # 8%
W, H = 6144, 3072


def watermark(im):
    layer = Image.new('L', im.size, 0)
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, 520)
    l, t, r, b = d.textbbox((0, 0), 'DRAFT', font=font)
    for k in range(4):                              # centres at yaw 0, 90, 180, -90
        cx = (W // 2 + k * W // 4) % W
        x, y = cx - (r - l) / 2 - l, H / 2 - (b - t) / 2 - t
        for dx in (0, -W, W):                       # wrap across the 180° seam
            d.text((x + dx, y), 'DRAFT', font=font, fill=255)
    alpha = layer.point(lambda v: round(v * TEXT_OPACITY))
    im.paste(Image.new('RGB', im.size, 'white'), (0, 0), alpha)
    return im


def build(row):
    src = os.path.join(ROOT, row['source'])
    im = Image.open(src).convert('RGB').resize((W, H), Image.LANCZOS)
    if row.get('draft', '').strip().lower() in ('yes', 'y', 'true', '1'):
        im = watermark(ImageEnhance.Color(im).enhance(SATURATION))
    out = os.path.join(ROOT, row['id'])
    with tempfile.TemporaryDirectory() as tmp:
        full = os.path.join(tmp, 'full.png'); im.save(full)
        prev = os.path.join(tmp, 'prev.png'); im.resize((2048, 1024), Image.LANCZOS).save(prev)
        for png, name, q in ((full, 'photo.webp', 85), (prev, 'photo-preview.webp', 70)):
            subprocess.run([CWEBP, '-quiet', '-q', str(q), '-m', '5', '-sharp_yuv', '-metadata', 'none',
                            png, '-o', os.path.join(out, name)], check=True)
    print(f"{row['id']}  {row['source']}  draft={row.get('draft') or 'no'}")


if __name__ == '__main__':
    only = set(sys.argv[1:])
    for row in csv.DictReader(open(os.path.join(ROOT, 'scenes.csv'), encoding='utf-8-sig')):
        if row.get('source') and (not only or row['id'] in only):
            build(row)
