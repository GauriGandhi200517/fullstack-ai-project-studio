"""Public synthetic fixtures and data-entry schemas."""
def f(key,label,kind="text",choices=None):
    d={"key":key,"label":label,"type":kind}
    if choices:d["options"]=choices
    return d
def t(fields, values):
    return [dict(zip([x["key"] for x in fields],r)) for r in values]
def define(name,tag,desc,palette,fields,values):
    return {"name":name,"tag":tag,"description":desc,"palette":palette,"fields":fields,"sample":t(fields,values)}
N="number"
Y=lambda key,label:f(key,label,"select",["Yes","No"])
CATALOG={}
CATALOG["framefocal"]=define("FrameFocal","BRAND STUDIO","Check centered-cover image crop math against a focal rectangle and protected safe margins. Coordinates are source pixel positions from the top-left.",["#174f64","#f0a657","#e6f3f4"],[
f("format","Format"),f("sw","Source W (px)",N),f("sh","Source H (px)",N),f("tw","Target W (px)",N),f("th","Target H (px)",N),f("fx","Focal X",N),f("fy","Focal Y",N),f("fw","Focal W",N),f("fh","Focal H",N),f("margin","Safe margin %",N)],
[["Square",1200,800,800,800,450,250,300,300,10],["Vertical",1200,800,540,960,100,100,300,400,10],["Wide hero",1200,800,1200,500,450,250,300,300,5]])
CATALOG["campaignspec"]=define("CampaignSpec","CAMPAIGN PREFLIGHT","Compare manually supplied asset metadata against approved campaign requirements. Duplicate channel/locale/variant combinations are flagged.",["#643457","#f4aa99","#faeef1"],[
f("channel","Channel"),f("language","Locale"),f("variant","Variant"),f("w","Actual W (px)",N),f("h","Actual H (px)",N),f("target_w","Required W",N),f("target_h","Required H",N),f("actual_mb","Size MB",N),f("max_mb","Limit MB",N),Y("approved","Approved")],
[["Feed","en","Hero",1080,1080,1080,1080,1.2,2,"Yes"],["Story","hi","Hero",1080,1800,1080,1920,2.5,2,"Yes"],["Feed","en","Hero",1080,1080,1080,1080,1,2,"No"]])
CATALOG["releaseaudience"]=define("ReleaseAudience","EDITORIAL DESK","Organize release-note drafts by audience and change category. High-impact or removed/deprecated features require explicit wording review.",["#62481a","#d4c46e","#fbf6e7"],[
f("item","Change item"),f("audience","Audience"),f("kind","Category","select",["Added","Changed","Fixed","Deprecated","Removed","Security"]),f("impact","Impact","select",["Low","Medium","High"]),f("text","Draft wording"),Y("published","Wording approved")],
[["CSV export","Operations","Added","Medium","Export a weekly synthetic stock report.","Yes"],["Legacy view","Administrators","Removed","High","Legacy filters are retired; use the new view.","No"],["Accent settings","Design","Fixed","Low","Accent preview is now consistent.","Yes"]])
CATALOG["typescale"]=define("TypeScale","RESPONSIVE TYPE LAB","Calculate fluid CSS typography formulas, midpoint line height, and an estimated text-column width. No external fonts or rendering.",["#3e4877","#d49cfa","#eef0fd"],[
f("style","Design token"),f("minimum","Min font px",N),f("maximum","Max font px",N),f("min_view","Min viewport px",N),f("max_view","Max viewport px",N),f("lh","Line-height",N),f("cpl","Characters/line",N),f("avg_em","Avg glyph em",N)],
[["Display",32,60,360,1440,1.12,30,0.5],["Body",15,19,360,1440,1.55,65,0.53],["Caption",12,14,360,1440,1.4,45,0.51]])
CATALOG["affinitymap"]=define("AffinityMap","UX CARD SORT","Analyze pairwise card grouping similarity from synthetic participants. Use commas between cards and | between separate groups. Example: Home, Contact | Checkout, Cart.",["#285f4b","#c4dd7d","#e9f7f0"],[
f("person","Synthetic participant"),f("cards","Groups (comma / |)")],
[["A","Dashboard, Reports | Account, Billing"],["B","Dashboard, Reports, Billing | Account"],["C","Dashboard, Reports | Account, Billing"]])
CATALOG["funneltrace"]=define("FunnelTrace","FUNNEL WORKSHOP","Compute retention and abandonment across sequential, synthetic opt-in funnels for multiple segments. Enter consecutive steps starting with one.",["#854a25","#fdce89","#fcf0e7"],[
f("segment","Aggregate segment"),f("step","Step number",N),f("label","Step label"),f("entrants","Entrants count",N)],
[["Desktop",1,"Landing",1000],["Desktop",2,"Details",650],["Desktop",3,"Opt in",310],["Mobile",1,"Landing",1600],["Mobile",2,"Details",850],["Mobile",3,"Opt in",275]])
CATALOG["tierfeaturegrid"]=define("TierFeatureGrid","PRODUCT QA","Compare expected plan entitlements with observed synthetic fixtures, including quota mismatches and disabled features with nonzero quotas.",["#324c84","#b2c9ff","#edf2ff"],[
f("feature","Feature"),f("tier","Tier rank",N),Y("expected","Expected access"),Y("actual","Observed access"),f("quota","Observed quota",N),f("expected_quota","Expected quota",N)],
[["Export",1,"No","Yes",20,0],["Export",2,"Yes","Yes",100,100],["Saved views",1,"Yes","Yes",3,5],["Saved views",2,"Yes","Yes",20,20]])
CATALOG["roadmapsignal"]=define("RoadmapSignal","PRODUCT STUDIO","Rank synthetic feature ideas using reach, impact, confidence and effort. Evidence references are supplied by you. Scores are transparent, not AI-generated.",["#514265","#eabbd4","#f6f0fc"],[
f("feature","Feature idea"),f("reach","Eligible reach",N),f("impact","Impact (0–3)",N),f("confidence","Confidence %",N),f("effort","Person-weeks",N),f("source","Evidence reference")],
[["Bulk labels",320,2,80,2,"Synthetic interview summary"],["Theme toggle",150,1,90,0.5,"Demo cohort"],["Keyboard shortcuts",200,1.5,45,1,"Synthetic pilot"]])
