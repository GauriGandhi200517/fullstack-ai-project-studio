"""First-fit shelf packing. Dimensions in arbitrary consistent units."""
from math import isfinite
from decimal import Decimal, InvalidOperation
SCALE=1000
import re
def num(v,lo,hi):
    if type(v) not in (int,float,str):raise ValueError()
    f=float(v)
    if not isfinite(f) or not lo<=f<=hi:raise ValueError()
    return f
def dimension(v,lo,hi):
    f=num(v,lo,hi)
    try: d=Decimal(str(v))*SCALE
    except InvalidOperation: raise ValueError() from None
    if d!=int(d):raise ValueError('Use no more than 3 decimal places')
    return int(d)
def integer(v,lo,hi):
    f=num(v,lo,hi)
    if f!=int(f):raise ValueError()
    return int(f)
def analyze(x):
    if set(x)!={'width','height','gap','pieces'}:raise ValueError()
    W=dimension(x['width'],1,10000);H=dimension(x['height'],1,10000);g=dimension(x['gap'],0,1000)
    raw=x['pieces']
    if not isinstance(raw,list) or not 1<=len(raw)<=60:raise ValueError()
    pcs=[];ids=set()
    for r in raw:
        if not isinstance(r,list) or len(r)!=5:raise ValueError()
        ident=r[0]
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,20}',ident) or ident in ids:raise ValueError()
        ids.add(ident);a=dimension(r[1],.01,10000);b=dimension(r[2],.01,10000);q=integer(r[3],1,100)
        rotate=r[4]
        if type(rotate)!=bool:raise ValueError()
        for k in range(q):
            pcs.append({'type':ident,'id':f'{ident}-{k+1}','w':a,'h':b,'rotatable':rotate})
        if len(pcs)>100:raise ValueError()
    pcs.sort(key=lambda p:(-max(p['w'],p['h']),-p['w']*p['h'],p['id']))
    shelves=[];placed=[];unplaced=[]
    for p in pcs:
        orientations=[(p['w'],p['h'],False)]
        if p['rotatable'] and p['w']!=p['h']:orientations.append((p['h'],p['w'],True))
        found=None
        for index,s in enumerate(shelves):
            for ww,hh,rotated in sorted(orientations,key=lambda t:(t[0],t[1])):
                if hh<=s['h'] and s['next_x']+ww<=W:
                    found=(index,s['next_x'],s['y'],ww,hh,rotated);break
            if found:break
        if not found:
            y=shelves[-1]['y']+shelves[-1]['h']+g if shelves else 0
            options=[(ww,hh,rot) for ww,hh,rot in orientations if ww<=W and y+hh<=H]
            if options:
                ww,hh,rot=min(options,key=lambda t:(t[1],t[0]))
                shelves.append({'y':y,'h':hh,'next_x':0})
                found=(len(shelves)-1,0,y,ww,hh,rot)
        if not found:unplaced.append({'id':p['id'],'w':p['w'],'h':p['h']});continue
        index,px,py,ww,hh,rot=found
        shelves[index]['next_x']=px+ww+g
        placed.append({'id':p['id'],'type':p['type'],'x':round(px,6),'y':round(py,6),'w':ww,'h':hh,'rotated':rot})
    area=sum(p['w']*p['h'] for p in placed)
    for p in placed:
        for k in ('x','y','w','h'):p[k]/=SCALE
    for p in unplaced:
        for k in ('w','h'):p[k]/=SCALE
    return {'sheet_width':W/SCALE,'sheet_height':H/SCALE,'gap':g/SCALE,'total':len(pcs),'packed':len(placed),'unplaced_count':len(unplaced),'occupancy_percent':round(100*area/(W*H),2),'shelves':len(shelves),'placed':placed,'unplaced':unplaced}
