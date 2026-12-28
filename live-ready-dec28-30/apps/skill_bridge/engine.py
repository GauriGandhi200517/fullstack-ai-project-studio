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
def analyze(text):
    data={'CURRENT':{},'REQUIRED':{}}
    section=None
    for lineno,line in rows(text):
        if line in ('[CURRENT]','[REQUIRED]'):
            section=line[1:-1]
            continue
        if section is None: raise ValueError(f'Line {lineno}: start with a section heading.')
        bits=[x.strip() for x in line.split('|')]
        if len(bits)!=2 or not bits[0] or bits[1] not in '0 1 2 3 4 5'.split():
            raise ValueError(f'Line {lineno}: use skill | level from 0–5.')
        k=bits[0].casefold()
        if k in data[section]: raise ValueError(f'Line {lineno}: duplicate skill.')
        data[section][k]=(bits[0],int(bits[1]))
    if not data['CURRENT'] or not data['REQUIRED']: raise ValueError('Both sections need at least one skill.')
    ranked=[]
    gaps=0
    for k,(name,required) in data['REQUIRED'].items():
        current=data['CURRENT'].get(k,('',0))[1]
        gap=max(0,required-current)
        gaps+=bool(gap)
        plan='Maintain and document evidence' if gap==0 else ('Start with a tutorial and one small demo' if current==0 else 'Build a focused hands-on exercise and self-assess')
        ranked.append((gap,name,[name,current,required,gap,plan]))
    ranked.sort(key=lambda x:(-x[0],x[1].casefold()))
    return result([('Role skills',len(ranked)),('At target',len(ranked)-gaps),('Skill gaps',gaps),('Largest gap',max(x[0] for x in ranked))],['Skill','Current','Target','Gap','Suggested next practice'],[x[2] for x in ranked],['This is a self-assessment matrix, not an ATS score. Select role requirements yourself and verify proficiency with project evidence.','Skill names match exactly after case normalization. Missing requirements in current skills count as level zero.'])
