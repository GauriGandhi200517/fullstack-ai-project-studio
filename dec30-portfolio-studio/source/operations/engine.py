"""Pure, bounded operational decision-support functions. Synthetic data only."""
from datetime import datetime
from collections import Counter, defaultdict
import math

class ValidationError(ValueError): pass

def fail(message): raise ValidationError(message)

def obj(v, label):
    if not isinstance(v, dict): fail(f'{label}: expected object')
    return v

def rows(v, label, max_len=100):
    if not isinstance(v, list) or len(v)>max_len: fail(f'{label}: expected array of at most {max_len} rows')
    return [obj(r, f'{label} row {i+1}') for i,r in enumerate(v)]

def t(r,k,optional=False):
    v=r.get(k)
    if v is None and optional:return ''
    if not isinstance(v,str) or not v.strip() or len(v)>100 or any(ord(c)<32 for c in v):fail(f'{k}: expected nonempty text up to 100 characters')
    return v.strip()

def n(r,k,lo=0,hi=1000000, integer=False):
    v=r.get(k)
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi or integer and int(v)!=v:fail(f'{k}: expected number between {lo} and {hi}'+(' (integer)' if integer else ''))
    return int(v) if integer else v

def ei(r,k,values):
    v=t(r,k)
    if v not in values:fail(f'{k}: expected one of {", ".join(values)}')
    return v

def when(r,k):
    v=t(r,k)
    try:
        d=datetime.fromisoformat(v.replace('Z','+00:00'))
        if d.tzinfo is None:fail(f'{k}: include UTC timezone e.g. 2026-12-30T09:00Z')
        return d
    except ValueError:fail(f'{k}: invalid ISO datetime with timezone')

def minutes(a,b):return (b-a).total_seconds()/60

def uniq(items,key, label):
    d={}
    for item in items:
        k=key(item)
        if k in d:fail(f'duplicate {label}: {k}')
        d[k]=item
    return d

def result(metrics, headers, table, notes, series=None):
    return {'metrics': [{'label':k,'value':v} for k,v in metrics], 'headers':headers,'rows':table,'notes':notes,'series':series or []}

def escalation(d):
    policy=uniq(rows(d.get('policies'),'policies'),lambda r:t(r,'severity'),'severity')
    for r in policy.values():n(r,'ack_minutes',1,1440,True);n(r,'level2_minutes',1,1440,True)
    incidents=uniq(rows(d.get('incidents'),'incidents'),lambda r:t(r,'incident'),'incident')
    now=when(d,'as_of'); events=defaultdict(dict)
    for r in rows(d.get('events'),'events'):
        id=t(r,'incident'); typ=ei(r,'type',('ack','level2','resolve')); at=when(r,'at')
        if id not in incidents:fail(f'Unknown incident {id}')
        if typ in events[id]:fail(f'duplicate {typ} for {id}')
        events[id][typ]=at
    table=[]; breached=0; open_n=0
    for id,r in incidents.items():
        start=when(r,'opened'); sev=t(r,'severity')
        if sev not in policy:fail(f'Unknown severity {sev}')
        if start>now:fail('opened later than as_of')
        ev=events[id]
        for a in ev.values():
            if not start<=a<=now:fail('event falls outside audit window')
        if 'resolve' in ev and any(v>ev['resolve'] for v in ev.values()):fail('event after resolution')
        if 'level2' in ev and 'ack' in ev and ev['level2']<ev['ack']:fail('level2 before ack')
        lim=policy[sev]; age=minutes(start,ev.get('resolve',now))
        ack=minutes(start,ev.get('ack',ev.get('resolve',now)))
        # resolved incidents still require ack; escalation is required by deadline unless resolved beforehand
        ack_bad=ack>lim['ack_minutes'] or ('resolve' in ev and 'ack' not in ev)
        esc=minutes(start,ev.get('level2',ev.get('resolve',now)))
        esc_bad=esc>lim['level2_minutes']
        status='BREACH' if ack_bad or esc_bad else ('RESOLVED' if 'resolve' in ev else 'WITHIN')
        breached+=status=='BREACH';open_n+='resolve' not in ev
        table.append([id,sev,round(age,1),'missing' if 'ack' not in ev else round(ack,1),'missing' if 'level2' not in ev else round(esc,1),status])
    return result([('Incidents',len(table)),('Breached',breached),('Still open',open_n)],['Incident','Severity','Age min','Ack min','Level 2 min','Outcome'],table,['Acknowledgment is required even when resolved quickly. Level 2 is required if the elapsed unresolved time exceeds its deadline. Audit uses the supplied as-of time.'],[{'label':r[0],'value':r[2]} for r in table])

def packout(d):
    manifest=defaultdict(int); scans=defaultdict(int); packages=defaultdict(set); scanned_serials=set(); dup=0; dup_keys=set()
    for r in rows(d.get('manifest'),'manifest'):
        key=(t(r,'order'),t(r,'sku')); manifest[key]+=n(r,'expected',1,10000,True)
    for r in rows(d.get('scans'),'scans'):
        key=(t(r,'order'),t(r,'sku')); serial=t(r,'serial'); pack=t(r,'package')
        if serial in scanned_serials:dup+=1;dup_keys.add(key);continue
        scanned_serials.add(serial); scans[key]+=1;packages[key].add(pack)
    table=[];missing=extra=0
    for key in sorted(manifest.keys()|scans.keys()):
        ex,act=manifest[key],scans[key]
        miss=max(0,ex-act); over=max(0,act-ex)
        missing+=miss;extra+=over
        status='DUPLICATE SCAN' if key in dup_keys else 'MISSING' if miss else 'EXTRA' if over else 'MATCH'
        table.append([*key,ex,act,miss,over,', '.join(sorted(packages[key])) or '—',status])
    return result([('Missing items',missing),('Extra items',extra),('Duplicate scans',dup),('Release', 'HOLD' if missing or extra or dup else 'READY')],['Order','SKU','Expected','Unique scanned','Missing','Extra','Packages','Status'],table,['Scan each physical unit once using a unique serial. Duplicate serials do not count toward fulfillment. Any mismatch holds the simulated shipment.'],[{'label':r[0]+'/'+r[1],'value':r[4]+r[5]} for r in table])

def custody(d):
    assets=uniq(rows(d.get('assets'),'assets'),lambda r:t(r,'asset'),'asset')
    groups=defaultdict(list)
    for r in rows(d.get('handoffs'),'handoffs'):
        a=t(r,'asset')
        if a not in assets:fail(f'Unknown asset {a}')
        groups[a].append((when(r,'at'),t(r,'from'),t(r,'to'),t(r,'seal')))
    table=[]; alerts=0; clean=0
    for asset,row in assets.items():
        owner=t(row,'initial_owner'); seal=t(row,'seal'); start=when(row,'registered_at'); seen=set(); issues=[]
        for at,origin,target,seen_seal in sorted(groups[asset]):
            reasons=[]
            if at<=start:reasons.append('non-increasing time')
            if at in seen:reasons.append('same timestamp')
            if origin!=owner:reasons.append('custodian mismatch')
            if origin==target:reasons.append('self handoff')
            if seen_seal!=seal:reasons.append('seal changed')
            seen.add(at)
            if reasons:issues+=reasons;alerts+=len(reasons)
            else:owner=target;start=at
            table.append([asset,at.isoformat(),origin,target,owner,'; '.join(reasons) or 'MATCH'])
        if not issues:clean+=1
        if not groups[asset]:table.append([asset,start.isoformat(),'—','—',owner,'NO HANDOFFS'])
    return result([('Assets',len(assets)),('Clean chains',clean),('Anomalies',alerts)],['Asset','Time','Reported from','Reported to','Verified custodian','Finding'],table,['Failed transitions never update verified custodian. Seal tokens are test identifiers, not cryptographic evidence. This simulated audit does not prove physical custody.'],[{'label':a,'value':len(groups[a])} for a in assets])

def approvals(d):
    rule=rows(d.get('rules'),'rules'); users=uniq(rows(d.get('approvers'),'approvers'),lambda r:t(r,'person'),'person'); rules={}
    for r in rule:
        dept=t(r,'department'); ceiling=n(r,'ceiling',0,100000000); role=t(r,'primary')
        if role not in users:fail('unknown primary approver')
        key=(dept,ceiling)
        if key in rules:fail('duplicate department ceiling')
        rules[key]=r
    delegates={}
    for r in rows(d.get('delegations'),'delegations'):
        p=t(r,'primary'); q=t(r,'delegate'); start=when(r,'start'); end=when(r,'end')
        if p not in users or q not in users or p==q or end<start:fail('invalid delegation')
        delegates.setdefault(p,[]).append((start,end,q))
    table=[]; routed=held=0; seen=set()
    for r in rows(d.get('requests'),'requests'):
        id=t(r,'request');dept=t(r,'department'); value=n(r,'amount',0,100000000); submitter=t(r,'submitter');date=when(r,'at')
        if id in seen:fail('duplicate request')
        seen.add(id)
        matches=sorted((mx,ru) for (dep,mx),ru in rules.items() if dep==dept and value<=mx)
        chosen='—';reason='No threshold rule';primary='—'
        if matches:
            mx,ru=matches[0]; primary=t(ru,'primary'); candidate=primary
            active=[q for start,end,q in delegates.get(primary,[]) if start<=date<=end]
            if len(active)>1:reason='Overlapping delegations'
            else:
                if active:candidate=active[0]
                available=ei(users[candidate],'available',('yes','no'))
                if candidate==submitter:reason='Self approval prohibited'
                elif available!='yes':reason='Approver unavailable'
                else:reason='Delegated approval' if candidate!=primary else 'Primary approval';chosen=candidate
        if chosen=='—':held+=1
        else:routed+=1
        table.append([id,dept,value,primary,chosen,reason])
    return result([('Requests',len(table)),('Routed',routed),('Held',held)],['Request','Department','Amount','Primary','Assigned approver','Reason'],table,['Simulation only: selects the smallest matching policy ceiling. One active delegation may override the primary; overlapping delegations, unavailable and self approval are held. No real approvals executed.'],[{'label':k,'value':v} for k,v in Counter(r[4] for r in table).items()])

def gauge(d):
    refs=uniq(rows(d.get('references'),'references'),lambda r:t(r,'point'),'reference point')
    for r in refs.values(): n(r,'target',-1000000,1000000);n(r,'tolerance',0,1000000)
    table=[]; pass_n=fail_n=0; seen=set()
    for r in rows(d.get('readings'),'readings'):
        device=t(r,'device');point=t(r,'point')
        if point not in refs:fail('unknown reference point')
        key=(device,point)
        if key in seen:fail('duplicate device-point reading pair')
        seen.add(key); ref=refs[point]
        before=n(r,'before',-1000000,1000000);after=n(r,'after',-1000000,1000000);target=ref['target'];tol=ref['tolerance']
        e1=before-target;e2=after-target;improve=abs(e1)-abs(e2)
        good=abs(e2)<=tol+1e-10*max(1,abs(target),abs(after))
        pass_n+=good;fail_n+=not good
        table.append([device,point,target,round(e1,6),round(e2,6),round(improve,6),tol,'WITHIN' if good else 'OUTSIDE'])
    return result([('Readings',len(table)),('Within tolerance',pass_n),('Outside tolerance',fail_n)],['Device','Point','Reference','Before error','After error','Abs improvement','Tolerance','Outcome'],table,['Synthetic instrument training data only. Signed error = observed minus target. Positive absolute improvement means closer to reference. Not a calibration certificate or a real release decision.'],[{'label':r[0]+'/'+r[1],'value':abs(r[4])} for r in table])

def aisle_walk(d):
    # Undirected graph for comparing a proposed pick sequence against a simple deterministic nearest-next heuristic.
    import heapq
    nodes=uniq(rows(d.get('nodes'),'nodes',60),lambda r:t(r,'node'),'node')
    origin=t(d,'origin'); finish=t(d,'finish')
    if origin not in nodes or finish not in nodes:fail('unknown origin or finish')
    graph=defaultdict(dict)
    for r in rows(d.get('edges'),'edges',100):
        a=t(r,'from');b=t(r,'to');dist=n(r,'meters',0.01,100000)
        if a==b or a not in nodes or b not in nodes or b in graph[a]:fail('invalid or duplicate aisle')
        graph[a][b]=dist;graph[b][a]=dist
    req=uniq(rows(d.get('picks'),'picks',30),lambda r:t(r,'node'),'pick node')
    if any(k not in nodes for k in req):fail('unknown pick node')
    order=sorted(req,key=lambda k:n(req[k],'sequence',1,10000,True))
    if len({req[k]['sequence'] for k in req})!=len(req):fail('duplicate pick sequence')
    def shortest(start,end):
        q=[(0,start)];best={start:0}
        while q:
            dist,here=heapq.heappop(q)
            if dist!=best[here]:continue
            if here==end:return dist
            for other,w in graph[here].items():
                new=dist+w
                if new<best.get(other,math.inf):best[other]=new;heapq.heappush(q,(new,other))
        fail('unreachable route between '+start+' and '+end)
    # require connectivity between all relevant nodes; bounded graph and picks
    current=origin;remaining=set(order);nearest=[]
    while remaining:
        chosen=min(remaining,key=lambda k:(shortest(current,k),k));nearest.append(chosen);remaining.remove(chosen);current=chosen
    table=[];totals=[]
    for label,route in [('Supplied',order),('Nearest next',nearest)]:
        path=[origin]+route+[finish];total=0
        for i,a in enumerate(path[:-1],1):
            b=path[i];dist=shortest(a,b);total+=dist
            table.append([label,i,a,b,round(dist,2),round(total,2)])
        totals.append(total)
    diff=totals[0]-totals[1]
    return result([('Supplied meters',round(totals[0],2)),('Heuristic meters',round(totals[1],2)),('Difference meters',round(diff,2))],['Strategy','Leg','From','To','Distance m','Cumulative m'],table,['Edges are undirected weighted aisles. Shortest path distance between picks, deterministic nearest-next heuristic (not globally optimal). Negative savings mean the supplied route is better. Synthetic layout only.'],[{'label':'Supplied','value':totals[0]},{'label':'Nearest next','value':totals[1]}])

def quorum(d):
    duration=n(d,'duration_minutes',15,480,True); min_quorum=n(d,'quorum',1,100,True); candidates=rows(d.get('candidates'),'candidates')
    people=uniq(rows(d.get('attendees'),'attendees'),lambda r:t(r,'person'),'person')
    if min_quorum>len(people):fail('quorum exceeds attendee count')
    required={k for k,r in people.items() if ei(r,'required',('yes','no'))=='yes'}
    availability=defaultdict(list)
    for r in rows(d.get('windows'),'windows'):
        id=t(r,'person');start=when(r,'start');end=when(r,'end')
        if id not in people or end<=start:fail('invalid availability window')
        availability[id].append((start,end))
    # Merge overlapping/adjacent availability windows so contiguous availability isn't split.
    for id,w in availability.items():
        merged=[]
        for a,b in sorted(w):
            if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(merged[-1][1],b))
            else:merged.append((a,b))
        availability[id]=merged
    from datetime import timedelta
    table=[]; seen=set()
    for r in candidates:
        start=when(r,'start')
        if start in seen:fail('duplicate candidate')
        seen.add(start); end=start+timedelta(minutes=duration)
        present={id for id in people if any(a<=start and b>=end for a,b in availability[id])}
        missed=required-present; okay=not missed and len(present)>=min_quorum
        table.append([start.isoformat(),end.isoformat(),len(present),', '.join(sorted(present)) or '—',', '.join(sorted(missed)) or '—','FEASIBLE' if okay else 'CONFLICT'])
    table.sort(key=lambda r:(r[5]!='FEASIBLE',-r[2],r[0]))
    best=next((r[0] for r in table if r[5]=='FEASIBLE'),'None')
    return result([('Candidates',len(table)),('Feasible slots',sum(r[5]=='FEASIBLE' for r in table)),('Best start',best)],['Start','End','Attendance','Available','Required missing','Outcome'],table,['A feasible slot must cover the entire duration, include all required attendees, and meet quorum. Highest attendance then earliest time breaks ties; no events created.'],[{'label':r[0][11:16],'value':r[2]} for r in table])

def parts(d):
    stock=defaultdict(int)
    for r in rows(d.get('stock'),'stock'):stock[t(r,'part')]+=n(r,'available',0,10000000,True)
    orders=uniq(rows(d.get('orders'),'orders'),lambda r:t(r,'work_order'),'work order')
    req=defaultdict(Counter)
    for r in rows(d.get('requirements'),'requirements'):
        wo=t(r,'work_order');part=t(r,'part');qty=n(r,'quantity',1,10000000,True)
        if wo not in orders:fail('unknown work order')
        req[wo][part]+=qty
    ranked=sorted(orders.items(), key=lambda kv:(n(kv[1],'priority',1,99,True),when(kv[1],'due'),kv[0]))
    out=[];ready=0;held=0
    for wo,r in ranked:
        if not req[wo]:fail('each order requires at least one part')
        missing={p:q-stock[p] for p,q in req[wo].items() if stock[p]<q}
        if not missing:
            ready+=1
            for p,q in req[wo].items():stock[p]-=q
        else:held+=1
        out.append([wo,r['priority'],', '.join(f'{p}: {q}' for p,q in sorted(req[wo].items())),', '.join(f'{p}: {q}' for p,q in sorted(missing.items())) or '—','HOLD' if missing else 'ALLOCATED'])
    return result([('Ready work orders',ready),('Held orders',held),('Remaining stock',sum(stock.values()))],['Work order','Priority','Parts requested','Shortage','Status'],out,['Priority 1 is highest. Earlier due date breaks ties. All required parts must be available to reserve an order; no partial reservations or real stock changes occur.'],[{'label':r[0],'value':sum(req[r[0]].values())} for r in out])

def downtime(d):
    groups=defaultdict(list)
    for r in rows(d.get('stops'),'stops'):
        equip=t(r,'equipment');code=t(r,'cause');start=when(r,'start');end=when(r,'end')
        if end<=start:fail('stop end must follow start')
        if minutes(start,end)>60*24*30:fail('one stop cannot exceed 30 days')
        groups[equip].append((start,end,code))
    # Reject overlapping time on same asset, as causes cannot be attributed without explicit split.
    by=defaultdict(float);cnt=Counter()
    for equip,g in groups.items():
        prev=None
        for start,end,code in sorted(g):
            if prev is not None and start<prev:fail(f'overlap for equipment {equip}; split conflicting events')
            prev=end;by[code]+=minutes(start,end);cnt[code]+=1
    total=sum(by.values());cum=0; table=[]
    for code,m in sorted(by.items(), key=lambda kv:(-kv[1],kv[0])):
        percent=100*m/total if total else 0; cum+=percent
        table.append([code,cnt[code],round(m,2),round(percent,2),round(cum,2)])
    top=table[0][0] if table else 'None'
    return result([('Downtime minutes',round(total,2)),('Equipment',len(groups)),('Top cause',top)],['Cause','Stops','Minutes','Share %','Cumulative %'],table,['Pareto ranking uses non-overlapping stops per equipment; simultaneous stops across different equipment are counted separately (asset-minutes). Not a safety assessment.'],[{'label':r[0],'value':r[2]} for r in table])

ENGINES={'escalation-pulse':escalation,'pack-proof':packout,'custody-relay':custody,'approve-grid':approvals,'gauge-trace':gauge,'quorum-align':quorum,'parts-bridge':parts,'downtime-pareto':downtime,'aisle-walk':aisle_walk}
