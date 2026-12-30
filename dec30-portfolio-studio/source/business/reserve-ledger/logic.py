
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
    unique(d['budgets'],'center');unique(d['requisitions'],'ref');unique(d['events'],'event')
    budgets={r['center']:money(r['budget']) for r in d['budgets']};reqs={r['ref']:r for r in d['requisitions']};posted=defaultdict(lambda:D(0));released=defaultdict(lambda:D(0));spent=defaultdict(lambda:D(0));open_res=defaultdict(lambda:D(0))
    for e in d['events']:
        key=e['ref']
        if key not in reqs or e['amount']<=0:raise Invalid('Unknown requisition or invalid event amount')
        target=posted if e['type']=='posted' else released;target[key]+=money(e['amount'])
    for key,r in reqs.items():
        center=r['center']; approved=money(r['approved'])
        if center not in budgets or approved<=0:raise Invalid('Unknown cost center or invalid approved amount')
        remaining=approved-posted[key]-released[key]
        if remaining<0:raise Invalid('Posted and released amount exceeds approval')
        spent[center]+=posted[key];open_res[center]+=remaining
    rows=[];over=0;available=D(0)
    for c,limit in budgets.items():
        left=limit-spent[c]-open_res[c];available+=left;over+=left<0;rows.append([c,fmt(limit),fmt(spent[c]),fmt(open_res[c]),fmt(left),'Overcommitted' if left<0 else 'Within authority'])
    return result([('Posted spend',fmt(sum(spent.values(),D(0)))),('Open reservations',fmt(sum(open_res.values(),D(0)))),('Remaining authority',fmt(available)),('Overcommitted centers',over)],['Cost center','Budget','Posted','Reserved','Available','Status'],rows,'Committed amounts remain reserved until posted or released; posted spend and open reservations are disjoint. No procurement approval is performed.')
