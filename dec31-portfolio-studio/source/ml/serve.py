from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from catalog import CATALOG
from engine import analyze,InputError
import html,json,argparse,os,threading
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
ASSETS={'/assets/app.js':('app.js','text/javascript; charset=utf-8'),'/assets/style.css':('style.css','text/css; charset=utf-8')}
ESC=html.escape
MAX_BODY=160000

def render(slug=None,prefix=''):
    prefix=prefix.rstrip('/')
    if prefix and (not prefix.startswith('/') or not all(c.isalnum() or c in '/-_' for c in prefix)):raise ValueError('Invalid path prefix')
    if slug:
        a=CATALOG[slug];title=a['name'];control=''
        if a.get('metric'):
            control=f'''<label for="quick">{ESC(a['control'])} · quick edit</label><div class="quick"><input id="quick" type="number" min="{a['min']}" max="{a['max']}" step="{a['step']}" data-field="{ESC(a['metric'])}"><button id="apply">Apply value</button></div>'''
        body=f'''<main data-slug="{ESC(slug)}" data-base="{ESC(prefix)}" data-identity="{ESC(slug)}"><section class="hero"><div class="mark" aria-hidden="true">{ESC(a['glyph'])}</div><div><p class="eyebrow">{ESC(a['tag'])} / MODEL STUDIO</p><h1>{ESC(title)}</h1><p>{ESC(a['description'])}</p></div></section><div class="workbench"><section class="panel editor"><div class="section-head"><h2>01 · Experiment setup</h2><span class="badge">LOCAL</span></div><p>{ESC(a['guidance'])}</p>{control}<label for="payload">Editable synthetic data (JSON)</label><textarea id="payload" rows="17" spellcheck="false"></textarea><div class="buttons"><button id="run" class="primary">Run experiment</button><button id="sample">Reset sample</button></div><p id="status" role="status" aria-live="polite"></p></section><section class="panel results"><div class="section-head"><h2>02 · Results</h2><button id="export" disabled>Export JSON</button></div><div class="metrics" id="metrics"></div><figure><figcaption id="chart-title">Experiment chart</figcaption><svg id="chart" viewBox="0 0 600 250" role="img" aria-labelledby="chart-title"></svg></figure><div class="tablewrap"><table id="table"><thead></thead><tbody></tbody></table></div><p id="notes"></p></section></div></main>'''
    else:
        title='Model Studio · Gauri Gandhi'; cards=''.join(f'<a href="{prefix}/apps/{s}" data-identity="{s}" class="card"><span class="mark">{ESC(a["glyph"])}</span><span class="eyebrow">{ESC(a["tag"])}</span><h2>{ESC(a["name"])}</h2><p>{ESC(a["description"])}</p><b>Open lab ↗</b></a>' for s,a in CATALOG.items())
        body=f'<main><section class="home"><p class="eyebrow">GAURI GANDHI • MACHINE LEARNING PORTFOLIO</p><h1>Understand the mechanics.<br>Build with evidence.</h1><p>Eight model experiments. Real local computation, editable synthetic data, and no paid APIs.</p></section><section class="cards">{cards}</section></main>'
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{ESC(title)}</title><link rel="stylesheet" href="{prefix}/assets/style.css"><script src="{prefix}/assets/app.js" defer></script></head><body><header><a href="{prefix}/" class="logo">◆ Model Studio</a><button id="theme" aria-label="Switch light or dark theme">Light / Dark</button></header>{body}<footer>Personal portfolio project owner: Gauri Gandhi · Built with AI assistance · Use synthetic test data only.</footer></body></html>'.encode()

page=render

class Handler(BaseHTTPRequestHandler):
    server_version='ModelStudio/1';sys_version='';protocol_version='HTTP/1.0'
    def log_message(self,*args):pass
    def setup(self): super().setup();self.connection.settimeout(7)
    def respond(self,status,data,typ='application/json; charset=utf-8'):
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)))
        for key,val in {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Permissions-Policy':'camera=(), microphone=(), geolocation=()','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"}.items():self.send_header(key,val)
        self.end_headers();self.wfile.write(data)
    def j(self,status,data): self.respond(status,json.dumps(data,allow_nan=False,separators=(',',':')).encode())
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/':return self.respond(200,render(),'text/html; charset=utf-8')
        if path=='/health':return self.j(200,{'ok':True,'workflows':len(CATALOG)})
        if path in ASSETS:
            file,typ=ASSETS[path];return self.respond(200,(ROOT/file).read_bytes(),typ)
        if path.startswith('/apps/') and path[6:] in CATALOG:return self.respond(200,render(path[6:]),'text/html; charset=utf-8')
        if path.startswith('/sample/') and path[8:] in CATALOG:return self.j(200,CATALOG[path[8:]]['sample'])
        return self.j(404,{'error':'Not found'})
    def do_POST(self):
        path=urlsplit(self.path).path
        if not path.startswith('/api/') or path[5:] not in CATALOG:return self.j(404,{'error':'Not found'})
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        allowed={'http://'+host,'https://'+host}
        if os.getenv('APP_ORIGIN'): allowed.add(os.environ['APP_ORIGIN'])
        if origin and origin not in allowed:return self.j(403,{'error':'Cross-origin submission blocked'})
        if self.headers.get_content_type()!='application/json':return self.j(415,{'error':'Send application/json'})
        try:length=int(self.headers.get('Content-Length',''))
        except ValueError:return self.j(411,{'error':'Content-Length required'})
        if length<1 or length>MAX_BODY:return self.j(413,{'error':'Invalid payload size'})
        def dup(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise InputError('Duplicate JSON object key')
                d[k]=v
            return d
        def bad(v):raise InputError('Non-finite JSON constant')
        try:
            payload=json.loads(self.rfile.read(length).decode(),object_pairs_hook=dup,parse_constant=bad)
            return self.j(200,analyze(path[5:],payload))
        except InputError as e:return self.j(400,{'error':str(e)})
        except (UnicodeDecodeError,ValueError,TypeError,OverflowError,RecursionError,KeyError):return self.j(400,{'error':'Input format or limits invalid'})
class Server(ThreadingHTTPServer):
    daemon_threads=True;request_queue_size=16
    def __init__(self,*a):
        self.slots=threading.BoundedSemaphore(16);self.pool=ThreadPoolExecutor(max_workers=8);super().__init__(*a)
    def process_request(self,r,a):
        if not self.slots.acquire(blocking=False):self.shutdown_request(r);return
        def task():
            try:self.process_request_thread(r,a)
            finally:self.slots.release()
        self.pool.submit(task)
    def server_close(self):super().server_close();self.pool.shutdown(wait=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=int(os.getenv('PORT','8098')));ap.add_argument('--render',action='store_true');a=ap.parse_args();host='127.0.0.1'
    if a.render:
        origin=os.getenv('APP_ORIGIN') or os.getenv('RENDER_EXTERNAL_URL')
        if not origin or not origin.startswith('https://'):ap.error('Set an approved HTTPS APP_ORIGIN or RENDER_EXTERNAL_URL')
        os.environ['APP_ORIGIN']=origin.rstrip('/');host='0.0.0.0'
    with Server((host,a.port),Handler) as srv:
        print(f'Model Studio on {host}:{srv.server_port}',flush=True)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
