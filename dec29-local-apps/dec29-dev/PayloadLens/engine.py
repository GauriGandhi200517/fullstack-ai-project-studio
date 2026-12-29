import json,math
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def size(x):return len(dump(x).encode("utf-8"))
def parse(p):
    def constant(_):raise ValueError("Non-finite numbers are unsupported")
    def obj(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("Duplicate object key")
            out[k]=v
        return out
    return json.loads(p,parse_constant=constant,object_pairs_hook=obj)
def analyze(p):
    raw=p.get("raw")
    if not isinstance(raw,str) or not raw.strip() or len(raw.encode("utf-8"))>50000:raise ValueError("Raw JSON needs 1–50000 UTF-8 bytes")
    data=parse(raw)
    if not isinstance(data,(dict,list)):raise ValueError("Top-level JSON must be an object or array")
    stack=[(data,0)];nodes=0;maxdepth=0
    while stack:
        value,d=stack.pop();nodes+=1;maxdepth=max(d,maxdepth)
        if nodes>10000 or d>30:raise ValueError("Payload exceeds 10,000 nodes or 30 nesting levels")
        if isinstance(value,dict):stack.extend((v,d+1) for v in value.values())
        elif isinstance(value,list):stack.extend((v,d+1) for v in value)
        elif isinstance(value,float) and not math.isfinite(value):raise ValueError("Non-finite numeric value")
    gross=len(raw.encode("utf-8"));compact=size(data);saved=gross-compact
    entries=data.items() if isinstance(data,dict) else enumerate(data)
    rows=[]
    for k,v in entries:
        ty="null" if v is None else "boolean" if isinstance(v,bool) else "object" if isinstance(v,dict) else "array" if isinstance(v,list) else "string" if isinstance(v,str) else "number"
        b=size(v);rows.append([str(k),ty,b,f"{100*b/compact:.1f}%"])
    rows.sort(key=lambda r:r[2],reverse=True)
    return {"summary":f"Compact output uses UTF-8 and no extra separator whitespace. Parsed {nodes} nodes at maximum depth {maxdepth}. Value byte shares omit key and container overhead. Re-serialization can expand escaped or numeric forms.","metrics":[{"label":"Raw bytes","value":gross},{"label":"Compact bytes","value":compact},{"label":"Raw minus compact","value":saved}],"columns":["Top-level field/index","Type","Value bytes","Share of compact"],"rows":rows[:200]}
