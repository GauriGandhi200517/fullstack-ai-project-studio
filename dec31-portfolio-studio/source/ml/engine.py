"""Small transparent model experiments. No external calls, data persistence or training APIs."""
import math, re, collections
class InputError(ValueError): pass

def fail(msg): raise InputError(msg)
def num(x,lo=-10000,hi=10000):
    if type(x) not in (float,int) or not math.isfinite(x) or not lo<=x<=hi: fail(f'Number must be in [{lo}, {hi}]')
    return float(x)
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi: fail(f'Integer must be in [{lo}, {hi}]')
    return x
def seq(x,lo=1,hi=100):
    if type(x) is not list or not lo<=len(x)<=hi: fail(f'List must contain {lo}–{hi} entries')
    return x
def label(x):
    if type(x) is not str or not x.strip() or len(x)>80: fail('Labels must be 1–80 characters')
    return x.strip()
def obj(x,keys):
    if type(x) is not dict or set(x)!=set(keys): fail('Expected fields: '+', '.join(keys))
    return x
def rnd(x): return round(x,6)
def point(x): return tuple(num(v,-1000,1000) for v in seq(x,2,2))
def distance(a,b): return math.dist(a,b)
def result(metrics,columns,rows,notes,chart=None):
    return dict(metrics=metrics,columns=columns,rows=rows,notes=notes,chart=chart or {})

def rank_blend(p):
    obj(p,['lists','constant']); k=num(p['constant'],1,100)
    rankings=seq(p['lists'],2,8); scores=collections.defaultdict(float); occurrences=collections.Counter()
    for source in rankings:
        seen=set()
        for i,item in enumerate(seq(source,1,80),1):
            item=label(item)
            if item in seen: fail('Each source list must contain distinct items')
            seen.add(item);scores[item]+=1/(k+i);occurrences[item]+=1
    ranking=sorted(scores,key=lambda x:(-scores[x],x));rows=[[i+1,item,rnd(scores[item]),occurrences[item]] for i,item in enumerate(ranking)]
    return result({'Unique items':len(ranking),'Winning item':ranking[0],'Top score':rnd(scores[ranking[0]])},['Rank','Item','RRF score','Lists present'],rows,'RRF sums 1/(constant + rank), using one-based ranks. Missing items contribute zero. Lexical ties are deterministic; scores are not probabilities.',{'kind':'bars','labels':ranking[:12],'values':[rnd(scores[x]) for x in ranking[:12]],'title':'Fused recommendations'})



def tokens(s):
    if type(s) is not str or len(s)>600: fail('Text must be 0–600 characters')
    return re.findall(r'[A-Za-z0-9]+',s.lower())
def text_bayes(p):
    obj(p,['training','text','alpha']); alpha=num(p['alpha'],0.05,10);train=seq(p['training'],2,60); counts=collections.defaultdict(collections.Counter); n_docs=collections.Counter(); vocabulary=set()
    for row in train:
        obj(row,['text','class']); c=label(row['class']); ts=tokens(row['text']);
        if not ts: fail('Training documents need at least one alphanumeric token')
        n_docs[c]+=1;counts[c].update(ts);vocabulary.update(ts)
    if not 2<=len(n_docs)<=10: fail('Use 2–10 training labels')
    test=collections.Counter(tokens(p['text']));known={t:v for t,v in test.items() if t in vocabulary};scores={};n=len(train)
    for c in n_docs:
        denom=sum(counts[c].values())+alpha*len(vocabulary)
        scores[c]=math.log(n_docs[c]/n)+sum(v*math.log((counts[c][t]+alpha)/denom) for t,v in known.items())
    peak=max(scores.values());weights={c:math.exp(v-peak) for c,v in scores.items()};normal=sum(weights.values());order=sorted(scores,key=lambda c:(-scores[c],c)); rows=[[c,n_docs[c],rnd(scores[c]),rnd(weights[c]/normal)] for c in order]
    return result({'Prediction':order[0],'Vocabulary':len(vocabulary),'Unknown tokens':sum(v for t,v in test.items() if t not in vocabulary)},['Class','Training docs','Log score','Normalized weight'],rows,'Multinomial naive Bayes with empirical class priors and additive smoothing. Unknown tokens are ignored. Weights are normalized model scores, not validated calibrated probabilities.',{'kind':'bars','title':'Class score weights','labels':order,'values':[rnd(weights[c]/normal) for c in order]})

def cluster_steps(p):
    obj(p,['points','centroids','iterations']);data=[point(x) for x in seq(p['points'],2,120)];cent=[point(x) for x in seq(p['centroids'],1,8)];steps=integer(p['iterations'],1,30)
    if len(cent)>len(data) or len(set(cent))<len(cent): fail('Use distinct centroids, no more than points')
    rows=[]
    for step in range(1,steps+1):
        groups=[[] for _ in cent]
        for pt in data: groups[min(range(len(cent)),key=lambda i:(distance(pt,cent[i]),i))].append(pt)
        new=[tuple(sum(p[i] for p in g)/len(g) for i in range(2)) if g else cent[j] for j,g in enumerate(groups)]
        # Report post-update assigned-cluster SSE, then may reassign next iteration.
        sse=sum(distance(pt,new[j])**2 for j,g in enumerate(groups) for pt in g)
        rows.append([step,rnd(sse),sum(not g for g in groups),'; '.join(f'({rnd(x)}, {rnd(y)})' for x,y in new)])
        moved=max(distance(a,b) for a,b in zip(cent,new));cent=new
        if moved<1e-9:break
    final=[[x,y,f'Cluster {min(range(len(cent)),key=lambda i:(distance((x,y),cent[i]),i))+1}'] for x,y in data]
    final_sse=sum(min(distance(pt,c)**2 for c in cent) for pt in data)
    return result({'Iterations':len(rows),'Final SSE':rnd(final_sse),'Clusters':len(cent)},['Step','Post-update SSE','Empty clusters','Updated centroids'],rows,'Lloyd k-means with supplied starting centroids. Empty clusters retain their previous centroid; ties use first centroid. Final SSE uses nearest final centroid; no guarantee of a global optimum.',{'kind':'scatter','title':'Final clusters and centers','points':final+[[*c,f'Center {i+1}'] for i,c in enumerate(cent)]})



def conformal_band(p):
    obj(p,['calibration','predictions','alpha']); a=num(p['alpha'],0.01,0.8);res=[]
    for row in seq(p['calibration'],2,120):
        obj(row,['actual','predicted']);res.append(abs(num(row['actual'])-num(row['predicted'])))
    n=len(res);rank=math.ceil((n+1)*(1-a)-1e-12)
    if rank>n: fail('Requested coverage requires more calibration points for a finite interval')
    q=sorted(res)[rank-1];preds=[num(x) for x in seq(p['predictions'],1,80)];rows=[[i+1,v,rnd(v-q),rnd(v+q)] for i,v in enumerate(preds)]
    return result({'Nominal coverage':rnd(1-a),'Residual rank':rank,'Half-width':rnd(q)},['Prediction','Center','Lower','Upper'],rows,'Split conformal absolute residual interval uses ceil((n+1)(1−alpha))-th smallest calibration residual. Marginal coverage depends on exchangeability and separate pre-trained predictor; no guarantee per subgroup or under distribution shift. No predictor is trained here.',{'kind':'bands','title':'Constructed prediction bands','values':[[r[2],r[1],r[3]] for r in rows[:20]]})

FUNCTIONS={
    'rank-blend': rank_blend,
    'text-bayes': text_bayes,
    'cluster-steps': cluster_steps,
    'conformal-band': conformal_band
}
def analyze(slug,payload):
    if slug not in FUNCTIONS: fail('Unknown experiment')
    return FUNCTIONS[slug](payload)
