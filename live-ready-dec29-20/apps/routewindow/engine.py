import json, math, re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, timedelta

def obj(value):
    if not isinstance(value,dict): raise ValueError("Expected an object.")
    return value

def rows(value,limit=100):
    if not isinstance(value,list) or not 1 <= len(value) <= limit: raise ValueError(f"Enter 1–{limit} rows.")
    return [obj(r) for r in value]

def txt(v, label="Name"):
    if not isinstance(v,str) or not v.strip() or len(v)>80 or any(ord(c)<32 for c in v): raise ValueError(f"{label} must be 1–80 printable characters.")
    return v.strip()

def num(v,label,lo=0,hi=1000000):
    if isinstance(v,bool) or not isinstance(v,(str,int,float)): raise ValueError(f"Invalid {label}.")
    if len(str(v))>32: raise ValueError(f"Invalid {label}.")
    try: n=Decimal(str(v))
    except InvalidOperation: raise ValueError(f"Invalid {label}.")
    if not n.is_finite() or n<Decimal(str(lo)) or n>Decimal(str(hi)): raise ValueError(f"{label} must be between {lo} and {hi}.")
    return n

def integer(v,label,lo=0,hi=1000000):
    n=num(v,label,lo,hi)
    if n!=n.to_integral_value(): raise ValueError(f"{label} must be a whole number.")
    return int(n)

def money(v):
    return float(Decimal(v).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))

def unique(names):
    if len({n.casefold() for n in names}) != len(names): raise ValueError("Row names must be unique.")

def day(v,label):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v): raise ValueError(f"Invalid {label} date.")
    try: d=date.fromisoformat(v)
    except ValueError: raise ValueError(f"Invalid {label} date.")
    if not date(2000,1,1)<=d<=date(2100,12,31): raise ValueError(f"{label} year must be between 2000 and 2100.")
    return d

def calculate(payload):
    p=obj(payload); start=integer(p.get("start"),"Start minute",0,1440); end=integer(p.get("end"),"End minute",0,1440); speed=num(p.get("speed"),"Travel speed",1,120)
    if end<=start: raise ValueError("End must follow start.")
    dx=float(num(p.get("depotX"),"Depot x",-1000,1000)); dy=float(num(p.get("depotY"),"Depot y",-1000,1000)); return_depot=p.get("returnDepot")
    if not isinstance(return_depot,bool): raise ValueError("Return to depot must be true or false.")
    points=[]
    for row in rows(p.get("items"),40):
        name=txt(row.get("name"));x=float(num(row.get("x"),"X coordinate",-1000,1000));y=float(num(row.get("y"),"Y coordinate",-1000,1000)); earliest=integer(row.get("open"),"Earliest minute",0,1440);latest=integer(row.get("close"),"Latest minute",0,1440);duration=integer(row.get("duration"),"Visit minutes",1,1440)
        if earliest>=latest:raise ValueError("Each opening time must precede its closing time.")
        points.append((name,x,y,earliest,latest,duration))
    unique([x[0] for x in points]); now=start; cur=(dx,dy); remaining=points[:]; stops=[]; distance=0.; travel=wait=0
    def leg(a,b):
        dist=math.hypot(a[0]-b[0],a[1]-b[1]);return dist,math.ceil(dist*60/float(speed))
    while remaining:
        candidates=[]
        for point in remaining:
            name,x,y,early,late,duration=point; dest=(x,y); dis,drive=leg(cur,dest);arr=now+drive;begin=max(arr,early); finish=begin+duration; _,home=leg(dest,(dx,dy))
            if finish<=late and finish+(home if return_depot else 0)<=end:candidates.append((dis,finish,name,point,drive,arr,begin))
        if not candidates:break
        dis,finish,name,point,drive,arr,begin=min(candidates,key=lambda c:(c[0],c[1],c[2].casefold()));remaining.remove(point);distance+=dis;travel+=drive;wait+=begin-arr;cur=(point[1],point[2]);now=finish
        stops.append({"name":name,"arrival":arr,"begin":begin,"finish":finish,"distance":round(dis,2),"status":"Scheduled"})
    if return_depot:
        dis,drive=leg(cur,(dx,dy));distance+=dis;travel+=drive;now+=drive
    for point in remaining:stops.append({"name":point[0],"arrival":None,"begin":None,"finish":None,"distance":None,"status":"Unscheduled"})
    return {"metrics":[{"label":"Scheduled visits","value":len(points)-len(remaining)},{"label":"Distance (km)","value":round(distance,2)},{"label":"Travel + wait (min)","value":travel+wait},{"label":"Day finishes","value":now,"format":"clock"}],"records":stops,"chart":[{"name":s["name"],"value":s["finish"]-s["begin"]} for s in stops if s["status"]=="Scheduled"],"note":"Greedy nearest-feasible route on synthetic Cartesian points; not maps, traffic, GPS or guaranteed globally optimal. Each window includes completion."}
