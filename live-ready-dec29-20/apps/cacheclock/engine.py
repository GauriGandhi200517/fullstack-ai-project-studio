from collections import OrderedDict
def bounded(v,low,high,label):
    if isinstance(v,bool) or not isinstance(v,int) or not low<=v<=high:raise ValueError(f"{label} must be an integer between {low} and {high}")
    return v
def analyze(p):
    ttl=bounded(p.get("ttl"),1,86400000,"TTL")
    cap=bounded(p.get("capacity"),1,1000,"Capacity")
    tr=p.get("trace")
    if not isinstance(tr,list) or not 1<=len(tr)<=1000:raise ValueError("Trace needs 1–1000 requests")
    cache=OrderedDict(); ever=set();rows=[];hits=0;miss=0;evictions=0;prev=-1
    for item in tr:
        if not isinstance(item,dict):raise ValueError("Each request must be an object")
        t=bounded(item.get("time_ms"),0,10**12,"time_ms")
        key=item.get("key")
        if not isinstance(key,str) or not key or len(key)>100:raise ValueError("Key needs 1–100 characters")
        if t<prev:raise ValueError("Trace time must be non-decreasing")
        prev=t;expired=[k for k,e in cache.items() if e<=t]
        for k in expired:cache.pop(k)
        evicted="—"
        if key in cache:
            hits+=1;event="HIT";cache.move_to_end(key)
        else:
            miss+=1;event="EXPIRED" if key in expired else ("MISS (seen)" if key in ever else "COLD MISS")
            if len(cache)>=cap:
                evicted,_=cache.popitem(last=False);evictions+=1
            cache[key]=t+ttl
        ever.add(key)
        if len(rows)<200:rows.append([t,key,event,evicted,", ".join(cache)])
    return {"summary":"Absolute TTL and LRU replacement; expired keys are purged before each request. The table shows the first 200 requests.","metrics":[{"label":"Hit rate","value":f"{hits/len(tr)*100:.1f}%"},{"label":"Misses","value":miss},{"label":"LRU evictions","value":evictions}],"columns":["Time (ms)","Key","Result","Evicted","LRU → MRU"],"rows":rows}
