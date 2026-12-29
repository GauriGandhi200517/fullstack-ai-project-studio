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

import calendar

def cycle(anchor,months):
    mi=anchor.year*12+anchor.month-1+months; y,m=divmod(mi,12);m+=1
    return date(y,m,min(anchor.day,calendar.monthrange(y,m)[1]))

def calculate(payload):
    p=obj(payload); today=day(p.get("today"),"As-of"); horizon=integer(p.get("horizon"),"Horizon days",1,365); cut=today+timedelta(days=horizon); events=[]; names=[]; missed=0
    for row in rows(p.get("items"),50):
        name=txt(row.get("name"));names.append(name); amount=num(row.get("amount"),"Fee",0,100000); anchor=day(row.get("next"),"Renewal"); notice=integer(row.get("notice"),"Notice days",0,365); freq=row.get("frequency")
        if freq not in ("Monthly","Quarterly","Yearly"):raise ValueError("Choose Monthly, Quarterly or Yearly.")
        step={"Monthly":1,"Quarterly":3,"Yearly":12}[freq]
        # Compute recurrence from anchor to avoid drift after short months.
        elapsed=(today.year-anchor.year)*12+today.month-anchor.month
        i=max(0,elapsed//step-1)
        while cycle(anchor,i*step)<today:i+=1
        first=True
        while True:
            renewal=cycle(anchor,i*step)
            if renewal>cut:break
            deadline=renewal-timedelta(days=notice); days=(deadline-today).days
            status="Deadline passed" if days<0 else "Due within 7 days" if days<=7 else "Upcoming"
            if first and days<0:missed+=1
            first=False
            events.append({"name":name,"renewal":renewal.isoformat(),"deadline":deadline.isoformat(),"days":days,"fee":money(amount),"status":status});i+=1
    unique(names);events.sort(key=lambda e:(e["renewal"],e["name"].casefold()));total=sum(Decimal(str(e["fee"])) for e in events); due=[e for e in events if 0<=e["days"]<=7]; monthly={}
    for e in events:monthly[e["renewal"][:7]]=monthly.get(e["renewal"][:7],Decimal(0))+Decimal(str(e["fee"]))
    return {"metrics":[{"label":"Projected fees","value":money(total),"format":"money"},{"label":"Renewal events","value":len(events)},{"label":"Deadlines next 7 days","value":len(due)},{"label":"Missed first deadlines","value":missed}],"records":events,"chart":[{"name":k,"value":money(v)} for k,v in monthly.items()],"note":"Planning projection only. Enter actual contract dates and notice rules yourself; no cancellation sent, payment collected or guarantee of vendor policy."}
