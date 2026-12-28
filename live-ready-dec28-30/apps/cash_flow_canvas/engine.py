import csv, io, json, math, re

def rows(text, n):
    if not isinstance(text,str) or not text.strip() or len(text)>16000: raise ValueError("Enter 1–100 rows (up to 16,000 characters).")
    data=list(csv.reader(io.StringIO(text.strip()),strict=True))
    if not 1 <= len(data)<=100 or any(len(r)!=n or any(len(v)>300 for v in r) for r in data): raise ValueError(f"Expected {n} fields per row; max 100 rows, 300 chars each.")
    return [[v.strip() for v in r] for r in data]
def number(value,lo,hi):
    try: n=float(value)
    except (ValueError,TypeError): raise ValueError("Invalid number.")
    if not math.isfinite(n) or not lo<=n<=hi: raise ValueError(f"Number must be between {lo} and {hi}.")
    return n
def whole(value,lo,hi):
    n=number(value,lo,hi)
    if not n.is_integer():raise ValueError("Expected whole number.")
    return int(n)
def label(value):
    if not value or len(value)>80: raise ValueError("Labels must be 1–80 characters.")
    return value
def report(metrics,header,items,note):
    return dict(metrics=metrics,columns=header,rows=items,note=note)
def cents(value,allow_negative):
    from decimal import Decimal,InvalidOperation
    try: d=Decimal(value)
    except InvalidOperation: raise ValueError("Invalid cash amount.")
    if not d.is_finite() or not (-1000000000 if allow_negative else 0)<=d<=1000000000:
        raise ValueError("Cash amount outside allowed range.")
    try: q=d.quantize(Decimal("0.01"))
    except InvalidOperation: raise ValueError("Invalid cash amount.")
    if q!=d:raise ValueError("Cash amounts require at most two decimal places.")
    return int(q*100)
def analyze(data,setting):
    cash=cents(setting,True); out=[]
    for period,inc,expense in rows(data,3):
        period=label(period); inc=cents(inc,False); expense=cents(expense,False)
        net=inc-expense;cash+=net
        out.append([period,inc/100,expense/100,net/100,cash/100,"Review shortfall" if cash<0 else "Positive balance"])
    return report([["Closing cash",cash/100],["Lowest cash",min(r[4] for r in out)],["Negative periods",sum(r[4]<0 for r in out)]],["Period","Inflows","Outflows","Net","Closing balance","Flag"],out,"Simple integer-cent cash arithmetic; no credit, interest, tax or probabilistic forecasting included.")

