
import math
def obj(value,name):
    if type(value) is not dict or len(value)>500: raise ValueError(name+" must be a bounded object")
    return value
def arr(value,name,limit=100):
    if type(value) is not list or len(value)>limit: raise ValueError(name+" must be an array of at most "+str(limit))
    return value
def num(value,lo,hi,name):
    if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi: raise ValueError(name+" out of range")
    return value
def integer(value,lo,hi,name):
    if type(value)is not int or not lo<=value<=hi: raise ValueError(name+" out of range")
    return value
def result(title,columns,rows,metrics,limitation):
    return dict(title=title,columns=columns,rows=rows,metrics=metrics,limitation=limitation)

def check(data):
    contract=obj(data.get("contract"),"contract")
    request=obj(contract.get("request"),"request schema")
    responses=obj(contract.get("responses"),"responses")
    fixtures=arr(data.get("fixtures"),"fixtures",100)
    def validate(schema, value):
        schema=obj(schema,"schema"); value=obj(value,"fixture value")
        errors=[]
        types={"integer":lambda x:type(x) is int,"number":lambda x:type(x) in (int,float),"string":lambda x:type(x) is str,"boolean":lambda x:type(x) is bool,"object":lambda x:type(x) is dict,"array":lambda x:type(x) is list}
        for key,kind in schema.items():
            if kind not in types: raise ValueError("Unsupported field type")
            if key not in value: errors.append("missing "+key)
            elif not types[kind](value[key]): errors.append("wrong type "+key)
        return errors
    rows=[]
    for f in fixtures:
        f=obj(f,"fixture"); label=str(f.get("label","fixture"))[:120]
        status=f.get("status")
        if type(status) is not int or not 100<=status<=599: raise ValueError("Invalid HTTP status")
        errors=["request: "+e for e in validate(request,f.get("request"))]
        if str(status) not in responses: errors.append("undocumented status")
        else: errors += ["response: "+e for e in validate(responses[str(status)], f.get("response"))]
        rows.append([label,status,"PASS" if not errors else "FAIL","; ".join(errors) or "All required fields match"])
    return result("Fixture validation",["Fixture","Status","Result","Evidence"],rows,{"passed":sum(r[2]=="PASS" for r in rows),"failed":sum(r[2]=="FAIL" for r in rows)}, "Flat required-field contract subset; no live requests, URLs, nested schema or additional-field checks.")
