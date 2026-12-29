"""Local-only stateless HTTP entry point. No accounts, storage, or network calls."""
import argparse, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from engine import calculate, Invalid
ROOT=Path(__file__).resolve().parent
LIMIT=65536
STATIC={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
class Handler(BaseHTTPRequestHandler):
    def _reply(self,code,content,mime):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers(); self.wfile.write(content)
    def _json(self,code,obj):
        self._reply(code,json.dumps(obj,ensure_ascii=True,allow_nan=False).encode(),'application/json; charset=utf-8')
    def do_GET(self):
        if self.path=='/health': return self._json(200,{'status':'ok'})
        if self.path not in STATIC: return self._json(404,{'error':'Not found'})
        f,mime=STATIC[self.path]; self._reply(200,(ROOT/f).read_bytes(),mime)
    def do_POST(self):
        if self.path!='/api/analyze': return self._json(404,{'error':'Not found'})
        if self.headers.get('Content-Type','').split(';')[0].strip()!='application/json':
            return self._json(415,{'error':'Send application/json'})
        try: n=int(self.headers.get('Content-Length','-1'))
        except ValueError: return self._json(400,{'error':'Invalid content length'})
        if n<0 or n>LIMIT: return self._json(413,{'error':'Request too large'})
        try:
            req=json.loads(self.rfile.read(n),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Non-finite')))
            result=calculate(req)
        except (Invalid,ValueError,UnicodeError,RecursionError) as exc:
            return self._json(400,{'error': str(exc)[:180] if isinstance(exc,Invalid) else 'Invalid input JSON'})
        self._json(200,result)
    def log_message(self,*args): pass
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Run this application')
    parser.add_argument('--host',default=os.environ.get('HOST','127.0.0.1'))
    parser.add_argument('--port',type=int,default=int(os.environ.get('PORT','8000')))
    args=parser.parse_args()
    with ThreadingHTTPServer((args.host,args.port),Handler) as server:
        print(f'Ready on http://{args.host}:{args.port}',flush=True)
        server.serve_forever()
