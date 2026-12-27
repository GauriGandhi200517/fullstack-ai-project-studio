"""Deterministic webhook laboratory, never makes network requests."""
import json, time, uuid

def replay(data, seen):
    if not isinstance(data, dict): raise ValueError("Expected an object")
    payload=data.get("payload")
    mapping=data.get("mapping", {})
    required=data.get("required", [])
    key=data.get("key")
    failures=data.get("failures",0)
    if not isinstance(payload,dict) or not isinstance(mapping,dict): raise ValueError("Payload and mapping must be objects")
    if not isinstance(required,list) or any(not isinstance(x,str) for x in required): raise ValueError("Required must be an array of strings")
    if not isinstance(key,str) or not key.strip() or len(key)>100: raise ValueError("Use an idempotency key of 1–100 characters")
    if type(failures) is not int or not 0<=failures<=4: raise ValueError("Failures must be between 0 and 4")
    output={}
    for target,path in mapping.items():
        if not isinstance(path,str) or not path: raise ValueError("Mapping values must be dot-separated property paths")
        value=payload
        for part in path.split("."):
            if not isinstance(value,dict) or part not in value:
                value=None; break
            value=value[part]
        if value is not None: output[target]=value
    if not mapping: output=dict(payload)
    missing=[x for x in required if x not in output or output[x] is None]
    trace=[]
    if missing: status="invalid"; trace=[{"attempt":0,"code":422,"delayMs":0,"note":"Missing: "+", ".join(missing)}]
    elif key in seen: status="duplicate"; trace=[{"attempt":0,"code":200,"delayMs":0,"note":"Duplicate key suppressed"}]
    else:
        for n in range(1,4):
            success=n>failures
            trace.append({"attempt":n,"code":200 if success else 503,"delayMs":0 if n==1 else 500*2**(n-2),"note":"Accepted locally" if success else "Simulated unavailable"})
            if success: break
        status="delivered" if trace[-1]["code"]==200 else "exhausted"
        if status=="delivered": seen.add(key)
    return {"id":str(uuid.uuid4()),"time":int(time.time()),"status":status,"key":key,"mapped":output,"trace":trace}
