"""Bounded deterministic research tools. All calculations operate on supplied synthetic data."""
import math
import re
from statistics import NormalDist

class ValidationError(ValueError): pass

def fail(message): raise ValidationError(message)
def rows(d,key,minimum=1,maximum=40):
    a=d.get(key)
    if not isinstance(a,list) or not minimum<=len(a)<=maximum or any(not isinstance(r,dict) for r in a): fail(f"{key}: enter {minimum}–{maximum} rows")
    return a

def txt(v, label, length=180, empty=False):
    if not isinstance(v,str) or len(v)>length or (not empty and not v.strip()): fail(f"{label}: expected {'0' if empty else '1'}–{length} characters")
    return v.strip()
def num(v,label,lo,hi,integer=False):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi or (integer and v!=int(v)): fail(f"{label}: expected {'whole ' if integer else ''}number {lo}–{hi}")
    return int(v) if integer else float(v)
def choice(v,label,options):
    if v not in options: fail(f"{label}: invalid choice")
    return v
def tokens(v,label,max_items=20):
    s=txt(v,label,300,True)
    vals=[x.strip() for x in s.split(",") if x.strip()]
    if len(vals)>max_items or any(len(x)>60 for x in vals): fail(f"{label}: too many or overly long labels")
    return list(dict.fromkeys(vals))
def unique(v, seen, label):
    if v in seen: fail(f"{label}: duplicate {v}")
    seen.add(v); return v

def result(title, metrics, cols, data, recommendation):
    return dict(title=title,metrics=[dict(label=k,value=v) for k,v in metrics],columns=cols,rows=data,recommendation=recommendation)

def biblio_merge(d):
    import unicodedata
    seen=set(); records=[]
    for r in rows(d,"references"):
        rid=unique(txt(r.get("record"),"Record ID",40),seen,"Record ID")
        title=txt(r.get("title"),"Title",220); year=num(r.get("year"),"Year",1500,2100,True)
        doi=txt(r.get("doi"),"DOI",150,True).casefold()
        doi=re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)","",doi)
        if doi and not re.fullmatch(r"10\.[0-9]{4,9}/[^\s]+",doi): fail("Malformed DOI or DOI URL")
        norm=" ".join(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",title).casefold()))
        if not norm: fail("Title must contain letters or digits")
        records.append((rid,title,year,doi,norm))
    matches=[]; exact=0; review=0; matched=set()
    for i,a in enumerate(records):
        for b in records[i+1:]:
            same_doi=bool(a[3] and a[3]==b[3])
            same_title=a[4]==b[4] and a[2]==b[2]
            if not (same_doi or same_title): continue
            conflict=bool(a[3] and b[3] and a[3]!=b[3])
            if same_doi:
                status="Same DOI"; exact+=1
                reason="Identifier match; title/year differ" if not same_title else "Identifier and title/year match"
            elif conflict:
                status="Review conflict"; review+=1; reason="Title/year match, different DOI"
            else:
                status="Review possible match"; review+=1; reason="Normalized title/year match"
            matched.update((a[0],b[0])); matches.append([a[0],b[0],status,reason])
    for a in records:
        if a[0] not in matched: matches.append([a[0],"—","No candidate","No matching DOI or normalized title/year"])
    return result("Duplicate bibliography review",[("References",len(records)),("DOI matches",exact),("Manual review pairs",review),("Unmatched records",len(records)-len(matched))],["Record A","Record B","Assessment","Reason"],matches,"Review before merging any reference. DOI normalization is syntactic, not network validation. Title/year matches are suggestions only; no references are modified.")

def screening_compass(d):
    seen=set(); out=[]; tally={"Include":0,"Exclude":0,"Review":0}
    criteria=[("population","Population"),("design","Study design"),("outcome","Outcome"),("language","Language")]
    for r in rows(d,"studies"):
        name=unique(txt(r.get("study"),"Study ID",70),seen,"Study ID")
        vals=[(label,choice(r.get(key),label,["Yes","No","Unclear"])) for key,label in criteria]
        no=[label for label,v in vals if v=="No"]
        unclear=[label for label,v in vals if v=="Unclear"]
        decision="Exclude" if no else "Review" if unclear else "Include"
        tally[decision]+=1
        reasons=no if no else unclear
        out.append([name,decision,", ".join(reasons) if reasons else "All criteria met"])
    return result("Screening decision ledger",[(x,tally[x]) for x in tally]+[("Screened",len(out))],["Study","Decision","Reason"],out,"Use the criteria from your registered protocol. Any No excludes; Unclear requires manual review. Synthetic decisions do not establish research validity.")

def exam_pace(d):
    minutes=num(d.get("minutes"),"Exam minutes",15,480,True); reserve=num(d.get("reserve"),"Review reserve",0,120,True)
    tasks=[]; seen=set()
    for r in rows(d,"questions",1,30):
        tasks.append((unique(txt(r.get("question"),"Question",60),seen,"Question"),num(r.get("marks"),"Marks",1,100,True),choice(r.get("difficulty"),"Difficulty",["Easy","Medium","Hard"])))
    budget=minutes-reserve
    if budget<len(tasks): fail("Review reserve leaves fewer than one minute per question")
    factor={"Easy":0.8,"Medium":1,"Hard":1.25}
    weights=[marks*factor[difficulty] for _,marks,difficulty in tasks]
    raw=[(budget-len(tasks))*w/sum(weights) for w in weights]
    allocated=[1+math.floor(x) for x in raw]
    left=budget-sum(allocated)
    for i in sorted(range(len(raw)),key=lambda i: (-(raw[i]-math.floor(raw[i])),i))[:left]: allocated[i]+=1
    elapsed=0; out=[]
    for (label,marks,difficulty),m in zip(tasks,allocated):
        elapsed+=m; out.append([label,marks,difficulty,m,elapsed])
    return result("Time allocation plan",[("Total marks",sum(t[1] for t in tasks)),("Working minutes",budget),("Review minutes",reserve),("Finish at minute",elapsed)],["Question","Marks","Difficulty","Minutes","Finish by"],out,"Use checkpoint times as a guide, not a guarantee. Difficulty weights 0.8/1/1.25; exact integer allocation keeps review reserve intact.")

def prereq_atlas(d):
    threshold=num(d.get("threshold"),"Mastery threshold",0,100); seen=set(); concepts={}
    for r in rows(d,"concepts"):
        name=unique(txt(r.get("topic"),"Concept",60),seen,"Concept")
        concepts[name]=(num(r.get("score"),"Mastery score",0,100),tokens(r.get("requires"),"Prerequisites"))
    for name,(_,deps) in concepts.items():
        for dep in deps:
            if dep not in concepts: fail("Unknown prerequisite: "+dep)
    state={}; order=[]
    def visit(x):
        if state.get(x)==1: fail("Prerequisite cycle found; remove circular dependency")
        if state.get(x)==2: return
        state[x]=1
        for dep in concepts[x][1]: visit(dep)
        state[x]=2; order.append(x)
    for name in concepts: visit(name)
    blocked={}; mastered=set(); ready=[]; out=[]
    for name in order:
        score,deps=concepts[name]
        blockers=[x for x in deps if x not in mastered]
        status="Blocked" if blockers else "Mastered" if score>=threshold else "Study next"
        if status=="Mastered": mastered.add(name)
        if status=="Study next": ready.append(name)
        if blockers: blocked[name]=blockers
        out.append([name,score,status,", ".join(blockers) or "—"])
    return result("Prerequisite mastery path",[("Mastered",len(mastered)),("Ready to study",len(ready)),("Blocked",len(blocked))],["Concept","Score %","Next action","Blocking prerequisites"],out,"Review prerequisite scores before advancing. A high score does not override unmastered dependencies; scores are supplied self-assessments.")

CLOZE=re.compile(r"\{\{c([1-9][0-9]?)::([^{}]*)\}\}")
def cloze_craft(d):
    seen=set(); out=[]; good=0
    longest=num(d.get("max_words"),"Maximum answer words",1,20,True)
    for r in rows(d,"cards"):
        name=unique(txt(r.get("card_id"),"Card ID",60),seen,"Card ID")
        content=txt(r.get("text"),"Card text",600)
        matches=list(CLOZE.finditer(content)); issues=[]
        remaining=CLOZE.sub(" ",content)
        if not matches: issues.append("No valid cloze")
        if "{{" in remaining or "}}" in remaining: issues.append("Malformed cloze syntax")
        groups=set(); answers=set()
        for m in matches:
            g,answer=m.group(1),m.group(2).split("::",1)[0].strip()
            if not answer: issues.append("Empty answer")
            if len(answer.split())>longest: issues.append("Long answer")
            if answer and re.search(r"(?<!\w)"+re.escape(answer)+r"(?!\w)",remaining,re.IGNORECASE): issues.append("Answer visible outside cloze")
            if answer.casefold() in answers: issues.append("Repeated answer")
            groups.add(g); answers.add(answer.casefold())
        if len(remaining.strip())<8: issues.append("Insufficient context")
        if len(matches)>4: issues.append("Too many blanks")
        issues=list(dict.fromkeys(issues))
        if not issues: good+=1
        out.append([name,len(matches),"Pass" if not issues else "Revise","; ".join(issues) or "No heuristic issues"])
    return result("Cloze quality audit",[("Cards",len(out)),("Pass",good),("Revise",len(out)-good)],["Card","Blanks","Status","Review findings"],out,"Syntax: {{c1::answer}}. This is a text heuristic, not a measure of conceptual correctness. No scheduling or personal data.")

def branch_pilot(d):
    start=txt(d.get("start"),"Start question",40); questions={}
    seen=set()
    for r in rows(d,"questions"):
        q=unique(txt(r.get("id"),"Question ID",40),seen,"Question ID")
        if q=="END": fail("END is reserved")
        prompt=txt(r.get("prompt"),"Prompt",220)
        yes=txt(r.get("yes_next"),"Yes destination",40); no=txt(r.get("no_next"),"No destination",40)
        questions[q]=(prompt,yes,no)
    if start not in questions: fail("Start question not found")
    for q,(_,yes,no) in questions.items():
        if any(x!="END" and x not in questions for x in (yes,no)): fail(f"Unknown route in {q}")
    # Explore graph, rejecting cycles so every response path terminates.
    visited=set(); pending=set()
    def visit(q):
        if q=="END": return
        if q in pending: fail("Skip-logic cycle detected")
        if q in visited: return
        pending.add(q)
        for dest in questions[q][1:]: visit(dest)
        pending.remove(q); visited.add(q)
    visit(start); reachable=set(visited)
    for q in questions: visit(q)
    answers={}
    for r in rows(d,"answers",0,40):
        q=txt(r.get("id"),"Answer question ID",40)
        if q not in questions or q in answers: fail("Unknown or repeated answer question")
        answers[q]=choice(r.get("answer"),"Answer",["Yes","No"])
    trace=[]; asked=set(); q=start
    while q!="END":
        prompt,yes,no=questions[q]; asked.add(q)
        if q not in answers:
            trace.append([q,prompt,"—","Missing response","Await input"]); break
        a=answers[q]; dest=yes if a=="Yes" else no
        trace.append([q,prompt,a,dest,"Followed"]); q=dest
    for other,(prompt,_,_) in questions.items():
        if other not in asked:
            trace.append([other,prompt,answers.get(other,"—"),"—","Unreachable" if other not in reachable else "Unexpected answer" if other in answers else "Not selected"])
    return result("Instrument routing trace",[("Questions reached",len(asked)),("Unreachable",len(questions)-len(reachable)),("Unexpected answers",len(set(answers)-asked)),("Path status","Complete" if q=="END" else "Incomplete")],["ID","Prompt","Response","Next","Routing status"],trace,"Yes/No paths use explicit question IDs or END. Fix unreachable questions, cycles, and unexpected answers before collecting any responses.")

def cohort_flow(d):
    seen=set(); out=[]; sum_enrolled=0; sum_analyzed=0; pass_count=0
    fields=("enrolled","withdrawn","lost","completed","analyzed")
    for r in rows(d,"arms",1,30):
        name=unique(txt(r.get("arm"),"Arm label",60),seen,"Arm label")
        e,w,l,c,a=[num(r.get(k),k,0,1000000,True) for k in fields]
        sum_enrolled+=e; sum_analyzed+=a
        unexplained=e-w-l-c
        issues=[]
        if unexplained>0: issues.append(f"{unexplained} participants unaccounted")
        if unexplained<0: issues.append(f"{-unexplained} participants overcounted")
        if a>c: issues.append("Analyzed exceeds completed")
        if not e and a: issues.append("No participants enrolled")
        if not issues: pass_count+=1
        out.append([name,e,w,l,c,a,unexplained,round(100*c/e,1) if e else "—", "; ".join(issues) or "Reconciled"])
    return result("Participant flow reconciliation",[("Enrolled",sum_enrolled),("Analyzed",sum_analyzed),("Reconciled arms",pass_count),("Review arms",len(out)-pass_count)],["Arm","Enrolled","Withdrew","Lost","Completed","Analyzed","Unassigned","Completion %","Finding"],out,"Assumes mutually exclusive withdrawn/lost/completed groups, and analysis is drawn only from completers. Intention-to-treat or other protocol analysis requires a different table. Use synthetic aggregate counts, never identifiable participants.")

def power_sketch(d):
    effect=num(d.get("effect"),"Standardized effect d",.05,3)
    power=num(d.get("power"),"Target power",.5,.99); alpha=num(d.get("alpha"),"Significance level",.001,.2); attr=num(d.get("attrition"),"Attrition %",0,60)
    sides=choice(d.get("sides"),"Test direction",["Two-sided","One-sided"])
    zalpha=NormalDist().inv_cdf(1-alpha/(2 if sides=="Two-sided" else 1)); zpower=NormalDist().inv_cdf(power)
    def calculate(e):
        raw=math.ceil(2*((zalpha+zpower)/e)**2)
        return raw,math.ceil(raw/(1-attr/100))
    raw,adjusted=calculate(effect)
    out=[]
    for label,e in [("Smaller",max(.05,effect*.8)),("Base",effect),("Larger",min(3,effect*1.2))]:
        n,adj=calculate(e); out.append([label,round(e,3),n,adj,2*adj])
    return result("Independent means sample plan",[("Per group",raw),("Recruit per group",adjusted),("Total recruitment",2*adjusted),("Assumption","Equal groups")],["Scenario","Effect d","Analyzable / arm","Recruit / arm","Total recruit"],out,"Normal approximation n=ceil(2[(zα+zpower)/d]²) assumes independent equal-size groups, common variance, planned effect; not exact t-test inference or clinical advice.")

CALCULATORS={"biblio-merge":biblio_merge,"screening-compass":screening_compass,"exam-pace":exam_pace,"prerequisite-atlas":prereq_atlas,"cloze-craft":cloze_craft,"branch-pilot":branch_pilot,"cohort-flow-audit":cohort_flow,"power-sketch":power_sketch}
