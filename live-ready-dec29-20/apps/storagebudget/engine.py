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
    exact(p,('csv','retention_days','growth_gib_day','forecast_days','budget_gib'))
    retain=number(p,'retention_days',0,36500,True);growth=number(p,'growth_gib_day',0,1000000);days=number(p,'forecast_days',0,3650,True);budget=number(p,'budget_gib',0,10000000000)
    _,data=csv_table(p['csv'],['category','size_bytes','age_days'])
    cats={}
    for label,size,age in data:
        label=label.strip()
        if not 1<=len(label)<=80:raise ValueError('Category required')
        size=uint(size,10**15);age=uint(age,36500)
        stats=cats.setdefault(label,[0,0,0]);stats[0]+=1;stats[1]+=size;stats[2]+=size if age<=retain else 0
    G=1024**3
    current=sum(x[1] for x in cats.values())/G; remaining=sum(x[2] for x in cats.values())/G; projection=remaining+growth*days
    rows=[[k,v[0],round(v[1]/G,3),round(v[2]/G,3),round((v[1]-v[2])/G,3)] for k,v in sorted(cats.items())]
    return out(f'Projected headroom {budget-projection:+.3f} GiB. Review candidates only; no files are read or deleted.', [('Current GiB',f'{current:.3f}'),('Review GiB',f'{current-remaining:.3f}'),('Projected GiB',f'{projection:.3f}')],rows,[{'label':k,'value':round(v[1]/G,3),'flag':v[1]>v[2]} for k,v in sorted(cats.items())])
