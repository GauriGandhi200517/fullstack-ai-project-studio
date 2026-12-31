"""Eight small, local-only developer workflows. Synthetic data only."""
from copy import deepcopy
import hashlib
import hmac
import json
import math
import re
from urllib.parse import urlsplit, urlunsplit, quote

def ensure(ok, msg):
    if not ok:
        raise ValueError(msg)

def obj(v, label='object'):
    ensure(isinstance(v,dict),f'{label} must be an object')
    return v

def arr(v,label='list',limit=80):
    ensure(isinstance(v,list) and len(v)<=limit,f'{label} must be a list of at most {limit} items')
    return v

def string(v,label='text',limit=2000):
    ensure(isinstance(v,str) and len(v)<=limit,f'{label} must be text up to {limit} characters')
    return v

def number(v,label='number',minval=0,maxval=1000000):
    ensure(type(v) in (int,float) and minval<=v<=maxval and math.isfinite(v),f'{label} must be a finite number from {minval} to {maxval}')
    return v

def integer(v,label='integer',minval=0,maxval=1000000):
    ensure(type(v)==int and minval<=v<=maxval,f'{label} must be an integer from {minval} to {maxval}')
    return v

def unique(v, label):
    ensure(len(set(v))==len(v),f'{label} contains duplicates')

def _json_equal(a,b):
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return a==b
    if type(a) is not type(b): return False
    if isinstance(a,list): return len(a)==len(b) and all(_json_equal(x,y) for x,y in zip(a,b))
    if isinstance(a,dict): return a.keys()==b.keys() and all(_json_equal(v,b[k]) for k,v in a.items())
    return a==b

def _pointer(s):
    string(s,'path',512)
    ensure(s=='' or s.startswith('/'),'path must be empty or a JSON Pointer starting with /')
    ensure(not re.search(r'~(?![01])',s),'invalid JSON Pointer escape')
    return [k.replace('~1','/').replace('~0','~') for k in s[1:].split('/')] if s else []

def _idx(v,k,add=False):
    if k=='-' and add:return len(v)
    ensure(re.fullmatch(r'0|[1-9][0-9]{0,4}', k) is not None,'invalid list index')
    i=int(k); ensure(i<len(v) or (add and i==len(v)),'list index outside document')
    return i

def _get(v,k):
    if isinstance(v,list): return v[_idx(v,k)]
    ensure(isinstance(v,dict) and k in v,'missing path')
    return v[k]

def patchpreview(d):
    ensure('document' in d,'document required')
    working=deepcopy(d['document']); ops=arr(d.get('operations'),'operations',40); rows=[]
    for i,operation in enumerate(ops):
        o=obj(operation); kind=o.get('op')
        ensure(kind in ('test','add','remove','replace'),'only add, remove, replace, test supported')
        path=string(o.get('path'),'path',512); parts=_pointer(path)
        ensure(kind=='remove' or 'value' in o,'value required')
        if kind=='test':
            cur=working
            for part in parts:cur=_get(cur,part)
            ensure(_json_equal(cur,o['value']),f'operation {i+1}: test failed')
        elif not parts:
            ensure(kind!='remove','removing the entire document is unsupported')
            working=deepcopy(o['value'])
        else:
            cur=working
            for part in parts[:-1]:cur=_get(cur,part)
            key=parts[-1]
            if isinstance(cur,list):
                idx=_idx(cur,key,kind=='add')
                if kind=='add':cur.insert(idx,deepcopy(o['value']))
                elif kind=='remove':cur.pop(idx)
                else:cur[idx]=deepcopy(o['value'])
            else:
                ensure(isinstance(cur,dict),'parent must be object or array')
                ensure(kind=='add' or key in cur,'path does not exist')
                if kind=='remove':del cur[key]
                else:cur[key]=deepcopy(o['value'])
        rows.append({'Step':i+1,'Operation':kind,'Pointer':path or '(root)','Outcome':'passed' if kind=='test' else 'applied'})
    return {'metrics':{'Operations applied':len(ops),'Assertions passed':sum(x['Operation']=='test' for x in rows)},'rows':rows,'output':working,'note':'Atomic dry run: no original file is changed. Unsupported move/copy operations are rejected.'}

def tokenbucket(d):
    capacity=number(d.get('capacity'),'capacity',0.000001,10000)
    refill=number(d.get('refill_per_second'),'refill_per_second',0,10000)
    balance=number(d.get('initial_tokens',capacity),'initial_tokens',0,capacity)
    prev=0; rows=[]; accepted=0
    for i,e in enumerate(arr(d.get('events'),'events',100)):
        e=obj(e); t=number(e.get('time'),'time',0,86400); cost=number(e.get('cost'),'cost',0.000001,10000)
        ensure(t>=prev,'event times must be nondecreasing')
        balance=min(capacity,balance+(t-prev)*refill); before=balance
        # compare exact binary floating point within a safe precision
        ok=balance>=cost or math.isclose(balance,cost,rel_tol=1e-12,abs_tol=1e-12)
        if ok:balance=max(0,balance-cost);accepted+=1
        rows.append({'Event':i+1,'Time (s)':t,'Cost':cost,'Tokens before':round(before,6),'Decision':'allow' if ok else 'deny','Tokens after':round(balance,6)})
        prev=t
    return {'metrics':{'Allowed':accepted,'Denied':len(rows)-accepted,'Remaining tokens':round(balance,6)},'rows':rows,'note':'One hypothetical requester. Denied requests consume no tokens; no network or real service access.'}


def strict_pairs(pairs):
    v={}
    for k,x in pairs:
        if k in v:raise ValueError('duplicate object key')
        v[k]=x
    return v

def strict_constant(s):
    raise ValueError('nonstandard numeric constant')

def strict_float(s):
    n=float(s)
    ensure(math.isfinite(n),'nonfinite number')
    return n

def strict_json(s):
    return json.loads(s,object_pairs_hook=strict_pairs,parse_constant=strict_constant,parse_float=strict_float)


def typeroute(d):
    disc=string(d.get('discriminator'),'discriminator',80)
    ensure(bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',disc)),'invalid discriminator property name')
    variants=obj(d.get('variants'),'variants')
    ensure(1<=len(variants)<=20,'1–20 variants required')
    accepted_types={'string','number','boolean','null','string[]','number[]'}
    def compatible(t,v):
        if t=='string':return isinstance(v,str)
        if t=='number':return type(v) in (int,float) and abs(v)<=1e100
        if t=='boolean':return type(v)==bool
        if t=='null':return v is None
        if t=='string[]':return isinstance(v,list) and all(compatible('string',x) for x in v)
        if t=='number[]':return isinstance(v,list) and all(compatible('number',x) for x in v)
        return False
    for tag,fields in variants.items():
        string(tag,'variant name',80); obj(fields,'variant fields');ensure(len(fields)<=25,'too many fields')
        for field,t in fields.items():
            ensure(bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',field)) and field!=disc,'invalid field name or reserved discriminator')
            ensure(isinstance(t,str) and t in accepted_types,'unsupported declared type')
    rows=[]
    for i,example in enumerate(arr(d.get('examples'),'examples',80),1):
        obj(example,'example'); tag=example.get(disc); issues=[]
        if not isinstance(tag,str) or tag not in variants:issues.append('unknown or missing discriminator')
        else:
            fields=variants[tag]
            issues.extend('missing: '+k for k in fields if k not in example)
            issues.extend('wrong type: '+k for k,t in fields.items() if k in example and not compatible(t,example[k]))
            issues.extend('unexpected: '+k for k in example if k!=disc and k not in fields)
        rows.append({'Example':i,'Variant':tag if isinstance(tag,str) else '(unknown)','Status':'valid' if not issues else 'invalid','Issues':'; '.join(issues) or 'none'})
    # All property names constrained. Tags string-escaped using JSON literals.
    code='type Event =\n'+'\n'.join('  | { '+disc+': '+json.dumps(tag,ensure_ascii=True)+'; '+'; '.join(k+': '+t for k,t in fields.items())+' }' for tag,fields in variants.items())+';'
    return {'metrics':{'Variants':len(variants),'Valid':sum(r['Status']=='valid' for r in rows),'Invalid':sum(r['Status']=='invalid' for r in rows)},'rows':rows,'output':code,'note':'Required-field and exact primitive/array subset only. Generated TypeScript is inert text; no compiler execution.'}


_UNRESERVED=set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~')
def _pct(part):
    ensure(not re.search(r'%(?![0-9a-fA-F]{2})',part),'invalid percent escape')
    def norm(m):
        char=chr(int(m.group()[1:],16))
        return char if char in _UNRESERVED else m.group().upper()
    return re.sub(r'%[0-9a-fA-F]{2}',norm,part)

def _canon(url):
    string(url,'url',2048)
    ensure(url==url.strip() and not any(ord(c)<=32 or ord(c)==127 or c=='\\' for c in url),'whitespace/control or backslash forbidden')
    parts=urlsplit(url)
    scheme=parts.scheme.lower()
    ensure(scheme in ('https','http'),'only http/https URLs supported')
    ensure(parts.username is None and parts.password is None,'credentials forbidden')
    host=parts.hostname
    ensure(host is not None and bool(host),'host required')
    # Domain-only comparisons; no IP usage/routing.
    ensure(':' not in host and '%' not in host,'IPv6/zone ID not supported for this tool')
    domain=host.encode('idna').decode('ascii').lower()
    ensure(len(domain)<=253 and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in domain.rstrip('.').split('.')),'invalid host label')
    port=parts.port
    ensure(port is None or 1<=port<=65535,'invalid port')
    netloc=domain+(':'+str(port) if port and (scheme,port) not in [('https',443),('http',80)] else '')
    # Keep path slash, dot segments, fragment and query ordering intact to avoid false equivalence.
    return urlunsplit((scheme,netloc,_pct(parts.path or '/'),_pct(parts.query),_pct(parts.fragment)))



def unicodecontour(d):
    import unicodedata
    values=arr(d.get('strings'),'strings',15)
    forms=('NFC','NFD','NFKC','NFKD')
    rows=[]; groups={}; nfc_changes=0
    def visible(text):
        return text.encode('unicode_escape').decode('ascii')
    def codepoints(text):
        return ' '.join(f'U+{ord(c):04X}' for c in text)
    for i,text in enumerate(values,1):
        string(text,'string',200)
        # Each result deliberately displays escapes, including controls and bidi markers.
        for form in forms:
            normalized=unicodedata.normalize(form,text)
            ensure(len(normalized)<=2000,'normalized string too long')
            changed=text!=normalized
            if form=='NFC':
                nfc_changes+=int(changed)
                groups.setdefault(normalized,[]).append(i)
            rows.append({'Input':i,'Form':form,'Original (escaped)':visible(text),'Normalized (escaped)':visible(normalized),'Code points':codepoints(normalized),'UTF-8 bytes':len(normalized.encode('utf-8')),'Changed':'yes' if changed else 'no'})
    collisions=[{'NFC value (escaped)':visible(k),'Inputs':v} for k,v in groups.items() if len(v)>1]
    return {'metrics':{'Strings':len(values),'NFC changes':nfc_changes,'Equal NFC groups':len(collisions)},'rows':rows,'output':collisions,'note':'Compares four Unicode normalization forms on synthetic text. Equal NFC values do not imply visual or semantic identity; compatibility forms may change meaning.'}


ENGINES={
    'patchpreview': patchpreview,
    'tokenbucket': tokenbucket,
    'typeroute': typeroute,
    'unicodecontour': unicodecontour
}

def guard_tree(data):
    n=0
    def visit(value,depth=0):
        nonlocal n
        n+=1;ensure(n<=10000 and depth<=25,'document too large or deeply nested')
        if isinstance(value,dict):
            ensure(len(value)<=200,'too many object fields')
            for k,v in value.items():
                string(k,'key',512);k.encode('utf-8');visit(v,depth+1)
        elif isinstance(value,list):
            ensure(len(value)<=200,'too many array entries')
            for x in value:visit(x,depth+1)
        elif isinstance(value,str):
            string(value,'string',24000);value.encode('utf-8')
        elif type(value) in (int,float):
            ensure(abs(value)<=1e100 and math.isfinite(value),'numeric magnitude too large or nonfinite')
        else:ensure(value is None or isinstance(value,bool),'invalid JSON type')
    visit(data)

def analyze(slug,data):
    try:
        guard_tree(data)
        result=ENGINES[slug](obj(data))
        guard_tree(result)
        return result
    except UnicodeError:
        raise ValueError('invalid Unicode data') from None
