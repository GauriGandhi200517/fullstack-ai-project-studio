"""Run a local, stateless, bounded HTTP API; Python 3.10+ standard library."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json, argparse, os
from app_logic import analyze
from common import ValidationError
ROOT=Path(__file__).resolve().parent
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/styles.css':('styles.css','text/css; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),'/config.json':('config.json','application/json; charset=utf-8')}
def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate JSON key')
        result[k]=v
    return result
def reject_constants(v):raise ValueError('Non-finite numbers not accepted')
class Handler(BaseHTTPRequestHandler):
    server_version='PortfolioDemo/1.0';sys_version=''
    def respond(self,status,body,typ='application/json; charset=utf-8'):
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(body)
    def js(self,status,body):self.respond(status,json.dumps(body,ensure_ascii=False,allow_nan=False).encode())
    def do_GET(self):
        if self.path=='/health':return self.js(200,{'ok':True})
        asset=ASSETS.get(self.path)
        if not asset:return self.js(404,{'error':'Not found'})
        self.respond(200,(ROOT/asset[0]).read_bytes(),asset[1])
    def do_POST(self):
        if self.path!='/api/analyze':return self.js(404,{'error':'Not found'})
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':return self.js(415,{'error':'JSON required'})
        if self.headers.get('Origin') and self.headers.get('Origin').removeprefix('http://').removeprefix('https://')!=self.headers.get('Host'):return self.js(403,{'error':'Cross-origin request rejected'})
        if self.headers.get('Transfer-Encoding'):return self.js(400,{'error':'Transfer-Encoding not supported'})
        length=self.headers.get('Content-Length')
        if not length or not length.isdigit() or int(length)==0:return self.js(400,{'error':'Content-Length required'})
        n=int(length)
        if n>65536:return self.js(413,{'error':'Request too large'})
        self.connection.settimeout(5)
        try:
            payload=json.loads(self.rfile.read(n).decode('utf-8'),object_pairs_hook=unique_pairs,parse_constant=reject_constants)
            return self.js(200,analyze(payload))
        except (ValidationError,ValueError,RecursionError,UnicodeError,OverflowError,TypeError) as e:
            return self.js(400,{'error':str(e)[:180] if isinstance(e,ValidationError) else 'Invalid JSON or unsupported values'})
        except TimeoutError:return self.js(408,{'error':'Request timed out'})
    def log_message(self,fmt,*args):pass
def server(host='127.0.0.1',port=8000):
    return ThreadingHTTPServer((host,port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=int(os.environ.get('PORT','8000')));p.add_argument('--host',default='127.0.0.1')
    args=p.parse_args();s=server(args.host,args.port);print(f'Listening on {args.host}:{s.server_port}',flush=True);s.serve_forever()
