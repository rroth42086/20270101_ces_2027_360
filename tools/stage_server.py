"""Staging server for the CES 2027 360 tour: DEVELOPMENT ONLY, never deployed.

Serves the project folder like `python3 -m http.server`, plus a small JSON API the staging page
(stage/index.html) uses to write placements straight into the CSVs, so nothing is copied or pasted:

  POST /api/hotspot  {"id", "scene", "yaw", "pitch"}            set a hotspot's home placement (hotspots.csv)
                     {"op": "clear", "id"}                      remove the home placement (scene is kept)
  POST /api/placement {"op": "add", "hotspot", "scene", "yaw", "pitch"}  add a copy of a hotspot (placements.csv)
                     {"op": "move", "id", "yaw", "pitch"} | {"op": "delete", "id"}
  POST /api/link     {"op": "add", "scene", "target", "yaw", "pitch", "type"?}  add a navigation arrow, or
                     with "type": "vehicle" a get-in-the-vehicle link (links.csv)
                     {"op": "move", "id", "yaw", "pitch"} | {"op": "delete", "id"}
  POST /api/start    {"scene", "yaw", "pitch"}                  set a scene's opening view (scenes.csv)

Only those four CSVs can be written. Every other column and row is kept as it was. The deployed
tour stays plain static files (same libraries as the reference); this script is a local tool only.
Usage: python3 tools/stage_server.py [project folder] [port]
"""
import csv, io, json, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8027
LOCK = threading.Lock()


DEFAULT_COLS = {'placements.csv': ['id', 'hotspot', 'scene', 'yaw', 'pitch', 'notes']}


def read_csv(name):
    if not (ROOT / name).exists() and name in DEFAULT_COLS: return list(DEFAULT_COLS[name]), []
    with open(ROOT / name, newline='', encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def write_csv(name, cols, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator='\n')
    w.writeheader(); w.writerows(rows)
    tmp = ROOT / f'.{name}.tmp'
    tmp.write_text(buf.getvalue(), encoding='utf-8-sig')
    tmp.replace(ROOT / name)          # atomic: the page never reads a half-written file


def deg(v):
    return f'{float(v):.1f}'


def api_hotspot(b):
    cols, rows = read_csv('hotspots.csv')
    row = next((r for r in rows if r['id'] == str(b['id'])), None)
    if not row: raise ValueError(f"no hotspot {b['id']}")
    if b.get('op') == 'clear': row.update(yaw='', pitch='')
    else: row.update(scene=b['scene'], yaw=deg(b['yaw']), pitch=deg(b['pitch']))
    write_csv('hotspots.csv', cols, rows)
    return row


def edit_rows(name, prefix, b, new_fields):
    cols, rows = read_csv(name)
    op = b.get('op')
    if op == 'add':
        n = 1 + max([int(r['id'].split('-')[-1]) for r in rows if r['id'].split('-')[-1].isdigit()] or [0])
        row = {c: '' for c in cols}
        row.update(id=f'{prefix}-{n}', yaw=deg(b['yaw']), pitch=deg(b['pitch']), **{k: str(b[k]) for k in new_fields})
        rows.append(row)
    else:
        row = next((r for r in rows if r['id'] == b['id']), None)
        if not row: raise ValueError(f"no link or placement {b['id']}")
        if op == 'move': row.update(yaw=deg(b['yaw']), pitch=deg(b['pitch']))
        elif op == 'delete': rows.remove(row)
        else: raise ValueError(f'unknown op {op}')
    write_csv(name, cols, rows)
    return row


def api_link(b):
    if b.get('op') == 'add':
        b = {**b, 'type': b.get('type') or ''}
        if b['type'] not in ('', 'vehicle'): raise ValueError(f"unknown link type {b['type']}")
        return edit_rows('links.csv', 'vehicle' if b['type'] else 'arrow', b, ('scene', 'target', 'type'))
    return edit_rows('links.csv', 'arrow', b, ())


def api_placement(b):
    if b.get('op') == 'add':
        _, hs = read_csv('hotspots.csv')
        if not any(r['id'] == str(b['hotspot']) for r in hs): raise ValueError(f"no hotspot {b['hotspot']}")
    return edit_rows('placements.csv', 'copy', b, ('hotspot', 'scene'))


def api_start(b):
    cols, rows = read_csv('scenes.csv')
    row = next((r for r in rows if r['id'] == b['scene']), None)
    if not row: raise ValueError(f"no scene {b['scene']}")
    row.update(start_yaw=deg(b['yaw']), start_pitch=deg(b['pitch']))
    write_csv('scenes.csv', cols, rows)
    return row


ROUTES = {'/api/hotspot': api_hotspot, '/api/placement': api_placement, '/api/link': api_link, '/api/start': api_start}


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')   # always serve the latest CSVs/images
        super().end_headers()

    def do_POST(self):
        fn = ROUTES.get(self.path)
        if not fn: return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
            with LOCK: result = fn(body)
            out, code = json.dumps({'ok': True, 'row': result}).encode(), 200
        except Exception as e:
            out, code = json.dumps({'ok': False, 'error': str(e)}).encode(), 400
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers(); self.wfile.write(out)

    def log_message(self, fmt, *args):
        if self.command == 'POST': super().log_message(fmt, *args)   # quiet for GETs


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Handler, directory=str(ROOT)))
    print(f'Serving HTTP on 127.0.0.1 port {PORT} — staging: http://localhost:{PORT}/stage/  (root {ROOT})', flush=True)
    srv.serve_forever()
