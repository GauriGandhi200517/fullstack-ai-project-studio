"""Local demonstration server: no external requests and no file uploads."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, argparse
from engine import analyze
BASE=Path(__file__).resolve().parent
MAX_BODY=95000
def paired(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('Duplicate JSON field.')
        result[k]=v
    return result
def invalid(_): raise ValueError('Numbers must be finite.')
class Handler(BaseHTTPRequestHandler):
    def send(self,code,body,kind):
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(body)
    def json(self,code,obj): self.send(code,json.dumps(obj,ensure_ascii=True,allow_nan=False).encode(),'application/json; charset=utf-8')
    def do_GET(self):
        if self.path=='/health': return self.json(200,{'status':'ok'})
        assets={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','application/javascript')}
        if self.path not in assets:return self.json(404,{'error':'Not found.'})
        name,mime=assets[self.path];self.send(200,(BASE/name).read_bytes(),mime+'; charset=utf-8')
    def do_POST(self):
        if self.path!='/api/analyze':return self.json(404,{'error':'Not found.'})
        if self.headers.get('Origin') and self.headers['Origin']!=('http://'+self.headers.get('Host','')):return self.json(403,{'error':'Cross-origin request rejected.'})
        if self.headers.get_content_type()!='application/json':return self.json(415,{'error':'Expected JSON content type.'})
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:return self.json(400,{'error':'Invalid body framing.'})
        try:n=int(self.headers['Content-Length'])
        except (ValueError,TypeError):return self.json(400,{'error':'Invalid content length.'})
        if not 0<n<=MAX_BODY:return self.json(413,{'error':'Body length exceeds limits or is empty.'})
        try:
            self.connection.settimeout(5)
            data=self.rfile.read(n)
            if len(data)!=n:raise ValueError('Body length mismatch.')
            payload=json.loads(data.decode('utf-8'),object_pairs_hook=paired,parse_constant=invalid)
            return self.json(200,analyze(payload))
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError,UnicodeError,TimeoutError):return self.json(400,{'error':'Invalid or out-of-range input. Check the field rules and try again.'})
    def log_message(self,*args):pass
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8765);opts=parser.parse_args()
    print(f'Demo: http://127.0.0.1:{opts.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',opts.port),Handler).serve_forever()
if __name__=='__main__':main()
