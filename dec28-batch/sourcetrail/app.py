"""Local-only JSON service; Python 3.10+. No third-party dependencies."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from engine import analyze

ROOT=Path(__file__).resolve().parent
MAX_BYTES=64*1024
ASSETS={'/':'index.html','/index.html':'index.html','/styles.css':'styles.css','/app.js':'app.js','/sample.json':'sample.json'}
TYPES={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json; charset=utf-8'}

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def get_request(self):
        s,a=super().get_request()
        s.settimeout(8)
        return s,a

class Handler(BaseHTTPRequestHandler):
    def _allowed(self):
        port=self.server.server_address[1]
        valid={f'127.0.0.1:{port}',f'localhost:{port}'}
        host=self.headers.get('Host','')
        origin=self.headers.get('Origin')
        return host in valid and (origin is None or origin in {'http://'+h for h in valid})
    def _send(self,status,body,kind='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)
    def _json(self,status,payload):
        self._send(status,json.dumps(payload,ensure_ascii=False,allow_nan=False).encode())
    def do_GET(self):
        if not self._allowed(): return self._json(403,{'error':'Local host/origin required.'})
        path=urlsplit(self.path).path
        name=ASSETS.get(path)
        if not name: return self._json(404,{'error':'Not found.'})
        return self._send(200,(ROOT/name).read_bytes(),TYPES[Path(name).suffix])
    def do_POST(self):
        if not self._allowed(): return self._json(403,{'error':'Local host/origin required.'})
        if self.path!='/api/analyze': return self._json(404,{'error':'Not found.'})
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
            return self._json(415,{'error':'Use JSON.'})
        try: n=int(self.headers.get('Content-Length','-1'))
        except ValueError: return self._json(400,{'error':'Invalid request length.'})
        if n<1 or n>MAX_BYTES: return self._json(413,{'error':'Request is empty or too large.'})
        try:
            payload=json.loads(self.rfile.read(n))
            if not isinstance(payload,dict) or set(payload)!={'text'} or not isinstance(payload['text'],str):
                raise ValueError('Provide exactly one text field.')
            if len(payload['text'])>24000: raise ValueError('Use at most 24,000 characters.')
            if not payload['text'].strip(): raise ValueError('Enter some text first.')
            result=analyze(payload['text'])
        except (ValueError,UnicodeDecodeError,RecursionError) as e:
            return self._json(400,{'error':str(e)[:200]})
        return self._json(200,result)
    def log_message(self, *args): pass

def make_server(port=0):
    return Server(('127.0.0.1',port),Handler)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Local-only personal prototype')
    parser.add_argument('--port',type=int,default=8090)
    args=parser.parse_args()
    with make_server(args.port) as server:
        print(f'Open http://127.0.0.1:{server.server_address[1]} (Ctrl+C to stop)')
        try: server.serve_forever()
        except KeyboardInterrupt: pass
