"""Pure, bounded analysis routines for synthetic operational scenarios."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING
import math

class InputError(ValueError):
    pass

def obj(v, field="input"):
    if not isinstance(v, dict): raise InputError(f"{field}: expected object")
    return v

def arr(v, field, minimum=1, maximum=100):
    if not isinstance(v,list) or not minimum<=len(v)<=maximum: raise InputError(f"{field}: expected list with {minimum}–{maximum} entries")
    return v

def string(v,field):
    if not isinstance(v,str) or not 1<=len(v.strip())<=80 or any(ord(c)<32 for c in v):
        raise InputError(f"{field}: expected nonempty text (max 80 chars)")
    return v.strip()

def real(v,field,lo=0,hi=1e6):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise InputError(f"{field}: expected number {lo}–{hi}")
    return v

def integer(v,field,lo=0,hi=10000):
    if type(v) is not int or not lo<=v<=hi:
        raise InputError(f"{field}: expected integer {lo}–{hi}")
    return v

def decimal(v,field,lo=0,hi=1e6):
    return Decimal(str(real(v,field,lo,hi)))

def number(v):
    return round(float(v), 2)

def metrics(**kwargs):
    return [{"label":k.replace("_"," "),"value":v} for k,v in kwargs.items()]

def report(m,cols,rows,notes,chart):
    return {"metrics":[{"label":k,"value":v} for k,v in m.items()],"columns":cols,"rows":rows,"notes":notes,"chart":[{"label":label,"value":number(value)} for label,value in chart]}

def parcel_dim(p):
    p=obj(p)
    divisor=decimal(p.get("divisor"),"divisor",1,1000000)
    step=decimal(p.get("round_step"),"round_step",0.01,100)
    rate=decimal(p.get("rate"),"rate",0,100000)
    minimum=decimal(p.get("minimum"),"minimum",0,10000000)
    billed_total=uplift=cost_total=Decimal(0)
    rows=[]; seen=set(); bars=[]
    for i,q in enumerate(arr(p.get("parcels"),"parcels")):
        q=obj(q); id=string(q.get("id"),f"parcel {i+1} id")
        if id in seen: raise InputError("Parcel IDs must be unique")
        seen.add(id)
        volume=decimal(q.get("length_cm"),"length_cm",0.01,1000)*decimal(q.get("width_cm"),"width_cm",0.01,1000)*decimal(q.get("height_cm"),"height_cm",0.01,1000)
        actual=decimal(q.get("actual_kg"),"actual_kg",0.01,10000)
        dim=volume/divisor
        billed=(max(actual,dim)/step).to_integral_value(rounding=ROUND_CEILING)*step
        actual_rounded=(actual/step).to_integral_value(rounding=ROUND_CEILING)*step
        cost=max(minimum,billed*rate)
        billed_total+=billed; uplift+=billed-actual_rounded; cost_total+=cost
        rows.append([id,number(actual),number(dim),number(billed),number(billed-actual_rounded),number(cost)])
        bars.append((id,billed))
    return report({"Parcels":len(rows),"Total billed kg":number(billed_total),"Dimensional uplift kg":number(uplift),"Illustrative total":number(cost_total)},["Parcel","Actual kg","Dimensional kg","Billed kg","Dim uplift kg","Estimated charge"],rows,["Dimensional weight = cm³/divisor. Billable weight rounds up the larger of actual and dimensional weights.","Uplift compares with rounded actual-only weight; tariff is hypothetical, not a carrier quote or invoice."],bars)

def wip_ribbon(p):
    p=obj(p); limit=integer(p.get("limit"),"limit",1,100); horizon=integer(p.get("horizon_min"),"horizon_min",1,100000)
    active=set(); finished=set(); starts=blocks=completed=peak=prev=weighted=0; rows=[]; bars=[]
    for e in arr(p.get("events"),"events",0,200):
        e=obj(e); t=integer(e.get("minute"),"minute",0,horizon)
        if t<prev: raise InputError("Events must be chronological.")
        weighted+=len(active)*(t-prev); prev=t
        id=string(e.get("id"),"id"); a=e.get("action")
        if a=="start":
            if id in active or id in finished: raise InputError("Repeated accepted start or reused completed ID")
            if len(active)>=limit: blocks+=1; state="Blocked · cap reached"
            else: starts+=1; active.add(id); state="Accepted"
        elif a=="finish":
            if id not in active: raise InputError("Finish requires previously accepted, active start")
            active.remove(id); finished.add(id); completed+=1; state="Completed"
        else: raise InputError("action must be start or finish")
        peak=max(peak,len(active)); rows.append([t,id,a,state,len(active)]); bars.append((f"{t}m",len(active)))
    weighted+=len(active)*(horizon-prev)
    return report({"Accepted starts":starts,"Blocked starts":blocks,"Completed":completed,"Remaining WIP":len(active),"Peak WIP":peak,"Mean WIP":number(weighted/horizon)},["Minute","Work ID","Attempt","Decision","WIP after"],rows,["Chronological event simulation; no work is scheduled or modified.","Mean WIP is time-weighted over the complete horizon; blocked starts do not enter active WIP."],bars)


def changeover(p):
    p=obj(p); initial=string(p.get("initial"),"initial")
    a=[string(x,"plan_a job") for x in arr(p.get("plan_a"),"plan_a",1,100)]
    b=[string(x,"plan_b job") for x in arr(p.get("plan_b"),"plan_b",1,100)]
    if Counter(a)!=Counter(b): raise InputError("Plans must cover the same job multiset.")
    matrix={}
    for e in arr(p.get("transitions"),"transitions",0,250):
        e=obj(e); pair=(string(e.get("from"),"from"),string(e.get("to"),"to")); cost=real(e.get("minutes"),"minutes",0,100000)
        if pair in matrix: raise InputError("Transition keys must be unique")
        if pair[0]==pair[1] and cost!=0: raise InputError("Same-type transitions must be zero")
        matrix[pair]=cost
    rows=[]; times=[]
    for label,plan in (("A",a),("B",b)):
        total=0; current=initial
        for i,x in enumerate(plan,1):
            if current==x: cost=0
            elif (current,x) in matrix: cost=matrix[current,x]
            else: raise InputError(f"Missing transition {current} → {x}")
            total+=cost; rows.append([label,i,current,x,number(cost),number(total)]); current=x
        times.append(total)
    return report({"Plan A min":number(times[0]),"Plan B min":number(times[1]),"B savings min":number(times[0]-times[1]),"Jobs per plan":len(a)},["Plan","Step","From","To","Setup min","Cumulative min"],rows,["Includes setup from the initial machine type. Same-type setup is 0.","Directed supplied transitions can differ by direction. This compares two plans; it does not search all schedules."],[("Plan A",times[0]),("Plan B",times[1])])

def donation_match(p):
    p=obj(p)
    def parse(raw,kind):
        out=[]; seen=set()
        for e in arr(raw,kind,0,60):
            e=obj(e); id=string(e.get("id"),f"{kind} id")
            if id in seen: raise InputError(f"{kind} IDs must be unique")
            seen.add(id)
            features=frozenset(string(x,"feature").casefold() for x in arr(e.get("features"),"features",0,20))
            score=integer(e.get("condition" if kind=="kits" else "min_condition"),"condition",1,5)
            out.append((id,string(e.get("category"),"category").casefold(),score,features))
        return out
    kits=parse(p.get("kits"),"kits"); reqs=parse(p.get("requests"),"requests")
    adj={i:[j for j,k in enumerate(kits) if k[1]==r[1] and k[2]>=r[2] and r[3]<=k[3]] for i,r in enumerate(reqs)}
    assigned={}
    def augment(i,seen):
        for j in adj[i]:
            if j in seen: continue
            seen.add(j)
            if j not in assigned or augment(assigned[j],seen):
                assigned[j]=i
                return True
        return False
    for i in sorted(adj,key=lambda i:(len(adj[i]),i)): augment(i,set())
    reverse={i:j for j,i in assigned.items()}
    rows=[[r[0],r[1],r[2],", ".join(kits[j][0] for j in adj[i]) or "None",kits[reverse[i]][0] if i in reverse else "Unmatched"] for i,r in enumerate(reqs)]
    return report({"Kits":len(kits),"Requests":len(reqs),"Compatible pairs":sum(map(len,adj.values())),"Matched":len(assigned),"Unmatched requests":len(reqs)-len(assigned)},["Requirement ID","Category","Minimum condition","Compatible kits","Matched kit"],rows,["Maximum cardinality via augmenting paths; ties follow input order after most-constrained requests.","Each synthetic kit and requirement slot is indivisible; matching is informational and does not infer human eligibility or perform distribution."],[("Matched",len(assigned)),("Unmatched",len(reqs)-len(assigned))])




ENGINES={
    'parcel-dim': parcel_dim,
    'wip-ribbon': wip_ribbon,
    'batch-changeover': changeover,
    'donation-match': donation_match
}
def analyze(slug,payload):
    if slug not in ENGINES: raise InputError("Unknown workflow")
    return ENGINES[slug](payload)
