"""Extract the hover zones from map/source/map.ai (Illustrator, saved with PDF compatibility).
Each layer named 01-09 holds one filled shape on the 1200x800 artboard (page 1). Writes
map/zones.json: [{"id": "01", "d": "<SVG path in 1200x800 top-left coordinates>"}, ...].
Usage: python3 tools/ai_zones.py [project folder]"""
import json, re, sys, zlib
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
data = (root / 'map' / 'source' / 'map.ai').read_bytes()
objs = {int(m.group(1)): m.group(2) for m in re.finditer(rb'(\d+) 0 obj(.*?)endobj', data, re.S)}

def stream(n):
    o = objs[n]; s = o[o.find(b'stream') + 6:].lstrip(b'\r\n')
    return zlib.decompressobj().decompress(s[:s.rfind(b'endstream')])

ocg_name = {n: re.search(rb'/Name\((.*?)\)', o).group(1).decode() for n, o in objs.items() if b'/Type/OCG' in o}
first_page = int(re.search(rb'/Kids\[(\d+) 0 R', objs[int(re.search(rb'/Pages (\d+) 0 R', data).group(1))]).group(1))
page = objs[first_page]
W, H = [float(v) for v in re.search(rb'/MediaBox\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', page).groups()[2:]]
props = dict((k.decode(), int(v)) for k, v in re.findall(rb'/(MC\d+) (\d+) 0 R', page.split(b'/Properties')[1]))
content = stream(int(re.search(rb'/Contents (\d+) 0 R', page).group(1))).decode('latin1')

def to_svg(body):
    tx = ty = 0.0; out = []; nums = []; cur = (0, 0)
    P = lambda x, y: f'{x + tx:.2f},{H - (y + ty):.2f}'
    for tok in re.findall(r'[-\d.]+|[A-Za-z*]+', body):
        if re.fullmatch(r'[-\d.]+', tok): nums.append(float(tok)); continue
        if tok == 'cm': tx, ty = nums[4], nums[5]
        elif tok == 'm': out.append('M' + P(*nums[:2])); cur = nums[:2]
        elif tok == 'l': out.append('L' + P(*nums[:2])); cur = nums[:2]
        elif tok == 'c': out.append('C' + ' '.join(P(*nums[i:i + 2]) for i in (0, 2, 4))); cur = nums[4:6]
        elif tok == 'v': out.append('C' + ' '.join([P(*cur), P(*nums[0:2]), P(*nums[2:4])])); cur = nums[2:4]
        elif tok == 'y': out.append('C' + ' '.join([P(*nums[0:2]), P(*nums[2:4]), P(*nums[2:4])])); cur = nums[2:4]
        elif tok == 'h': out.append('Z')
        elif tok == 're': pass   # clip rectangles (artboard), not part of the shape
        nums = []
    d = ' '.join(out)
    return d if d.endswith('Z') else d + ' Z'

zones = []
for mc, body in re.findall(r'/OC /(MC\d+) BDC(.*?)EMC', content, re.S):
    name = ocg_name[props[mc]]
    if re.fullmatch(r'\d\d', name):
        zones.append({'id': name, 'd': to_svg(body.split(' re\nW n')[-1])})
zones.sort(key=lambda z: z['id'])
(root / 'map').mkdir(exist_ok=True)
(root / 'map' / 'zones.json').write_text(json.dumps({'width': W, 'height': H, 'zones': zones}, indent=1))
print(f'{len(zones)} zones ({", ".join(z["id"] for z in zones)}) on a {W:g}x{H:g} artboard -> map/zones.json')
