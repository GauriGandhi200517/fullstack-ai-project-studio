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


