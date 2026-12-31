"""Stateless local HTTP entry point. Python 3 standard library only."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from html import escape
from pathlib import Path
import json,argparse,socket,os,re
from catalog import CATALOG
from engine import analyze
ROOT=Path(__file__).resolve().parent
MAX=128*1024
STATIC={'ui.css':'text/css; charset=utf-8','ui.js':'text/javascript; charset=utf-8'}
def render(slug=None,prefix=''):
    if prefix and not re.fullmatch(r'/[A-Za-z0-9_-]+',prefix):raise ValueError('Invalid prefix')
    if slug:
        a=CATALOG[slug]; title=a['name']; palette=a['palette']; accent,pop,wash=palette
        body=f'''<header class="top"><a href="{prefix}/">Design Workshop <span> / </span> {escape(a['tag'])}</a><button id="theme" type="button" aria-pressed="false">Dark theme</button></header><section class="hero"><div><span class="eyebrow">{escape(a['tag'])} · SYNTHETIC DATA WORKBENCH</span><h1>{escape(title)}</h1><p>{escape(a['description'])}</p><span class="chip">{escape(a['workflow'])}</span></div><div class="hero-mark" aria-hidden="true">{escape(a['icon'])}</div></section><section class="panel"><header><div><span class="eyebrow">01 / INPUT</span><h2>Working sample</h2><p>Edit any field, restore the sample, or add up to 48 rows.</p></div><div class="controls"><button id="sample" type="button">Reset sample</button><button id="add" type="button">+ Row</button></div></header><div class="scroll"><table id="input" aria-label="Input rows"><thead></thead><tbody></tbody></table></div><div class="controls actions"><button id="run" class="primary" type="button">Run analysis</button><span id="error" role="alert"></span></div></section><section class="panel" id="output" aria-live="polite"><header><div><span class="eyebrow">02 / RESULTS</span><h2>Analysis</h2></div><button id="export" type="button" disabled>Export JSON</button></header><div id="metrics" class="metrics"></div><div id="visual" class="visual"></div><div class="scroll"><table id="result" aria-label="Results"></table></div><ul id="notes"></ul><p id="hint">Run the analysis to view results.</p></section>'''
    else:
        title='Design Workshop';accent,pop,wash='#315367','#eac27c','#eef5f5';cards=''.join(f'''<a class="card" href="{prefix}/apps/{slug}" style="--accent:{a['palette'][0]};--wash:{a['palette'][2]}"><span class="icon" aria-hidden="true">{escape(a['icon'])}</span><span class="eyebrow">{escape(a['tag'])}</span><h2>{escape(a['name'])}</h2><p>{escape(a['description'])}</p><strong>Open workbench →</strong></a>''' for slug,a in CATALOG.items())
        body=f'''<header class="top"><span>GAURI GANDHI / PERSONAL PORTFOLIO</span><button id="theme" type="button" aria-pressed="false">Dark theme</button></header><section class="hero"><div><span class="eyebrow">CLIENT WORKFLOW TOOLS</span><h1>Design Workshop</h1><p>Eight different design and data-product workflows. All editable, with real Python computation and local JSON reports. No paid APIs, model inference or network calls.</p></div><div class="hero-mark">◇</div></section><section class="cards">{cards}</section>'''
    return f'''<!doctype html><html lang="en" data-app="{escape(slug or '')}" data-base="{escape(prefix)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="{prefix}/ui.css"><script defer src="{prefix}/ui.js"></script></head><body style="--accent:{accent};--pop:{pop};--wash:{wash}"><main>{body}<footer>Personal portfolio project owner: Gauri Gandhi · Developed with AI assistance · Local synthetic-data prototype, not a production service.</footer></main></body></html>'''

def fixture(slug):return {'fields':CATALOG[slug]['fields'],'rows':CATALOG[slug]['sample']}
def reject_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('Duplicate JSON key.')
        d[k]=v
    return d
class Handler(BaseHTTPRequestHandler):
    server_version='DesignWorkshop';sys_version=''
    def log_message(self,*args):pass
    def respond(self,code,payload,ctype='application/json; charset=utf-8'):
        raw=payload if isinstance(payload,bytes) else payload.encode('utf-8') if isinstance(payload,str) else json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
        self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none';script-src 'self';style-src 'self' 'unsafe-inline';connect-src 'self';img-src 'self';base-uri 'none';frame-ancestors 'none';form-action 'none'");self.send_header('Referrer-Policy','no-referrer');self.send_header('Permissions-Policy','camera=(),microphone=(),geolocation=()');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        p=urlsplit(self.path).path
        if p=='/':return self.respond(200,render(),'text/html; charset=utf-8')
        if p=='/health':return self.respond(200,{'ok':True,'workflows':len(CATALOG)})
        if p[1:] in STATIC:return self.respond(200,(ROOT/p[1:]).read_bytes(),STATIC[p[1:]])
        if p.startswith('/apps/') and p[6:] in CATALOG:return self.respond(200,render(p[6:]),'text/html; charset=utf-8')
        if p.startswith('/sample/') and p[8:] in CATALOG:return self.respond(200,fixture(p[8:]))
        return self.respond(404,{'error':'Not found'})
    def do_POST(self):
        self.connection.settimeout(5);p=urlsplit(self.path).path
        if not p.startswith('/api/') or p[5:] not in CATALOG:return self.respond(404,{'error':'Not found'})
        expected=getattr(self.server,'allowed_origin',None) or f'http://127.0.0.1:{self.server.server_port}'
        origin=self.headers.get('Origin')
        if origin and origin!=expected:return self.respond(403,{'error':'Cross-origin request denied'})
        if self.headers.get('Content-Type','').split(';')[0].lower().strip()!='application/json':return self.respond(415,{'error':'Send application/json'})
        if self.headers.get('Transfer-Encoding') is not None or len(self.headers.get_all('Content-Length',[]))!=1:return self.respond(400,{'error':'Unsupported body framing'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length<1:raise ValueError('Missing request body.')
            if length>MAX:return self.respond(413,{'error':'Body exceeds limit'})
            raw=self.rfile.read(length)
            if len(raw)!=length:raise ValueError('Incomplete request')
            def invalid(_):raise ValueError('Nonfinite JSON number')
            data=json.loads(raw.decode('utf-8'),parse_constant=invalid,object_pairs_hook=reject_duplicates)
            report=analyze(p[5:],data)
        except (ValueError,UnicodeError,RecursionError,OverflowError) as e:return self.respond(400,{'error':str(e)[:200]})
        except (socket.timeout,OSError):return self.respond(408,{'error':'Read timed out'})
        return self.respond(200,report)
def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8099);a=p.parse_args();s=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'Design Workshop: http://127.0.0.1:{a.port}/',flush=True)
    try:s.serve_forever()
    finally:s.server_close()
if __name__=='__main__':main()
