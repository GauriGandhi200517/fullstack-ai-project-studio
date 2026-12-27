"""Explainable, deliberately scoped JSON Schema/OpenAPI comparison."""
import json

def compare(old,new):
    if not isinstance(old,dict) or not isinstance(new,dict): raise ValueError("Both revisions must be objects")
    findings=[]
    def add(level,path,why,test):
        findings.append(dict(level=level,path=path,reason=why,test=test))
    def schema(a,b,p,depth=0):
        if depth>25: raise ValueError("Schema nesting exceeds 25")
        if not isinstance(a,dict) or not isinstance(b,dict): return
        if "type" in b and a.get("type")!=b["type"]: add("breaking",p,"Type changed or constrained","Check an old valid value is still accepted")
        if "enum" in b and isinstance(b["enum"],list):
            if "enum" not in a or any(x not in b["enum"] for x in a.get("enum",[])): add("breaking",p,"Allowed enum values narrowed","Submit a formerly permitted enum value")
        for key,direction in [("minLength",1),("minItems",1),("minimum",1),("maxLength",-1),("maxItems",-1),("maximum",-1)]:
            x,y=a.get(key),b.get(key)
            if isinstance(y,(int,float)) and (not isinstance(x,(int,float)) or (y-x)*direction>0): add("breaking",p, f"{key} tightened","Exercise the former boundary value")
        ra,rb=set(a.get("required",[])),set(b.get("required",[]))
        for name in sorted(rb-ra): add("breaking",p+"/"+name,"New required property","Submit legacy object without this property")
        ap,bp=a.get("properties",{}),b.get("properties",{})
        if not isinstance(ap,dict) or not isinstance(bp,dict): raise ValueError("properties must be an object")
        if b.get("additionalProperties") is False and a.get("additionalProperties") is not False: add("breaking",p,"Additional properties now rejected","Submit an extra legacy property")
        for name in sorted(ap.keys()-bp.keys()): add("review",p+"/"+name,"Property no longer documented; consumers may depend on it","Validate a legacy object containing this property")
        for name in sorted(bp.keys()-ap.keys()-rb): add("compatible",p+"/"+name,"Optional property added","Submit legacy object without the new property")
        for name in sorted(ap.keys()&bp.keys()): schema(ap[name],bp[name],p+"/"+name,depth+1)
        if "items" in a and "items" in b: schema(a["items"],b["items"],p+"/items",depth+1)
        if a.get("$ref")!=b.get("$ref"): add("review",p,"Reference changed; definitions require review","Review referenced schema changes")
    if "openapi" in old or "openapi" in new:
        if "openapi" not in old or "openapi" not in new: raise ValueError("Compare two OpenAPI documents or two JSON schemas")
        pa,pb=old.get("paths",{}),new.get("paths",{})
        if not isinstance(pa,dict) or not isinstance(pb,dict): raise ValueError("paths must be an object")
        for path in sorted(pa.keys()-pb.keys()): add("breaking",path,"Endpoint removed","Call former endpoint")
        for path in sorted(pb.keys()-pa.keys()): add("compatible",path,"Endpoint added","Run smoke test")
        methods={"get","post","put","patch","delete","head","options","trace"}
        for path in sorted(pa.keys()&pb.keys()):
            for method in sorted(methods & pa[path].keys() - pb[path].keys()): add("breaking",method.upper()+" "+path,"HTTP operation removed","Verify former operation")
            for method in sorted(methods & pa[path].keys() & pb[path].keys()):
                a,b=pa[path][method],pb[path][method]; p=method.upper()+" "+path
                ar,br=a.get("responses",{}),b.get("responses",{})
                for code in sorted(ar.keys()-br.keys()): add("review",p+"/"+code,"Response status removed","Verify former status contract")
                def params(op): return {(q.get("in"),q.get("name")) for q in op.get("parameters",[]) if isinstance(q,dict) and q.get("required")}
                for name in sorted(params(b)-params(a),key=str): add("breaking",p+"/"+str(name),"New required parameter","Send legacy request without parameter")
                ab,bb=a.get("requestBody",{}),b.get("requestBody",{})
                if bb.get("required") and not ab.get("required"): add("breaking",p,"Request body now required","Send request with no body")
                ac,bc=ab.get("content",{}),bb.get("content",{})
                for media in sorted(ac.keys()-bc.keys()): add("breaking",p,"Request media type removed: "+media,"Send request with previous content type")
                for media in sorted(ac.keys()&bc.keys()): schema(ac[media].get("schema",{}),bc[media].get("schema",{}),p+"/request/"+media)
        sa,sb=old.get("components",{}).get("schemas",{}),new.get("components",{}).get("schemas",{})
        for name in sorted(sa.keys()-sb.keys()): add("review","components/"+name,"Named schema removed","Review references to removed schema")
        for name in sorted(sa.keys()&sb.keys()): schema(sa[name],sb[name],"components/"+name)
    else: schema(old,new,"$")
    return {"findings":findings,"counts":{k:sum(f["level"]==k for f in findings) for k in ["breaking","review","compatible"]}}
