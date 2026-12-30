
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
    tests=arr(data.get("tests"),"tests",100); mutants=arr(data.get("mutants"),"mutants",250)
    if not tests or not all(type(x)is str and x for x in tests) or len(set(tests))!=len(tests):raise ValueError("Unique test names required")
    seen=set(); rows=[]; killed=survived=equiv=untested=0
    for m in mutants:
        m=obj(m,"mutant"); id=m.get("id"); equivalent=m.get("equivalent"); outcomes=arr(m.get("outcomes"),"outcomes",100)
        if type(id)is not str or not id or id in seen or type(equivalent)is not bool or len(outcomes)!=len(tests) or any(x not in ("kill","survive","skip") for x in outcomes):raise ValueError("Invalid mutant or outcome count")
        seen.add(id)
        if equivalent:
            if "kill" in outcomes: raise ValueError("Equivalent mutant cannot be marked killed")
            equiv+=1;status="EXCLUDED"
        elif "kill" in outcomes:killed+=1;status="KILLED"
        elif "survive" in outcomes:survived+=1;status="SURVIVED"
        else:untested+=1;status="UNTESTED"
        rows.append([id,status,", ".join(tests[i] for i,x in enumerate(outcomes) if x=="kill") or "—"])
    denom=killed+survived+untested
    return result("Mutation evidence",["Mutant","Status","Killing tests"],rows,{"killed":killed,"survived":survived,"untested":untested,"equivalent_excluded":equiv,"conservative_score_percent":round(100*killed/denom,2) if denom else "undefined"},"No mutation execution. Equivalent classification is user supplied. Conservative score counts untested non-equivalent mutants in denominator; missing classifications can bias the result.")
