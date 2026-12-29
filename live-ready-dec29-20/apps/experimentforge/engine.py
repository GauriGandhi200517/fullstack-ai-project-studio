"""Seeded randomized blocks for simulated A/B research planning."""
import random
from collections import Counter
from .common import *
def analyze(payload):
    p=obj(payload,['seed','ratio','units'],'Request')
    seed=num(p['seed'],'Random seed',0,2**31-1,True);ratio=num(p['ratio'],'Percent treatment',1,99,True)/100
    rs=rows(p['units'],'Units',2,120);blocks={};names=[]
    for r in rs:
        r=obj(r,['unit','block'],'Unit');unit=txt(r['unit'],'Unit ID');block=txt(r['block'],'Block')
        names.append(unit.casefold());blocks.setdefault(block,[]).append(unit)
    distinct(names,'Unit IDs')
    if len(blocks)>20:raise ValidationError('Maximum 20 blocks')
    rng=random.Random(seed);assign=[];tbl=[]
    for block,units in sorted(blocks.items()):
        units=sorted(units);rng.shuffle(units)
        n=len(units);n_a=int(n*ratio+.5)
        if n>=2:n_a=max(1,min(n-1,n_a))
        for i,u in enumerate(units):assign.append([u,block,'Treatment' if i<n_a else 'Control'])
        tbl.append([block,n,n_a,n-n_a])
    assign.sort(key=lambda r:(r[1],r[0]));a=sum(r[2]=='Treatment' for r in assign);n=len(assign)
    return {'metrics':[{'label':'Units allocated','value':n},{'label':'Treatment','value':a},{'label':'Control','value':n-a}],'chart':{'title':'Groups by block · treatment / control','items':[{'label':f'{r[0]} / T','value':r[2]} for r in tbl]+[{'label':f'{r[0]} / C','value':r[3]} for r in tbl]},'columns':['Unit ID','Block','Group'],'table':assign,'insights':[f'Seed {seed}; target treatment {ratio*100:g}%, actual {a/n*100:.1f}%. Results reproducible using same inputs.', 'Treatment count rounded per block, constrained so blocks of ≥2 contain both groups. Single-unit blocks may contain one group only.', 'Simulation only. No sample-size or causal validity guarantee; no human subject allocation or ethical approval workflow.']}
