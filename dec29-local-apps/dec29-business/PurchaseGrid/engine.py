import json, math, re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, timedelta

def obj(value):
    if not isinstance(value,dict): raise ValueError("Expected an object.")
    return value

def rows(value,limit=100):
    if not isinstance(value,list) or not 1 <= len(value) <= limit: raise ValueError(f"Enter 1–{limit} rows.")
    return [obj(r) for r in value]

def txt(v, label="Name"):
    if not isinstance(v,str) or not v.strip() or len(v)>80 or any(ord(c)<32 for c in v): raise ValueError(f"{label} must be 1–80 printable characters.")
    return v.strip()

def num(v,label,lo=0,hi=1000000):
    if isinstance(v,bool) or not isinstance(v,(str,int,float)): raise ValueError(f"Invalid {label}.")
    if len(str(v))>32: raise ValueError(f"Invalid {label}.")
    try: n=Decimal(str(v))
    except InvalidOperation: raise ValueError(f"Invalid {label}.")
    if not n.is_finite() or n<Decimal(str(lo)) or n>Decimal(str(hi)): raise ValueError(f"{label} must be between {lo} and {hi}.")
    return n

def integer(v,label,lo=0,hi=1000000):
    n=num(v,label,lo,hi)
    if n!=n.to_integral_value(): raise ValueError(f"{label} must be a whole number.")
    return int(n)

def money(v):
    return float(Decimal(v).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))

def unique(names):
    if len({n.casefold() for n in names}) != len(names): raise ValueError("Row names must be unique.")

def day(v,label):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v): raise ValueError(f"Invalid {label} date.")
    try: d=date.fromisoformat(v)
    except ValueError: raise ValueError(f"Invalid {label} date.")
    if not date(2000,1,1)<=d<=date(2100,12,31): raise ValueError(f"{label} year must be between 2000 and 2100.")
    return d

def calculate(payload):
    p=obj(payload); weights=[num(p.get(k),k+" weight",0,100) for k in ("priceWeight","leadWeight","defectWeight","serviceWeight")]; total=sum(weights)
    if total<=0:raise ValueError("At least one weight must be positive.")
    weights=[w/total for w in weights]; budget=num(p.get("maxPrice"),"Max quote",0,10000000); deadline=integer(p.get("maxLead"),"Max lead days",0,365); vendors=[]
    for row in rows(p.get("items"),50):
        name=txt(row.get("name"));cost=num(row.get("cost"),"Quote amount",0,10000000);lead=integer(row.get("lead"),"Lead days",0,365);defect=num(row.get("defect"),"Defect rate",0,100);service=num(row.get("service"),"Service rating",0,100)
        vendors.append((name,cost,Decimal(lead),defect,service))
    unique([v[0] for v in vendors]);eligible=[v for v in vendors if v[1]<=budget and v[2]<=deadline];out=[]
    if eligible:
        minmax=[(min(v[i] for v in eligible),max(v[i] for v in eligible)) for i in range(1,5)]
        for v in eligible:
            parts=[]
            for idx,(val,(lo,hi)) in enumerate(zip(v[1:],minmax)):
                score=Decimal(1) if hi==lo else (val-lo)/(hi-lo) if idx==3 else (hi-val)/(hi-lo)
                parts.append(score*weights[idx]*100)
            out.append({"name":v[0],"quote":money(v[1]),"lead":int(v[2]),"defect":float(v[3]),"service":float(v[4]),"score":round(float(sum(parts)),2),"breakdown":" / ".join(str(round(float(x),1)) for x in parts),"status":"Eligible"})
        out.sort(key=lambda r:(-r["score"],r["name"].casefold()))
    for v in vendors:
        if v not in eligible:
            reason="Price + lead limit" if v[1]>budget and v[2]>deadline else "Price limit" if v[1]>budget else "Lead limit"
            out.append({"name":v[0],"quote":money(v[1]),"lead":int(v[2]),"defect":float(v[3]),"service":float(v[4]),"score":None,"breakdown":"–","status":reason})
    best=out[0] if eligible else None
    return {"metrics":[{"label":"Top-ranked supplier","value":best["name"] if best else "None"},{"label":"Eligible quotes","value":len(eligible)},{"label":"Leading score / 100","value":best["score"] if best else None},{"label":"Excluded quotes","value":len(vendors)-len(eligible)}],"records":out,"chart":[{"name":o["name"],"value":o["score"]} for o in out if o["score"] is not None],"note":"Decision support only. Eligible bids are min-max normalized; ties contribute full weight, no purchase placed. Breakdown is cost / lead / defects / support."}
