"""Standalone generated app, standard library only, loopback only."""
import argparse, json, secrets, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from engine import validate_blueprint, evaluate
HERE=Path(__file__).resolve().parent
SPEC=validate_blueprint(json.loads((HERE/'blueprint.json').read_text(encoding='utf-8')))
TOKEN=secrets.token_urlsafe(32)
ASSETS={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/style.css':'style.css','/blueprint.json':'blueprint.json'}
MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8'}
def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key')
        out[k]=v
    return out
def reject(x):raise ValueError('Non-finite JSON number')
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup();self.connection.settimeout(10)
    def log_message(self,*_):pass
    def origin(self):return 'http://127.0.0.1:'+str(self.server.server_address[1])
    def valid_host(self):return self.headers.get_all('Host')==[self.origin()[7:]]
    def send_data(self,data,status=200,kind='application/json; charset=utf-8'):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
    def js(self,out,status=200):self.send_data(json.dumps(out,allow_nan=False).encode(),status)
    def do_GET(self):
        if not self.valid_host():return self.js({'error':'Only exact loopback Host accepted'},403)
        if self.path=='/health':return self.js({'status':'ok'})
        if self.path=='/api/session':return self.js({'csrf':TOKEN})
        f=ASSETS.get(self.path)
        if not f:return self.js({'error':'Not found'},404)
        return self.send_data((HERE/f).read_bytes(),kind=MIME[Path(f).suffix])
    def do_POST(self):
        if not self.valid_host() or self.headers.get('Origin') not in (None,self.origin()) or not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),TOKEN):return self.js({'error':'Request rejected'},403)
        if self.path!='/api/evaluate':return self.js({'error':'Not found'},404)
        if self.headers.get('Content-Type','').split(';')[0].strip()!='application/json' or self.headers.get('Transfer-Encoding'):return self.js({'error':'JSON required'},415)
        try:
            lengths=self.headers.get_all('Content-Length')
            if not lengths or len(lengths)!=1 or not lengths[0].isdigit():raise ValueError('Invalid length')
            n=int(lengths[0])
            if n>300000:return self.js({'error':'Too large'},413)
            p=json.loads(self.rfile.read(n).decode(),object_pairs_hook=_pairs,parse_constant=reject)
            if not isinstance(p,dict) or set(p)!={'rows'}:raise ValueError('Expected rows')
            return self.js(evaluate(SPEC,p['rows']))
        except (ValueError,TypeError,RecursionError,UnicodeError,socket.timeout):return self.js({'error':'Invalid record payload'},400)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8000);a=p.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',a.port),Handler) as s:print(f'Open http://127.0.0.1:{s.server_port}');s.serve_forever()
