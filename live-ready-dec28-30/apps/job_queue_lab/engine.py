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

import heapq
def analyze(v):
    require(v,['backoff','jobs']);backoff=integer(v['backoff'],'backoff',0,100)
    jobs=v['jobs']
    if not isinstance(jobs,list) or not 1<=len(jobs)<=100:raise ValueError('Use 1–100 jobs')
    q=[];ids=set();seq=0
    for job in jobs:
        require(job,['id','arrival','duration','failures','max_retries']);name=bounded_text(job['id'],'id')
        if name in ids:raise ValueError('Duplicate id')
        ids.add(name)
        a=integer(job['arrival'],'arrival',0,1000);d=integer(job['duration'],'duration',1,100);f=integer(job['failures'],'failures',0,5);r=integer(job['max_retries'],'max_retries',0,5)
        heapq.heappush(q,(a,seq,name,d,f,r,1));seq+=1
    clock=0;rows=[];ok=failed=busy=0
    while q:
        ready,_,name,d,f,r,n=heapq.heappop(q);start=max(clock,ready);clock=start+d;busy+=d
        if n>f:out='Completed';ok+=1
        elif n<=r:
            out='Retry scheduled';heapq.heappush(q,(clock+backoff*(2**(n-1)),seq,name,d,f,r,n+1));seq+=1
        else:out='Failed';failed+=1
        rows.append([name,n,ready,start,clock,start-ready,out])
    usage=round(100*busy/clock,1)
    return report([('Completed',ok),('Failed',failed),('Finish tick',clock)],f'{len(rows)} attempts; worker busy {usage}% from tick 0. Equal readiness uses insertion order.',[section('Execution timeline',['Job','Try','Ready','Start','End','Wait','Outcome'],rows)])
