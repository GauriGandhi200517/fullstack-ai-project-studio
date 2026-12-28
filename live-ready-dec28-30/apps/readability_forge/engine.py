"""English readability heuristics, not a validated human evaluation."""
import re
from collections import Counter
from math import isfinite
WORD=re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
STOP=set('a an and are as at be been but by can could did do does for from had has have he her here how i if in is it its may me more most my no not of on one or our out over s she should so than that the their them then there these they this those through to too under up us very was we were what when where which who will with would you your'.split())
def syll(w):
    s=w.lower();count=len(re.findall(r'[aeiouy]+',s))
    if s.endswith('e') and not s.endswith(('le','ye')) and count>1:count-=1
    return max(1,count)
def analyze(x):
    if set(x)!={'text','limit'}:raise ValueError()
    text=x['text'];lim=x['limit']
    if not isinstance(text,str) or not text.strip() or len(text)>15000:raise ValueError()
    if type(lim) not in (int,float) or not isfinite(lim) or int(lim)!=lim or not 5<=lim<=100:raise ValueError()
    fragments=[s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+',text.strip()) if WORD.search(s)]
    words=WORD.findall(text)
    if not words or not fragments or len(fragments)>2000:raise ValueError()
    total=len(words);sv=sum(syll(w) for w in words);sent=len(fragments)
    wps=total/sent
    ease=206.835-1.015*wps-84.6*(sv/total)
    grade=.39*wps+11.8*(sv/total)-15.59
    details=[{'sentence':s,'words':len(WORD.findall(s)),'flagged':len(WORD.findall(s))>lim} for s in fragments]
    terms=Counter(w.lower() for w in words if w.lower() not in STOP and len(w)>2).most_common(12)
    return {'words':total,'sentences':sent,'paragraphs':sum(bool(p.strip()) for p in re.split(r'\n\s*\n',text)),'avg_words':round(wps,2),'estimated_syllables':sv,'reading_ease':round(ease,1),'grade_estimate':round(grade,1),'long_sentences':sum(d['flagged'] for d in details),'limit':int(lim),'details':details,'terms':[{'term':w,'count':n} for w,n in terms]}
