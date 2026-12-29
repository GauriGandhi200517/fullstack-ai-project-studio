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


def div(a,b): return a/b if b else None
def scores(rows,t):
    tp=tn=fp=fn=0
    for _,y,p in rows:
        if p>=t:
            if y:tp+=1
            else:fp+=1
        elif y:fn+=1
        else:tn+=1
    return tp,tn,fp,fn,div(tp,tp+fp),div(tp,tp+fn),div(tn,tn+fp),div(2*tp,2*tp+fp+fn)
def analyze(payload):
    data=rows_from(payload,("id","actual","score"))
    threshold=num(payload.get("threshold",.5),"Threshold",0,1)
    nb=integer(payload.get("bins",5),"Calibration bins",2,10)
    seen=set();rows=[]
    for row in data:
        rid=uniq_id(row,"id",seen)
        if row["actual"] not in ("0","1"):raise InputError("Actual values must be 0 or 1.")
        rows.append((rid,int(row["actual"]),num(row["score"],"Score",0,1)))
    tp,tn,fp,fn,precision,recall,specificity,f1=scores(rows,threshold)
    brier=sum((p-y)**2 for _,y,p in rows)/len(rows)
    calib=[];ece=0
    for i in range(nb):
        lo,hi=i/nb,(i+1)/nb
        members=[(y,p) for _,y,p in rows if lo<=p and (p<hi or (i==nb-1 and p==1))]
        if members:
            avg=sum(p for y,p in members)/len(members);rate=sum(y for y,p in members)/len(members)
            ece+=len(members)/len(rows)*abs(avg-rate)
        else:avg=rate=None
        calib.append([f"{lo:.2f}–{hi:.2f}",len(members),rounded(avg),rounded(rate),rounded(abs(avg-rate)) if members else None])
    sweep=[]
    for t in sorted(set(i/10 for i in range(11))|{threshold}):
        a,b,c,d,pr,re,sp,f=scores(rows,t)
        sweep.append([rounded(t),a,c,b,d,rounded(pr),rounded(re),rounded(f)])
    warnings=[]
    if any(x is None for x in (precision,recall,specificity,f1)):warnings.append("Some rates are undefined because the denominator is zero.")
    if len(rows)<30:warnings.append("Small sample: calibration frequencies and rates are descriptive, not reliable population estimates.")
    summary=f"Scores ≥ {threshold:.2f} are predicted positive. Undefined ratios remain null."
    return {"metrics":[metric("True positive",tp),metric("False positive",fp),metric("True negative",tn),metric("False negative",fn),metric("Accuracy",rounded((tp+tn)/len(rows))),metric("F1",rounded(f1)),metric("Brier score",rounded(brier),"lower is better"),metric("Calibration ECE",rounded(ece),"weighted absolute gap")],"warnings":warnings,
      "charts":[{"label":r[0],"a":r[2] or 0,"b":r[3] or 0} for r in calib if r[1]],"legend":["Mean score","Positive fraction"],"chart_max":1,
      "tables":[{"title":"Threshold sweep","columns":["Threshold","TP","FP","TN","FN","Precision","Recall","F1"],"rows":sweep},{"title":"Calibration","columns":["Score interval","Count","Mean score","Positive fraction","Gap"],"rows":calib},{"title":"Decisions","columns":["ID","Actual","Score","Prediction","Outcome"],"rows":[[rid,y,p,int(p>=threshold),"correct" if int(p>=threshold)==y else "incorrect"] for rid,y,p in rows]},{"title":"At selected threshold","columns":["Precision","Recall","Specificity","Balanced accuracy"],"rows":[[rounded(precision),rounded(recall),rounded(specificity),rounded((recall+specificity)/2) if recall is not None and specificity is not None else None]]}],"summary":summary}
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
