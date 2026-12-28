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
    hours=number(setting,0.5,24); out=[]; demand=capacity=0
    for q,n,mins,staff in rows(data,4):
        q=label(q); n=whole(n,0,100000); mins=number(mins,1,1440); staff=whole(staff,0,1000)
        d=n*mins; c=staff*hours*60; short=max(0,d-c)
        utilization=round(d/c*100,1) if c else ("No capacity" if d else "0%")
        extra=math.ceil(short/(hours*60))
        out.append([q,round(d/60,1),round(c/60,1),utilization,round(short/60,1),extra])
        demand+=d;capacity+=c
    out.sort(key=lambda r:r[4],reverse=True)
    return report([["Work hours",round(demand/60,1)],["Staffed hours",round(capacity/60,1)],["Queues short",sum(r[4]>0 for r in out)]],["Queue","Needed h","Capacity h","Utilization %","Shortfall h","Extra agents"],out,"Each queue is independent; staffing estimate rounds up. Forecast is not a schedule optimizer.")

