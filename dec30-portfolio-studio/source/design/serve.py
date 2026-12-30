from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from html import escape
import argparse,json,os,socket
from apps import ANALYZE
from catalog import CATALOG

ROOT=Path(__file__).resolve().parent
MAX_BYTES=131072
def html_page(slug=None):
    if slug:
        a=CATALOG[slug]; name=a['name']
        body=f'''<header class="masthead"><a class="back" href="/">← Design Portfolio Lab</a><button id="theme" type="button" aria-label="Change color theme">Night theme</button></header>
<div class="hero"><div class="tag">{escape(a["tag"])}</div><h1>{escape(a["name"])}</h1><p>{escape(a["description"])}</p></div>
<section class="panel"><div class="section-head"><div><h2>Input worksheet</h2><p>Use editable synthetic examples. Each row needs all values; 60 rows maximum.</p></div><div class="tools"><button id="sample" type="button">Reset sample</button><button id="add" type="button">+ New row</button></div></div>
<div class="scroll"><table id="input" aria-label="Editable input worksheet"><thead></thead><tbody></tbody></table></div>
<div class="action"><button id="run" type="button" class="primary">Analyze worksheet</button><span id="error" role="alert"></span></div></section>
<section id="output" class="panel" aria-live="polite"><h2>Result report</h2><div id="stats" class="stats"></div><div class="scroll"><table id="report" aria-label="Analysis results"></table></div><ul id="notes"></ul><button id="export" disabled type="button">Download report JSON</button></section>'''
        style="--accent:"+a['palette'][0]+";--pop:"+a['palette'][1]+";--wash:"+a['palette'][2]
        return page(name,body,style,slug)
    links="".join(f'<a class="overview-card" href="/{slug}" style="--accent:{a["palette"][0]};--wash:{a["palette"][2]}"><span>{escape(a["tag"])}</span><strong>{escape(a["name"])}</strong><p>{escape(a["description"])}</p><b>Open worksheet →</b></a>' for slug,a in CATALOG.items())
    return page("Design Portfolio Lab",f'''<header class="masthead"><span>GAURI GANDHI / PORTFOLIO</span><button id="theme" type="button">Night theme</button></header><div class="hero"><div class="tag">CLIENT-RELEVANT WORKFLOWS</div><h1>Design Portfolio Lab</h1><p>Eight distinct deterministic tools with editable synthetic worksheets. Local Python analysis and JSON reporting. No uploads, AI inference, paid services or user accounts.</p></div><div class="overview">{links}</div>''',"--accent:#344e66;--pop:#dcba85;--wash:#eaf2f5",None)
def page(title,body,style,slug):
    # Palette values originate in the static catalog only; inline style explicitly allowed by CSP.
    return f'<!doctype html><html lang="en" data-app="{slug or ""}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="/ui.css"><script src="/ui.js" defer></script></head><body style="{style}"><main>{body}<footer>Personal portfolio project owned by Gauri Gandhi · developed with AI assistance · synthetic-data workflow, not a production service.</footer></main></body></html>'

class Handler(BaseHTTPRequestHandler):
    server_version="DesignPortfolio"
    sys_version=""
    def log_message(self,format,*args):
        # Do not log untrusted payloads or request paths.
        pass
    def send(self,status,payload,ctype="application/json"):
        if not isinstance(payload,bytes):
            payload=payload.encode("utf-8") if isinstance(payload,str) else json.dumps(payload,ensure_ascii=False,allow_nan=False).encode("utf-8")
        self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Referrer-Policy","no-referrer");self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        self.end_headers()
        self.wfile.write(payload)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/health":return self.send(200,{"ok":True,"applications":len(CATALOG)})
        if path in ("/ui.js","/ui.css"):
            return self.send(200,(ROOT/path[1:]).read_bytes(),"text/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8")
        if path=="/":return self.send(200,html_page(),"text/html; charset=utf-8")
        slug=path.strip("/")
        if path=="/"+slug and slug in CATALOG:return self.send(200,html_page(slug),"text/html; charset=utf-8")
        if path.startswith("/catalog/") and path[9:] in CATALOG:return self.send(200,CATALOG[path[9:]])
        return self.send(404,{"error":"Not found"})
    def do_POST(self):
        self.connection.settimeout(8)
        path=urlsplit(self.path).path
        slug=path[5:] if path.startswith("/api/") else None
        if slug not in ANALYZE:return self.send(404,{"error":"Not found"})
        origin=self.headers.get("Origin")
        host=self.headers.get("Host")
        if origin and origin not in (f"http://{host}",f"https://{host}"):return self.send(403,{"error":"Cross-origin requests are not allowed."})
        if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":return self.send(415,{"error":"Use application/json."})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<1:return self.send(400,{"error":"Missing JSON body."})
            if n>MAX_BYTES:return self.send(413,{"error":"Worksheet too large."})
            body=self.rfile.read(n)
            if len(body)!=n:return self.send(400,{"error":"Incomplete body."})
            def no_constant(_):raise ValueError("Non-finite JSON number.")
            data=json.loads(body,parse_constant=no_constant)
            if not isinstance(data,dict) or set(data)!={"rows"}:raise ValueError("Expected rows only.")
            result=ANALYZE[slug](data["rows"])
            return self.send(200,result)
        except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError,KeyError,json.JSONDecodeError) as exc:
            message=str(exc)[:300] if isinstance(exc,ValueError) else "Invalid worksheet values."
            return self.send(400,{"error":message})
        except (socket.timeout,TimeoutError):return self.send(408,{"error":"Request timed out."})

def make_server(host="127.0.0.1",port=0):
    return ThreadingHTTPServer((host,port),Handler)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--render",action="store_true");ap.add_argument("--port",type=int,default=None)
    args=ap.parse_args();port=args.port or int(os.environ.get("PORT","8092"))
    with make_server("0.0.0.0" if args.render else "127.0.0.1",port) as server:
        print(f"Design Portfolio Lab: port {server.server_port}",flush=True);server.serve_forever()
