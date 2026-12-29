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


from collections import Counter, defaultdict
import hashlib

def analyze(payload):
    rows=rows_from(payload,("sample_id","label","group"))
    desired=num(payload.get("test_pct",30),"Test percentage",10,60)/100
    seed=integer(payload.get("seed",17),"Seed",0,99999)
    mode=payload.get("grouped","yes")
    if mode not in ("yes","no"): raise InputError("Invalid split mode.")
    if len(rows)<4: raise InputError("At least 4 rows are required.")
    seen=set(); groups=defaultdict(list)
    for row in rows:
        sid=uniq_id(row,"sample_id",seen)
        label=required_string(row["label"],"Label",60)
        group=required_string(row["group"],"Group",80)
        groups[group if mode=="yes" else sid].append(row)
    if len(groups)<2: raise InputError("Grouped mode requires at least two groups.")
    totals=Counter(r["label"] for r in rows)
    if len(totals)>20: raise InputError("At most 20 distinct labels.")
    def tie(s):return hashlib.sha256(f"{seed}:{s}".encode()).hexdigest()
    selected=set()
    if mode=="no":
        by=defaultdict(list)
        for r in rows:by[r["label"]].append(r["sample_id"])
        for label, ids in by.items():
            count=min(len(ids)-1,max(1,round(len(ids)*desired))) if len(ids)>1 else 0
            selected.update(sorted(ids,key=tie)[:count])
        if not selected:
            selected.add(min(groups,key=tie))
    else:
        counts={g:Counter(r["label"] for r in members) for g,members in groups.items()}
        current=Counter(); size=0
        def objective(c,n):
            class_loss=sum((c[k]/v-desired)**2 for k,v in totals.items())/len(totals)
            return 2*(n/len(rows)-desired)**2+class_loss
        remaining=sorted(groups,key=tie)
        while len(remaining)>1:
            g=min(remaining,key=lambda x:(objective(current+counts[x],size+len(groups[x])),tie(x)))
            cost=objective(current+counts[g], size+len(groups[g]))
            if selected and cost>=objective(current,size)-1e-12:break
            selected.add(g); current.update(counts[g]);size+=len(groups[g]);remaining.remove(g)
    test=[r for r in rows if (r["group"] if mode=="yes" else r["sample_id"]) in selected]
    train=[r for r in rows if (r["group"] if mode=="yes" else r["sample_id"]) not in selected]
    tr,te=Counter(r["label"] for r in train),Counter(r["label"] for r in test)
    overlap=sorted(set(r["group"] for r in train)&set(r["group"] for r in test))
    shares=[]
    warnings=[]
    for label in sorted(totals):
        shares.append([label,tr[label],te[label],totals[label],round(100*te[label]/totals[label],1)])
        if tr[label]==0 or te[label]==0: warnings.append(f"Label {label} is missing from {'train' if tr[label]==0 else 'holdout'}; evaluate coverage before use.")
    if overlap: warnings.append(f"{len(overlap)} named groups overlap across splits. Grouped mode avoids that leakage.")
    actual=100*len(test)/len(rows)
    if abs(actual-100*desired)>8: warnings.append("Holdout size differs by more than 8 percentage points; group sizes or sparse labels may limit balance.")
    assignments=[[r["sample_id"],r["label"],r["group"],"holdout" if (r["group"] if mode=="yes" else r["sample_id"]) in selected else "train"] for r in rows]
    return {"metrics":[metric("Train rows",len(train),"observations"),metric("Holdout rows",len(test),f"{actual:.1f}% actual"),metric("Cross-split groups",len(overlap),"group overlap"),metric("Class coverage",sum(tr[k]>0 and te[k]>0 for k in totals),f"of {len(totals)} labels")],
        "warnings":warnings,"charts":[{"label":r[0],"a":r[1],"b":r[2]} for r in shares],"legend":["Train","Holdout"],
        "tables":[{"title":"Distribution","columns":["Class","Train","Holdout","Total","Holdout %"],"rows":shares},{"title":"Assignments","columns":["Sample ID","Class","Group","Assigned split"],"rows":assignments}],"summary":f"{mode=='yes' and 'Group-safe' or 'Individual'} holdout, target {100*desired:.0f}% with seed {seed}."}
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
