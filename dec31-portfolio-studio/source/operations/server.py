"""Local demo server. Start: python server.py --port 8087"""
import argparse, html, json, os, re
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from catalog import CATALOG
from engine import analyze, InputError

ROOT=Path(__file__).resolve().parent
MAX_BODY=65536
CSP="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
e=html.escape

def render(slug,prefix=""):
    if slug not in CATALOG: raise KeyError(slug)
    if not re.fullmatch(r"(?:/[a-zA-Z0-9_-]+)*",prefix): raise ValueError("Invalid base path")
    d=CATALOG[slug]
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(d["name"])} — Operations Lab</title><link rel="stylesheet" href="{e(prefix)}/static/app.css">
<script defer src="{e(prefix)}/static/app.js"></script></head>
<body class="{e(slug)}" data-slug="{e(slug)}" data-base="{e(prefix)}">
<header><div class="brand"><span class="mark">◈</span> Operations Lab <span class="brand-sub">/ {e(d["category"])}</span></div><div class="header-actions"><a href="{e(prefix)}/">All labs</a><button id="theme" type="button" aria-pressed="false">◐ Theme</button></div></header>
<main><section class="hero"><div class="eyebrow">SYNTHETIC DATA • PERSONAL PORTFOLIO</div><h1>{e(d["name"])}</h1><p class="tagline">{e(d["tagline"])}</p><p class="description">{e(d["description"])}</p></section>
<div class="workspace"><section class="panel input-panel"><div class="panel-head"><div><p class="micro">01 / INPUT</p><h2>Scenario workbench</h2></div><button type="button" id="reset" class="secondary">Reset sample</button></div>
<p class="hint">{e(d["hint"])}</p><div class="segmented"><button id="form-mode" type="button" aria-pressed="true">Edit fields</button><button id="json-mode" type="button" aria-pressed="false">JSON</button></div>
<form id="scenario" autocomplete="off"><div id="fields"></div><div id="json-wrap" hidden><label for="raw">Scenario JSON</label><textarea id="raw" rows="18" spellcheck="false"></textarea></div><div class="actions"><button id="analyze" type="submit" disabled>Analyze scenario →</button><span id="status" aria-live="polite">Loading sample…</span></div></form>
<p id="error" role="alert" hidden></p></section>
<section class="panel output-panel"><div class="panel-head"><div><p class="micro">02 / EVIDENCE</p><h2>Results</h2></div><button id="export" type="button" class="secondary" disabled>Download JSON</button></div>
<p id="intro-result" class="hint">Run the scenario to inspect its evidence. The sample is ready to edit.</p><div id="metrics" class="metrics" aria-live="polite"></div><div id="chart" class="chart"></div><div id="table-wrap" class="table-wrap" hidden><table><thead id="cols"></thead><tbody id="rows"></tbody></table></div>
<ul id="notes" class="notes"></ul></section></div>
<footer>Gauri Gandhi · AI-assisted personal portfolio prototype · Synthetic scenarios only · Not a production service.</footer></main></body></html>'''

def index(prefix=""):
    links="".join(f'<a class="hub-card {e(slug)}" href="{e(prefix)}/apps/{e(slug)}"><span class="micro">{e(d["category"])}</span><h2>{e(d["name"])}</h2><p>{e(d["tagline"])}</p><span>Open lab →</span></a>' for slug,d in CATALOG.items())
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Operations Lab</title><link rel="stylesheet" href="{e(prefix)}/static/app.css"></head><body><header><div class="brand"><span class="mark">◈</span> Operations Lab</div></header><main><section class="hero"><div class="eyebrow">Eight independent analytical workflows</div><h1>Operational evidence, in focus.</h1><p>Pick a synthetic scenario workbench. No accounts, data uploads or external APIs.</p></section><section class="hub-grid">{links}</section><footer>Gauri Gandhi · AI-assisted personal portfolio prototypes</footer></main></body></html>'

render_page=render

def pairs(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("Duplicate JSON key")
        out[k]=v
    return out

def bad_constant(x): raise ValueError("Non-finite JSON constant")

class Handler(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.0"
    def setup(self):
        super().setup(); self.connection.settimeout(8)
    def log_message(self,fmt,*args):
        return
    def send(self,status,payload,content="application/json; charset=utf-8"):
        raw=json.dumps(payload,ensure_ascii=False,allow_nan=False).encode("utf-8") if not isinstance(payload,(bytes,str)) else payload.encode() if isinstance(payload,str) else payload
        self.send_response(status)
        self.send_header("Content-Type",content)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",CSP)
        self.end_headers()
        try: self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        p=urlsplit(self.path).path
        if p=="/": return self.send(200,index(),"text/html; charset=utf-8")
        if p=="/health": return self.send(200,{"ok":True,"workflows":len(CATALOG)})
        if p in ("/static/app.css","/static/app.js"):
            return self.send(200,(ROOT/p.lstrip("/")).read_bytes(),"text/css; charset=utf-8" if p.endswith(".css") else "application/javascript; charset=utf-8")
        for pre in ("/apps/","/sample/"):
            if p.startswith(pre) and p[len(pre):] in CATALOG:
                slug=p[len(pre):]
                return self.send(200,render(slug),"text/html; charset=utf-8") if pre=="/apps/" else self.send(200,CATALOG[slug]["sample"])
        self.send(404,{"error":"Not found"})
    def do_POST(self):
        p=urlsplit(self.path).path
        if not p.startswith("/api/") or p[5:] not in CATALOG: return self.send(404,{"error":"Not found"})
        origin=self.headers.get("Origin")
        valid_origins={f"http://localhost:{self.server.server_port}",f"http://127.0.0.1:{self.server.server_port}"}
        if origin and origin not in valid_origins: return self.send(403,{"error":"Origin not allowed"})
        if self.headers.get("Transfer-Encoding"): return self.send(400,{"error":"Chunked requests not supported"})
        if self.headers.get_content_type()!="application/json": return self.send(415,{"error":"Expected application/json"})
        try:
            length=int(self.headers.get("Content-Length",""))
            if length<1 or length>MAX_BODY: return self.send(413,{"error":"Invalid or oversized request body"})
            body=self.rfile.read(length)
            if len(body)!=length: return self.send(400,{"error":"Incomplete body"})
            payload=json.loads(body.decode("utf-8"),object_pairs_hook=pairs,parse_constant=bad_constant)
            result=analyze(p[5:],payload)
            self.send(200,result)
        except InputError as ex: self.send(400,{"error":str(ex)})
        except (UnicodeError,ValueError,RecursionError,OverflowError,TypeError): self.send(400,{"error":"Malformed or unsupported input"})
        except TimeoutError: self.send(408,{"error":"Request timed out"})
def make_server(port=8087):
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8087)
    args=parser.parse_args()
    server=make_server(args.port)
    print(f"Operations Lab: http://127.0.0.1:{server.server_port}",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
