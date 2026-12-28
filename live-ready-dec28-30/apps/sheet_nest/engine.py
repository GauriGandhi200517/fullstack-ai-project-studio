"""Compare regular rectangular print layouts, not a general packing optimizer."""
import math

def number(data,name,lo,hi):
    v=data.get(name)
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f"{name} must be between {lo} and {hi}.")
    return float(v)

def analyze(data):
    pw=number(data,"paperWidth",50,1000); ph=number(data,"paperHeight",50,1000)
    cw=number(data,"cardWidth",5,1000); ch=number(data,"cardHeight",5,1000)
    margin=number(data,"margin",0,100); gap=number(data,"gap",0,50)
    count=data.get("quantity")
    if type(count) is not int or not 1<=count<=10000: raise ValueError("Quantity must be 1–10,000.")
    aw,ah=pw-2*margin,ph-2*margin
    if aw<=0 or ah<=0: raise ValueError("Margins consume the sheet.")
    cases=[]
    for label,w,h in [("Upright",cw,ch),("Rotated",ch,cw)]:
        cols=max(0,math.floor((aw+gap)/(w+gap)+1e-9)); rows=max(0,math.floor((ah+gap)/(h+gap)+1e-9))
        capacity=cols*rows
        cases.append({"orientation":label,"width":w,"height":h,"columns":cols,"rows":rows,"perSheet":capacity,
                      "sheets":math.ceil(count/capacity) if capacity else None,
                      "coverage":round(100*capacity*w*h/(pw*ph),2)})
    best=max(cases,key=lambda x:x["perSheet"])
    if not best["perSheet"]: raise ValueError("Card does not fit either orientation within the margins.")
    preview=[]
    for i in range(min(best["perSheet"],count,300)):
        preview.append({"x":margin+(i%best["columns"])*(best["width"]+gap),"y":margin+(i//best["columns"])*(best["height"]+gap),
                        "width":best["width"],"height":best["height"]})
    return {"paperWidth":pw,"paperHeight":ph,"margin":margin,"gap":gap,"quantity":count,"options":cases,
            "best":best,"unusedLastSheet":best["sheets"]*best["perSheet"]-count,"preview":preview,
            "previewTruncated":min(best["perSheet"],count)>300}
