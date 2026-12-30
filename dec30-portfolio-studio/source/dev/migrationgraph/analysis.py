
import math
def obj(value,name):
    if type(value) is not dict or len(value)>500: raise ValueError(name+" must be a bounded object")
    return value
def arr(value,name,limit=100):
    if type(value) is not list or len(value)>limit: raise ValueError(name+" must be an array of at most "+str(limit))
    return value
def num(value,lo,hi,name):
    if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi: raise ValueError(name+" out of range")
    return value
def integer(value,lo,hi,name):
    if type(value)is not int or not lo<=value<=hi: raise ValueError(name+" out of range")
    return value
def result(title,columns,rows,metrics,limitation):
    return dict(title=title,columns=columns,rows=rows,metrics=metrics,limitation=limitation)

def check(data):
    entries=arr(data.get("migrations"),"migrations",150); applied=arr(data.get("applied",[]),"applied",150)
    if not all(type(x)is str and x for x in applied): raise ValueError("Applied IDs must be nonempty strings")
    known=set(applied); todo={}
    for row in entries:
        row=obj(row,"migration"); i=row.get("id"); d=arr(row.get("depends",[]),"depends",100)
        if type(i)is not str or not i or len(i)>100 or i in todo or not all(type(x)is str and x for x in d): raise ValueError("Bad or duplicate migration ID")
        todo[i]=set(d)
    all_ids=set(todo)|known
    pending={k:v for k,v in todo.items() if k not in known}
    rows=[]; missing={}
    for k,v in sorted(pending.items()):
        if not v<=all_ids: missing[k]=v-all_ids
    for k,v in missing.items(): rows.append([k,"BLOCKED","Missing: "+", ".join(sorted(v))])
    for k in missing: pending.pop(k)
    step=1
    while pending:
        ready=sorted(k for k,v in pending.items() if v<=known)
        if not ready: break
        for k in ready: rows.append([k,"BATCH "+str(step),"Prerequisites satisfied"]); known.add(k); pending.pop(k)
        step+=1
    for k,v in sorted(pending.items()): rows.append([k,"BLOCKED","Unresolved: "+", ".join(sorted(v-known))+" (cycle or blocked dependency)"])
    return result("Migration execution plan",["Migration","Plan","Explanation"],rows,{"planned":sum(r[1].startswith("BATCH") for r in rows),"blocked":sum(r[1]=="BLOCKED" for r in rows),"batches":step-1},"Graph planning only; no SQL execution or database connection; blocked nodes may depend on a cycle rather than belong to it.")
