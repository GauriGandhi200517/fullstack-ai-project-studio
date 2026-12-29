from __future__ import annotations
import csv, io, math, json, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
MAX_BODY = 220_000
MAX_ROWS = 1000

class InputError(ValueError):
    pass

def rows_from(payload, required):
    if not isinstance(payload,dict): raise InputError("Expected a JSON object.")
    raw=payload.get("csv")
    if not isinstance(raw,str) or not raw.strip(): raise InputError("CSV data is required.")
    if len(raw)>150000: raise InputError("CSV exceeds 150,000 characters.")
    try:
        reader=csv.DictReader(io.StringIO(raw.lstrip("\ufeff")), strict=True)
        fields=reader.fieldnames
        if not fields or len(fields)>20 or len(fields)!=len(set(fields)) or any(k not in fields for k in required): raise InputError("Expected columns: "+", ".join(required))
        out=[]
        for record in reader:
            if len(out)>=MAX_ROWS: raise InputError("Limit is 1,000 data rows.")
            if None in record or any(record[k] is None for k in fields): raise InputError("Malformed CSV row.")
            if any(len(record[k])>160 for k in fields): raise InputError("Cell exceeds 160 characters.")
            if not any(v.strip() for v in record.values()): continue
            out.append({k:v.strip() for k,v in record.items()})
    except csv.Error as exc: raise InputError("Invalid CSV format.") from exc
    if not out: raise InputError("At least one data row is required.")
    return out

def num(v,label,lo=-1e9,hi=1e9):
    if isinstance(v,bool): raise InputError(label+" must be numeric.")
    try: x=float(v)
    except (ValueError,TypeError): raise InputError(label+" must be numeric.")
    if not math.isfinite(x) or not lo<=x<=hi: raise InputError(f"{label} must be between {lo} and {hi}.")
    return x

def integer(v,label,lo,hi):
    x=num(v,label,lo,hi)
    if x!=int(x): raise InputError(label+" must be a whole number.")
    return int(x)

def required_string(value,label,maxlen=80):
    if not value or len(value)>maxlen: raise InputError(label+" must contain 1–"+str(maxlen)+" characters.")
    return value

def uniq_id(row,key,seen):
    v=required_string(row[key],key,80)
    if v in seen: raise InputError("Duplicate "+key+": "+v)
    seen.add(v)
    return v

def rounded(x): return round(x,6) if x is not None else None
def metric(label,value,detail=""):
    return {"label":label,"value":value,"detail":detail}


from collections import defaultdict
from bisect import bisect_right

def quantile(sorted_values,p):
    pos=(len(sorted_values)-1)*p
    i=int(pos); f=pos-i
    return sorted_values[i]*(1-f)+sorted_values[min(i+1,len(sorted_values)-1)]*f

def analyze(payload):
    rows=rows_from(payload,("period","feature","value"))
    nb=integer(payload.get("bins",4),"Quantile bins",2,10)
    smooth=num(payload.get("smoothing",0.5),"Pseudocount",.01,2)
    features=defaultdict(lambda:{"reference":[],"current":[]})
    for row in rows:
        p=row["period"]
        if p not in ("reference","current"):raise InputError("Period must be reference or current.")
        f=required_string(row["feature"],"Feature",60)
        features[f][p].append(num(row["value"],"Value"))
    if len(features)>20:raise InputError("At most 20 features.")
    overview=[];details=[];warnings=[];chart=[]
    for name,periods in sorted(features.items()):
        ref=sorted(periods["reference"]); cur=periods["current"]
        if len(ref)<2 or not cur:raise InputError(f"Feature {name} requires at least 2 reference and 1 current values.")
        if len(ref)<20 or len(cur)<20:warnings.append(f"{name}: small sample; drift values are descriptive only.")
        boundaries=sorted(set(quantile(ref,i/nb) for i in range(1,nb)))
        constant=len(set(ref))==1
        if constant:
            warnings.append(f"{name}: constant reference; special below/equal/above bins used, not a full distribution estimate.")
            c=ref[0]
            def index(x): return 0 if x<c else 1 if x==c else 2
            nr=[0,0,0];nc=[0,0,0]
        else:
            def index(x): return bisect_right(boundaries,x)
            nr=[0]*(len(boundaries)+1);nc=nr.copy()
        for x in ref:nr[index(x)]+=1
        for x in cur:nc[index(x)]+=1
        p=[(x+smooth)/(len(ref)+smooth*len(nr)) for x in nr]
        q=[(x+smooth)/(len(cur)+smooth*len(nc)) for x in nc]
        psi=sum((b-a)*math.log(b/a) for a,b in zip(p,q))
        js=sum(0.5*a*math.log(a/((a+b)/2))+0.5*b*math.log(b/((a+b)/2)) for a,b in zip(p,q))
        shift=sum(cur)/len(cur)-sum(ref)/len(ref)
        overview.append([name,len(ref),len(cur),len(nr),rounded(psi),rounded(js),rounded(shift)])
        chart.append({"label":name,"a":rounded(psi),"b":rounded(js)})
        for i,(a,b) in enumerate(zip(nr,nc)):
            lower="−∞" if i==0 or constant else f"{boundaries[i-1]:.6g}"
            upper="+∞" if i==len(boundaries) or constant else f"{boundaries[i]:.6g}"
            interval=([f"< {c:g}",f"= {c:g}",f"> {c:g}"][i] if constant else f"[{lower}, {upper})")
            details.append([name,interval,a,b,rounded(p[i]),rounded(q[i])])
    top=max(overview,key=lambda r:r[4])
    return {"metrics":[metric("Features",len(overview)),metric("Highest PSI",top[4],top[0]),metric("Maximum JS",max(r[5] for r in overview),"nats"),metric("Total observations",len(rows))],"warnings":warnings,
        "charts":chart,"legend":["PSI","Jensen–Shannon (nats)"],"tables":[{"title":"Features","columns":["Feature","Ref rows","Current rows","Bins","PSI","JS (nats)","Mean shift"],"rows":overview},{"title":"Bin details","columns":["Feature","Interval","Reference","Current","Smoothed ref share","Smoothed current share"],"rows":details}],"summary":f"Reference quantiles with {smooth:g} pseudocount per bin; identical empirical populations produce zero divergence when sample size matches."}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): return
    def send_bytes(self,status,data,ctype):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def send_json(self,status,payload):
        self.send_bytes(status,json.dumps(payload,ensure_ascii=False,allow_nan=False).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        files={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/config.js":("config.js","text/javascript; charset=utf-8")}
        if self.path=="/health": return self.send_json(200,{"status":"ok"})
        f=files.get(self.path)
        if not f: return self.send_json(404,{"error":"Not found"})
        self.send_bytes(200,(ROOT/f[0]).read_bytes(),f[1])
    def do_POST(self):
        if self.path!="/api/analyze": return self.send_json(404,{"error":"Not found"})
        if self.headers.get_content_type()!="application/json": return self.send_json(415,{"error":"JSON required"})
        try: length=int(self.headers.get("Content-Length","0"))
        except ValueError: return self.send_json(400,{"error":"Invalid request size"})
        if length<1 or length>MAX_BODY: return self.send_json(413,{"error":"Request size is invalid or too large"})
        self.connection.settimeout(5)
        try:
            payload=json.loads(self.rfile.read(length))
            data=analyze(payload)
            return self.send_json(200,data)
        except (UnicodeError,json.JSONDecodeError): return self.send_json(400,{"error":"Invalid JSON"})
        except InputError as e: return self.send_json(400,{"error":str(e)})
        except TimeoutError: return self.send_json(408,{"error":"Request timeout"})
        except Exception: return self.send_json(500,{"error":"Analysis failed safely"})
def main():
    host=os.environ.get("HOST","127.0.0.1")
    port=int(os.environ.get("PORT","8000"))
    ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=="__main__": main()
