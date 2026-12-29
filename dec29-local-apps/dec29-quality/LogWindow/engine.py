import csv, io, math
from decimal import Decimal, InvalidOperation
def exact(p,keys):
    if not isinstance(p,dict) or set(p)!=set(keys): raise ValueError('Unexpected fields')
def number(p,k,lo,hi,integer=False):
    x=p[k]
    if type(x) not in (float,int) or not math.isfinite(x) or not lo<=x<=hi or integer and int(x)!=x: raise ValueError(k)
    return int(x) if integer else float(x)
def csv_table(text,expected=None):
    if not isinstance(text,str) or len(text)>70000:raise ValueError('CSV size')
    try: rows=list(csv.reader(io.StringIO(text),strict=True))
    except csv.Error as exc: raise ValueError('Malformed CSV') from exc
    if not rows or not 1<=len(rows[0])<=20 or len(rows)>1001:raise ValueError('CSV dimensions')
    h=[v.strip() for v in rows[0]]
    if any(not v or len(v)>80 for v in h) or len(h)!=len(set(h)) or (expected and h!=expected):raise ValueError('CSV header')
    data=rows[1:]
    if not data or any(len(r)!=len(h) or any(len(v)>500 for v in r) for r in data):raise ValueError('CSV row')
    return h,data
def uint(v,maximum):
    if not isinstance(v,str) or not v.isascii() or not v.isdecimal() or len(v)>16:raise ValueError('Nonnegative integer required')
    i=int(v)
    if i>maximum:raise ValueError('Integer too large')
    return i
def out(summary,metrics,rows,bars=None):
    return {'summary':summary,'metrics':[{'label':k,'value':v} for k,v in metrics],'rows':rows,'bars':bars or []}
from datetime import datetime,timezone
import statistics
def analyze(p):
    exact(p,('csv','bucket_minutes','baseline_buckets','burst_multiplier','min_count'))
    step=60*number(p,'bucket_minutes',1,60,True); n=number(p,'baseline_buckets',1,12,True)
    multiplier=number(p,'burst_multiplier',1.1,20); minimum=number(p,'min_count',1,1000000,True)
    _,data=csv_table(p['csv'],['timestamp','count'])
    buckets={}
    for stamp,cnt in data:
        if not stamp.endswith('Z'):raise ValueError('UTC Z required')
        t=datetime.fromisoformat(stamp[:-1]+'+00:00')
        if not 2000<=t.year<=2100:raise ValueError('Date range')
        key=int(t.timestamp())//step*step
        buckets[key]=buckets.get(key,0)+uint(cnt,1000000)
    lo,hi=min(buckets),max(buckets)
    if (hi-lo)//step>200:raise ValueError('Window too wide')
    history=[];rows=[];bars=[];flagged=0
    for k in range(lo,hi+step,step):
        value=buckets.get(k,0); baseline=statistics.median(history[-n:]) if len(history)>=n else None
        burst=baseline is not None and value>=minimum and (baseline==0 or value>=baseline*multiplier)
        flagged+=int(burst)
        stamp=datetime.fromtimestamp(k,timezone.utc).strftime('%H:%M %d %b')
        rows.append([stamp,value,baseline if baseline is not None else 'Warming up','Burst' if burst else 'Normal' if baseline is not None else 'Warm-up'])
        bars.append({'label':stamp,'value':value,'flag':burst})
        history.append(value)
    return out('Peak and burst counts are computed from the supplied synthetic log aggregates only.', [('Total events',sum(history)),('Peak bucket',max(history)),('Burst buckets',flagged)],rows,bars)
