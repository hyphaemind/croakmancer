"""Tiny static server for the DragonBones viewer: serves _viewer/ at '/', the
installed npm packages at '/node_modules/', and each character's export folder at
'/export/<id>_<name>/'. stdlib only, no deps.
"""
import http.server
import socketserver
from pathlib import Path

HERE = Path(__file__).resolve().parent         # art/dragonbones/_viewer
DB = HERE.parent                                # art/dragonbones
PORT = 8943


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split('?', 1)[0].split('#', 1)[0]
        if path.startswith('/node_modules/'):
            return str(HERE / path.lstrip('/'))
        if path.startswith('/export/'):
            return str(DB / path[len('/export/'):])
        if path == '/':
            path = '/index.html'
        return str(HERE / path.lstrip('/'))

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()


if __name__ == '__main__':
    with socketserver.TCPServer(('127.0.0.1', PORT), Handler) as httpd:
        print('serving on', PORT)
        httpd.serve_forever()
