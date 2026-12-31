"""Deterministic local learning tools. Validation is deliberately strict and bounded."""
import re, math, random, heapq
from collections import Counter, defaultdict
from datetime import date
from statistics import median, quantiles
from catalog import CATALOG

class InputError(ValueError): pass
def require(cond,msg):
    if not cond: raise InputError(msg)
def string(v,name,limit=20000):
    require(isinstance(v,str),f'{name} must be text.')
    require(0<len(v.strip())<=limit,f'{name} must contain 1–{limit} characters.')
    return v
def integer(v,name,lo=0,hi=1000000):
    require(not isinstance(v,bool),f'{name} must be an integer.')
    try:
        val=int(v)
        require(str(v).strip()==str(val) or (type(v) is int),f'{name} must be an integer.')
    except (ValueError,TypeError,OverflowError): raise InputError(f'{name} must be an integer.') from None
    require(lo<=val<=hi,f'{name} must be in {lo}–{hi}.')
    return val
def lines(v,name,cap=300):
    xs=[x.strip() for x in string(v,name).splitlines() if x.strip()]
    require(0<len(xs)<=cap,f'{name} must have 1–{cap} nonempty lines.')
    require(all(len(x)<=500 for x in xs),f'{name}: lines may not exceed 500 characters.')
    return xs
def parts(v,name,n,cap=300):
    x=[tuple(s.strip() for s in r.split('|')) for r in lines(v,name,cap)]
    require(all(len(p)==n and all(p) for p in x),f'{name} requires {n} nonempty fields separated by | on every line.')
    return x
def result(metrics,cols,rows,notes,chart=None):
    return {'metrics':metrics,'columns':cols,'rows':rows,'notes':notes,'chart':chart or []}
def citations(p):
    draft=string(p['draft'],'Draft')
    refs={}
    for a,b in parts(p['references'],'Reference inventory',2):
        n=integer(a,'Reference ID',1,9999)
        require(n not in refs,f'Duplicate reference {n}.')
        refs[n]=b
    found=[int(m) for m in re.findall(r'\[([0-9]{1,4})\]',draft)]
    require(len(found)<=500,'At most 500 simple citations allowed.')
    first=list(dict.fromkeys(found)); c=Counter(found)
    rows=[]; misses=set(first)-set(refs); uncited=set(refs)-set(first)
    for order,n in enumerate(first,1):
        vals=[]
        if n not in refs: vals.append('Missing record')
        if n!=order: vals.append(f'First-appearance expected [{order}]')
        rows.append([n,refs.get(n,'—'),c[n],order,'; '.join(vals) or 'OK'])
    for n in sorted(uncited): rows.append([n,refs[n],0,'—','Not cited'])
    return result({'Citations':len(found),'Unique cited':len(first),'Missing references':len(misses),'Uncited entries':len(uncited),'Out-of-order first appearances':sum(i!=n for i,n in enumerate(first,1))}, ['ID','Reference','Occurrences','First order','Review'], rows,['Recognizes only simple [n] markers with 1–4 digits; does not parse citation ranges or verify sources.'],[[str(n),v] for n,v in sorted(c.items())])
def interleave(p):
    seed=integer(p['seed'],'Seed')
    pool=defaultdict(list); rng=random.Random(seed)
    for t,q in parts(p['cards'],'Practice cards',2):
        pool[t].append(q)
    for v in pool.values(): rng.shuffle(v)
    n=sum(map(len,pool.values())); minimum=max(0,2*max(map(len,pool.values()))-n-1)
    h=[(-len(vals),rng.random(),k) for k,vals in pool.items()]
    heapq.heapify(h); seq=[]
    while h:
        count,_,topic=heapq.heappop(h)
        if seq and topic==seq[-1][0] and h:
            nc,_,nt=heapq.heappop(h)
            heapq.heappush(h,(count,rng.random(),topic))
            count,topic=nc,nt
        seq.append((topic,pool[topic].pop()))
        if count<-1: heapq.heappush(h,(count+1,rng.random(),topic))
    repeats=sum(a[0]==b[0] for a,b in zip(seq,seq[1:]))
    return result({'Cards':n,'Topics':len(pool),'Adjacent repeats':repeats,'Unavoidable minimum':minimum}, ['Position','Topic','Prompt','Repeated previous?'],[[i,t,q,'Yes' if i>1 and t==seq[i-2][0] else 'No'] for i,(t,q) in enumerate(seq,1)],['Greedy max-remaining selection avoids the immediately preceding topic whenever an alternative exists. This is a practice ordering tool, not a learning-outcome predictor.'], [[t,v] for t,v in sorted(Counter(t for t,q in seq).items())])
DIM=['M','L','T','I','K','N','J']
def dimension(v,name):
    counts=Counter()
    for sym,e in parts(v,name,2,60):
        require(sym in DIM,f'Unknown dimension {sym}; use M, L, T, I, K, N, J.')
        counts[sym]+=integer(e,'Exponent',-20,20)
    return counts
def formula(p):
    l=dimension(p['left'],'Left units'); r=dimension(p['right'],'Right units')
    rows=[[s,l[s],r[s],l[s]-r[s],'Match' if l[s]==r[s] else 'Mismatch'] for s in DIM]
    mismatches=sum(x[3]!=0 for x in rows)
    return result({'Matching dimensions':7-mismatches,'Mismatch count':mismatches,'Equivalent':'Yes' if not mismatches else 'No'},['Base dimension','Left exponent','Right exponent','Residual','Check'],rows,['M mass; L length; T time; I current; K temperature; N amount; J luminous intensity. Exponents add across repeated factors. Matching dimensions does not establish correctness of an equation.'],[[s,abs(l[s]-r[s])] for s in DIM])
def shuffled(cards,seed):
    result=list(cards); rng=random.Random(seed); rng.shuffle(result); return result
def blueprint(p):
    targets={}
    for topic,skill,pct in parts(p['targets'],'Targets',3,100):
        key=(topic,skill); require(key not in targets,'Duplicate topic/skill target.')
        targets[key]=integer(pct,'Target percent',0,100)
    require(sum(targets.values())==100,'Target percentages must sum to 100.')
    actual=Counter(); ids=set()
    for q,t,s,v in parts(p['questions'],'Questions',4):
        require(q not in ids,'Duplicate question ID.'); ids.add(q)
        actual[(t,s)]+=integer(v,'Question points',1,10000)
    tot=sum(actual.values()); rows=[]
    for t,s in sorted(set(targets)|set(actual)):
        key=(t,s); n=actual[key]; pct=100*n/tot; target=targets.get(key,0)
        rows.append([t,s,target,n,round(pct,2),round(pct-target,2),'Missing' if target>0 and not n else ('Unplanned' if key not in targets else ('On target' if abs(pct-target)<1e-9 else 'Review'))])
    return result({'Total points':tot,'Questions':len(ids),'Missing categories':sum(v>0 and not actual[k] for k,v in targets.items()),'Unplanned categories':len(set(actual)-set(targets))},['Topic','Skill','Target %','Points','Actual %','Difference pp','Coverage'],rows,['Percentages are computed from question point allocations, not student results. Targets may be freely edited.'],[[f'{t} — {s}',round(100*actual[(t,s)]/tot,2)] for t,s in sorted(set(targets)|set(actual))])
HANDLERS={
    'citation-order': citations,
    'recall-interleave': interleave,
    'formula-balance': formula,
    'question-blueprint': blueprint
}
def analyze(slug,payload):
    require(slug in HANDLERS,'Unknown workflow.')
    require(type(payload) is dict,'Body must be a JSON object.')
    fields={field[0] for field in CATALOG[slug]['fields']}
    require(set(payload)==fields,'Supply exactly the fields shown in the form.')
    return HANDLERS[slug](payload)
