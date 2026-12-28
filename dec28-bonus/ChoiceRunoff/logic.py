"""Educational IRV model for fictional group preferences, non-political."""
import re
def analyze(x):
    if set(x)!={'choices','ballots'}:raise ValueError()
    choices=x['choices'];ballots=x['ballots']
    if not isinstance(choices,list) or not 2<=len(choices)<=10:raise ValueError()
    if any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,39}',v) or not v.strip() or v!=v.strip() for v in choices):raise ValueError()
    if len(set(choices))!=len(choices) or len(set(v.casefold() for v in choices))!=len(choices):raise ValueError()
    if not isinstance(ballots,list) or not 1<=len(ballots)<=100:raise ValueError()
    clean=[];total=0
    for b in ballots:
        if not isinstance(b,dict) or set(b)!={'weight','ranking'}:raise ValueError()
        weight=b['weight'];rank=b['ranking']
        if type(weight)!=int or not 1<=weight<=100 or not isinstance(rank,list) or not 1<=len(rank)<=len(choices):raise ValueError()
        if any(not isinstance(c,str) or c not in choices for c in rank) or len(set(rank))!=len(rank):raise ValueError()
        total+=weight;clean.append((weight,rank))
    if total>500:raise ValueError()
    active=choices.copy();rounds=[];winner=None;outcome='unresolved'
    while active:
        counts={c:0 for c in active};exhausted=0
        for weight,rank in clean:
            picked=next((c for c in rank if c in counts),None)
            if picked is None:exhausted+=weight
            else:counts[picked]+=weight
        counted=total-exhausted
        record={'number':len(rounds)+1,'counts':counts,'exhausted':exhausted,'active_weight':counted,'majority_required':counted//2+1,'eliminated':None,'tie':[]}
        rounds.append(record)
        if counted==0:
            outcome='no active preferences';break
        leader=max(active,key=lambda c:counts[c])
        if counts[leader]>counted/2:
            winner=leader;outcome='strict majority';break
        low=min(counts.values());tied=[c for c in active if counts[c]==low]
        if len(tied)>1:
            record['tie']=tied;outcome='lowest-place tie requires rule';break
        record['eliminated']=tied[0];active.remove(tied[0])
    return {'total_weight':total,'round_count':len(rounds),'winner':winner,'outcome':outcome,'rounds':rounds}
