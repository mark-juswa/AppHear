"""Avatar audit server (127.0.0.1 only).

  python -I tools/avatar_audit/inventory.py I:/AppHear-AvatarAudit
  python -I tools/avatar_audit/serve.py I:/AppHear-AvatarAudit [port]
  -> http://127.0.0.1:8770/tools/avatar_audit/audit.html

Serves the repository (GLBs, model-viewer, decoders) and /data/ = the data dir (inventory, thumbnails, saved
reviews and check results). POST /api/save/<reviews|metrics_original|metrics_new>.json writes into the data dir
(the previous file is kept as .bak).
"""
import http.server
import json
import os
import re
import shutil
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8770
SAVABLE = re.compile(r'/api/save/(reviews|metrics_original|metrics_new)\.json')


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.glb': 'model/gltf-binary', '.js': 'text/javascript', '.wasm': 'application/wasm'}

    def translate_path(self, path):
        path = path.split('?', 1)[0].split('#', 1)[0]
        parts = [p for p in path.split('/') if p not in ('', '.', '..')]
        if parts[:1] == ['data']:
            return os.path.join(DATA, *parts[1:])
        return os.path.join(REPO, *parts)

    def do_POST(self):
        m = SAVABLE.fullmatch(self.path)
        if not m:
            self.send_error(404)
            return
        body = self.rfile.read(int(self.headers['Content-Length']))
        json.loads(body)  # must be valid JSON
        path = os.path.join(DATA, m.group(1) + '.json')
        if os.path.exists(path):
            shutil.copyfile(path, path + '.bak')
        with open(path, 'wb') as f:
            f.write(body)
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


print(f'http://127.0.0.1:{PORT}/tools/avatar_audit/audit.html  (data: {DATA})', flush=True)
http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
