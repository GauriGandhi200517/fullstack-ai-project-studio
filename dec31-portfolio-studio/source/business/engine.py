"""Bounded deterministic illustrative business workflows. No external service."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, datetime
from calendar import monthrange
from catalog import CATALOG
import re
D=Decimal
CENT=D('.01')
def money(x): return x.quantize(CENT, rounding=ROUND_HALF_UP)
def num(v,label='number',low=0,high=100000000,integer=False):
    if isinstance(v,bool) or v is None or not isinstance(v,(str,int,float,Decimal)): raise ValueError(f'{label}: expected number')
    if len(str(v))>32: raise ValueError(f'{label}: numeric input too long')
    try: x=D(str(v))
    except InvalidOperation: raise ValueError(f'{label}: expected number') from None
    if not x.is_finite() or x<D(str(low)) or x>D(str(high)) or (integer and x!=x.to_integral_value()):
        raise ValueError(f'{label}: expected {"whole " if integer else ""}number between {low} and {high}')
    return int(x) if integer else x
def txt(v,label):
    if not isinstance(v,str) or not v.strip() or len(v)>120: raise ValueError(f'{label}: enter 1–120 characters')
    return v.strip()
def day(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v): raise ValueError('Enter date YYYY-MM-DD')
    try: d=date.fromisoformat(v)
    except ValueError: raise ValueError('Invalid calendar date') from None
    if not 1900<=d.year<=2100: raise ValueError('Date year range is 1900–2100')
    return d
def month(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}',v): raise ValueError('Enter month YYYY-MM')
    return day(v+'-01')
def monthadd(d,i):
    a=d.year*12+d.month-1+i
    return date(a//12,a%12+1,1).isoformat()[:7]
def check_choice(v,values,label):
    if v not in values: raise ValueError(f'{label}: unsupported option')
    return v
def getrow(r,keys):
    if not isinstance(r,dict) or set(r)!=set(keys): raise ValueError('Row fields do not match workflow schema')
    return r
def f(x):
    if isinstance(x,D): return float(x)
    return x
def result(metrics,columns,rows,notes,chart):
    return {'metrics':[[k,f(v)] for k,v in metrics], 'columns':columns,'rows':[[f(v) for v in row] for row in rows], 'notes':notes,'chart':{'labels':[str(k) for k,v in chart], 'values':[f(v) for k,v in chart]}}
def rev(p,rows):
    opening=money(num(p['opening'],'opening'))
    keys=['new','expansion','contraction','churn','reactivation']
    sums={k:D(0) for k in keys}; out=[]
    for row in rows:
        k=check_choice(row['event'],keys,'event'); amount=money(num(row['amount'],'amount'))
        if k in ['contraction','churn']: amount=-amount
        sums[k]+=amount; out.append([txt(row['customer'],'customer'),k,amount])
    closing=opening+sum(sums.values())
    if closing<0: raise ValueError('Closing revenue cannot be negative; check opening and movements')
    return result([('Opening MRR',opening),('Net movement',closing-opening),('Closing MRR',closing)],['Customer','Lifecycle','Signed MRR movement'],out,['All movement amounts are entered positive; churn and contraction are subtracted. This is a change reconciliation, not a customer ledger.'], [('Opening',opening)]+[(k,sums[k]) for k in keys]+[('Closing',closing)])
def matching(p,rows):
    tol=num(p['price_tolerance'],'price tolerance'); ok=0; out=[]; mismatch=D(0); total=D(0); counts={'OK':0,'Review':0}; seen=set()
    for r in rows:
        line=txt(r['line'],'line')
        if line.casefold() in seen: raise ValueError('Duplicate line reference')
        seen.add(line.casefold()); ordered=num(r['ordered'],'ordered'); received=num(r['received'],'received'); inv=num(r['invoiced'],'invoiced')
        po=num(r['po_price'],'PO price'); actual=num(r['invoice_price'],'invoice price'); flags=[]
        if received!=ordered: flags.append('receipt differs from order')
        if inv!=received: flags.append('invoice differs from receipt')
        if abs(actual-po)>tol: flags.append('price outside tolerance')
        value=money(inv*actual); total+=value
        if flags: mismatch+=value; counts['Review']+=1
        else: ok+=1; counts['OK']+=1
        out.append([line,ordered,received,inv,po,actual,'; '.join(flags) or 'OK',value])
    return result([('Matched lines',ok),('Review lines',len(rows)-ok),('Invoice value',total),('Review value',mismatch)],['Line','Ordered','Received','Invoiced','PO price','Invoice price','Finding','Invoice value'],out,['Exact quantity match; absolute unit price difference may equal the tolerance. Review values are gross line totals, not disputed amounts. No payment is authorized.'],list(counts.items()))
def proration(p,rows):
    cycle=month(p['cycle']); n=monthrange(cycle.year,cycle.month)[1]; out=[]; oldtotal=D(0); newtotal=D(0)
    for r in rows:
        name=txt(r['account'],'account'); effective=day(r['effective'])
        if (effective.year,effective.month)!=(cycle.year,cycle.month): raise ValueError('Effective date must be inside billing month')
        old=num(r['old'],'old monthly fee'); new=num(r['new'],'new monthly fee')
        nold=effective.day-1;nnew=n-nold
        billed=money((old*nold+new*nnew)/D(n)); oldtotal+=money(old); newtotal+=billed
        out.append([name,effective.isoformat(),nold,nnew,billed,billed-money(old)])
    return result([('Cycle days',n),('Old-plan baseline',oldtotal),('Prorated bill',newtotal),('Total adjustment',newtotal-oldtotal)],['Account','Effective date','Old days','New days','Cycle bill','Adjustment'],out,['The change takes effect on the entered date; that day belongs to the new plan. Calendar-day proration, no tax or actual billing.'],[(r[0],r[-1]) for r in out])
def capacity(p,rows):
    pool=money(num(p['pool'],'pool')); available=num(p['available'],'available',1); out=[]; used=D(0); rate=pool/available
    raw=[]
    for r in rows:
        name=txt(r['activity'],'activity'); count=num(r['count'],'count',0,1000000,True); minutes=num(r['minutes'],'minutes',0,100000)
        t=count*minutes; used+=t; raw.append([name,count,minutes,t])
    if used>available: raise ValueError('Activity minutes exceed available productive minutes; adjust cap or rows')
    # distribute rounded allocations with exact cent total via largest remainder for assigned/unused.
    cents=int(pool*100)
    allocations=[cents*r[3]/available for r in raw]+[cents*(available-used)/available]
    rounded=[int(x) for x in allocations]; rem=cents-sum(rounded)
    for i in sorted(range(len(rounded)),key=lambda i:(-(allocations[i]-rounded[i]),i))[:rem]: rounded[i]+=1
    for i,r in enumerate(raw): out.append(r+[D(rounded[i])/100])
    idle=D(rounded[-1])/100; assigned=pool-idle
    return result([('Cost/minute',round(rate,4)),('Minutes used',used),('Allocated cost',assigned),('Unused capacity cost',idle)],['Activity','Count','Minutes per activity','Total minutes','Allocated cost'],out,['Uniform cost rate and fixed practical capacity. Cents assigned by largest remainder across used/unused capacity; exact pool reconciliation. Not a staff performance score.'],[(r[0],r[-1]) for r in out]+[('Unused',idle)])
ANALYZERS={
    'revenue-bridge': rev,
    'invoice-match3': matching,
    'subscription-prism': proration,
    'capacity-cost': capacity
}
def analyze(slug,payload):
    if slug not in CATALOG: raise ValueError('Unknown workflow')
    if not isinstance(payload,dict): raise ValueError('Expected object')
    cfg=CATALOG[slug]
    if set(payload)!=set(['rows']+[f['key'] for f in cfg['settings']]): raise ValueError('Unexpected or missing fields')
    rows=payload['rows']
    if not isinstance(rows,list) or not 1<=len(rows)<=40: raise ValueError('Enter 1–40 rows')
    keys=[f['key'] for f in cfg['fields']]
    for r in rows: getrow(r,keys)
    return ANALYZERS[slug](payload,rows)
