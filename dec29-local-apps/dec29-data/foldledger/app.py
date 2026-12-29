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


from datetime import date
from collections import Counter
def analyze(payload):
    data=rows_from(payload,("date","value"))
    mode=payload.get("mode","expanding")
    if mode not in ("expanding","rolling"):raise InputError("Invalid window mode.")
    initial=integer(payload.get("train",6),"Training rows",3,500)
    horizon=integer(payload.get("horizon",3),"Horizon",1,100)
    gap=integer(payload.get("gap",1),"Gap",0,100)
    step=integer(payload.get("step",3),"Step",1,100)
    seen=set();series=[]
    for item in data:
        d=uniq_id(item,"date",seen)
        try:
            dt=date.fromisoformat(d)
            if dt.isoformat()!=d:raise ValueError
        except ValueError:raise InputError("Dates must use YYYY-MM-DD.")
        series.append((dt,num(item["value"],"Value")))
    series.sort()
    if initial+gap+horizon>len(series):raise InputError("Not enough rows for initial train + gap + test horizon.")
    folds=[];preds=[];coverage=Counter();last_errors=[];mean_errors=[];chart=[]
    train_end=initial
    while train_end+gap+horizon<=len(series):
        if len(folds)>=100:raise InputError("Too many folds; increase step or reduce input.")
        train_start=0 if mode=="expanding" else train_end-initial
        test_start=train_end+gap; test_end=test_start+horizon
        tr=series[train_start:train_end];te=series[test_start:test_end]
        last=tr[-1][1]; mean=sum(x for _,x in tr)/len(tr)
        errs=[abs(x-last) for _,x in te]; mers=[abs(x-mean) for _,x in te]
        last_errors.extend(errs); mean_errors.extend(mers); k=len(folds)+1
        for (dt,val),l,m in zip(te,errs,mers):
            coverage[dt]+=1;preds.append([k,dt.isoformat(),rounded(val),rounded(last),rounded(mean),rounded(l),rounded(m)])
        folds.append([k,tr[0][0].isoformat(),tr[-1][0].isoformat(),len(tr),gap,te[0][0].isoformat(),te[-1][0].isoformat(),len(te),rounded(sum(errs)/len(errs)),rounded(sum(mers)/len(mers))])
        chart.append({"label":f"Fold {k}","a":rounded(sum(errs)/horizon),"b":rounded(sum(mers)/horizon)})
        train_end+=step
    overlaps=sum(v>1 for v in coverage.values());warnings=[]
    if overlaps:warnings.append(f"{overlaps} distinct test dates occur in multiple folds; aggregate MAE is weighted by test prediction, not unique dates.")
    if any((b[0]-a[0]).days!=1 for a,b in zip(series,series[1:])):warnings.append("Irregular calendar spacing detected; row counts are not day counts.")
    return {"metrics":[metric("Folds",len(folds)),metric("Test predictions",len(preds),f"{len(coverage)} unique dates"),metric("Last-value MAE",rounded(sum(last_errors)/len(last_errors))),metric("Mean baseline MAE",rounded(sum(mean_errors)/len(mean_errors)))],"warnings":warnings,
      "charts":chart,"legend":["Last-value MAE","Training mean MAE"],"tables":[{"title":"Fold overview","columns":["Fold","Train start","Train end","Train rows","Gap rows","Test start","Test end","Test rows","Last MAE","Mean MAE"],"rows":folds},{"title":"Test predictions","columns":["Fold","Date","Actual","Last baseline","Mean baseline","Last abs err","Mean abs err"],"rows":preds}],"summary":f"{mode.title()} windows; {gap} excluded rows between training and each evaluation. Future values are never used in training."}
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
