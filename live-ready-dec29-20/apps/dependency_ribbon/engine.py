from collections import defaultdict, deque
from datetime import date
class Invalid(ValueError): pass
def obj(value,keys,label):
    if type(value) is not dict or set(value)!=set(keys): raise Invalid(f'{label}: expected fields {", ".join(keys)}')
    return value
def array(value,lo,hi,label):
    if type(value) is not list or not lo<=len(value)<=hi: raise Invalid(f'{label}: expected {lo}–{hi} items')
    return value
def string(value,label,limit=80):
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit or any(ord(c)<32 for c in value): raise Invalid(f'{label}: enter 1–{limit} printable characters')
    return value.strip()
def integer(value,lo,hi,label):
    if type(value) is not int or not lo<=value<=hi: raise Invalid(f'{label}: enter a whole number from {lo} to {hi}')
    return value
def enum(value,options,label):
    if value not in options: raise Invalid(f'{label}: choose {", ".join(options)}')
    return value
def unique_ids(rows,field='id'):
    ids=[r[field] for r in rows]
    if len(set(ids))!=len(ids): raise Invalid(f'Duplicate {field} values must be renamed')
    return ids

def calculate(req):
    obj(req,['rows'],'Project')
    rows=[]
    for item in array(req['rows'],1,40,'Tasks'):
        obj(item,['id','name','duration','deps'],'Task')
        rows.append({'id':string(item['id'],'Task ID',24),'name':string(item['name'],'Task name'),'duration':integer(item['duration'],1,365,'Duration'),'deps':[string(v,'Prerequisite ID',24) for v in array(item['deps'],0,39,'Prerequisites')]})
    ids=unique_ids(rows); by={r['id']:r for r in rows}; edges=defaultdict(list); indeg={}
    for r in rows:
        if len(set(r['deps']))!=len(r['deps']): raise Invalid('Repeated prerequisites are not allowed')
        if r['id'] in r['deps']: raise Invalid('A task cannot depend on itself')
        if any(dep not in by for dep in r['deps']): raise Invalid(f'Unknown prerequisite on {r["id"]}')
        indeg[r['id']]=len(r['deps'])
        for dep in r['deps']: edges[dep].append(r['id'])
    ready=deque(t for t in ids if indeg[t]==0); order=[]; early={}; finish={}
    while ready:
        k=ready.popleft(); order.append(k); early[k]=max([finish[v] for v in by[k]['deps']] or [0]); finish[k]=early[k]+by[k]['duration']
        for nxt in edges[k]:
            indeg[nxt]-=1
            if indeg[nxt]==0: ready.append(nxt)
    if len(order)!=len(ids): raise Invalid('Dependency cycle detected. Remove circular prerequisites.')
    horizon=max(finish.values()); late_start={}; late_finish={}
    for k in reversed(order):
        late_finish[k]=min([late_start[v] for v in edges[k]] or [horizon]); late_start[k]=late_finish[k]-by[k]['duration']
    timeline=[dict(by[k],early=early[k],finish=finish[k],late=late_start[k],slack=late_start[k]-early[k],critical=late_start[k]==early[k]) for k in order]
    return {'duration':horizon,'critical':sum(r['critical'] for r in timeline),'flexible':sum(not r['critical'] for r in timeline),'timeline':timeline}
