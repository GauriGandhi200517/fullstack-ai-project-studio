"""Synthetic linear calibration; no certified metrological uncertainty."""
from math import isfinite,sqrt
def num(v,lo=-1e6,hi=1e6):
    if type(v) not in (int,float,str):raise ValueError()
    f=float(v)
    if not isfinite(f) or not lo<=f<=hi:raise ValueError()
    return f
def analyze(x):
    if set(x)!={'points','tolerance','predict'}:raise ValueError()
    tol=num(x['tolerance'],0,1e6);predict=num(x['predict'])
    data=x['points']
    if not isinstance(data,list) or not 3<=len(data)<=250:raise ValueError()
    pts=[]
    for row in data:
        if not isinstance(row,list) or len(row)!=2:raise ValueError()
        pts.append((num(row[0]),num(row[1])))
    if len({a for a,b in pts})<3:raise ValueError()
    n=len(pts);xm=sum(a for a,b in pts)/n;ym=sum(b for a,b in pts)/n
    xx=sum((a-xm)**2 for a,b in pts)
    if xx<1e-12:raise ValueError()
    m=sum((a-xm)*(b-ym) for a,b in pts)/xx;intercept=ym-m*xm
    residuals=[b-(m*a+intercept) for a,b in pts]
    sse=sum(r*r for r in residuals);sst=sum((b-ym)**2 for a,b in pts)
    r2=None if sst<=1e-12 else 1-sse/sst
    flagged=[abs(r)>tol for r in residuals]
    out=lambda v:round(v,8)
    lo=min(a for a,b in pts);hi=max(a for a,b in pts)
    return {'slope':out(m),'intercept':out(intercept),'r2':None if r2 is None else out(r2),'rmse':out(sqrt(sse/n)),'flagged':sum(flagged),'tolerance':tol,'predict_x':predict,'predicted':out(m*predict+intercept),'extrapolation':predict<lo or predict>hi,'fit_line':[[lo,out(m*lo+intercept)],[hi,out(m*hi+intercept)]],'samples':[{'x':a,'reference':b,'fitted':out(m*a+intercept),'residual':out(r),'flagged':flag} for (a,b),r,flag in zip(pts,residuals,flagged)]}
