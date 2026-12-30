"""HTTP entry point. Run python serve.py for local portfolio hub."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from catalog import CATALOG
from engine import analyze,InputError
import argparse,json,html,os,socket
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
MAX_BODY=150_000
STYLE=(ROOT/"static.css").read_bytes()
SCRIPT=(ROOT/"app.js").read_bytes()
def page(slug=None):
    if slug is None:
        cards="".join(f'<a class="card" href="/apps/{k}"><small>{html.escape(v["tag"])}</small><h2>{html.escape(v["name"])}</h2><p>{html.escape(v["description"])}</p><span>Open workspace →</span></a>' for k,v in CATALOG.items())
        body=f"<header><span>ML / Evaluation lab</span><button id='theme'>Theme</button></header><main><section class='hero'><small>GAURI GANDHI · PERSONAL PROJECTS</small><h1>Model evidence workbench</h1><p>Eight independent decision-support tools. All sample data is synthetic; no model or paid service is called.</p></section><section class='cards'>{cards}</section></main>"
    else:
        v=CATALOG[slug]; esc=html.escape
        body=f"""<header><a href="/">ML / Evaluation lab</a><button id="theme">Theme</button></header>
        <main data-slug="{esc(slug)}"><section class="hero"><small>{esc(v["tag"])} · PERSONAL PROJECT</small>
        <h1>{esc(v["name"])}</h1><p>{esc(v["description"])}</p><span class="pill">Deterministic calculation · Private inputs</span></section>
        <div class="layout"><section class="panel"><h2>Input data</h2><p>Edit the synthetic JSON or replace it with your test records.</p>
        <label for="payload">JSON records</label><textarea id="payload" rows="18" spellcheck="false"></textarea>
        <div class="controls"><button class="primary" id="run">Analyze data</button><button id="sample">Reset sample</button><button id="export">Export results</button></div>
        <p id="feedback" role="status" aria-live="polite"></p></section>
        <section class="panel result"><h2>Evidence summary</h2><p>Computed metrics and record-level results</p>
        <div id="metrics" class="metrics"></div><div class="scroll"><table id="table"><thead></thead><tbody></tbody></table></div><p id="notes" class="note"></p></section></div></main>"""
    title=CATALOG[slug]["name"] if slug else "ML Evidence Lab"
    accent=CATALOG[slug]["color"] if slug else "#536e97"
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><link rel="stylesheet" href="/assets/style.css"><script src="/assets/app.js" defer></script></head><body data-accent="{accent}">{body}<footer>Designed as a personal portfolio project by Gauri Gandhi with AI assistance. Synthetic data and evidence only.</footer></body></html>'.encode()
class Handler(BaseHTTPRequestHandler):
    server_version="EvidenceLab/1"
    sys_version=""
    protocol_version="HTTP/1.0"
    def log_message(self,*args):pass
    def respond(self,status,data,typ="application/json; charset=utf-8"):
        self.send_response(status);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(data)))
        for k,v in {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'","Permissions-Policy":"camera=(), microphone=(), geolocation=()"}.items():self.send_header(k,v)
        self.end_headers(); self.wfile.write(data)
    def j(self,status,data):self.respond(status,json.dumps(data,allow_nan=False,separators=(",",":")).encode())
    def do_GET(self):
        route=urlsplit(self.path).path
        if route=="/": return self.respond(200,page(),"text/html; charset=utf-8")
        if route=="/health":return self.j(200,{"status":"ok","workflows":len(CATALOG)})
        if route=="/assets/style.css":return self.respond(200,STYLE,"text/css; charset=utf-8")
        if route=="/assets/app.js":return self.respond(200,SCRIPT,"application/javascript; charset=utf-8")
        if route.startswith("/apps/") and route[6:] in CATALOG:return self.respond(200,page(route[6:]),"text/html; charset=utf-8")
        if route.startswith("/sample/") and route[8:] in CATALOG:return self.j(200,CATALOG[route[8:]]["sample"])
        return self.j(404,{"error":"Not found"})
    def do_POST(self):
        route=urlsplit(self.path).path
        if not route.startswith("/api/") or route[5:] not in CATALOG:return self.j(404,{"error":"Not found"})
        # Browser submissions may originate only from this host or an explicitly configured public origin.
        origin=self.headers.get("Origin")
        allowed={"http://"+self.headers.get("Host",""),"https://"+self.headers.get("Host","")}
        if os.getenv("APP_ORIGIN"):allowed.add(os.environ["APP_ORIGIN"])
        if origin and origin not in allowed:return self.j(403,{"error":"Cross-origin submission blocked"})
        if self.headers.get_content_type()!="application/json":return self.j(415,{"error":"Send application/json"})
        try: length=int(self.headers.get("Content-Length",""))
        except ValueError:return self.j(411,{"error":"Content-Length required"})
        if length<1 or length>MAX_BODY:return self.j(413,{"error":"Invalid payload size"})
        try:
            def no_constants(x):raise InputError("Non-finite JSON number")
            def no_dup(pairs):
                d={}
                for k,v in pairs:
                    if k in d:raise InputError("Duplicate JSON key")
                    d[k]=v
                return d
            payload=json.loads(self.rfile.read(length).decode("utf-8"),parse_constant=no_constants,object_pairs_hook=no_dup)
            answer=analyze(route[5:],payload)
            return self.j(200,answer)
        except (InputError,UnicodeDecodeError,ValueError,TypeError,OverflowError,RecursionError):
            return self.j(400,{"error":"Invalid input. Check the example schema and input limits."})
    def setup(self):
        super().setup();self.connection.settimeout(8)

class BoundedServer(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=24
    def __init__(self,*args):
        self.pool=ThreadPoolExecutor(max_workers=8)
        self.slots=__import__('threading').BoundedSemaphore(16)
        super().__init__(*args)
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request);return
        def task():
            try:self.process_request_thread(request,address)
            finally:self.slots.release()
        self.pool.submit(task)
    def server_close(self):
        super().server_close();self.pool.shutdown(wait=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--host",default="127.0.0.1");ap.add_argument("--port",type=int,default=int(os.getenv("PORT","8099")));ap.add_argument("--render",action="store_true");args=ap.parse_args()
    host="0.0.0.0" if args.render else args.host
    with BoundedServer((host,args.port),Handler) as srv:
        print(f"Evidence lab on {host}:{args.port}",flush=True)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass
if __name__=="__main__":main()
