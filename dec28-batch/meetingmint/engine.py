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
from datetime import date

def analyze(text):
    output=[]
    owners=set()
    review=0
    for lineno,line in rows(text):
        who, sep, action=line.partition(':')
        owner=who.strip() if sep and who.strip() else ''
        action=action.strip() if owner else line
        due=''
        marker=re.search(r';\s*due\s*(.*?)\s*$',action,re.I)
        notes=[]
        if marker:
            action=action[:marker.start()].strip()
            try: due=date.fromisoformat(marker.group(1)).isoformat()
            except ValueError: notes.append('Invalid due date')
        else: notes.append('No due date')
        if not owner: notes.append('No owner')
        else: owners.add(owner.casefold())
        if not action: notes.append('No action text')
        if notes: review+=1
        output.append([owner or 'Unassigned',action or '—',due or '—',' / '.join(notes) or 'Ready for review'])
    return result([('Notes',len(output)),('Named owners',len(owners)),('Need attention',review),('Structured',len(output)-review)],['Owner','Action','Due date','Review cue'],output,['This extracts structured notes, not commitments. Confirm the owner and deadlines with participants.','Relative or ambiguous dates are not inferred.'])
