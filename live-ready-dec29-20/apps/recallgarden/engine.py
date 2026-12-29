"""Deterministic spaced repetition suggestions, based on explicit self-ratings."""
from datetime import timedelta
from .common import *
def analyze(payload):
    p=obj(payload, ['today','cards'],'Request');today=day(p['today'],'Review date')
    cards=rows(p['cards'],'Cards',1,60)
    out=[]
    for i,r in enumerate(cards,1):
        r=obj(r,['topic','due','interval','ease','rating'],'Card')
        name=txt(r['topic'],'Topic');due=day(r['due'],'Due date')
        interval=num(r['interval'],'Interval',1,365,True);ease=num(r['ease'],'Ease',1.3,3)
        rating=enum(r['rating'],'Recall rating',['Unrated','Again','Hard','Good','Easy'])
        if rating=='Unrated':
            next_due=due;new_interval=interval;new_ease=ease;note='Keep current schedule'
        else:
            if rating=='Again':new_interval=1;new_ease=max(1.3,ease-.20)
            elif rating=='Hard':new_interval=max(1,int(interval*1.2+.5));new_ease=max(1.3,ease-.15)
            elif rating=='Good':new_interval=max(interval+1,int(interval*ease+.5));new_ease=ease
            else:new_interval=max(interval+1,int(interval*ease*1.3+.5));new_ease=min(3,ease+.15)
            new_interval=min(365,new_interval);next_due=today+timedelta(days=new_interval);note='Review again '+next_due.isoformat()
        out.append(dict(topic=name,due=due.isoformat(),rating=rating,interval=new_interval,ease=round(new_ease,2),next_due=next_due.isoformat(),note=note,due_now=due<=today))
    distinct([r['topic'].casefold() for r in out],'Topics')
    out.sort(key=lambda r:(r['next_due'],r['topic'].casefold()))
    counts=[sum(x['next_due']==(today+timedelta(days=i)).isoformat() for x in out) for i in range(8)]
    return {'metrics':[{'label':'Due now','value':sum(x['due_now'] for x in out)},{'label':'Rated today','value':sum(x['rating']!='Unrated' for x in out)},{'label':'Next 7 days','value':sum(counts[1:])}], 'chart':{'title':'Projected reviews · next 8 dates','items':[{'label':(today+timedelta(days=i)).strftime('%d %b'),'value':v} for i,v in enumerate(counts)]}, 'columns':['Topic','Previous due','Rating','New interval','Ease','Next due','Action'], 'table':[[x['topic'],x['due'],x['rating'],str(x['interval'])+' d',x['ease'],x['next_due'],x['note']] for x in out], 'insights':['Ratings are explicitly supplied by you. No model predicts mastery.','Intervals use 1 day for Again; Hard multiplies interval by 1.2; Good by ease; Easy by ease × 1.3. Ease is bounded 1.3–3.0.']}
