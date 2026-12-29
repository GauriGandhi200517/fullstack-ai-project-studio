import math
from datetime import date
class ValidationError(ValueError): pass
def obj(v, keys, name):
    if not isinstance(v,dict) or set(v)!=set(keys): raise ValidationError(f"{name} must contain exactly: {', '.join(keys)}")
    return v
def rows(v, name, lo=1, hi=120):
    if not isinstance(v,list) or not lo<=len(v)<=hi: raise ValidationError(f'{name} requires {lo}–{hi} rows')
    return v
def txt(v,name,limit=80):
    if not isinstance(v,str) or not 1<=len(v.strip())<=limit:raise ValidationError(f'{name}: enter 1–{limit} characters')
    return v.strip()
def num(v,name,lo,hi,integer=False):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi or (integer and int(v)!=v):raise ValidationError(f'{name}: enter a {"whole " if integer else ""}number between {lo} and {hi}')
    return int(v) if integer else float(v)
def enum(v,name,choices):
    if v not in choices:raise ValidationError(f'{name}: choose one of {", ".join(map(str,choices))}')
    return v
def day(v,name):
    if not isinstance(v,str) or len(v)!=10:raise ValidationError(f'{name}: enter YYYY-MM-DD')
    try: d=date.fromisoformat(v)
    except ValueError:raise ValidationError(f'{name}: invalid date')
    if d.year<2000 or d.year>2099:raise ValidationError(f'{name}: dates 2000–2099 only')
    return d
def distinct(values,name):
    if len(set(values))!=len(values):raise ValidationError(f'{name}: duplicate names or IDs')
