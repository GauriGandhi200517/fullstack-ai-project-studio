"""Small bounded relational join; never eval, execute formulas, or connect to a database."""
import csv, io
from collections import defaultdict

def table(value):
    if not isinstance(value,str) or len(value)>24000: raise ValueError("CSV text must be at most 24,000 characters.")
    try:
        rows=list(csv.reader(io.StringIO(value), strict=True))
    except csv.Error as e: raise ValueError("Malformed CSV.") from e
    if not rows or not rows[0]: raise ValueError("Missing header.")
    hdr=[x.strip() for x in rows[0]]
    if len(hdr)>12 or any(not x or len(x)>50 for x in hdr) or len(set(hdr))!=len(hdr): raise ValueError("Use up to 12 distinct non-empty column names.")
    if len(rows)>101: raise ValueError("Use at most 100 data rows per table.")
    body=[r for r in rows[1:] if r]
    if any(len(r)!=len(hdr) or any(len(c)>500 for c in r) for r in body): raise ValueError("Every row needs the header's width; cells capped at 500 characters.")
    return hdr,body

def analyze(data):
    lh,left=table(data.get("left")); rh,right=table(data.get("right"))
    lk=data.get("leftKey"); rk=data.get("rightKey"); mode=data.get("mode")
    if lk not in lh or rk not in rh: raise ValueError("Keys must match column headers.")
    if mode not in ("left","inner"): raise ValueError("Select left or inner join.")
    li,ri=lh.index(lk),rh.index(rk)
    index=defaultdict(list)
    for j,r in enumerate(right):
        if r[ri]!="": index[r[ri]].append((j,r))
    matches=set(); missing=[]; out=[]; expansions=0
    for n,r in enumerate(left):
        hits=index.get(r[li],[]) if r[li]!="" else []
        if hits:
            expansions+=max(0,len(hits)-1)
            for j,t in hits:
                matches.add(j)
                out.append(r+t)
                if len(out)>400: raise ValueError("Join would create more than 400 output rows; reduce cardinality.")
        else:
            missing.append(n+1)
            if mode=="left":
                out.append(r+[""]*len(rh))
                if len(out)>400: raise ValueError("Join would create more than 400 output rows; reduce cardinality.")
    return {"headers":[f"L.{x}" for x in lh]+[f"R.{x}" for x in rh],"rows":out,
            "leftRows":len(left),"rightRows":len(right),"outputRows":len(out),
            "unmatchedLeft":missing,"unmatchedRight":[j+1 for j in range(len(right)) if j not in matches],
            "duplicateRightKeys":sorted(k for k,v in index.items() if len(v)>1),
            "extraRowsFromDuplicates":expansions}
