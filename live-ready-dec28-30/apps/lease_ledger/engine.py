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
    days=whole(setting,1,365);out=[]
    for ident,unit,issue,urgency,age in rows(data,5):
        ident=label(ident);unit=label(unit);issue=label(issue)
        if urgency not in ("High","Medium","Low"):raise ValueError("Urgency must be High, Medium or Low.")
        age=whole(age,0,3650); review=age>=days or urgency=="High"
        score={"High":30,"Medium":15,"Low":0}[urgency]+min(age,30)
        action="Escalate to qualified contact" if urgency=="High" else ("Review outstanding request" if review else "Schedule routine review")
        out.append([ident,unit,issue,urgency,age,score,action,review])
    out.sort(key=lambda r:(r[5],r[4]),reverse=True)
    return report([["Requests",len(out)],["Needs review",sum(r[7] for r in out)],["Oldest days",max(r[4] for r in out)]],["Ticket","Unit","Category","Urgency","Days open","Queue score","Next action"],[r[:7] for r in out],"Queue score only; emergency response and legal obligations are outside this demo.")

