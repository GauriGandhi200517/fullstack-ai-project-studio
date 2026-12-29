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
def analyze(p):
    exact(p,('stable_requests','stable_errors','candidate_requests','candidate_errors','min_sample','max_increase_pp','stage'))
    sr=number(p,'stable_requests',1,100000000,True);se=number(p,'stable_errors',0,sr,True)
    cr=number(p,'candidate_requests',1,100000000,True);ce=number(p,'candidate_errors',0,cr,True)
    minimum=number(p,'min_sample',1,100000000,True);limit=number(p,'max_increase_pp',0,100)
    stage=number(p,'stage',0,100,True);schedule=[0,5,10,25,50,100]
    if stage not in schedule:raise ValueError('Current stage must be one of 0,5,10,25,50,100.')
    stable=100*se/sr;candidate=100*ce/cr;increase=candidate-stable
    decision='Hold • insufficient samples' if min(sr,cr)<minimum else 'Hold • error regression' if increase>limit+1e-10 else 'Review for next stage' if stage<100 else 'Review completion'
    nxt=schedule[schedule.index(stage)+1] if stage<100 else 100
    rows=[[v,'Completed' if v<stage else 'Current' if v==stage else 'Next review' if v==nxt and decision.startswith('Review') else 'Pending'] for v in schedule]
    return out(f'{decision}. Advisory only; the app never deploys software or changes traffic.', [('Stable error',f'{stable:.3f}%'),('Candidate error',f'{candidate:.3f}%'),('Difference',f'{increase:+.3f} pp')],rows,[{'label':'Stable','value':round(stable,3),'flag':False},{'label':'Candidate','value':round(candidate,3),'flag':increase>limit+1e-10}])
