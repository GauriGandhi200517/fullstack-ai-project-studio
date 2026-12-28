"""Bounded, illustrative time-of-use simulation."""
from decimal import Decimal,InvalidOperation
from math import isfinite

def num(value, low=0, high=1000):
    if type(value) not in (int,float,str) or len(str(value))>25: raise ValueError()
    try: d=Decimal(str(value))
    except InvalidOperation: raise ValueError() from None
    if not d.is_finite() or not low<=d<=high or d.as_tuple().exponent < -4:raise ValueError()
    return d
def integer(v,low,high):
    d=num(v,low,high)
    if d!=int(d):raise ValueError()
    return int(d)
def analyze(x):
    if set(x)!={'loads','peak_start','peak_end','peak_rate','off_rate','shift_to'}:raise ValueError()
    start=integer(x['peak_start'],0,23);end=integer(x['peak_end'],1,24);target=integer(x['shift_to'],0,23)
    if start>=end or start<=target<end:raise ValueError()
    pr=num(x['peak_rate']);orr=num(x['off_rate'])
    raw=x['loads']
    if not isinstance(raw,list) or not 1<=len(raw)<=24:raise ValueError()
    used=set();base=[Decimal(0)]*24;shiftable=[Decimal(0)]*24
    for row in raw:
        if not isinstance(row,list) or len(row)!=3:raise ValueError()
        h=integer(row[0],0,23);q=num(row[1],0,500);mov=num(row[2],0,500)
        if h in used or mov>q:raise ValueError()
        used.add(h);base[h]=q;shiftable[h]=mov
    scenario=base.copy();moved=Decimal(0)
    for h in range(start,end):
        scenario[h]-=shiftable[h];moved+=shiftable[h]
    scenario[target]+=moved
    def cost(v):return sum(q*(pr if start<=h<end else orr) for h,q in enumerate(v))
    baseline=cost(base);changed=cost(scenario)
    rr=lambda z:float(z.quantize(Decimal('0.0001')))
    return {'total_kwh':rr(sum(base)),'baseline_cost':rr(baseline),'scenario_cost':rr(changed),'difference':rr(baseline-changed),'moved_kwh':rr(moved),'start':start,'end':end,'target':target,'hours':[{'hour':h,'peak':start<=h<end,'baseline':rr(base[h]),'scenario':rr(scenario[h]),'rate':rr(pr if start<=h<end else orr)} for h in range(24)]}
