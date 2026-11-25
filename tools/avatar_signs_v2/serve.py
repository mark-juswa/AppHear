"""Local review server (127.0.0.1 only): serves the repository and a build directory, and saves the review page's
rendered PNG sheets.

  python -I tools/avatar_signs_v2/serve.py <build dir> [port]
  -> http://127.0.0.1:8765/tools/avatar_signs_v2/review.html?glb=/out/preview.glb
Routes: /out/<file> = files of <build dir>; POST /save/<name>.png -> <build dir>/renders/<name>.png.
"""
import http.server
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split('?', 1)[0]
        if path.startswith('/out/'):
            return os.path.join(OUT, *[p for p in path[5:].split('/') if p not in ('', '..')])
        return os.path.join(REPO, *[p for p in path.split('/') if p not in ('', '..')])

    def do_POST(self):
        m = re.fullmatch(r'/save/([A-Za-z0-9_.-]+\.png)', self.path)
        if not m:
            self.send_error(404)
            return
        data = self.rfile.read(int(self.headers['Content-Length']))
        os.makedirs(os.path.join(OUT, 'renders'), exist_ok=True)
        open(os.path.join(OUT, 'renders', m.group(1)), 'wb').write(data)
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
