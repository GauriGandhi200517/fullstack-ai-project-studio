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
RULES={"Sizing":("size","small","large","fit","tight"),"Damage":("cracked","damaged","broken","scratched"),"Wrong item":("wrong item","incorrect","different item"),"Changed mind":("changed my mind","no longer","unwanted"),"Defect":("does not work","faulty","battery","defect"),"Description mismatch":("not as described","misleading","description")}
def analyze(data,setting):
    minimum=whole(setting,1,8); out=[]
    for ident,note in rows(data,2):
        ident=label(ident)
        if not note:raise ValueError("Reason text is required.")
        match={k:[w for w in words if re.search(r"(?<!\w)"+re.escape(w)+r"(?!\w)",note.lower())] for k,words in RULES.items()}
        mx=max(map(len,match.values()));best=[k for k,v in match.items() if len(v)==mx and mx>=minimum]
        category=best[0] if len(best)==1 else "Review"
        evidence="; ".join(k+": "+", ".join(v) for k,v in match.items() if v) or "No matched keyword"
        out.append([ident,note,category,evidence,"Suggested" if len(best)==1 else "Human review"])
    groups={}
    for row in out:groups[row[2]]=groups.get(row[2],0)+1
    top=max(groups,key=groups.get)
    return report([["Notes",len(out)],["Needs review",groups.get("Review",0)],["Top category",top]],["Return ID","Reason","Category","Evidence","Disposition"],out,"Keyword rules are transparent and limited; review sarcasm, context, multilingual text and ambiguous matches manually.")

