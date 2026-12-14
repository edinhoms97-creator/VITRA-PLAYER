#!/usr/bin/env python3
"""Serve the local visual TV lab; no API proxy or credentials are required."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os

os.chdir(Path(__file__).resolve().parent.parent)

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(302)
            self.send_header('Location', '/tools/tv-simulator.html')
            self.end_headers()
            return
        if self.path.split('?', 1)[0] not in ('/index.html', '/tools/tv-simulator.html'):
            self.send_error(404)
            return
        return super().do_GET()

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', '4173'))), Handler).serve_forever()
