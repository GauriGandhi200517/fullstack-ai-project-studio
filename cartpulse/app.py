"""CartPulse: explainable daily demand planning."""
import csv, io, json, math, re
from collections import defaultdict
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).parent
DEMO='date,sku,units,stock\n'+''.join(f'2026-01-{i:02},TEA-{s},{(i*3+s*7)%17+5},{stock}\n' for i in range(1,29) for s,stock in [(1,42),(2,5),(3,180)])
def analyze(raw,window=7,lead=7):
    if type(window) is not int or not 2<=window<=30 or type(lead) is not int or not 1<=lead<=90: raise ValueError('Window 2–30 and lead time 1–90 days.')
    reader=csv.DictReader(io.StringIO(raw))
    if not {'date','sku','units','stock'}.issubset(reader.fieldnames or []): raise ValueError('Required columns: date,sku,units,stock')
    groups=defaultdict(dict)
    for row in reader:
        if sum(map(len,groups.values()))>=10000: raise ValueError('Maximum 10,000 rows.')
        sku=row['sku'].strip()
        if not re.fullmatch(r'[A-Za-z0-9._ -]{1,64}',sku): raise ValueError('Invalid SKU.')
        day=date.fromisoformat(row['date'])
        units,stock=int(row['units']),int(row['stock'])
        if not 0<=units<=1000000 or not 0<=stock<=1000000: raise ValueError('Units and stock must be nonnegative integers ≤ 1,000,000.')
        if day in groups[sku]: raise ValueError('Duplicate SKU/date.')
        groups[sku][day]=(units,stock)
    if not groups: raise ValueError('CSV is empty.')
    result=[]
    for sku,records in sorted(groups.items()):
        days=sorted(records)
        if len(days)<window+1: raise ValueError(f'{sku}: need at least {window+1} daily observations.')
        if (days[-1]-days[0]).days != len(days)-1: raise ValueError(f'{sku}: dates must be consecutive. Include zero-sale days.')
        y=[records[d][0] for d in days]; stock=records[days[-1]][1]
        expected=sum(y[-window:])/window
        holdout=max(1,min(7,len(y)-window))
        errs=[abs(y[i]-sum(y[i-window:i])/window) for i in range(len(y)-holdout,len(y))]
        target=math.ceil(expected*lead*1.2)
        result.append(dict(sku=sku,stock=stock,forecast=round(expected,2),mae=round(sum(errs)/len(errs),2),holdout=holdout,reorder=max(0,target-stock),target=target,risk='Critical' if stock<expected*lead else 'Watch' if stock<target else 'Healthy',history=y[-30:]))
    return result
class Handler(BaseHTTPRequestHandler):
    def send(self,status,obj,mime='application/json'):
        b=(json.dumps(obj) if mime=='application/json' else obj).encode()
        self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=='/': self.send(200,(ROOT/'index.html').read_text(),'text/html; charset=utf-8')
        elif self.path=='/demo': self.send(200,{'csv':DEMO})
        else: self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path!='/analyze': return self.send(404,{'error':'Not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=500000: raise ValueError('Request must be under 500 KB.')
            data=json.loads(self.rfile.read(n))
            self.send(200,{'items':analyze(data['csv'],data.get('window',7),data.get('lead',7))})
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError, csv.Error) as e: self.send(400,{'error':str(e)})
def run(port=8000): ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
    import sys
    run(int(sys.argv[1]) if len(sys.argv)>1 else 8000)
