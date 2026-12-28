"""Bounded, deterministic, local analysis; no network or external LLM."""

def rows(text, maximum=100):
    if not isinstance(text,str) or not text.strip() or len(text)>24000:
        raise ValueError('Provide nonempty text of at most 24,000 characters.')
    lines=[(i,line.strip()) for i,line in enumerate(text.splitlines(),1) if line.strip()]
    if len(lines)>maximum: raise ValueError(f'Use at most {maximum} nonblank lines.')
    return lines
def result(metrics,headers,table,notes):
    return {'metrics':[{'label':str(k),'value':str(v)} for k,v in metrics],
            'headers':headers,'rows':table,'notes':notes}
from collections import Counter

def analyze(text):
    parsed=[]
    for lineno,line in rows(text):
        parts=[x.strip() for x in line.split('|',2)]
        if len(parts)!=3 or not parts[0]: raise ValueError(f'Line {lineno}: claim | source | excerpt required.')
        parsed.append(parts)
    counts=Counter(claim.casefold() for claim,_,_ in parsed)
    output=[]
    ready=0
    for claim,source,excerpt in parsed:
        states=[]
        if not source: states.append('No source label')
        if not excerpt: states.append('No excerpt')
        if not states: ready+=1
        if counts[claim.casefold()]>1: states.append('Repeated claim — compare sources')
        output.append([claim,source or '—',excerpt or '—','; '.join(states) or 'Evidence supplied'])
    return result([('Claims',len(parsed)),('Evidence supplied',ready),('Need source/excerpt',len(parsed)-ready),('Repeated claims',sum(v>1 for v in counts.values()))],['Claim','Supplied source','Exact excerpt','Review cue'],output,['Evidence presence is not fact verification. Read the original source and check relevance before citing.','Repeated claims are marked so contradictions or multiple sources can be compared manually.'])
