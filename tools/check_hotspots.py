"""Check hotspots.csv: required fields, placement, scene ids, CTA links (HTTP status).
Usage: python3 tools/check_hotspots.py <project folder>"""
import csv, sys, urllib.request
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
scenes = {r['id'] for r in csv.DictReader(open(root / 'scenes.csv', encoding='utf-8-sig'))}
rows = list(csv.DictReader(open(root / 'hotspots.csv', encoding='utf-8-sig')))

def status(url):
    try:
        req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'Mozilla/5.0'})
        return urllib.request.urlopen(req, timeout=15).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return type(e).__name__

pl = root / 'placements.csv'
copies = list(csv.DictReader(open(pl, encoding='utf-8-sig'))) if pl.exists() else []
print(f'{len(rows)} hotspots, scenes: {", ".join(sorted(scenes))}\n')
for r in rows:
    issues = []
    if not r['headline']: issues.append('no headline')
    if not r['copy']: issues.append('no copy')
    if r['scene'] and r['scene'] not in scenes: issues.append(f"unknown scene '{r['scene']}'")
    extra = [c for c in copies if c['hotspot'] == r['id']]
    for c in extra:
        if c['scene'] not in scenes: issues.append(f"{c['id']}: unknown scene '{c['scene']}'")
    if not (r['scene'] and r['yaw'] and r['pitch']) and not extra: issues.append('not placed')
    elif extra: issues.append(f"+{len(extra)} cop{'y' if len(extra) == 1 else 'ies'} ({', '.join(c['scene'] for c in extra)})")
    for n in (1, 2, 3):
        label, url = r[f'cta{n}_label'], r[f'cta{n}_url']
        if label and not url: issues.append(f'CTA {n} "{label}" has no URL')
        elif url:
            s = status(url)
            if s != 200: issues.append(f'CTA {n} {url} -> {s}')
    print(f"{r['id']:>3}  {r['headline'][:34]:<34}  " + ('OK' if not issues else '; '.join(issues)))
