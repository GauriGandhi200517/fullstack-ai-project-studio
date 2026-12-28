from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import csv, io, json, math, sys, re
from urllib.parse import urlsplit

ROOT=Path(__file__).parent
MAX=32768
def rows(text, n):
    if not isinstance(text,str) or not text.strip() or len(text)>16000: raise ValueError("Enter 1–100 rows (up to 16,000 characters).")
    data=list(csv.reader(io.StringIO(text.strip()),strict=True))
    if not 1 <= len(data)<=100 or any(len(r)!=n or any(len(v)>300 for v in r) for r in data): raise ValueError(f"Expected {n} fields per row; max 100 rows, 300 chars each.")
    return [[v.strip() for v in r] for r in data]
def number(value,lo,hi):
    try: n=float(value)
    except (ValueError,TypeError): raise ValueError("Invalid number.")
    if not math.isfinite(n) or not lo<=n<=hi: raise ValueError(f"Number must be between {lo} and {hi}.")
    return n
def whole(value,lo,hi):
    n=number(value,lo,hi)
    if not n.is_integer():raise ValueError("Expected whole number.")
    return int(n)
def label(value):
    if not value or len(value)>80: raise ValueError("Labels must be 1–80 characters.")
    return value
def report(metrics,header,items,note):
    return dict(metrics=metrics,columns=header,rows=items,note=note)
RULES={"Sizing":("size","small","large","fit","tight"),"Damage":("cracked","damaged","broken","scratched"),"Wrong item":("wrong item","incorrect","different item"),"Changed mind":("changed my mind","no longer","unwanted"),"Defect":("does not work","faulty","battery","defect"),"Description mismatch":("not as described","misleading","description")}
def analyze(data,setting):
    minimum=whole(setting,1,8); out=[]
    for ident,note in rows(data,2):
        ident=label(ident)
        if not note:raise ValueError("Reason text is required.")
        match={k:[w for w in words if re.search(r"(?<!\w)"+re.escape(w)+r"(?!\w)",note.lower())] for k,words in RULES.items()}
        mx=max(map(len,match.values()));best=[k for k,v in match.items() if len(v)==mx and mx>=minimum]
        category=best[0] if len(best)==1 else "Review"
        evidence="; ".join(k+": "+", ".join(v) for k,v in match.items() if v) or "No matched keyword"
        out.append([ident,note,category,evidence,"Suggested" if len(best)==1 else "Human review"])
    groups={}
    for row in out:groups[row[2]]=groups.get(row[2],0)+1
    top=max(groups,key=groups.get)
    return report([["Notes",len(out)],["Needs review",groups.get("Review",0)],["Top category",top]],["Return ID","Reason","Category","Evidence","Disposition"],out,"Keyword rules are transparent and limited; review sarcasm, context, multilingual text and ambiguous matches manually.")

class Handler(BaseHTTPRequestHandler):
    def _valid_host(self):
        return self.headers.get("Host","") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
    def send(self,code,body,ctype="application/json; charset=utf-8"):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if not self._valid_host():return self.send(403,{"error":"Invalid host"})
        mapping={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css"),"/app.js":("app.js","application/javascript"),"/health":(None,None)}
        if self.path not in mapping:return self.send(404,{"error":"Not found"})
        file,mime=mapping[self.path]
        return self.send(200,(ROOT/file).read_bytes(),mime) if file else self.send(200,{"ok":True})
    def do_POST(self):
        if not self._valid_host():return self.send(403,{"error":"Invalid host"})
        origin=self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"):return self.send(403,{"error":"Origin not allowed"})
        if self.path!="/api/analyze":return self.send(404,{"error":"Not found"})
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":return self.send(415,{"error":"JSON required"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=MAX:return self.send(413,{"error":"Request too large or empty"})
            payload=json.loads(self.rfile.read(n))
            if not isinstance(payload,dict) or not isinstance(payload.get("data"),str) or not isinstance(payload.get("setting"),str):raise ValueError("Invalid request.")
            result=analyze(payload["data"],payload["setting"])
            return self.send(200,result)
        except (ValueError,csv.Error,UnicodeDecodeError) as e:
            return self.send(400,{"error":str(e)[:180]})
if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8000
    print(f"Open http://127.0.0.1:{port}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
