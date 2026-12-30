"""Single-service deployment adapter. All routes registered at startup from reviewed source files."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from importlib.util import spec_from_file_location,module_from_spec
from threading import BoundedSemaphore
import argparse, html, json, math, os, re, socket, sys
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"source"
MAX_BODY=262144
MAX_RESPONSE=2_000_000
ASSETS={}; CHECKS={}; WORKFLOWS=[]
CSP="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
def dump(obj):return json.dumps(obj,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
def load(path,name,aliases=None):
    # Only explicit startup paths, not URL-derived imports; aliases restored before serving.
    previous={key:sys.modules.get(key) for key in (aliases or {})}
    sys.modules.update(aliases or {})
    try:
        spec=spec_from_file_location("dec30_"+name,path)
        module=module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for key,value in previous.items():
            if value is None:sys.modules.pop(key,None)
            else:sys.modules[key]=value
def register(path,content,ctype,inline_style=False):
    if path in ASSETS or path in CHECKS:raise RuntimeError("Duplicate route")
    if isinstance(content,str):content=content.encode()
    ASSETS[path]=(content,ctype,inline_style)
def js(path,file,pairs):
    s=file.read_text()
    for old,new in pairs:
        if old not in s:raise RuntimeError("Expected JavaScript route literal missing: "+old)
        s=s.replace(old,new)
    register(path,s,"text/javascript; charset=utf-8")
def html_page(path,content,prefix,inline_style=False):
    if isinstance(content,bytes):content=content.decode()
    # Fixed static source markup only. Prefix site-root-relative href/src; never modify externally provided data.
    content=re.sub(r'\b(href|src)=(["\'])/(?!/)',lambda m:m[1]+"="+m[2]+prefix+"/",content)
    register(path,content,"text/html; charset=utf-8",inline_style)
def css(path,file):register(path,file.read_bytes(),"text/css; charset=utf-8")
def static_json(path,obj):register(path,dump(obj),"application/json; charset=utf-8")
def work(group,slug,title,desc,page,api,fixture,fn,fixture_route,max_body):
    if api in ASSETS or api in CHECKS:raise RuntimeError("Duplicate API route")
    CHECKS[api]=(fn,max_body)
    WORKFLOWS.append({"group":group,"slug":slug,"name":title,"description":desc,"route":page,"api":api,"fixture":fixture,"fixture_route":fixture_route})
PUBLIC_ROUTES=json.loads((ROOT/"routes.json").read_text())
PUBLIC_SLUGS={group:{r["slug"] for r in PUBLIC_ROUTES if r["group"]==group} for group in {r["group"] for r in PUBLIC_ROUTES}}
assert len(PUBLIC_ROUTES)==24
def selected(group,catalog):
    return {k:v for k,v in catalog.items() if k in PUBLIC_SLUGS[group]}
def build():
    base=SOURCE/"ml";catmod=load(base/"catalog.py","ml_catalog");eng=load(base/"engine.py","ml_engine")
    catmod.CATALOG=selected("ml",catmod.CATALOG)
    server=load(base/"serve.py","ml_page",{"catalog":catmod,"engine":eng})
    html_page("/ml/",server.page(),"/ml");css("/ml/assets/style.css",base/"static.css")
    js("/ml/assets/app.js",base/"app.js",[('"/api/"','"/ml/api/"'),('"/sample/"','"/ml/sample/"')])
    for slug,v in catmod.CATALOG.items():
        page="/ml/apps/"+slug;api="/ml/api/"+slug;sample="/ml/sample/"+slug
        html_page(page,server.page(slug),"/ml");static_json(sample,v["sample"])
        work("ml",slug,v["name"],v["description"],page,api,v["sample"],lambda p,s=slug,f=eng.analyze:f(s,p),sample,150000)
    base=SOURCE/"design";catmod=load(base/"catalog.py","design_catalog");eng=load(base/"apps.py","design_engine")
    catmod.CATALOG=selected("design",catmod.CATALOG)
    server=load(base/"serve.py","design_page",{"catalog":catmod,"apps":eng})
    html_page("/design/",server.html_page(),"/design",True);css("/design/ui.css",base/"ui.css")
    js("/design/ui.js",base/"ui.js",[('"/api/"','"/design/api/"'),('"/catalog/"','"/design/catalog/"')])
    def design_call(p,f):
        if type(p)is not dict or set(p)!={"rows"}:raise ValueError("Expected rows only")
        return f(p["rows"])
    for slug,v in catmod.CATALOG.items():
        page="/design/"+slug;api="/design/api/"+slug;sample="/design/catalog/"+slug
        html_page(page,server.html_page(slug),"/design",True);static_json(sample,v)
        work("design",slug,v["name"],v["description"],page,api,{"rows":v["sample"]},lambda p,f=eng.ANALYZE[slug]:design_call(p,f),sample,131072)
    base=SOURCE/"research";cat=load(base/"catalog.py","research_catalog").CATALOG;eng=load(base/"model.py","research_engine")
    cat=selected("research",cat)
    source_html=(base/"static/index.html").read_text()
    html_page("/research/",source_html,"/research");css("/research/styles.css",base/"static/styles.css")
    js("/research/app.js",base/"static/app.js",[('location.pathname.split("/").filter(Boolean)[1]','location.pathname.split("/").filter(Boolean)[2]'),('"/apps/"','"/research/apps/"'),('"/api/analyze/"','"/research/api/analyze/"'),('"/api/catalog"','"/research/api/catalog"')])
    static_json("/research/api/catalog",cat)
    for slug,v in cat.items():
        page="/research/apps/"+slug+"/";api="/research/api/analyze/"+slug
        html_page(page,source_html,"/research")
        work("research",slug,v["name"],v["description"],page,api,v["example"],eng.CALCULATORS[slug],"/research/api/catalog",65536)
    base=SOURCE/"operations";cat=load(base/"metadata.py","operations_catalog").APPS;eng=load(base/"engine.py","operations_engine")
    cat=selected("operations",cat)
    html_page("/operations/",(base/"static/index.html").read_text(),"/operations");css("/operations/styles.css",base/"static/styles.css")
    js("/operations/app.js",base/"static/app.js",[("'/api/catalog'","'/operations/api/catalog'"),("'/app/'","'/operations/app/'"),("'/api/analyze/'","'/operations/api/analyze/'"),("'/api/meta/'","'/operations/api/meta/'")])
    static_json("/operations/api/catalog",{"apps":[dict(slug=k,name=v['name'],category=v['category'],mark=v['mark'],description=v['description'],accent=v['accent']) for k,v in cat.items()]})
    for slug,v in cat.items():
        page="/operations/app/"+slug;api="/operations/api/analyze/"+slug;sample="/operations/api/meta/"+slug
        html_page(page,(base/"static/tool.html").read_text(),"/operations");static_json(sample,v)
        work("operations",slug,v["name"],v["description"],page,api,v["sample"],eng.ENGINES[slug],sample,65536)
    for group in ("business","dev"):
        inv=json.loads((SOURCE/group/"inventory.json").read_text())
        for item in inv:
            slug=item["slug"];base=SOURCE/group/slug;prefix="/"+group+"/"+slug
            html_page(prefix+"/",(base/"index.html").read_text(),prefix)
            css(prefix+"/style.css",base/"style.css")
            if group=="business":
                logic=load(base/"logic.py","business_"+slug.replace("-","_"))
                v=logic.CONFIG;fixture={s["name"]:s["rows"] for s in v["sections"]};name=v["title"];desc=v["description"]
                sample=prefix+"/config.json";api=prefix+"/api/analyze"
                static_json(sample,v);js(prefix+"/app.js",base/"app.js",[("'/api/analyze'","'"+api+"'"),("'/config.json'","'"+sample+"'")])
                fn=logic.run;limit=262144
            else:
                name=item["name"];desc=item["description"]
                fixture=json.loads((base/"sample.json").read_text());sample=prefix+"/sample.json";api=prefix+"/api/check"
                static_json(sample,fixture);js(prefix+"/app.js",base/"app.js",[('"/api/check"','"'+api+'"'),('"/sample.json"','"'+sample+'"')])
                fn=load(base/"analysis.py","dev_"+slug).check;limit=65536
            work(group,slug,name,desc,prefix+"/",api,fixture,fn,sample,limit)
    static_json("/health",{"ok":True,"workflows":len(WORKFLOWS)})
    # All cards use known route strings and escaped source metadata; no user-controlled rendering.
    cards=[]
    for group in ("business","dev","ml","design","research","operations"):
        names=[v for v in WORKFLOWS if v["group"]==group]
        cards.append("<section><h2>"+html.escape(group.title())+" · "+str(len(names))+"</h2><div class='grid'>"+ "".join("<article><h3><a href='"+html.escape(v["route"],quote=True)+"'>"+html.escape(v["name"])+"</a></h3><p>"+html.escape(v["description"])+"</p></article>" for v in names)+"</div></section>")
    register("/", "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Gauri Gandhi · Dec30 Portfolio Studio</title><link href='/hub.css' rel='stylesheet'></head><body><main><header><span>PORTFOLIO STUDIO / DEC30</span><h1>Evidence-driven application lab</h1><p>"+str(len(WORKFLOWS))+" distinct analytical prototypes. Choose a workflow and use synthetic or public test data only. No customer data, model calls or paid services.</p></header>"+ "".join(cards)+"<footer>Personal projects owned by Gauri Gandhi · developed with AI assistance · prototype demos, not production services.</footer></main></body></html>","text/html; charset=utf-8")
    register("/hub.css","body{font:16px/1.5 system-ui;background:#101825;color:#e9f0f7;margin:0}main{max-width:1150px;margin:auto;padding:24px}header{border-bottom:1px solid #34455a;padding:16px 0 25px}header span{color:#98cbc7;letter-spacing:.14em;font-size:12px}h1{font-size:clamp(27px,5vw,46px);line-height:1.12}h2{margin-top:30px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(245px,1fr));gap:14px}article{padding:17px;border:1px solid #33465c;background:#192536;border-radius:12px}h3{margin:0}a{color:#a4e9d6;text-decoration:none}a:hover,a:focus-visible{text-decoration:underline}p,footer{color:#c0cddd}footer{border-top:1px solid #34455a;margin-top:30px;padding-top:20px}","text/css; charset=utf-8")
def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("Duplicate key")
        d[k]=v
    return d
def constant(value):raise ValueError("Non-finite JSON")
def validate_tree(data):
    # Explicit depth, finite numbers, string and total node limits; domain engines impose tighter limits.
    todo=[(data,0)];count=0
    while todo:
        value,depth=todo.pop();count+=1
        if count>40000 or depth>24:raise ValueError("Payload complexity limit")
        if type(value)is dict:
            if any(len(k)>1000 for k in value):raise ValueError("Object key too long")
            todo.extend((v,depth+1) for v in value.values())
        elif type(value)is list:todo.extend((v,depth+1) for v in value)
        elif type(value)is float and not math.isfinite(value):raise ValueError("Non-finite JSON")
        elif type(value)is str and len(value)>10000:raise ValueError("String too long")
        elif type(value)is int and value.bit_length()>128:raise ValueError("Integer too large")
    if type(data)is not dict:raise ValueError("Object required")
def normalize_origin(value):
    try:
        u=urlsplit(value)
        if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.path or u.query or u.fragment:raise ValueError
        if not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]{1,5})?",u.netloc):raise ValueError
        return u.scheme+"://"+u.netloc.lower()
    except (ValueError,TypeError):raise ValueError("Invalid origin")
class Handler(BaseHTTPRequestHandler):
    server_version="PortfolioStudio";sys_version="";protocol_version="HTTP/1.0"
    def setup(self):
        super().setup();self.connection.settimeout(8)
    def log_message(self,*args):pass
    def reply(self,status,data,ctype="application/json; charset=utf-8",inline_style=False):
        if not isinstance(data,bytes):data=dump(data)
        self.close_connection=True
        self.send_response(status)
        self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)))
        self.send_header("Content-Security-Policy",CSP.replace("style-src 'self'","style-src 'self' 'unsafe-inline'") if inline_style else CSP)
        for k,v in {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY","Permissions-Policy":"camera=(), microphone=(), geolocation=()","Connection":"close"}.items():self.send_header(k,v)
        self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
    def valid_host(self):
        # Exact Host allowlist. Do not trust forwarded headers or arbitrary request host for origin policy.
        vals=self.headers.get_all("Host",[])
        return len(vals)==1 and vals[0].lower() in self.server.hosts
    def valid_route(self):
        return self.path.startswith("/") and not any(c in self.path for c in ("?","#","%","\\","//")) and all(32<ord(c)<127 for c in self.path)
    def do_GET(self):
        # Exact, data-free health route also supports hosting probes with an internal Host.
        if self.path=="/health":return self.reply(200,{"ok":True,"workflows":len(WORKFLOWS)})
        if not self.valid_host():return self.reply(403,{"error":"Host not permitted"})
        if not self.valid_route() or self.path not in ASSETS:return self.reply(404,{"error":"Not found"})
        content,ctype,inline=ASSETS[self.path];return self.reply(200,content,ctype,inline)
    def do_POST(self):
        if not self.valid_host():return self.reply(403,{"error":"Host not permitted"})
        if not self.valid_route() or self.path not in CHECKS:return self.reply(404,{"error":"Not found"})
        origin=self.headers.get_all("Origin",[])
        if origin and (len(origin)!=1 or origin[0].lower() not in self.server.origins):return self.reply(403,{"error":"Cross-origin request blocked"})
        if self.headers.get_all("Transfer-Encoding",[]):return self.reply(400,{"error":"Transfer-Encoding not supported"})
        types=self.headers.get_all("Content-Type",[])
        if len(types)!=1 or types[0].split(";")[0].strip().lower()!="application/json":return self.reply(415,{"error":"JSON required"})
        lengths=self.headers.get_all("Content-Length",[])
        if len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,7}",lengths[0]):return self.reply(411,{"error":"Single valid Content-Length required"})
        fn,limit=CHECKS[self.path];length=int(lengths[0])
        if not 0<length<=min(limit,MAX_BODY):return self.reply(413,{"error":"Payload outside size limit"})
        try:
            raw=self.rfile.read(length)
            if len(raw)!=length:raise ValueError("Incomplete body")
            p=json.loads(raw.decode("utf-8"),parse_constant=constant,object_pairs_hook=pairs);validate_tree(p)
            payload=dump(fn(p))
            if len(payload)>MAX_RESPONSE:return self.reply(413,{"error":"Computed report too large"})
            return self.reply(200,payload)
        except (socket.timeout,TimeoutError):return self.reply(408,{"error":"Request timed out"})
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,ArithmeticError):return self.reply(400,{"error":"Invalid input; review the synthetic sample and bounds"})
        except (BrokenPipeError,ConnectionResetError):return
        except Exception:return self.reply(500,{"error":"Analysis failed safely"})
    def unsupported(self):return self.reply(405,{"error":"Method not permitted"})
    do_PUT=do_DELETE=do_PATCH=do_OPTIONS=unsupported
class Server(ThreadingHTTPServer):
    daemon_threads=True;request_queue_size=16
    def __init__(self,address,origins=None):
        self.pool=ThreadPoolExecutor(max_workers=6);self.slots=BoundedSemaphore(12)
        super().__init__(address,Handler)
        port=self.server_port
        self.origins=set(origins or {f"http://127.0.0.1:{port}",f"http://localhost:{port}"})
        self.hosts={urlsplit(x).netloc for x in self.origins}
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):self.shutdown_request(request);return
        def task():
            try:self.process_request_thread(request,address)
            finally:self.slots.release()
        self.pool.submit(task)
    def server_close(self):
        super().server_close();self.pool.shutdown(wait=True)
build()
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--render",action="store_true");parser.add_argument("--port",type=int);args=parser.parse_args()
    port=args.port if args.port is not None else int(os.getenv("PORT","8090"))
    if args.render:
        origin=os.getenv("APP_ORIGIN") or os.getenv("RENDER_EXTERNAL_URL")
        if not origin:raise SystemExit("Render launch requires APP_ORIGIN or RENDER_EXTERNAL_URL")
        origin=normalize_origin(origin)
        if not origin.startswith("https://"):raise SystemExit("Render origin must be HTTPS")
        host="0.0.0.0";origins={origin}
    else:host="127.0.0.1";origins=None
    with Server((host,port),origins) as server:
        print(f"Portfolio studio at {host}:{server.server_port}; {len(WORKFLOWS)} workflows",flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=="__main__":main()
