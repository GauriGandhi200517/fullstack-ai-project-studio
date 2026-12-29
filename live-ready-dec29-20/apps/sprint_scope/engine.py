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
    obj(req,['rows','capacity','buffer'],'Sprint backlog')
    cap=integer(req['capacity'],1,200,'Capacity'); buf=integer(req['buffer'],0,50,'Reserve buffer')
    usable=cap*(100-buf)//100; rows=[]
    for idx,item in enumerate(array(req['rows'],1,50,'Stories')):
        obj(item,['title','points','tier'],'Story')
        rows.append({'title':string(item['title'],'Story title'),'points':integer(item['points'],1,100,'Story points'),'tier':enum(item['tier'],['Must','Should','Could'],'Priority'),'position':idx})
    order=sorted(rows,key=lambda item:({'Must':0,'Should':1,'Could':2}[item['tier']],item['position']))
    remaining=usable; current=[]; spill=[]
    for r in order:
        if r['points']<=remaining:
            current.append(r); remaining-=r['points']
        else:
            spill.append(dict(r,reason='Story larger than usable sprint' if r['points']>usable else 'Not enough remaining capacity'))
    next_remaining=usable; next_items=[]; later=[]
    for r in spill:
        if r['points']<=next_remaining:
            next_items.append(r);next_remaining-=r['points']
        else: later.append(r)
    return {'capacity':cap,'usable':usable,'reserved':cap-usable,'committed':usable-remaining,'remaining':remaining,'current':current,'next':next_items,'later':later,'must_spill':sum(r['tier']=='Must' for r in spill),'total_points':sum(r['points'] for r in rows)}
