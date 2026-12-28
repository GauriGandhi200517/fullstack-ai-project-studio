import argparse,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer as _ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from logic import analyze
ROOT=Path(__file__).parent
class ThreadingHTTPServer(_ThreadingHTTPServer):
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(8)
        return sock,addr
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def out(self,status,body,mime):
        self.send_response(status)
        for k,v in {'Content-Type':mime,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self';script-src 'self';style-src 'self';connect-src 'self';object-src 'none';frame-ancestors 'none';base-uri 'none'"}.items(): self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def j(self,status,obj): self.out(status,json.dumps(obj,allow_nan=False).encode(),'application/json')
    def local(self):
        host=self.headers.get('Host','');port=self.server.server_port
        return host in (f'localhost:{port}',f'127.0.0.1:{port}') and self.headers.get('Origin') in (None,f'http://{host}')
    def do_GET(self):
        if not self.local():return self.j(403,{'error':'Local requests only'})
        p=urlsplit(self.path).path
        if p=='/health':return self.j(200,{'status':'ok'})
        files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css'),'/sample.json':('sample.json','application/json')}
        if p not in files:return self.j(404,{'error':'Not found'})
        f,m=files[p]; self.out(200,(ROOT/f).read_bytes(),m)
    def do_POST(self):
        if not self.local():return self.j(403,{'error':'Local requests only'})
        if self.path!='/api/analyze':return self.j(404,{'error':'Not found'})
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':return self.j(415,{'error':'Use JSON'})
        if self.headers.get('Transfer-Encoding'):return self.j(400,{'error':'Unsupported encoding'})
        try:n=int(self.headers.get('Content-Length','0'))
        except ValueError:return self.j(400,{'error':'Invalid length'})
        if not 0<n<=120000:return self.j(413,{'error':'Empty or oversized input'})
        try:
            body=json.loads(self.rfile.read(n),parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite number')))
            if not isinstance(body,dict) or set(body)!={'input'}:raise ValueError('Expected one input field')
            result=analyze(body['input'])
            self.j(200,result)
        except (ValueError,TypeError,OverflowError,RecursionError,UnicodeError,KeyError) as e:
            self.j(400,{'error':str(e)[:150] if isinstance(e,ValueError) else 'Invalid input'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8080);a=p.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',a.port),Handler) as s:
        print(f'Open http://127.0.0.1:{s.server_port}',flush=True)
        s.serve_forever()
