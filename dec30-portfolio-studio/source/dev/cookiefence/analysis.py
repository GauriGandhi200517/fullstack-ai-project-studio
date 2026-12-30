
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
    items=arr(data.get("cookies"),"cookies",120); rows=[]; flagged=0
    for c in items:
        c=obj(c,"cookie")
        name=c.get("name"); purpose=c.get("purpose"); secure=c.get("secure"); http=c.get("httpOnly"); same=c.get("samesite"); path=c.get("path"); domain=c.get("domain","")
        if type(name)is not str or not name or len(name)>100 or purpose not in ("session","preferences","other") or type(secure)is not bool or type(http)is not bool or same not in ("Strict","Lax","None","Unset") or type(path)is not str or type(domain)is not str: raise ValueError("Invalid cookie attributes")
        issues=[]
        if same=="None" and not secure:issues.append("SameSite=None requires Secure")
        if purpose=="session":
            if not secure:issues.append("session lacks Secure")
            if not http:issues.append("session lacks HttpOnly")
            if same=="Unset":issues.append("session lacks explicit SameSite")
        if name.startswith("__Host-") and (not secure or path!="/" or domain):issues.append("__Host- requires Secure, Path=/, no Domain")
        if name.startswith("__Secure-") and not secure:issues.append("__Secure- requires Secure")
        flagged+=bool(issues); rows.append([name,purpose,"REVIEW" if issues else "PASS","; ".join(issues) or "No baseline violation"])
    return result("Cookie attribute review",["Cookie name","Purpose","Finding","Evidence"],rows,{"cookies":len(rows),"flagged":flagged},"Synthetic cookie metadata only. Checks a narrow hardening baseline, not full browser behavior, entropy, CSRF or live authentication.")
