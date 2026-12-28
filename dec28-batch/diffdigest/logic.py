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

import re
CUES={'access check':r'\b(auth|login|permission|verify|is_active)\b','query boundary':r'\b(sql|query|execute)\b','environment handling':r'\b(env|config|setting)\b','test change':r'\btest_\w+'}
def analyze(value):
    if not isinstance(value,str) or not value.strip() or len(value)>50000:raise ValueError('Paste a diff under 50000 characters')
    files={};current=None;in_hunk=False;hunks=0
    for line in value.splitlines():
        if line.startswith('diff --git '):
            current=line[11:][:180];files.setdefault(current,[0,0,set()]);in_hunk=False
        elif line.startswith('+++ ') and not in_hunk and current is None:
            current=line[4:][:180];files.setdefault(current,[0,0,set()])
        elif line.startswith('@@ '):
            if current is None:raise ValueError('Hunk without a file header')
            in_hunk=True;hunks+=1
        elif in_hunk and current is not None:
            if line.startswith('+'):
                files[current][0]+=1
                for label,pattern in CUES.items():
                    if re.search(pattern,line,re.I):files[current][2].add(label)
            elif line.startswith('-'):files[current][1]+=1
            elif not line.startswith((' ','\\')):in_hunk=False
    if not files or not hunks:raise ValueError('Unified diff requires file and hunk headers')
    if len(files)>100:raise ValueError('At most 100 files')
    rows=[[f,v[0],v[1],', '.join(sorted(v[2])) or 'No cue'] for f,v in files.items()]
    added=sum(v[0] for v in files.values());removed=sum(v[1] for v in files.values())
    return report([('Files',len(files)),('Added',added),('Removed',removed)],f'{hunks} hunks parsed. Keyword cues help prioritize manual review; they do not prove risk.',[section('Change inventory',['File header','Added','Removed','Review cue'],rows)])
