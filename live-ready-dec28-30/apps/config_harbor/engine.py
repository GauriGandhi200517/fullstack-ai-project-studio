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

import re,math
SENSITIVE=re.compile(r'password|secret|credential|private.?key|api.?key|access.?token|bearer',re.I)
def flatten(value):
    out={}
    def walk(obj,path,depth):
        if depth>10:raise ValueError('JSON depth limited to 10')
        if len(out)>500:raise ValueError('At most 500 paths')
        if isinstance(obj,dict):
            if path:out[path]=('object',len(obj))
            for k,v in obj.items():
                if not isinstance(k,str) or not k or '.' in k or len(k)>70 or SENSITIVE.search(k):raise ValueError('Use safe demo key names, without dots or sensitive key labels')
                walk(v,f'{path}.{k}' if path else k,depth+1)
        elif isinstance(obj,list):
            if len(obj)>100:raise ValueError('Array too large')
            out[path]=('array',obj)
        elif obj is None or isinstance(obj,(str,int,float,bool)):
            if isinstance(obj,float) and not math.isfinite(obj):raise ValueError('Nonfinite number')
            if isinstance(obj,str) and len(obj)>1000:raise ValueError('String too large')
            out[path]=(type(obj).__name__,obj)
        else:raise ValueError('Unsupported value')
    if not isinstance(value,dict):raise ValueError('Both configurations must be objects')
    walk(value,'',0)
    return out
def analyze(v):
    require(v,['before','after','required']);a,b=flatten(v['before']),flatten(v['after']);required=v['required']
    if not isinstance(required,list) or len(required)>100:raise ValueError('Required must be a list of up to 100 paths')
    req=[bounded_text(x,'required path',150) for x in required]
    rows=[]
    for k in sorted(set(a)|set(b)):
        if k not in a:rows.append([k,'Added','—',b[k][0]])
        elif k not in b:rows.append([k,'Removed',a[k][0],'—'])
        elif a[k][0]!=b[k][0]:rows.append([k,'Type changed',a[k][0],b[k][0]])
        elif a[k][0]!='object' and a[k][1]!=b[k][1]:rows.append([k,'Value changed',a[k][0],b[k][0]])
    missing=sorted(set(req)-set(b))
    return report([('Changes',len(rows)),('Type changes',sum(r[1]=='Type changed' for r in rows)),('Missing',len(missing))],'Values suppressed in the output. Arrays compared as whole values; required paths checked against the after configuration.',[section('Structural differences',['Path','Change','Before type','After type'],rows),section('Required paths missing',['Path'],[[x] for x in missing])])
