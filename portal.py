"""Minimal local launchpad; deliberately never serves repository or credential files."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
PAGE=Path(__file__).with_name('index.html').read_bytes()
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path not in ('/','/index.html','/health'):
   self.send_error(404);return
  content=b'OK' if self.path=='/health' else PAGE
  self.send_response(200);self.send_header('Content-Type','text/plain' if self.path=='/health' else 'text/html; charset=utf-8');self.send_header('Content-Length',str(len(content)));self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(content)
if __name__=='__main__':
 print('Suite launchpad: http://127.0.0.1:8100',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8100),Handler).serve_forever()
