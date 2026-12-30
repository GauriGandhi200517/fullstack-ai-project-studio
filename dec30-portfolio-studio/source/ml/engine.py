"""Deterministic ML evaluation workflows. No model inference or external services."""
from collections import Counter, defaultdict
from itertools import combinations
import math
MAX_ROWS=500
class InputError(ValueError): pass

def obj(x):
    if type(x) is not dict: raise InputError("Expected an object")
    return x
def rows(x,n=1):
    if type(x) is not list or not n<=len(x)<=MAX_ROWS: raise InputError(f"Expected {n}–{MAX_ROWS} rows")
    return x
def label(x):
    if type(x) is not str or not x.strip() or len(x)>80: raise InputError("Labels must be non-empty strings, max 80 characters")
    return x.strip()
def number(x,lo=-1e9,hi=1e9):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi: raise InputError("Numeric value is outside bounds")
    return float(x)
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi: raise InputError(f"Expected integer from {lo} to {hi}")
    return x
def div(a,b): return round(a/b,4) if b else None
def rnd(x): return round(x,4)
def output(metrics,cols,data,notes):
    return {"metrics":metrics,"columns":cols,"rows":data,"notes":notes}

def cohort(p):
    groups=defaultdict(Counter)
    for r in rows(p.get("records")):
        r=obj(r); group=label(r.get("cohort")); actual=integer(r.get("actual"),0,1); pred=integer(r.get("prediction"),0,1)
        groups[group][(actual,pred)]+=1
    data=[]
    for g,c in sorted(groups.items()):
        tp=c[1,1];tn=c[0,0];fp=c[0,1];fn=c[1,0];n=sum(c.values())
        data.append([g,n,tp,fp,tn,fn,div(tp,tp+fn),div(fp,fp+tn),div(tp+fp,n)])
    tprs=[d[6] for d in data if d[6] is not None];fprs=[d[7] for d in data if d[7] is not None]
    gap=lambda v:rnd(max(v)-min(v)) if len(v)>1 else None
    return output({"Cohorts":len(data),"TPR gap":gap(tprs),"FPR gap":gap(fprs)},["Cohort","Count","TP","FP","TN","FN","TPR","FPR","Positive rate"],data,"Rates require non-zero denominators. Small groups are unstable; gaps are descriptive, not a causal or legal fairness verdict.")

def leak(p):
    by_group=defaultdict(list);by_fp=defaultdict(list);seen=set()
    for r in rows(p.get("records")):
        r=obj(r);rid=label(r.get("id"));split=label(r.get("split"));group=label(r.get("group"));fp=label(r.get("fingerprint"))
        if rid in seen:raise InputError("Record IDs must be unique")
        if split not in ("train","validation","test"):raise InputError("Split must be train, validation, or test")
        seen.add(rid);by_group[group].append((rid,split));by_fp[fp].append((rid,split))
    data=[]; affected=set()
    for kind,buckets in (("Group",by_group),("Fingerprint",by_fp)):
        for k,rs in sorted(buckets.items()):
            splits=sorted({s for _,s in rs})
            if len(splits)>1:
                ids=sorted(r for r,_ in rs);affected.update(ids);data.append([kind,k,", ".join(splits),", ".join(ids),len(ids)])
    return output({"Records":len(seen),"Cross-split links":len(data),"Affected records":len(affected)},["Leak type","Key","Splits","Records","Count"],data,"Exact matches only: a fingerprint is an externally supplied stable identifier, not fuzzy similarity. Review collisions and assign groups to one split.")

def retrieval(p):
    k=integer(p.get("k"),1,30); data=[]
    for q in rows(p.get("queries")):
        q=obj(q);qid=label(q.get("query"));ranked=[label(v) for v in rows(q.get("ranked"))];rel=[label(v) for v in rows(q.get("relevant"))]
        if len(set(ranked))!=len(ranked) or len(set(rel))!=len(rel):raise InputError("Duplicate document IDs within a query")
        if len(ranked)<k:raise InputError("Each query must have at least k ranked documents")
        relevant=set(rel); top=ranked[:k];hits=[i+1 for i,d in enumerate(top) if d in relevant]
        dcg=sum(1/math.log2(i+1) for i in hits);idcg=sum(1/math.log2(i+1) for i in range(1,min(k,len(rel))+1))
        data.append([qid,len(hits),div(len(hits),k),div(len(hits),len(rel)),div(1,hits[0]) if hits else 0,rnd(dcg/idcg)])
    if len({r[0] for r in data})!=len(data):raise InputError("Query IDs must be unique")
    mean=lambda i:rnd(sum(r[i] for r in data)/len(data))
    return output({"Mean Precision@k":mean(2),"Mean Recall@k":mean(3),"Mean nDCG@k":mean(5),"MRR@k":mean(4)},["Query","Hits","Precision@k","Recall@k","RR@k","nDCG@k"],data,"Binary ground truth. Scores compare supplied rankings, not actual embedding generation or an inference service.")

def error_taxonomy(p):
    classes=[label(v) for v in rows(p.get("classes"),2)]
    if len(classes)>12 or len(set(classes))!=len(classes) or any("->" in c for c in classes):raise InputError("Use 2–12 unique classes")
    costs=obj(p.get("costs")); expected={a+"->"+b for a in classes for b in classes if a!=b}
    if set(costs)!=expected:raise InputError("Supply every off-diagonal actual->predicted cost")
    weights={k:number(v,0,10000) for k,v in costs.items()}
    confusion=Counter(); seen=set()
    for r in rows(p.get("predictions")):
        r=obj(r);rid=label(r.get("id"));actual=label(r.get("actual"));pred=label(r.get("prediction"))
        if rid in seen or actual not in classes or pred not in classes:raise InputError("Invalid class or duplicate record")
        seen.add(rid);confusion[actual,pred]+=1
    data=[]
    for a,b in sorted(confusion):
        if a!=b:
            n=confusion[a,b];w=weights[a+"->"+b];data.append([a,b,n,w,n*w])
    data.sort(key=lambda r:(-r[-1],r[0],r[1]))
    error=sum(r[2] for r in data);severity=sum(r[4] for r in data)
    return output({"Predictions":len(seen),"Errors":error,"Total custom cost":rnd(severity),"Mean cost per prediction":div(severity,len(seen))},["Actual","Predicted","Errors","Unit severity","Total severity"],data,"User-supplied severity weights are planning values, not observed losses. This is multiclass error triage, not fairness certification.")

def quantile(p):
    low=number(p.get("q_low"),0.01,0.49);high=number(p.get("q_high"),0.51,0.99)
    groups=defaultdict(list);seen=set()
    def pin(y,q,t):
        return (t*(y-q) if y>=q else (1-t)*(q-y))
    for row in rows(p.get("forecasts")):
        r=obj(row);rid=label(r.get("id"));g=label(r.get("segment"));y=number(r.get("actual"));lo=number(r.get("low"));hi=number(r.get("high"))
        if rid in seen or lo>hi:raise InputError("Duplicate ID or reversed quantiles")
        seen.add(rid);groups[g].append((y,lo,hi))
    data=[]
    def summarize(g,values):
        n=len(values);coverage=sum(lo<=y<=hi for y,lo,hi in values)
        return [g,n,div(coverage,n),rnd(sum(hi-lo for y,lo,hi in values)/n),rnd(sum(pin(y,lo,low) for y,lo,hi in values)/n),rnd(sum(pin(y,hi,high) for y,lo,hi in values)/n)]
    all_values=[v for vs in groups.values() for v in vs]; overall=summarize("All",all_values)
    data.extend(summarize(g,v) for g,v in sorted(groups.items()))
    return output({"Nominal interval":rnd(high-low),"Empirical coverage":overall[2],"Mean width":overall[3]},["Segment","Count","Coverage","Width","Low pinball loss","High pinball loss"],data,"Evaluate supplied quantile forecasts, not a trained model. Nominal and empirical coverage differ on finite samples; use held-out data.")

def missing(p):
    feats=[label(f) for f in rows(p.get("features"),2)]
    if len(feats)>14 or len(set(feats))!=len(feats):raise InputError("Use 2–14 distinct feature names")
    data_rows=rows(p.get("records")); patterns=Counter(); vals=[]
    for r in data_rows:
        r=obj(r)
        if set(r)!=set(feats):raise InputError("Each row must contain exactly the declared feature keys")
        pat=tuple(f for f in feats if r[f] is None)
        for f in feats:
            v=r[f]
            if v is not None and (type(v) not in (str,int,float,bool) or (type(v)==str and len(v)>200) or (type(v) in (int,float) and not math.isfinite(v))):raise InputError("Use null or scalar feature values")
        vals.append(set(pat));patterns[pat]+=1
    data=[["Pattern",", ".join(pat) or "(complete)",count,div(count,len(vals))] for pat,count in patterns.most_common()]
    for a,b in combinations(feats,2):
        n=sum(a in v and b in v for v in vals)
        if n:data.append(["Co-missing pair",a+" + "+b,n,div(n,len(vals))])
    return output({"Rows":len(vals),"Missing patterns":len(patterns),"Incomplete rows":len(vals)-patterns[()]},["Type","Feature set","Count","Fraction"],data,"Only explicit JSON null counts as missing. Co-missing patterns reveal shared gaps; they do not establish MCAR/MAR/MNAR causes.")

def budget(p):
    total=integer(p.get("budget"),0,2000); groups=[];seen=set()
    for r in rows(p.get("strata")):
        r=obj(r);name=label(r.get("stratum"));pool=integer(r.get("unlabeled"),0,10000);w=number(r.get("priority"),0,100)
        if name in seen:raise InputError("Strata must be unique")
        seen.add(name);groups.append([name,pool,w,0])
    if len(groups)>100:raise InputError("Too many strata")
    remaining=min(total,sum(r[1] for r in groups if r[2]>0))
    # Allocate discretely with diminishing marginal priority; deterministic ties.
    for _ in range(remaining):
        candidates=[r for r in groups if r[3]<r[1] and r[2]>0]
        if not candidates:break
        pick=sorted(candidates,key=lambda r:(-r[2]/(1+r[3]),r[0]))[0];pick[3]+=1
    assigned=sum(r[3] for r in groups)
    return output({"Budget":total,"Assigned":assigned,"Unused":total-assigned},["Stratum","Available","Priority","Allocate","Remaining pool"],[[*r,r[1]-r[3]] for r in sorted(groups)],"Greedy diminishing priority allocation; not an optimal active-learning algorithm. Priority 0 excludes a stratum; no samples are sent or labeled.")

def abstain(p):
    samples=[];seen=set()
    for r in rows(p.get("predictions")):
        r=obj(r);rid=label(r.get("id"));conf=number(r.get("confidence"),0,1);correct=integer(r.get("correct"),0,1)
        if rid in seen:raise InputError("Prediction IDs must be unique")
        seen.add(rid);samples.append((conf,correct))
    thresholds=p.get("thresholds");thresholds=[number(t,0,1) for t in rows(thresholds)]
    if len(thresholds)>30 or len(set(thresholds))!=len(thresholds):raise InputError("Use up to 30 unique thresholds")
    maxrisk=number(p.get("max_error"),0,1);data=[]
    for t in sorted(thresholds):
        kept=[c for s,c in samples if s>=t]; accepted=len(kept);err=accepted-sum(kept);risk=div(err,accepted);eligible=bool(accepted and err/accepted<=maxrisk)
        data.append([t,accepted,div(accepted,len(samples)),err,risk,"Yes" if eligible else "No"])
    candidates=[r for r in data if r[-1]=="Yes"]
    best=max(candidates,key=lambda r:(r[1],-r[0])) if candidates else None
    return output({"Records":len(samples),"Best threshold":best[0] if best else None,"Accepted coverage":best[2] if best else None},["Threshold","Accepted","Coverage","Errors","Selective risk","Risk target met"],data,"Use labeled validation data; selecting thresholds on test data biases results. No guarantee of future risk.")

ENGINES={"cohort-gauge":cohort,"leak-sieve":leak,"retrieval-scorecard":retrieval,"error-taxonomy":error_taxonomy,"quantile-prism":quantile,"null-pattern-studio":missing,"label-budgeter":budget,"abstention-atelier":abstain}
def analyze(slug,p):
    if slug not in ENGINES:raise InputError("Unknown workflow")
    return ENGINES[slug](obj(p))
