"""Local dev server: serves public/ and runs the same handler Vercel runs.

    python3 dev.py            -> http://localhost:8000
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'api'))

from move import _move_for  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'public')
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json'}


class Dev(BaseHTTPRequestHandler):
    def _json(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if self.path.split('?')[0] != '/api/move':
            self._json(404, {'error': 'not found'})
            return
        length = int(self.headers.get('Content-Length') or 0)
        payload = json.loads(self.rfile.read(length) or b'{}')
        status, body = _move_for(payload)
        self._json(status, body)

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/':
            path = '/index.html'
        full = os.path.join(ROOT, path.lstrip('/'))
        if not os.path.isfile(full):
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'not found')
            return
        data = open(full, 'rb').read()
        self.send_response(200)
        self.send_header('Content-Type', TYPES.get(os.path.splitext(full)[1], 'application/octet-stream'))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        return


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print('serving on http://localhost:%d' % port)
    ThreadingHTTPServer(('0.0.0.0', port), Dev).serve_forever()
