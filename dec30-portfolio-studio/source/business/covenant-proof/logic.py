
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
    asof=date(d['settings'][0]['as_of']); unique(d['obligations'],'ref')
    counts=Counter(); out=[]
    for r in d['obligations']:
        due=date(r['due']); done=date(r['completed']) if r['completed'] else None
        if done and done>asof: raise Invalid('Completion cannot be after the review date')
        if r['accepted']=='yes' and (not r['evidence'] or not done): raise Invalid('Accepted obligation requires evidence and completion date')
        if r['accepted']=='yes':
            status='Accepted late' if done>due else 'Accepted on time'
        elif due<asof: status='Overdue'
        elif done and r['evidence']: status='Awaiting acceptance'
        else: status='Open'
        counts[status]+=1
        out.append([r['ref'],r['deliverable'],r['due'],r['evidence'] or 'Missing',status,max(0,((done if r['accepted']=='yes' else asof)-due).days)])
    return result([('Accepted',counts['Accepted on time']+counts['Accepted late']),('Overdue',counts['Overdue']),('Awaiting acceptance',counts['Awaiting acceptance'])],['Reference','Deliverable','Deadline','Evidence','Status','Days late'],out,'Evidence references are supplied by the reviewer; this tool does not authenticate files or contracts.')
