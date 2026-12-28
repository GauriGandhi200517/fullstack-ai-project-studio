"""Semantic version sorting and a deliberately small compatibility range grammar."""
import re
PAT=re.compile(r'^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$')

def parse(value):
    if not isinstance(value,str) or not 1<=len(value)<=80: raise ValueError("Version must be bounded SemVer.")
    m=PAT.fullmatch(value)
    if not m: raise ValueError(f"Invalid semantic version: {value[:40]}")
    a,b,c=(int(m.group(i)) for i in range(1,4))
    if max(a,b,c)>10**8: raise ValueError("Version components exceed demo limit.")
    pre=m.group(4)
    if pre and any(x.isdigit() and len(x)>1 and x[0]=='0' for x in pre.split('.')): raise ValueError("Numeric prerelease identifiers cannot have leading zeros.")
    tok=tuple((0,int(x)) if x.isdigit() else (1,x) for x in pre.split('.')) if pre else ()
    return (a,b,c,1 if pre is None else 0,tok)

def matches(version, expr):
    m=re.fullmatch(r'([~^]|>=|<=|>|<|=)?\s*(\S+)', expr)
    if not m: raise ValueError("Use a single version comparator per constraint.")
    op=m.group(1) or "="; ref=parse(m.group(2)); v=parse(version)
    if op=="=": return v==ref
    if op==">=": return v>=ref
    if op=="<=": return v<=ref
    if op==">": return v>ref
    if op=="<": return v<ref
    a,b,c=ref[:3]
    if op=="~": ceiling=(a,b+1,0,0,())
    elif a>0: ceiling=(a+1,0,0,0,())
    elif b>0: ceiling=(0,b+1,0,0,())
    else: ceiling=(0,0,c+1,0,())
    return ref<=v<ceiling

def analyze(data):
    raw=data.get("versions"); expr=data.get("constraints")
    if not isinstance(raw,str) or not isinstance(expr,str) or len(raw)>6000 or len(expr)>1000: raise ValueError("Enter bounded version/constraint text.")
    versions=[x.strip() for x in raw.splitlines() if x.strip()]
    if not 1<=len(versions)<=50 or len(set(versions))!=len(versions): raise ValueError("Enter 1–50 distinct version strings.")
    rules=[x.strip() for x in expr.splitlines() if x.strip()]
    if not 1<=len(rules)<=8: raise ValueError("Enter 1–8 constraints.")
    for v in versions: parse(v)
    # Validate each rule even if no version is admitted.
    eligible=[]
    for v in sorted(versions,key=parse,reverse=True):
        checks=[matches(v,r) for r in rules]
        include=parse(v)[3]==1 or data.get("includePrerelease") is True
        eligible.append({"version":v,"checks":checks,"eligible":all(checks) and include,
                         "prerelease":parse(v)[3]==0})
    preferred=next((r["version"] for r in eligible if r["eligible"]),None)
    current=data.get("current")
    baseline=parse(current)
    bump=None
    if preferred:
        selected=parse(preferred)
        if selected<baseline: bump="Downgrade"
        elif selected[:3]==baseline[:3]: bump="Same core version"
        elif selected[0]!=baseline[0]: bump="Major"
        elif selected[1]!=baseline[1]: bump="Minor"
        else: bump="Patch"
    return {"current":current,"rules":rules,"rows":eligible,"recommended":preferred,"releaseChange":bump,
            "eligibleCount":sum(r["eligible"] for r in eligible)}
