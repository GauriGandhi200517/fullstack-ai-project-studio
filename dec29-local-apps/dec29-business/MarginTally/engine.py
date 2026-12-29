import json, math, re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, timedelta

def obj(value):
    if not isinstance(value,dict): raise ValueError("Expected an object.")
    return value

def rows(value,limit=100):
    if not isinstance(value,list) or not 1 <= len(value) <= limit: raise ValueError(f"Enter 1–{limit} rows.")
    return [obj(r) for r in value]

def txt(v, label="Name"):
    if not isinstance(v,str) or not v.strip() or len(v)>80 or any(ord(c)<32 for c in v): raise ValueError(f"{label} must be 1–80 printable characters.")
    return v.strip()

def num(v,label,lo=0,hi=1000000):
    if isinstance(v,bool) or not isinstance(v,(str,int,float)): raise ValueError(f"Invalid {label}.")
    if len(str(v))>32: raise ValueError(f"Invalid {label}.")
    try: n=Decimal(str(v))
    except InvalidOperation: raise ValueError(f"Invalid {label}.")
    if not n.is_finite() or n<Decimal(str(lo)) or n>Decimal(str(hi)): raise ValueError(f"{label} must be between {lo} and {hi}.")
    return n

def integer(v,label,lo=0,hi=1000000):
    n=num(v,label,lo,hi)
    if n!=n.to_integral_value(): raise ValueError(f"{label} must be a whole number.")
    return int(n)

def money(v):
    return float(Decimal(v).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))

def unique(names):
    if len({n.casefold() for n in names}) != len(names): raise ValueError("Row names must be unique.")

def day(v,label):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v): raise ValueError(f"Invalid {label} date.")
    try: d=date.fromisoformat(v)
    except ValueError: raise ValueError(f"Invalid {label} date.")
    if not date(2000,1,1)<=d<=date(2100,12,31): raise ValueError(f"{label} year must be between 2000 and 2100.")
    return d

def calculate(payload):
    p=obj(payload); scenario=num(p.get("returnLift"),"Return rate adjustment",-100,100); fee_lift=num(p.get("feeLift"),"Fee adjustment",-100,100)
    out=[]; names=[]; revenue=Decimal(0); cost=Decimal(0); contribution=Decimal(0); base_total=Decimal(0)
    for row in rows(p.get("items"),50):
        sku=txt(row.get("sku"),"SKU"); names.append(sku); qty=integer(row.get("qty"),"Quantity",1,100000); price=num(row.get("price"),"Unit price",0,100000); cogs=num(row.get("cogs"),"Unit cost",0,100000); discount=num(row.get("discount"),"Discount",0,100); fee=num(row.get("fee"),"Channel fee",0,100); refund=num(row.get("refund"),"Returns",0,100); packaging=num(row.get("pack"),"Packaging",0,10000); return_cost=num(row.get("returnCost"),"Return processing",0,10000)
        # Fractional expected returned quantity represents average scenarios, not actual individual orders.
        adj_ret=max(Decimal(0),min(Decimal(100),refund+scenario)); adj_fee=max(Decimal(0),min(Decimal(100),fee+fee_lift))
        def case(ret,fee_rate):
            retained=Decimal(qty)*(1-ret/100); sales=retained*price*(1-discount/100); variable=retained*cogs+Decimal(qty)*packaging+Decimal(qty)*ret/100*return_cost+sales*fee_rate/100
            return sales,variable,sales-variable
        sales,variable,profit=case(adj_ret,adj_fee); base=case(refund,fee)[2];revenue+=sales;cost+=variable;contribution+=profit;base_total+=base
        out.append({"name":sku,"net":money(sales),"cost":money(variable),"margin":money(profit),"rate":round(float(profit/sales*100),1) if sales else None,"delta":money(profit-base),"signal":"Loss" if profit<0 else "Positive" if profit>0 else "Break-even"})
    unique(names);out.sort(key=lambda r:r["margin"],reverse=True)
    return {"metrics":[{"label":"Net retained sales","value":money(revenue),"format":"money"},{"label":"Contribution","value":money(contribution),"format":"money"},{"label":"Scenario change","value":money(contribution-base_total),"format":"money"},{"label":"Margin rate","value":round(float(contribution/revenue*100),1) if revenue else None,"format":"percent"}],"records":out,"chart":[{"name":r["name"],"value":r["margin"]} for r in out],"note":"Expected values; assumes returned units recover saleable COGS. No fixed overhead, tax or marketplace policy advice."}
