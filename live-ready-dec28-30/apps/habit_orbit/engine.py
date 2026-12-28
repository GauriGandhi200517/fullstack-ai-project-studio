"""Planning engine. No remote model, paid providers, or external requests."""
from pathlib import Path
from datetime import date, timedelta, datetime
from decimal import Decimal, InvalidOperation
import json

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
    rows=normalized(payload); today=day(payload.get("as_of","")); habits={}
    for x in rows:
        name=require(x["habit"],"habit"); d=day(x["day"]); status=option(x["status"],["done","skipped"])
        if d>today: raise ValueError("Check-in date must not be in the future.")
        entries=habits.setdefault(name,{})
        if d in entries: raise ValueError("Each habit may have one check-in per day.")
        entries[d]=status
    out=[]
    for name,entries in sorted(habits.items()):
        done={d for d,v in entries.items() if v=="done"}
        current=0; d=today
        while d in done: current+=1; d-=timedelta(days=1)
        best=run=0; prior=None
        for d in sorted(done):
            run=run+1 if prior is not None and (d-prior).days==1 else 1
            best=max(best,run); prior=d
        out.append({"habit":name,"completed":len(done),"logged":len(entries),"current":current,"best":best,"rate":f"{len(done)*100/len(entries):.0f}%"})
    history=[{"habit":n,"date":d.isoformat(),"status":s} for n,e in sorted(habits.items()) for d,s in sorted(e.items(),reverse=True)]
    return response([metric("Tracked habits",len(habits)),metric("Completed check-ins",sum(x["completed"] for x in out)),metric("Longest current streak",max(x["current"] for x in out))],out,history,"A missed day is not a failure. Completion ratio counts only logged entries; current streak ends today, and missing days break streaks.")


