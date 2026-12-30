"""Eight deterministic, synthetic-data design workflows. No model inference."""
from __future__ import annotations
import math
from collections import Counter, defaultdict

def number(x, field, lo=0, hi=1_000_000):
    if isinstance(x, bool) or not isinstance(x, (int,float)) or not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"{field} must be a finite number between {lo} and {hi}.")
    return x
def string(x, field):
    if not isinstance(x,str) or not x.strip() or len(x.strip())>300:
        raise ValueError(f"{field} requires 1–300 characters.")
    return x.strip()
def integer(x, field, lo=0, hi=1_000_000):
    x=number(x,field,lo,hi)
    if int(x)!=x: raise ValueError(f"{field} must be a whole number.")
    return int(x)
def yesno(x, field):
    if x not in ("Yes","No"): raise ValueError(f"{field} must be Yes or No.")
    return x=="Yes"
def split(x, field):
    items=[v.strip() for v in string(x,field).split(",")]
    if not all(items) or len(items)>20 or len(set(items))!=len(items): raise ValueError(f"{field} must contain up to 20 unique comma-separated entries.")
    return items
def rows(x,fields,min_rows=1):
    if not isinstance(x,list) or not min_rows<=len(x)<=60: raise ValueError(f"Enter {min_rows}–60 rows.")
    expected=set(fields)
    for row in x:
        if not isinstance(row,dict) or set(row)!=expected: raise ValueError("Unexpected or missing input columns.")
    return x
def done(stats,columns,table,notes):
    return {"stats":[{"label":k,"value":v} for k,v in stats],"columns":columns,"rows":table,"notes":notes}
def frame(rows_in):
    table=[]; safe=0; sumcrop=0
    for r in rows(rows_in,"format sw sh tw th fx fy fw fh margin".split()):
        name=string(r["format"],"Format")
        sw=integer(r["sw"],"Source width",1,24000);sh=integer(r["sh"],"Source height",1,24000)
        tw=integer(r["tw"],"Target width",1,24000);th=integer(r["th"],"Target height",1,24000)
        fx=number(r["fx"],"Focal X",0,sw);fy=number(r["fy"],"Focal Y",0,sh)
        fw=number(r["fw"],"Focal width",1,sw);fh=number(r["fh"],"Focal height",1,sh)
        if fx+fw>sw or fy+fh>sh: raise ValueError("Focal rectangle must fit the source image.")
        m=number(r["margin"],"Margin (%)",0,49)/100
        scale=max(tw/sw,th/sh)
        x=(sw*scale-tw)/2;y=(sh*scale-th)/2
        left,top,right,bottom=fx*scale-x,fy*scale-y,(fx+fw)*scale-x,(fy+fh)*scale-y
        ok=left>=m*tw-1e-9 and top>=m*th-1e-9 and right<=tw*(1-m)+1e-9 and bottom<=th*(1-m)+1e-9
        crop=100*(1-tw*th/(scale*scale*sw*sh))
        sumcrop+=crop;safe+=ok
        table.append([name,f"{tw}×{th}",f"{scale:.3f}×",f"{max(crop,0):.1f}%",f"{left:.0f}, {top:.0f}, {right:.0f}, {bottom:.0f}","SAFE" if ok else "REFRAME"])
    return done([("Variants",len(table)),("Safe",safe),("Needs reframing",len(table)-safe),("Mean crop",f"{max(sumcrop/len(table),0):.1f}%")],["Format","Target px","Cover scale","Area cropped","Focal bounds (target px)","Check"],table,["Centered cover cropping only; no actual image processing. Reframe if a focal rectangle intersects a protected margin."])

def campaign(rs):
    table=[];seen=set();issues=0;ready=0
    for r in rows(rs,"channel language variant w h target_w target_h actual_mb max_mb approved".split()):
        parts=[string(r[k],k.title()) for k in ["channel","language","variant"]]
        w=integer(r["w"],"Width",1,24000);h=integer(r["h"],"Height",1,24000)
        tw=integer(r["target_w"],"Target width",1,24000);th=integer(r["target_h"],"Target height",1,24000)
        actual=number(r["actual_mb"],"File size (MB)",0,2000);limit=number(r["max_mb"],"Max size (MB)",0.001,2000)
        approved=yesno(r["approved"],"Approved")
        key=tuple(p.casefold() for p in parts);flags=[]
        if key in seen: flags.append("Duplicate variant")
        seen.add(key)
        if (w,h)!=(tw,th): flags.append("Wrong dimensions")
        if actual>limit: flags.append("File exceeds size budget")
        if not approved: flags.append("Approval pending")
        issues+=len(flags);ready+=not flags
        table.append(parts+[f"{w}×{h}",f"{actual:g}/{limit:g} MB","; ".join(flags) or "READY"])
    return done([("Assets",len(table)),("Ready",ready),("Blocked",len(table)-ready),("Total issues",issues)],["Channel","Locale","Variant","Supplied px","File budget","Preflight"],table,["Specifications are supplied by the user, not assumed platform rules. No file uploads or publishing."])

def release(rs):
    table=[]; groups=Counter(); blocked=0
    for r in rows(rs,"item audience kind impact text published".split()):
        item=string(r["item"],"Item"); audience=string(r["audience"],"Audience")
        kind=string(r["kind"],"Category"); impact=string(r["impact"],"Impact")
        if kind not in ("Added","Changed","Fixed","Deprecated","Removed","Security"): raise ValueError("Unknown change category.")
        if impact not in ("Low","Medium","High"): raise ValueError("Unknown impact.")
        line=string(r["text"],"Release wording");approved=yesno(r["published"],"Approved")
        blocker=(kind in ("Removed","Deprecated") or impact=="High") and not approved
        blocked+=blocker;groups[audience]+=1
        action="HOLD: review high-impact wording" if blocker else "READY FOR OUTLINE" if approved else "REVIEW"
        table.append([audience,kind,item,impact,line,action])
    order={"Security":0,"Removed":1,"Deprecated":2,"Changed":3,"Added":4,"Fixed":5}
    table.sort(key=lambda x:(x[0].casefold(),order[x[1]],x[2].casefold()))
    return done([("Items",len(table)),("Audiences",len(groups)),("High-impact holds",blocked),("Approved",sum(x[-1]=="READY FOR OUTLINE" for x in table))],["Audience","Category","Item","Impact","Draft wording","Next step"],table,["Grouped editorial outline; it does not send or publish release notes. Unapproved wording remains for human review."])

def typers(rs):
    table=[];total=0
    for r in rows(rs,"style minimum maximum min_view max_view lh cpl avg_em".split()):
        name=string(r["style"],"Style")
        lo=number(r["minimum"],"Minimum font px",8,200);hi=number(r["maximum"],"Maximum font px",lo,300)
        vmin=number(r["min_view"],"Minimum viewport px",200,4000);vmax=number(r["max_view"],"Maximum viewport px",vmin+1,8000)
        lh=number(r["lh"],"Line height multiplier",0.8,3)
        cpl=integer(r["cpl"],"Target characters per line",15,150);avg=number(r["avg_em"],"Average em width",0.2,1)
        slope=(hi-lo)/(vmax-vmin);inter=lo-slope*vmin;mid=(lo+hi)/2
        css=f"clamp({lo:g}px, calc({inter:.4f}px {'+' if slope>=0 else '-'} {abs(slope*100):.4f}vw), {hi:g}px)"
        width=mid*cpl*avg;total+=width
        table.append([name,css,f"{mid:.1f}px",f"{mid*lh:.1f}px",f"{width:.1f}px",f"{lh:g}"])
    return done([("Type styles",len(table)),("Mean column estimate",f"{total/len(table):.1f}px")],["Style","Responsive formula","Midpoint size","Line at midpoint","Measure estimate","Line height"],table,["Estimates assume an average glyph width. Real typography needs font and language testing. CSS is returned as inert text, not executed."])

def affinity(rs):
    data=rows(rs,"person cards".split(),2); people=set(); counts=Counter(); items=set()
    for r in data:
        person=string(r["person"],"Participant")
        if person in people: raise ValueError("One row per participant; combine groups with |.")
        people.add(person)
        raw=string(r["cards"],"Grouping")
        groups=[split(g,"Group") for g in raw.split("|")]
        if len(groups)>15: raise ValueError("Too many groups.")
        cards=[v for g in groups for v in g]
        if len(set(cards))!=len(cards): raise ValueError("A participant cannot place one card twice.")
        if len(cards)>30: raise ValueError("At most 30 cards per participant.")
        items.update(cards)
        for a in cards:
            for b in cards:
                if a<b: counts[(a,b,"seen")]+=1
        for g in groups:
            for a in g:
                for b in g:
                    if a<b: counts[(a,b,"same")]+=1
    if len(items)>40: raise ValueError("At most 40 distinct cards across participant rows.")
    table=[]
    for a in sorted(items):
        for b in sorted(items):
            if a>=b or not counts[(a,b,"seen")]: continue
            n=counts[(a,b,"seen")];same=counts[(a,b,"same")];pct=100*same/n
            table.append([a,b,same,n,round(pct,1)])
    table.sort(key=lambda x:(-x[4],-x[3],x[0],x[1]))
    return done([("Participants",len(people)),("Unique cards",len(items)),("Observed pairs",len(table)),("Strong pairs ≥75%",sum(x[4]>=75 for x in table))],["Card A","Card B","Co-grouped","Both seen","Similarity %"],table,["Pair denominators include only participants who placed both cards. Use synthetic card names; no identifying research data."])

def funnel(rs):
    segments=defaultdict(dict)
    for r in rows(rs,"segment step label entrants".split(),2):
        segment=string(r["segment"],"Segment");step=integer(r["step"],"Step number",1,25)
        label=string(r["label"],"Step label");n=integer(r["entrants"],"Entrants",0,10000000)
        if step in segments[segment]: raise ValueError("Duplicate step within a segment.")
        segments[segment][step]=(label,n)
    table=[];start=0;end=0;losses=[]
    for segment,steps in sorted(segments.items()):
        if sorted(steps)!=list(range(1,len(steps)+1)) or len(steps)<2:
            raise ValueError("Each segment needs consecutive step numbers beginning at 1, with at least two steps.")
        base=steps[1][1]
        if not base: raise ValueError("Each segment needs nonzero initial entrants.")
        previous=base;start+=base
        for step,(label,n) in sorted(steps.items()):
            if n>previous: raise ValueError("Entrants cannot increase after a previous step in the same sequential funnel.")
            dropped=previous-n
            pct=None if previous==0 else round(100*n/previous,2)
            table.append([segment,step,label,n,dropped,"N/A" if pct is None else f"{pct:.2f}%",f"{100*n/base:.2f}%"])
            if step>1: losses.append((dropped,segment,label))
            previous=n
        end+=previous
    largest=max(losses)
    return done([("Segments",len(segments)),("Initial entrants",start),("Final completions",end),("Overall conversion",f"{100*end/start:.2f}%"),("Largest step loss",f"{largest[0]} at {largest[1]} / {largest[2]}")],["Segment","Step","Label","Entrants","Lost from prior","Step retention","From initial"],table,["Sequential aggregate funnel only. Do not paste individual event identifiers, customer records, or marketing contact data. Different segment funnels should represent comparable final outcomes."])

def entitle(rs):
    table=[];seen=set();gaps=0;permissions=Counter()
    for r in rows(rs,"feature tier expected actual quota expected_quota".split()):
        feature=string(r["feature"],"Feature");tier=integer(r["tier"],"Tier rank",1,20)
        exp=yesno(r["expected"],"Expected access");actual=yesno(r["actual"],"Observed access")
        cap=integer(r["quota"],"Observed quota",0,1_000_000); target=integer(r["expected_quota"],"Expected quota",0,1_000_000)
        if not exp and target: raise ValueError("Expected quota must be zero when expected access is No.")
        key=(feature.casefold(),tier)
        if key in seen: raise ValueError("Duplicate feature/tier pair.")
        seen.add(key);permissions[feature]+=actual
        flags=[]
        if exp!=actual: flags.append("ACCESS MISMATCH")
        if cap!=target: flags.append("QUOTA MISMATCH")
        if not actual and cap: flags.append("DISABLED WITH QUOTA")
        gaps+=bool(flags)
        table.append([feature,tier,"Yes" if exp else "No","Yes" if actual else "No",target,cap,"; ".join(flags) or "MATCH"])
    table.sort(key=lambda x:(x[-1]=="MATCH",x[0].casefold(),x[1]))
    return done([("Checks",len(table)),("Mismatches",gaps),("Matched",len(table)-gaps),("Features",len(permissions))],["Feature","Tier rank","Expected access","Observed access","Expected quota","Observed quota","Comparison"],table,["Audits pasted entitlement fixtures only. Does not enforce access, check real accounts, or change billing."])

def roadmap(rs):
    table=[];scores=0
    for r in rows(rs,"feature reach impact confidence effort source".split()):
        feature=string(r["feature"],"Feature");reach=integer(r["reach"],"Eligible reach",0,10000000)
        impact=number(r["impact"],"Impact score",0,3);confidence=number(r["confidence"],"Confidence %",0,100)
        effort=number(r["effort"],"Effort person-weeks",0.1,10000);source=string(r["source"],"Evidence")
        rice=reach*impact*(confidence/100)/effort
        scores+=rice
        table.append([feature,reach,impact,confidence,effort,source,round(rice,3)])
    table.sort(key=lambda x:(-x[-1],x[0].casefold()))
    return done([("Candidates",len(table)),("Top scoring",table[0][0]),("Total effort wk",round(sum(x[4] for x in table),2)),("Low confidence <50%",sum(x[3]<50 for x in table))],["Feature","Reach","Impact","Confidence %","Effort weeks","Evidence reference","RICE score"],table,["Reach × impact × confidence fraction ÷ effort. This is exploratory prioritization, not an automatic roadmap or production forecast."])

ANALYZE={"framefocal":frame,"campaignspec":campaign,"releaseaudience":release,"typescale":typers,"affinitymap":affinity,"funneltrace":funnel,"tierfeaturegrid":entitle,"roadmapsignal":roadmap}
