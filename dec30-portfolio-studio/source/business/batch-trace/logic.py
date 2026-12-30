
from decimal import Decimal, ROUND_HALF_UP
from datetime import date as Date, datetime, timedelta
from collections import Counter, defaultdict
import json,math,re
from pathlib import Path
D=Decimal
CONFIG=json.loads(Path(__file__).with_name('config.json').read_text())
class Invalid(ValueError):pass
def date(s):
    if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):raise Invalid('Invalid date')
    try:
        v=Date.fromisoformat(s)
        if not 1900<=v.year<=2100:raise Invalid('Date out of range')
        return v
    except ValueError:raise Invalid('Invalid date')
def dt(s):
    if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}',s):raise Invalid('Invalid UTC date/time')
    try:
        x=datetime.fromisoformat(s)
        if not 1900<=x.year<=2100:raise Invalid('Date out of range')
        return x
    except ValueError:raise Invalid('Invalid UTC date/time')
def money(v):return D(v).quantize(D('.01'),rounding=ROUND_HALF_UP)
def fmt(v):return format(money(v),'.2f')
def unique(rows,key):
    if len({r[key] for r in rows})!=len(rows):raise Invalid('Duplicate '+key)
def result(metrics,headers,rows,note):
    return {'metrics':[{'label':a,'value':b} for a,b in metrics],'headers':headers,'rows':rows,'note':note}
def normalize(data):
    if not isinstance(data,dict) or set(data)!={s['name'] for s in CONFIG['sections']}:raise Invalid('Unexpected sections')
    result={}
    for section in CONFIG['sections']:
        name=section['name']; rows=data[name]
        minimum=1 if name in ('settings','obligations','plans','headers','lines','tasks','invoices','payments','claims','counts','tickets','budgets','requisitions','lots') else 0
        if not isinstance(rows,list) or not minimum<=len(rows)<=section['max_rows']:raise Invalid('Invalid number of rows in '+name)
        fixed=[]
        for row in rows:
            fields=section['fields']
            if not isinstance(row,dict) or set(row)!={f['name'] for f in fields}:raise Invalid('Unexpected field in '+name)
            cleaned={}
            for f in fields:
                val=row[f['name']];k=f['kind'];label=f['label']
                if k in ('number','int'):
                    if isinstance(val,bool) or not isinstance(val,(int,float,str)) or len(str(val))>24:raise Invalid('Invalid '+label)
                    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',str(val)):raise Invalid('Nonnegative number required for '+label)
                    num=D(str(val))
                    if num>D('1000000') or -num.as_tuple().exponent>4 or (k=='int' and num!=num.to_integral_value()):raise Invalid('Number out of range for '+label)
                    cleaned[f['name']]=int(num) if k=='int' else num
                else:
                    if not isinstance(val,str) or len(val)>180 or any(ord(c)<32 for c in val):raise Invalid('Invalid '+label)
                    v=val.strip()
                    if k not in ('optional','optional_date') and not v:raise Invalid('Missing '+label)
                    if k=='choice' and v not in f['options']:raise Invalid('Invalid '+label)
                    if k in ('date','optional_date') and v:date(v)
                    if k=='datetime':dt(v)
                    cleaned[f['name']]=v
            fixed.append(cleaned)
        result[name]=fixed
    return result
def run(data):
    return analyze(normalize(data))

def analyze(d):
    unique(d['lots'],'id');lots={r['id']:r for r in d['lots']};target=d['settings'][0]['target']
    if target not in lots:raise Invalid('Trace target is not registered')
    graph=defaultdict(list);used=Counter();pairs=set();incoming=Counter()
    for u in d['uses']:
        a,b=u['source'],u['dest'];pair=(a,b)
        if a not in lots or b not in lots or a==b or u['qty']<=0 or pair in pairs:raise Invalid('Invalid, duplicate, or unknown consumption link')
        pairs.add(pair);graph[a].append(b);used[a]+=u['qty'];incoming[b]+=1
    if any(used[k]>lots[k]['produced'] for k in used):raise Invalid('Consumption exceeds stated produced units')
    temporary=set();complete=set()
    def visit(k):
        if k in temporary:raise Invalid('Lot genealogy has a cycle')
        if k in complete:return
        temporary.add(k)
        for child in graph[k]:visit(child)
        temporary.remove(k);complete.add(k)
    for k in lots:visit(k)
    distances={target:0};q=[target]
    for k in q:
        for child in graph[k]:
            if child not in distances:distances[child]=distances[k]+1;q.append(child)
    rows=[]
    for k,r in lots.items():
        depth=distances.get(k);status='Source' if depth==0 else ('Direct' if depth==1 else ('Indirect' if depth is not None else 'Not linked'))
        rows.append([k,r['part'],r['produced'],used[k],depth if depth is not None else '—',status])
    return result([('Direct downstream',sum(v==1 for v in distances.values())),('Indirect downstream',sum(v>=2 for v in distances.values())),('Source lot remaining',lots[target]['produced']-used[target])],['Lot','Part','Produced','Consumed','Trace distance','Relationship'],rows,'Relationship is based only on submitted lot links. A trace indicates possible exposure; this is not a recall decision or safety certification.')
