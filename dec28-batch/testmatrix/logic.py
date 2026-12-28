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

def analyze(v):
    require(v,['requirements','tests']);req=v['requirements'];tests=v['tests']
    if not isinstance(req,list) or not 1<=len(req)<=75 or not isinstance(tests,list) or len(tests)>300:raise ValueError('Use 1–75 requirements and up to 300 test cases')
    ids={};mapping={}
    for r in req:
        require(r,['id','name','conditions']);i=bounded_text(r['id'],'requirement id',40);name=bounded_text(r['name'],'name');cs=r['conditions']
        if i in ids or not isinstance(cs,list) or not 1<=len(cs)<=20:raise ValueError('Unique requirement ids and 1–20 conditions required')
        cs=[bounded_text(x,'condition',100) for x in cs]
        if len(cs)!=len(set(cs)):raise ValueError('Duplicate condition')
        ids[i]=name
        for c in cs:mapping[(i,c)]=[]
    seen=set()
    for t in tests:
        require(t,['id','requirement','condition','status']);tid=bounded_text(t['id'],'test id',40);rid=bounded_text(t['requirement'],'requirement id',40);cond=bounded_text(t['condition'],'condition',100)
        if tid in seen:raise ValueError('Duplicate test id')
        seen.add(tid)
        if (rid,cond) not in mapping or t['status'] not in ('pass','fail','blocked','not-run'):raise ValueError('Unknown requirement/condition or status')
        mapping[(rid,cond)].append(t['status'])
    covered=sum(bool(x) for x in mapping.values());passed=sum(bool(x) and all(s=='pass' for s in x) for x in mapping.values())
    rows=[]
    for (rid,condition),statuses in mapping.items():
        state='Missing' if not statuses else 'Passing' if all(s=='pass' for s in statuses) else 'Needs review'
        rows.append([rid,ids[rid],condition,len(statuses),state])
    total=len(mapping)
    return report([('Mapped',f'{covered}/{total}'),('All passing',passed),('Coverage',f'{round(100*covered/total,1)}%')],f'{total-covered} conditions have no test. {covered-passed} mapped conditions are not fully passing. Statuses are supplied, not run here.',[section('Condition coverage',['Req.','Goal','Condition','Tests','Status'],rows)])
