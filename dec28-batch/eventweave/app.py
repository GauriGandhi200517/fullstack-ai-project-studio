"""Local-only planning API. No remote model, paid providers, or external requests."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import date, timedelta, datetime
from decimal import Decimal, InvalidOperation
import argparse, json

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / 'spec.json').read_text(encoding='utf-8'))
MAX_BYTES = 32768
def metric(label, value): return {"label":label,"value":value}
def bounded_int(value, low, high):
    try:
        if not isinstance(value,str) or not value.isdigit() or len(value)>6: raise ValueError()
        number = int(value)
        if not low <= number <= high: raise ValueError()
        return number
    except (TypeError,ValueError): raise ValueError(f"Enter whole number {low}–{high}.")
def money(value):
    try:
        amount=Decimal(value)
        if not amount.is_finite() or amount < 0 or amount > 1000000 or amount.as_tuple().exponent < -2: raise InvalidOperation()
        return amount.quantize(Decimal('.01'))
    except (InvalidOperation,ValueError,TypeError): raise ValueError("Use a non-negative USD amount with up to two decimals (maximum 1,000,000).")
def day(value):
    try:
        if len(value)!=10: raise ValueError()
        return date.fromisoformat(value)
    except (TypeError, ValueError): raise ValueError("Use a date YYYY-MM-DD.")
def time(value):
    try:
        if len(value)!=5 or value[2]!=':': raise ValueError()
        return int(value[:2])*60+int(value[3:]) if 0<=int(value[:2])<24 and 0<=int(value[3:])<60 else (_ for _ in ()).throw(ValueError())
    except (ValueError,TypeError): raise ValueError("Use time HH:MM.")
def cash(v): return "$"+format(v,",.2f")
def require(value, label):
    if not value: raise ValueError(f"Enter {label}.")
    return value
def option(value, allowed):
    value=value.lower()
    if value not in allowed: raise ValueError("Choose one of: "+", ".join(allowed))
    return value
def normalized(payload):
    if not isinstance(payload,dict) or set(payload)-{"rows","as_of","budget","tables","capacity"}: raise ValueError("Invalid input.")
    raw=payload.get("rows")
    if not isinstance(raw,list) or not 1<=len(raw)<=100: raise ValueError("Enter 1–100 rows.")
    keys=[f[0] for f in SPEC["fields"]]
    rows=[]
    for row in raw:
        if not isinstance(row,dict) or set(row)!=set(keys): raise ValueError("All row fields must match the planner.")
        if any(not isinstance(v,str) or len(v)>120 or any(ord(c)<32 for c in v) for v in row.values()): raise ValueError("Use short single-line text (120 characters).")
        rows.append({k:v.strip() for k,v in row.items()})
    return rows
def response(metrics,rows,secondary,notes):
    return {"metrics":metrics,"rows":rows,"secondary":secondary,"notes":notes}

def analyze(payload):
    rows=normalized(payload)
    tables=bounded_int(payload.get("tables",""),1,30); capacity=bounded_int(payload.get("capacity",""),1,20)
    sessions=[]; parties=[]
    for x in rows:
        kind=option(x["kind"],["session","party"]); name=require(x["name"],"name")
        if kind=="session":
            space=require(x["space"],"venue"); start=time(x["start"]); duration=bounded_int(x["amount"],1,720)
            if start+duration>1440: raise ValueError("Sessions must end within the same day.")
            sessions.append({"session":name,"venue":space,"start":start,"end":start+duration})
        else:
            if x["space"] or x["start"]: raise ValueError("Leave venue and start empty for guest parties.")
            parties.append((name,bounded_int(x["amount"],1,100)))
    sessions.sort(key=lambda x:(x["start"],x["venue"]))
    conflict=0; clashing=set()
    for i,a in enumerate(sessions):
        for j,b in enumerate(sessions[i+1:],i+1):
            if a["venue"].casefold()==b["venue"].casefold() and max(a["start"],b["start"])<min(a["end"],b["end"]):
                conflict+=1; clashing.update([i,j])
    for i,s in enumerate(sessions):
        s["status"]="Clash" if i in clashing else "Clear"
        for k in ["start","end"]: s[k]=f"{s[k]//60:02d}:{s[k]%60:02d}"
    remaining=[capacity]*tables; assigned=[]
    for name,size in parties:
        target=next((i for i,r in enumerate(remaining) if r>=size),None)
        if target is not None: remaining[target]-=size
        assigned.append({"party":name,"size":size,"table":f"T{target+1}" if target is not None else "–","status":"Placed" if target is not None else "Unplaced"})
    return response([metric("Schedule clash pairs",conflict),metric("Placed parties",sum(x["status"]=="Placed" for x in assigned)),metric("Seats left",sum(remaining))],sessions,assigned,"First-fit keeps each party together without optimization; unplaced parties need review. Same-day schedule only, no outreach.")


class Handler(BaseHTTPRequestHandler):
    server_version="LocalPlanner"
    def setup(self):
        self.request.settimeout(8)
        super().setup()
    def allowed(self):
        port=self.server.server_port
        hosts={f"127.0.0.1:{port}",f"localhost:{port}"}
        if self.headers.get("Host") not in hosts: return False
        origin=self.headers.get("Origin")
        return origin is None or origin in {"http://"+h for h in hosts}
    def send_body(self,status,data,kind):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def api(self,status,data):self.send_body(status,json.dumps(data,ensure_ascii=True).encode("utf-8"),"application/json; charset=utf-8")
    def do_GET(self):
        if not self.allowed(): return self.api(403,{"error":"Local access only"})
        paths={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/app.js":("app.js","application/javascript; charset=utf-8"),"/spec.json":("spec.json","application/json; charset=utf-8")}
        if self.path=="/health": return self.api(200,{"status":"ok","app":SPEC["slug"]})
        if self.path not in paths: return self.api(404,{"error":"Not found"})
        f,kind=paths[self.path]; self.send_body(200,(ROOT/f).read_bytes(),kind)
    def do_POST(self):
        if not self.allowed(): return self.api(403,{"error":"Local access only"})
        if self.path!="/api/analyze": return self.api(404,{"error":"Not found"})
        if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":return self.api(415,{"error":"JSON only"})
        if self.headers.get("Transfer-Encoding") is not None:return self.api(400,{"error":"Transfer-Encoding not supported"})
        try:
            length=int(self.headers.get("Content-Length","0"))
        except ValueError:return self.api(400,{"error":"Invalid length"})
        if not 0<length<=MAX_BYTES: return self.api(413,{"error":"Payload exceeds 32 KB or is empty"})
        try:
            content=json.loads(self.rfile.read(length).decode("utf-8")); result=analyze(content)
        except (ValueError,TypeError,OverflowError,RecursionError,UnicodeError,TimeoutError):return self.api(400,{"error":"Invalid input. Review dates, status, amounts and row values."})
        self.api(200,result)
    def log_message(self,*args): pass
def serve(port=8000):
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as s:
        print(f"{SPEC['slug']} running at http://127.0.0.1:{s.server_port}",flush=True); s.serve_forever()
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--port",type=int,default=8000); args=parser.parse_args()
    serve(args.port)
