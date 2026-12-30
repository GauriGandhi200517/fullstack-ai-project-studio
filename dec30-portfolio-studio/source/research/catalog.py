"""Metadata for genuine synthetic demonstrations, field controls and app identities."""


def f(key,label,kind="text",options=None,min=None,max=None,step=None,default=None):
    return {k:v for k,v in dict(key=key,label=label,kind=kind,options=options,min=min,max=max,step=step,default=default).items() if v is not None}
def group(key,title,fields): return dict(key=key,title=title,fields=fields)
def app(name,tagline,description,groups,example,settings=None):
    return dict(name=name,tagline=tagline,description=description,groups=groups,example=example,settings=settings or [])

CATALOG={
 "biblio-merge":app("BiblioMerge","Review duplicate references","Find normalized DOI or title/year duplicates and identifier conflicts. Review candidates before merging.",
    [group("references","Bibliography records",[f("record","Record ID"),f("title","Title"),f("year","Year","number",min=1500,max=2100,step=1),f("doi","DOI or DOI URL (optional)")])],
    {"references":[{"record":"R1","title":"Synthetic learning study","year":2025,"doi":"10.1234/demo1"},{"record":"R2","title":"Synthetic Learning Study","year":2025,"doi":"https://doi.org/10.1234/demo1"},{"record":"R3","title":"Research Notes","year":2023,"doi":""},{"record":"R4","title":"Research notes!","year":2023,"doi":"10.1234/demo2"},{"record":"R5","title":"Unrelated report","year":2022,"doi":""}]}),
"screening-compass":app("ScreeningCompass","Transparent research screening","Screen literature against four explicitly supplied eligibility criteria; build a reproducible inclusion/exclusion reason ledger.",
    [group("studies","Study screening decisions",[f("study","Study ID")]+[f(k,n,"select",["Yes","No","Unclear"]) for k,n in [("population","Population"),("design","Study design"),("outcome","Outcome"),("language","Language")]])],
    {"studies":[{"study":"S-101","population":"Yes","design":"Yes","outcome":"Yes","language":"Yes"},{"study":"S-102","population":"No","design":"Yes","outcome":"Yes","language":"Yes"},{"study":"S-103","population":"Yes","design":"Unclear","outcome":"Yes","language":"Yes"},{"study":"S-104","population":"Yes","design":"No","outcome":"No","language":"Yes"}]}),
"exam-pace":app("ExamPace","A timed exam game plan","Allocate writing minutes from marks and difficulty, with a protected revision buffer and finish-by checkpoints.",
    [group("questions","Question plan",[f("question","Question label"),f("marks","Marks","number",min=1,max=100,step=1),f("difficulty","Difficulty","select",["Easy","Medium","Hard"])])],
    {"minutes":180,"reserve":15,"questions":[{"question":"Q1 short answers","marks":20,"difficulty":"Easy"},{"question":"Q2 unit I","marks":10,"difficulty":"Medium"},{"question":"Q3 unit II","marks":10,"difficulty":"Hard"},{"question":"Q4 unit III","marks":10,"difficulty":"Medium"},{"question":"Q5 unit IV","marks":10,"difficulty":"Hard"}]},
    [f("minutes","Total exam minutes","number",min=15,max=480,step=1),f("reserve","Review reserve minutes","number",min=0,max=120,step=1)]),
"prerequisite-atlas":app("PrerequisiteAtlas","Mastery before advancement","Represent concept dependencies, diagnose blocked study paths and find the next unblocked learning tasks. Detect circular plans.",
    [group("concepts","Concept dependency graph",[f("topic","Concept name"),f("score","Mastery %","number",min=0,max=100,step=.1),f("requires","Prerequisites (comma-separated)")])],
    {"threshold":75,"concepts":[{"topic":"Boolean logic","score":88,"requires":""},{"topic":"Truth tables","score":55,"requires":"Boolean logic"},{"topic":"Branch coverage","score":82,"requires":"Truth tables"},{"topic":"Control-flow graphs","score":70,"requires":"Boolean logic"},{"topic":"Path testing","score":50,"requires":"Branch coverage, Control-flow graphs"}]},
    [f("threshold","Mastery threshold %","number",min=0,max=100,step=.1)]),
"cloze-craft":app("ClozeCraft","Make blanks worth learning","Check cloze flashcards for missing and malformed syntax, overly long or repeated answers, leaked answers and weak context.",
    [group("cards","Cloze items",[f("card_id","Card label"),f("text","Card text ({{c1::answer}})","textarea")])],
    {"max_words":5,"cards":[{"card_id":"F1","text":"Testing checks expected against {{c1::actual}} behavior."},{"card_id":"F2","text":"The term mutation means a {{c1::mutation}}."},{"card_id":"F3","text":"{{c1::}} is the answer."},{"card_id":"F4","text":"An example with no blank."}]},
    [f("max_words","Maximum answer words","number",min=1,max=20,step=1)]),
 "branch-pilot":app("BranchPilot","Test instrument skip logic","Model a research questionnaire's branching logic. Validate a synthetic answer path, find unreachable questions and unexpected responses.",
    [group("questions","Question routes",[f("id","Question ID"),f("prompt","Question label"),f("yes_next","Yes → ID or END"),f("no_next","No → ID or END")]),group("answers","Synthetic response set",[f("id","Question ID"),f("answer","Response","select",["Yes","No"])])],
    {"start":"Q1","questions":[{"id":"Q1","prompt":"Used the demo?","yes_next":"Q2","no_next":"Q3"},{"id":"Q2","prompt":"Satisfied?","yes_next":"END","no_next":"Q3"},{"id":"Q3","prompt":"Want a guide?","yes_next":"END","no_next":"END"},{"id":"Q4","prompt":"Unused follow-up","yes_next":"END","no_next":"END"}],"answers":[{"id":"Q1","answer":"Yes"},{"id":"Q2","answer":"Yes"},{"id":"Q3","answer":"No"}]},[f("start","Start question ID")]),
"cohort-flow-audit":app("CohortFlowAudit","Reconcile participant counts","Reconcile study-arm participant flow using aggregate counts; flag unexplained records and impossible analysis totals.",
    [group("arms","Synthetic study arms",[f("arm","Arm label")]+[f(k,k.capitalize(),"number",min=0,max=1000000,step=1) for k in ("enrolled","withdrawn","lost","completed","analyzed")])],
    {"arms":[{"arm":"Group A","enrolled":100,"withdrawn":5,"lost":10,"completed":85,"analyzed":80},{"arm":"Group B","enrolled":100,"withdrawn":8,"lost":6,"completed":80,"analyzed":82}]}),
"power-sketch":app("PowerSketch","Estimate study recruitment","Explore approximate two-independent-means sample sizes, with effect sensitivity, significance level, target power and recruitment attrition.",
    [],{"effect":.5,"power":.8,"alpha":.05,"attrition":15,"sides":"Two-sided"},
    [f("effect","Standardized effect d","number",min=.05,max=3,step=.01),f("power","Target power (0–1)","number",min=.5,max=.99,step=.01),f("alpha","Significance level α","number",min=.001,max=.2,step=.001),f("attrition","Expected attrition %","number",min=0,max=60,step=.1),f("sides","Test direction","select",["Two-sided","One-sided"])])
}
