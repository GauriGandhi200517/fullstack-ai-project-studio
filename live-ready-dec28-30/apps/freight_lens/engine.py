import csv, io, json, math, re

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
def analyze(data,setting):
    threshold=number(setting,1,100); out=[]
    for ident,status,delay,temp in rows(data,4):
        ident=label(ident); status=label(status)
        if status not in ("Delayed","In transit","At risk","Delivered"):raise ValueError("Unknown shipment status.")
        d=number(delay,0,1000); t=number(temp,0,50)
        score=0 if status=="Delivered" else min(100,round(d*2+t*6+{"Delayed":15,"At risk":10,"In transit":0}[status]))
        band="Critical" if score>=threshold else ("Monitor" if score>=20 else "Low")
        action=("Confirm location & review temperature exception" if t>3 else "Confirm updated ETA") if band=="Critical" else ("Monitor milestones" if band=="Monitor" else "No immediate exception")
        out.append([ident,status,score,band,action])
    out.sort(key=lambda r:r[2],reverse=True)
    return report([["Shipments",len(out)],["Critical",sum(r[3]=="Critical" for r in out)],["Highest score",max(r[2] for r in out)]],["Shipment","Status","Score","Priority","Suggested next step"],out,"Rule-based risk estimate from supplied data; verify with actual shipment records.")

