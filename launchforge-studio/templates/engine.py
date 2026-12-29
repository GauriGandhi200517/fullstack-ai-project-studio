"""Strict declarative app runtime. No eval, arbitrary code, or external calls."""
import datetime, math, re
MAX_ROWS=250
TYPES={'text','number','checkbox','date'}
OPS={'add','subtract','multiply','divide','percent'}
MODES={'tracker','calculator','scorer'}
KEY=re.compile(r'^[a-z][a-z0-9_]{0,23}$')
NAME=re.compile(r'^[A-Za-z0-9][A-Za-z0-9 _-]{1,48}$')
def _clean_text(value,maximum,minimum=0):
    if not isinstance(value,str) or len(value)>maximum or len(value.strip())<minimum: raise ValueError('Invalid text')
    if any(ord(c)<32 and c not in '\n\t' for c in value): raise ValueError('Invalid text control character')
    return value.strip()
def _numeric(value,low=-1e6,high=1e6):
    if type(value) not in (float,int) or not low<=value<=high or not math.isfinite(value): raise ValueError('Number outside allowed range')
    return value
def validate_blueprint(b):
    if not isinstance(b,dict) or set(b)-{'name','idea','mode','palette','fields','sample_rows','operation','weights'}: raise ValueError('Unexpected blueprint fields')
    name=_clean_text(b.get('name'),49,2)
    if not NAME.fullmatch(name): raise ValueError('Name: 2–49 letters, digits, spaces, _ or -')
    idea=_clean_text(b.get('idea'),600,3)
    mode=b.get('mode')
    palette=b.get('palette','indigo')
    if mode not in MODES or palette not in {'indigo','teal','coral','violet'}: raise ValueError('Choose a supported mode and palette')
    fields=b.get('fields')
    if not isinstance(fields,list) or not 2<=len(fields)<=8: raise ValueError('Choose 2 to 8 fields')
    seen=set(); validated=[]
    for f in fields:
        if not isinstance(f,dict) or set(f)!={'key','label','kind'}: raise ValueError('Fields require key, label and kind')
        key=f.get('key'); lbl=_clean_text(f.get('label'),36,1); kind=f.get('kind')
        if not isinstance(key,str) or not KEY.fullmatch(key) or key in seen or key in {'__proto__','constructor','prototype'} or kind not in TYPES: raise ValueError('Invalid or duplicate field key/type')
        seen.add(key); validated.append({'key':key,'label':lbl,'kind':kind})
    numeric=[f['key'] for f in validated if f['kind']=='number']
    out={'name':name,'idea':idea,'mode':mode,'palette':palette,'fields':validated}
    if mode=='calculator':
        op=b.get('operation')
        if not isinstance(op,dict) or set(op)!={'kind','left','right'} or op.get('kind') not in OPS or op.get('left') not in numeric or op.get('right') not in numeric or op['left']==op['right']:raise ValueError('Calculator needs two different number fields and an operation')
        out['operation']=op
    if mode=='scorer':
        weights=b.get('weights')
        if not isinstance(weights,dict) or len(weights)<1 or set(weights)!=set(numeric):raise ValueError('Set one weight per numeric score field')
        for weight in weights.values(): _numeric(weight,0,100)
        if sum(weights.values())<=0:raise ValueError('At least one positive weight is required')
        out['weights']=weights
    samples=b.get('sample_rows',[])
    if not isinstance(samples,list) or len(samples)>10: raise ValueError('At most 10 synthetic sample rows')
    out['sample_rows']=[validate_row(out,r) for r in samples]
    return out
def validate_row(b,row):
    if not isinstance(row,dict) or set(row)!={f['key'] for f in b['fields']}:raise ValueError('Row does not match fields')
    out={}
    for f in b['fields']:
        k=f['key'];v=row[k];t=f['kind']
        if t=='text':out[k]=_clean_text(v,240)
        elif t=='number':out[k]=_numeric(v,0,100) if b['mode']=='scorer' else _numeric(v)
        elif t=='checkbox':
            if type(v) is not bool:raise ValueError('Expected checkbox value')
            out[k]=v
        elif t=='date':
            if v=='':out[k]='';continue
            if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d\d-\d\d',v):raise ValueError('Expected ISO date')
            out[k]=datetime.date.fromisoformat(v).isoformat()
    return out
def evaluate(b,rows):
    if not isinstance(rows,list) or len(rows)>MAX_ROWS:raise ValueError('Maximum 250 records')
    rows=[validate_row(b,r) for r in rows]
    values=[]
    if b['mode']=='calculator':
        op=b['operation'];k=op['kind']
        for row in rows:
            a,c=row[op['left']],row[op['right']]
            val={'add':lambda:a+c,'subtract':lambda:a-c,'multiply':lambda:a*c,'divide':lambda:a/c if c else None,'percent':lambda:a/c*100 if c else None}[k]()
            values.append(round(val,5) if val is not None and math.isfinite(val) else None)
    if b['mode']=='scorer':
        w=b['weights'];total=sum(w.values())
        values=[round(math.fsum(row[k]*(v/total) for k,v in w.items()),4) for row in rows]
    metrics={'records':len(rows)}
    if values:
        valid=[v for v in values if v is not None]
        if valid:
            scale=max(abs(v) for v in valid)
            # Normalize before aggregating to prevent overflow even for repeated huge results.
            mean=scale*max(-1.0,min(1.0,math.fsum(v/scale for v in valid)/len(valid))) if scale else 0
            metrics['mean_result']=round(mean,4) if math.isfinite(mean) else None
        else: metrics['mean_result']=None
        metrics['unavailable']=len(values)-len(valid)
    for f in b['fields']:
        if f['kind']=='checkbox':metrics[f['key']+'_complete']=sum(row[f['key']] for row in rows)
    return {'rows':rows,'values':values,'metrics':metrics}
