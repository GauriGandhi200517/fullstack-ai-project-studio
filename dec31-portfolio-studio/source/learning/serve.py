"""Loopback-only standard-library HTTP runtime; no file or external-network input."""
import argparse, html, json, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from catalog import CATALOG
from engine import analyze, InputError
BASE=Path(__file__).resolve().parent
def esc(x): return html.escape(str(x),quote=True)
def render(slug=None,prefix=''):
    if slug:
        c=CATALOG[slug]; sample=c['sample']; name=c['name']; purpose=c['purpose']; color=c['color']
        fields=[]
        for id,label,typ,hint in c['fields']:
            control=f'<textarea id="{id}" name="{id}" maxlength="20000" rows="6" required data-kind="text">{esc(sample[id])}</textarea>' if typ=='textarea' else f'<input id="{id}" name="{id}" type="number" required step="1" value="{esc(sample[id])}" data-kind="number">'
            fields.append(f'<div class="field"><label for="{id}">{esc(label)}</label><p class="hint">{esc(hint)}</p>{control}</div>')
        body=f'''<section class="hero"><span class="eyebrow">LEARNING LAB / {esc(slug.upper().replace('-',' '))}</span><h1>{esc(name)}</h1><p>{esc(purpose)}</p></section><main class="grid"><section class="panel"><div class="sectiontop"><h2>Configure your example</h2><button id="sample" type="button" class="quiet">Reset sample</button></div><form id="analysis">{''.join(fields)}<button type="submit" class="action">Analyze example <span>→</span></button></form><p class="hint">Use synthetic examples. Data is processed transiently and not saved.</p><div id="error" role="alert" aria-live="polite"></div></section><section class="panel output" aria-live="polite"><div class="sectiontop"><h2>Results</h2><button type="button" id="export" class="quiet" disabled>Export JSON</button></div><div id="metrics"></div><div id="bars"></div><div class="tablewrap"><table id="table"><thead></thead><tbody></tbody></table></div><ul id="notes"></ul><p id="status">Analyze an example to see a reproducible result.</p></section></main>'''
    else:
        name='StudyLab Collection';color='#35766a'
        body=f'''<section class="hero"><span class="eyebrow">GAURI GANDHI / PERSONAL PROJECTS</span><h1>StudyLab Collection</h1><p>Eight focused open-input educational workflows, each with a measurable computation and an editable synthetic example.</p></section><main class="cards">{''.join(f'<article class="panel card" data-color="{c["color"]}"><span class="eyebrow">TOOL {i:02}</span><h2>{esc(c["name"])}</h2><p>{esc(c["purpose"])}</p><a href="{prefix}/apps/{s}">Open workflow →</a></article>' for i,(s,c) in enumerate(CATALOG.items(),1))}</main>'''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(name)} — StudyLab</title><link rel="stylesheet" href="{prefix}/static/style.css"></head><body data-slug="{esc(slug or '')}" data-base="{esc(prefix)}" data-accent="{esc(color)}"><header><a class="brand" href="{prefix}/"><span>SL</span><strong>StudyLab</strong></a><button id="theme" class="quiet" type="button" aria-label="Toggle dark mode">Dark mode</button></header>{body}<footer>Gauri Gandhi · AI-assisted personal prototype · Synthetic inputs only · No external APIs</footer><script defer src="{prefix}/static/app.js"></script></body></html>'''.encode('utf-8')
class Handler(BaseHTTPRequestHandler):
    server_version='StudyLab/1'; sys_version=''
    def log_message(self,*args): pass
    def write(self,status,data,typ):
        self.send_response(status)
        self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def j(self,status,value):
        self.write(status,json.dumps(value,ensure_ascii=False,allow_nan=False).encode(),'application/json; charset=utf-8')
    def host_ok(self):
        allowed={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
        return self.headers.get('Host') in allowed
    def do_GET(self):
        if not self.host_ok(): return self.j(403,{'error':'Host not allowed.'})
        path=urlsplit(self.path).path
        if path=='/': return self.write(200,render(),'text/html; charset=utf-8')
        if path=='/health':return self.j(200,{'ok':True,'workflows':len(CATALOG)})
        if path in ('/static/style.css','/static/app.js'):
            f=path.split('/')[-1]
            return self.write(200,(BASE/'static'/f).read_bytes(),'text/css' if f.endswith('.css') else 'text/javascript')
        m=re.fullmatch(r'/(apps|sample)/([a-z0-9-]+)/?',path)
        if m and m[2] in CATALOG:
            return self.write(200,render(m[2]),'text/html; charset=utf-8') if m[1]=='apps' else self.j(200,CATALOG[m[2]]['sample'])
        return self.j(404,{'error':'Page not found.'})
    def do_POST(self):
        origin=self.headers.get('Origin'); port=self.server.server_port
        if not self.host_ok() or (origin and origin not in {f'http://127.0.0.1:{port}',f'http://localhost:{port}'}): return self.j(403,{'error':'Origin not allowed.'})
        path=urlsplit(self.path).path
        m=re.fullmatch(r'/api/([a-z0-9-]+)/?',path)
        if not (m and m[1] in CATALOG): return self.j(404,{'error':'Workflow not found.'})
        if self.headers.get_content_type()!='application/json':return self.j(415,{'error':'Send application/json.'})
        if self.headers.get('Transfer-Encoding'): return self.j(400,{'error':'Transfer-Encoding not supported.'})
        try:
            raw=int(self.headers.get('Content-Length','0'))
            if not 1<=raw<=65536:return self.j(413,{'error':'Body size must be 1–65,536 bytes.'})
            data=json.loads(self.rfile.read(raw),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Invalid JSON constant')))
            return self.j(200,analyze(m[1],data))
        except (InputError, ValueError,UnicodeError,RecursionError) as e:
            return self.j(400,{'error':str(e)[:250]})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8080);args=ap.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'StudyLab available at http://127.0.0.1:{server.server_port}',flush=True);server.serve_forever()
