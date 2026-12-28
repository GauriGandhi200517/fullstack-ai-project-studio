def metric(label,value): return dict(label=label,value=value)
def section(title,headers,rows): return dict(title=title,headers=headers,rows=rows)
def report(metrics,summary,sections): return dict(metrics=[metric(*m) for m in metrics],summary=summary,sections=sections)
def bounded_text(v,label,maxlen=120):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:raise ValueError(f'{label} must be non-empty text, max {maxlen} chars')
    return v.strip()
def integer(v,label,lo=0,hi=10000):
    if type(v) is not int or not lo<=v<=hi:raise ValueError(f'{label} must be integer {lo}–{hi}')
    return v
def require(v,keys):
    if not isinstance(v,dict) or set(v)!=set(keys):raise ValueError('Unexpected or missing fields; use demo structure')
    return v

import math
def pct(vals,p):
    vals=sorted(vals);return vals[max(0,math.ceil(p*len(vals))-1)]
def parse(items):
    if not isinstance(items,list) or not 1<=len(items)<=1000:raise ValueError('Each sample requires 1–1000 requests')
    routes={}
    for i in items:
        require(i,['route','ms','ok']);r=bounded_text(i['route'],'route',100);t=i['ms']
        if type(t) not in (int,float) or not math.isfinite(t) or not 0.1<=t<=120000 or type(i['ok']) is not bool:raise ValueError('ms must be 0.1–120000 and ok a boolean')
        routes.setdefault(r,[]).append((t,i['ok']))
    if len(routes)>100:raise ValueError('At most 100 routes')
    return routes
def analyze(v):
    require(v,['threshold_percent','baseline','candidate']);threshold=integer(v['threshold_percent'],'threshold_percent',0,1000)
    base,cand=parse(v['baseline']),parse(v['candidate']);rows=[];regressions=0
    for route in sorted(set(base)|set(cand)):
        a,b=base.get(route,[]),cand.get(route,[])
        if a and b:
            x=pct([t for t,_ in a],.95);y=pct([t for t,_ in b],.95);delta=100*(y-x)/x;flag='Regression' if delta>threshold else 'Within threshold';regressions+=delta>threshold
            rows.append([route,len(a),len(b),x,y,f'{delta:+.1f}%',flag])
        else:rows.append([route,len(a),len(b),'—','—','—','Unpaired'])
    flat=[z for arr in cand.values() for z in arr];fail=sum(not ok for _,ok in flat);p50=pct([t for t,_ in flat],.5)
    return report([('Candidate p50',f'{p50} ms'),('Regressions',regressions),('Failure rate',f'{round(100*fail/len(flat),1)}%')],f'Nearest-rank p95 for paired routes; regression means candidate p95 exceeds baseline by more than {threshold}%. Tiny samples are illustrative only.',[section('Route comparison',['Route','Baseline n','Candidate n','Base p95 ms','New p95 ms','Delta','Flag'],rows)])
