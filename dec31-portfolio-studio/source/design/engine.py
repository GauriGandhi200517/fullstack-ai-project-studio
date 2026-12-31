"""Deterministic analysis engines. No inference, external I/O, or persistent data."""
from __future__ import annotations
from collections import Counter
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
import math,re
from catalog import CATALOG

def txt(v,key,empty=False,limit=240):
    if not isinstance(v,str) or len(v)>limit or any(ord(x)<32 for x in v):raise ValueError(f'{key} must be text, at most {limit} characters.')
    v=v.strip()
    if not v and not empty:raise ValueError(f'{key} is required.')
    return v

def num(v,key,lo=0,hi=1_000_000,whole=False):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi or (whole and int(v)!=v):raise ValueError(f'{key} must be {"a whole" if whole else "a finite"} number from {lo} to {hi}.')
    return int(v) if whole else v

def choice(v,key,opts):
    if v not in opts:raise ValueError(f'{key} must be one of {", ".join(opts)}.')
    return v

def unique(values,key):
    if len(set(values))!=len(values):raise ValueError(f'{key} values must be unique.')

def result(stats,columns,rows,notes,chart=None):
    vals=[{'label':k,'value':v} for k,v in stats]
    return {'metrics':vals,'columns':columns,'rows':rows,'notes':notes,'chart':chart or []}

def token_cascade(rows):
    tokens={}
    for r in rows:
        k=txt(r['token'],'Token name',limit=64)
        if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}',k):raise ValueError('Token names use alphanumeric, ., -, _ characters.')
        if k in tokens:raise ValueError('Token names must be unique.')
        tokens[k]=(choice(r['kind'],'Kind',['literal','alias']),txt(r['value'],'Value',limit=150))
    out=[]; counts=Counter()
    for start in tokens:
        path=[]; cur=start
        while True:
            if cur in path:
                status='Cycle'; terminal='—'; path.append(cur); break
            path.append(cur)
            if cur not in tokens:status='Missing'; terminal='—'; break
            kind,val=tokens[cur]
            if kind=='literal':status='Resolved';terminal=val;break
            cur=val
        counts[status]+=1
        out.append([start,' → '.join(path),status,terminal])
    return result([('Tokens',len(tokens)),('Resolved',counts['Resolved']),('Missing targets',counts['Missing']),('Cycle affected',counts['Cycle'])],['Token','Resolution path','Status','Literal value'],out,['An alias is one exact name, not an expression. Cycle and missing counts include affected upstream aliases. No source files are edited.'],[{'label':k,'value':counts[k]} for k in ['Resolved','Missing','Cycle']])




def hex_rgb(value):
    s=txt(value,'sRGB hex',limit=7)
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',s):raise ValueError('Use six-digit hex colors, e.g. #ffffff.')
    return s.lower(),[int(s[i:i+2],16)/255 for i in [1,3,5]]

def lab(rgb):
    r,g,b=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in rgb]
    xyz=[(.4124564*r+.3575761*g+.1804375*b)/.95047,(.2126729*r+.7151522*g+.0721750*b),(.0193339*r+.1191920*g+.9503041*b)/1.08883]
    delta=6/29; f=lambda t:t**(1/3) if t>delta**3 else t/(3*delta*delta)+4/29
    x,y,z=map(f,xyz);return (116*y-16,500*(x-y),200*(y-z))

def color_delta(rows):
    out=[];names=[];chart=[];flagged=0
    for r in rows:
        n=txt(r['name'],'Pair name',limit=80);names.append(n);ref,rgb=hex_rgb(r['reference']);c,crgb=hex_rgb(r['candidate']);threshold=num(r['threshold'],'Review threshold',0,300)
        delta=math.dist(lab(rgb),lab(crgb));flagged+=delta>threshold
        out.append([n,ref,c,round(delta,4),threshold,'Review' if delta>threshold else 'Within threshold']);chart.append({'label':n,'value':round(delta,4)})
    unique(names,'Pair name')
    return result([('Pairs',len(rows)),('Above threshold',flagged),('Maximum ΔE76',max(x[3] for x in out))],['Pair','Reference','Candidate','ΔE76','Threshold','Status'],out,['Converts gamma-encoded sRGB to linear RGB, XYZ relative to D65 white point, then CIE Lab. CIE76 distance is Euclidean; it is not CIEDE2000 or evidence of accessible contrast.'],chart)

def asset_delivery(rows):
    names=[];out=[];chart=[];over=0;total=0
    for r in rows:
        n=txt(r['name'],'Scenario',limit=80);names.append(n);slot=num(r['slot'],'Slot width',1,10000);dpr=num(r['dpr'],'DPR',0.25,8);budget=num(r['budget'],'Budget',0,1_000_000)
        raw=txt(r['variants'],'Candidates',limit=300);pairs=[]
        for part in raw.split(','):
            m=re.fullmatch(r'\s*(\d{1,5}):(\d{1,7}(?:\.\d{1,3})?)\s*',part)
            if not m:raise ValueError('Candidates must look like 320:22,640:48 (width:sizeKiB).')
            width=num(int(m[1]),'Candidate width',1,40000,True);size=num(float(m[2]),'Size',0.001,1_000_000);pairs.append((width,size))
        if len(pairs)>16:raise ValueError('At most 16 candidates.')
        unique([p[0] for p in pairs],'Widths');pairs.sort();target=slot*dpr
        pick=next((p for p in pairs if p[0]>=target),pairs[-1]);total+=pick[1];over+=pick[1]>budget
        srcset=', '.join(f'asset-{w}.webp {w}w' for w,s in pairs)
        out.append([n,round(target,2),pick[0],pick[1],budget,'Review budget' if pick[1]>budget else 'Within budget','Upscale risk' if pick[0]<target else 'Sufficient pixels',srcset]);chart.append({'label':n,'value':pick[1]})
    unique(names,'Scenario')
    return result([('Scenarios',len(rows)),('Predicted total KiB',round(total,3)),('Over budget',over)],['Scenario','Target px','Selected width','Selected KiB','Budget KiB','Budget','Resolution','Illustrative srcset'],out,['This simple heuristic selects the smallest width at least slot × DPR, or the largest if none qualifies. Browser selection also depends on actual sizes, cache, connection and other factors. Filenames are placeholders; no images are fetched.'],chart)


def form_copy_lint(rows):
    names=[];out=[];issues=Counter()
    for r in rows:
        n=txt(r['id'],'Field ID',limit=80);names.append(n);label=txt(r['label'],'Label',True,120);required=choice(r['required'],'Required',['yes','no']);indicated=choice(r['indicated'],'Indicator shown',['yes','no']);err=txt(r['error'],'Error example',True,300);keyword=txt(r['prefix'],'Keyword',limit=60);flags=[]
        if not label:flags.append('Missing visible label')
        if required=='yes' and indicated=='no':flags.append('Missing required indicator')
        if required=='no' and indicated=='yes':flags.append('Unexpected required indicator')
        if required=='yes' and not err:flags.append('Missing required error example')
        if err and not re.search(r'(?<!\w)'+re.escape(keyword)+r'(?!\w)',err,re.IGNORECASE):flags.append('Keyword not found in error')
        for flag in flags:issues[flag]+=1
        out.append([n,label or '—',required,indicated,err or '—','; '.join(flags) or 'No structural findings'])
    unique(names,'Field ID')
    labels=Counter(txt(r['label'],'Label',True,120).casefold() for r in rows if r['label'].strip())
    return result([('Fields',len(rows)),('Flagged fields',sum(x[-1]!='No structural findings' for x in out)),('Missing labels',issues['Missing visible label']),('Repeated label strings',sum(k>1 for k in labels.values()))],['ID','Label','Required','Indicator','Error example','Review cues'],out,['Exact keyword presence is a structural cue, not a semantic or accessibility judgement. Optional fields may have validation requirements; missing examples are only flagged here for required fields. Repeated label strings are counted separately, not assumed erroneous.'],[{'label':k,'value':v} for k,v in issues.items()])

ANALYZE={
    'tokencascade': token_cascade,
    'colordelta': color_delta,
    'assetdelivery': asset_delivery,
    'formcopylint': form_copy_lint
}
def analyze(slug,payload):
    if slug not in ANALYZE:raise ValueError('Unknown workflow.')
    if not isinstance(payload,dict) or set(payload)!={'rows'}:raise ValueError('Expected an object containing rows only.')
    rows=payload['rows'];fields={x['key'] for x in CATALOG[slug]['fields']}
    if not isinstance(rows,list) or not 1<=len(rows)<=48:raise ValueError('Provide 1–48 input rows.')
    for r in rows:
        if not isinstance(r,dict) or set(r)!=fields:raise ValueError('Unknown or missing input columns.')
    return ANALYZE[slug](rows)
