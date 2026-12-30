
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
    unique(d['plans'],'sku'); plans={r['sku']:r for r in d['plans']}
    seen=set(); assigned=Counter(); inactive=Counter()
    for r in d['assignments']:
        if r['sku'] not in plans: raise Invalid('Assignment uses unknown SKU')
        pair=(r['sku'],r['user'])
        if pair in seen: raise Invalid('Duplicate license assignment')
        seen.add(pair);assigned[r['sku']]+=1
        if r['active']=='no':inactive[r['sku']]+=1
    rows=[]; over=unused=0; stranded=D(0)
    for sku,p in plans.items():
        n=p['purchased']; a=assigned[sku]; excess=max(a-n,0); slack=max(n-a,0); over+=excess;unused+=slack;cost=money(p['price']*(slack+min(inactive[sku],max(0,n-slack))))
        stranded+=cost
        rows.append([sku,n,a,inactive[sku],excess,slack,fmt(cost)])
    return result([('Excess seats',over),('Unused seats',unused),('Unused/inactive cost estimate',fmt(stranded))],['SKU','Purchased','Assigned','Inactive','Excess','Unused','Est. cost'],rows,'Cost estimate counts unused purchased seats and inactive purchased allocations without double counting; no billing changes are made.')
