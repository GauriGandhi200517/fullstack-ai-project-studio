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
import re
from collections import Counter

THEMES={'Performance':set('slow lag fast speed loading performance'.split()),'Usability':set('confusing intuitive interface navigation dashboard beautiful mobile checkout layout'.split()),'Search':set('search filter filters results'.split()),'Reliability':set('crash broken failed error bug login'.split()),'Pricing':set('price expensive billing cost payment'.split()),'Support':set('support response help helpful service'.split()),'Feature request':set('wish request add feature better like'.split())}
POS=set('great helpful beautiful fast intuitive easy love excellent good useful'.split())
NEG=set('confusing slow expensive failed broken crash error difficult hate awful bad lag'.split())
def analyze(text):
    counts=Counter()
    tones=Counter()
    output=[]
    for _,line in rows(text):
        tokens=set(re.findall(r"[a-z]+",line.lower()))
        tags=[label for label,keys in THEMES.items() if tokens & keys] or ['Other']
        counts.update(tags)
        balance=len(tokens & POS)-len(tokens & NEG)
        tone='Positive cue' if balance>0 else 'Negative cue' if balance<0 else 'Mixed / unclear'
        tones[tone]+=1
        output.append([line,', '.join(tags),tone,', '.join(sorted(tokens & (POS|NEG))) or '—'])
    top=sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:3]
    notes=['Theme counts (multi-label): '+', '.join(f'{k}: {v}' for k,v in sorted(counts.items(),key=lambda x:(-x[1],x[0]))), 'Repeated words within a comment count once. Tone uses an English dictionary; sarcasm, negation and context are not understood. Inspect feedback manually.']
    return result([('Comments',len(output)),('Themes',len(counts)),('Negative cues',tones['Negative cue']),('Top theme',top[0][0])],['Feedback','Matched themes','Tone cue','Signal terms'],output,notes)
