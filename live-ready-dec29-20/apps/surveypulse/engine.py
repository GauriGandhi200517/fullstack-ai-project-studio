"""Aggregate anonymous synthetic ordinal survey data without inferential claims."""
from .common import *
def analyze(payload):
    p=obj(payload,['responses'],'Request');rs=rows(p['responses'],'Responses',1,120)
    items=[];groups={};labels={}
    for r in rs:
        r=obj(r,['respondent','item','rating'],'Response');rid=txt(r['respondent'],'Respondent ID').casefold();item=txt(r['item'],'Question')
        item=labels.setdefault(item.casefold(),item)
        rating=enum(r['rating'],'Response rating',['Missing','1','2','3','4','5'])
        items.append((rid,item,rating));groups.setdefault(item,[])
        if rating!='Missing':groups[item].append(int(rating))
    distinct([(r[0].casefold(),r[1].casefold()) for r in items],'Respondent/question pairs')
    names={x[0] for x in items};counts=[0]*5;table=[];missing=0
    for item,ratings in sorted(groups.items()):
        n=len(ratings);m=len(names)-n;missing+=m
        for x in ratings:counts[x-1]+=1
        med='—'
        if n:
            ss=sorted(ratings);med=f'{(ss[(n-1)//2]+ss[n//2])/2:g}'
        table.append([item,n,m,*[ratings.count(x) for x in range(1,6)],med, f'{sum(x>=4 for x in ratings)/n*100:.1f}%' if n else '—'])
    expected=len(names)*len(groups);observed=sum(counts)
    return {'metrics':[{'label':'Respondents','value':len(names)},{'label':'Completeness','value':f'{observed/expected*100:.1f}%'},{'label':'Missing responses','value':missing}],'chart':{'title':'Observed response distribution','items':[{'label':str(i+1),'value':n} for i,n in enumerate(counts)]},'columns':['Question','Responded','Missing','1','2','3','4','5','Median','4–5 share'],'table':table,'insights':['Absent respondent–question rows count as missing. Missing values are never imputed.','Likert ratings are ordinal; medians and counts summarize this sample only. No population inference or representativeness claim.','Use anonymized synthetic IDs; avoid real participant identities or confidential responses.']}
