"""Standalone HTTP server. localhost default; explicit origin required for hosted port."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
import argparse,json,os,html,math
from catalog import CATALOG
from engine import analyze
ROOT=Path(__file__).resolve().parent
LIMIT=96*1024
def strictjson(raw):
    def reject(x): raise ValueError('Non-finite input not allowed')
    def nodup(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('Duplicate JSON field')
            out[k]=v
        return out
    return json.loads(raw,parse_constant=reject,object_pairs_hook=nodup)
def jbytes(x): return json.dumps(x,allow_nan=False,ensure_ascii=False).encode()
def render(slug,prefix=''):
    import re
    if slug not in CATALOG: raise ValueError('Unknown workflow')
    if prefix and not re.fullmatch(r'/[a-z0-9/_-]+',prefix): raise ValueError('Invalid prefix')
    src=(ROOT/'index.html').read_text(encoding='utf-8')
    src=src.replace('<body>',f'<body data-base="{prefix}" data-slug="{slug}">')
    for path in ('/style.css','/theme.js','/app.js'):
        src=src.replace(f'="{path}"',f'="{prefix}{path}"')
    return src.replace('href="/"',f'href="{prefix}/"')

def hub():
    cards=''.join(f'<a class="hub-card" href="/apps/{s}" style="--accent:{c["accent"]}"><b class="mark">{c["icon"]}</b><h2>{html.escape(c["title"])}</h2><p>{html.escape(c["purpose"])}</p><span>Open workbench →</span></a>' for s,c in CATALOG.items())
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Business Operations Lab</title><link rel="stylesheet" href="/style.css"><body class="hub"><header><a class="brand" href="/">OPERATIONS / 08</a><button id="theme">Toggle theme</button></header><main><div class="kicker">GAURI GANDHI • PORTFOLIO STUDIO</div><h1>Business Operations Lab</h1><p>Eight bounded, interactive synthetic-data workflows. No accounts, transactions or external requests.</p><div class="hub-grid">{cards}</div></main><script src="/theme.js"></script></body></html>'
class Handler(BaseHTTPRequestHandler):
    server_version='BusinessLab/1.0'
    sys_version=''
    def reply(self,status,body,ctype='application/json; charset=utf-8',headers=None):
        if not isinstance(body,bytes): body=body.encode()
        self.send_response(status)
        for k,v in {'Content-Type':ctype,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",'Permissions-Policy':'camera=(), microphone=(), geolocation=()'}.items(): self.send_header(k,v)
        for k,v in (headers or {}).items(): self.send_header(k,v)
        self.end_headers()
        if self.command!='HEAD': self.wfile.write(body)
    def err(self,status,message): self.reply(status,jbytes({'error':message}))
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/': self.reply(200,hub(),'text/html; charset=utf-8'); return
        if path=='/health': self.reply(200,jbytes({'ok':True,'workflows':len(CATALOG)})); return
        if path in {'/app.js','/style.css','/theme.js'}:
            self.reply(200,(ROOT/path[1:]).read_bytes(),'text/css; charset=utf-8' if path.endswith('.css') else 'application/javascript; charset=utf-8');return
        for prefix in ('/apps/','/sample/'):
            if path.startswith(prefix):
                slug=path[len(prefix):]
                if slug not in CATALOG: break
                if prefix=='/apps/': self.reply(200,render(slug),'text/html; charset=utf-8')
                else: self.reply(200,jbytes(CATALOG[slug]))
                return
        self.err(404,'No such route')
    do_HEAD=do_GET
    def do_POST(self):
        path=urlparse(self.path).path
        if not path.startswith('/api/') or path[5:] not in CATALOG: self.err(404,'No such route');return
        origin=self.headers.get('Origin')
        expected=self.server.app_origin
        if origin and origin!=expected: self.err(403,'Foreign origin denied');return
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json': self.err(415,'Expected JSON');return
        if self.headers.get('Transfer-Encoding'): self.err(400,'Transfer encoding not accepted'); return
        try: n=int(self.headers.get('Content-Length','-1'))
        except ValueError: self.err(400,'Bad length');return
        if n<1 or n>LIMIT: self.err(413,'Payload must be 1–98304 bytes');return
        try:
            self.connection.settimeout(10)
            raw=self.rfile.read(n)
            if len(raw)!=n: raise ValueError('Incomplete request')
            data=strictjson(raw.decode('utf-8'))
            out=analyze(path[5:],data)
            self.reply(200,jbytes(out))
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,ArithmeticError) as e:
            self.err(400,str(e)[:200])
        except TimeoutError:
            self.err(408,'Request timed out')
    def log_message(self,fmt,*args):
        if os.environ.get('BUSINESS_LOG')=='1': super().log_message(fmt,*args)
def make_server(port=8080,host='127.0.0.1',origin=None):
    s=ThreadingHTTPServer((host,port),Handler)
    s.app_origin=origin or f'http://127.0.0.1:{s.server_port}'
    return s
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8080);ap.add_argument('--render',action='store_true');args=ap.parse_args()
    if args.render:
        origin=os.environ.get('APP_ORIGIN') or os.environ.get('RENDER_EXTERNAL_URL','')
        if urlparse(origin).scheme!='https' or not urlparse(origin).hostname or urlparse(origin).path not in ('','/'): raise SystemExit('Verified HTTPS origin required')
        server=make_server(int(os.environ['PORT']),'0.0.0.0',origin.rstrip('/'))
    else: server=make_server(args.port)
    print('Business Operations Lab:',server.app_origin,flush=True);server.serve_forever()
