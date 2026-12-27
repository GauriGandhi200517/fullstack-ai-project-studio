"""ReconLoom: review-only ledger reconciliation."""
import csv, io, json, re
from datetime import date
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).parent
INV='id,date,amount,reference\nI-100,2026-01-01,120.00,alpha-ord\nI-101,2026-01-05,240.00,beta-ord\nI-102,2026-01-09,240.00,beta-ord\nI-103,2026-01-12,70.00,gamma-ord'
PAY='id,date,amount,reference\nP-200,2026-01-02,120.00,alpha-ord\nP-201,2026-01-07,240.00,beta-ord\nP-202,2026-01-12,50.00,other'
def parse(raw):
    if not isinstance(raw,str): raise ValueError('CSV must be text.')
    r=csv.DictReader(io.StringIO(raw))
    if not {'id','date','amount','reference'}.issubset(r.fieldnames or []): raise ValueError('Required columns: id,date,amount,reference.')
    rows={}
    for x in r:
        if len(rows)>=500: raise ValueError('Maximum 500 records per ledger.')
        uid=x['id'].strip(); ref=x['reference'].strip()
        if not re.fullmatch(r'[A-Za-z0-9._-]{1,64}',uid) or uid in rows: raise ValueError('IDs must be unique, nonempty, and contain only letters, digits, dot, underscore, hyphen.')
        if len(ref)>100: raise ValueError('Reference exceeds 100 characters.')
        d=date.fromisoformat(x['date']); amount=Decimal(x['amount'])
        if not amount.is_finite() or not Decimal('0')<amount<=Decimal('100000000') or amount!=amount.quantize(Decimal('.01')): raise ValueError('Amount must be positive, ≤100 million and at most two decimal places.')
        rows[uid]=dict(id=uid,date=d.isoformat(),amount=str(amount.quantize(Decimal('.01'))),reference=ref)
    if not rows: raise ValueError('Ledger is empty.')
    return rows
def match(inv,pay):
    a,b=parse(inv),parse(pay); suggestions=[]; degree_a={i:0 for i in a}; degree_b={i:0 for i in b}
    for i,x in a.items():
        for j,y in b.items():
            if x['amount']!=y['amount']: continue
            delta=abs((date.fromisoformat(x['date'])-date.fromisoformat(y['date'])).days)
            if delta>7: continue
            ratio=SequenceMatcher(None,x['reference'].lower(),y['reference'].lower()).ratio() if x['reference'] and y['reference'] else 0
            score=round(60+25*(1-delta/7)+15*ratio,1)
            suggestions.append(dict(invoice=i,payment=j,score=score,days=delta,reference_similarity=round(ratio*100),amount=x['amount']))
            degree_a[i]+=1;degree_b[j]+=1
    for row in suggestions: row['state']='Ambiguous' if degree_a[row['invoice']]>1 or degree_b[row['payment']]>1 else 'Candidate'
    suggestions.sort(key=lambda r:(-r['score'],r['invoice'],r['payment']))
    return dict(invoices=list(a.values()),payments=list(b.values()),suggestions=suggestions,unmatched_invoices=[i for i,n in degree_a.items() if n==0],unmatched_payments=[i for i,n in degree_b.items() if n==0])
def export(inv,pay,approved):
    result=match(inv,pay); available={(x['invoice'],x['payment']):x for x in result['suggestions']}
    seen_i=set();seen_p=set(); rows=[]
    if not isinstance(approved,list): raise ValueError('Approvals must be a list.')
    for pair in approved:
        if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(x,str) for x in pair): raise ValueError('Invalid approval pair.')
        i,p=pair
        if (i,p) not in available or i in seen_i or p in seen_p: raise ValueError('Invalid or conflicting approval.')
        seen_i.add(i);seen_p.add(p); rows.append(available[i,p])
    out=io.StringIO(); writer=csv.DictWriter(out,fieldnames=['invoice','payment','amount','score','status'],lineterminator='\n');writer.writeheader()
    for x in rows:
        # Spreadsheet formula injection prevention for string IDs.
        safe=lambda v: "'"+v if v.startswith(('=','+','-','@')) else v
        writer.writerow(dict(invoice=safe(x['invoice']),payment=safe(x['payment']),amount=x['amount'],score=x['score'],status='Manually approved'))
    return out.getvalue()
class Handler(BaseHTTPRequestHandler):
    def send(self,status,payload,typ='application/json'):
        body=(json.dumps(payload) if typ=='application/json' else payload).encode()
        self.send_response(status); self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path=='/': self.send(200,(ROOT/'index.html').read_text(),'text/html; charset=utf-8')
        elif self.path=='/demo': self.send(200,{'invoices':INV,'payments':PAY})
        else:self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path not in ('/match','/export'):return self.send(404,{'error':'Not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=300000: raise ValueError('Request exceeds 300 KB or empty.')
            d=json.loads(self.rfile.read(n))
            if self.path=='/match': self.send(200,match(d['invoices'],d['payments']))
            else:self.send(200,export(d['invoices'],d['payments'],d['approved']),'text/csv; charset=utf-8')
        except (ValueError,TypeError,KeyError,AttributeError,InvalidOperation,csv.Error) as e:self.send(400,{'error':str(e)})
if __name__=='__main__':
    import sys
    ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1]) if len(sys.argv)>1 else 8001),Handler).serve_forever()
