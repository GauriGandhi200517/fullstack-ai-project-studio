"""DataPrism: CSV profiling and reversible cleaning with robust statistics."""
import argparse,csv,io,json,math,statistics
from collections import Counter
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).parent
DEMO='''region,product,orders,revenue
North,Notebook,22,440
South,Pen,18,360
North,Notebook,22,440
East,Notebook,20,400
West,Pen,,410
East,Pencil,19,380
North,Pen,23,460
South,Pencil,21,420
West,Notebook,20,400
West,Pencil,300,6000
North,,24,480
South,Notebook,18,360'''
MISSING={'','na','n/a','null','none'}
def absent(val):return val.strip().lower() in MISSING
def num(v):
    try:
        n=float(v)
        return n if math.isfinite(n) else None
    except (ValueError,TypeError):return None
def parse(source):
    if not isinstance(source,str) or len(source.encode())>2_000_000:raise ValueError('CSV must be text under 2 MB.')
    try: raw=list(csv.reader(io.StringIO(source.lstrip('\ufeff')),strict=True))
    except csv.Error as e:raise ValueError('Invalid CSV: '+str(e))
    if len(raw)<2 or len(raw)>10001:raise ValueError('CSV needs a header and 1–10,000 records.')
    headers=[v.strip() for v in raw[0]]
    if not headers or len(headers)>100 or any(not h for h in headers) or len(set(headers))!=len(headers):raise ValueError('Use 1–100 unique non-empty column names.')
    rows=raw[1:]
    if any(len(r)!=len(headers) for r in rows):raise ValueError('Every record must match the header width.')
    return headers,rows
def profile(header,rows):
    duplicates=[];seen=set(); missing=0;columns=[];anomalies=[]
    for i,r in enumerate(rows):
        key=tuple(r)
        if key in seen:duplicates.append(i)
        seen.add(key)
    for j,h in enumerate(header):
        vals=[r[j] for r in rows];present=[v for v in vals if not absent(v)];nums=[num(v) for v in present]
        count=len(vals)-len(present);missing+=count
        is_numeric=bool(present) and all(n is not None for n in nums)
        col=dict(name=h,missing=count,unique=len(set(present)),kind='numeric' if is_numeric else 'text',median=None,method=None,anomalies=0)
        if is_numeric:
            median=statistics.median(nums);col['median']=median;col['min']=min(nums);col['max']=max(nums)
            if len(nums)>=4:
                mad=statistics.median(abs(x-median) for x in nums)
                if mad>0:
                    col['method']='Modified Z > 3.5 (MAD)'
                    score=lambda x:0.67448975*abs(x-median)/mad;threshold=3.5
                else:
                    q1,_,q3=statistics.quantiles(nums,n=4,method='inclusive')
                    iqr=q3-q1
                    if iqr>0:
                        col['method']='IQR distance > 1.5'
                        score=lambda x:max((q1-x)/iqr,(x-q3)/iqr,0);threshold=1.5
                    else:
                        score=None;col['method']='No robust spread'
                if score:
                    for i,v in enumerate(vals):
                        if not absent(v):
                            s=score(num(v))
                            if s>threshold:
                                anomalies.append(dict(row=i,column=h,value=v,score=round(s,2),method=col['method']));col['anomalies']+=1
        columns.append(col)
    total=len(rows)*len(header)
    return dict(rows=len(rows),fields=len(header),missing=missing,duplicate_rows=len(duplicates),duplicate_indices=duplicates,anomaly_count=len(anomalies),anomalies=anomalies[:500],anomaly_rows=sorted(set(a['row'] for a in anomalies)),completeness=round((total-missing)/total*100,1) if total else 100,columns=columns,preview=rows[:30])
def spreadsheet_safe(value):
    # Preserve true finite numeric cells; neutralize formulas in textual cells.
    text=value.lstrip()
    return "'"+value if (text.startswith(('=','+','-','@')) and num(value) is None) or value.startswith(('\t','\r','\n')) else value
def clean(source,options):
    h,r=parse(source);p=profile(h,r)
    if not isinstance(options,dict) or any(type(v) is not bool for v in options.values()) or any(k not in {'duplicates','impute','outliers'} for k in options):raise ValueError('Invalid cleaning settings.')
    excluded=set()
    if options.get('duplicates'):excluded.update(p['duplicate_indices'])
    if options.get('outliers'):excluded.update(p['anomaly_rows'])
    cleaned=[row[:] for i,row in enumerate(r) if i not in excluded];imputed=0
    if options.get('impute'):
        for j,c in enumerate(p['columns']):
            if c['kind']!='numeric':continue
            values=[num(row[j]) for row in cleaned if not absent(row[j])]
            if not values:continue
            median=statistics.median(values)
            for row in cleaned:
                if absent(row[j]):row[j]=format(median,'.15g');imputed+=1
    out=io.StringIO();writer=csv.writer(out);writer.writerow([spreadsheet_safe(v) for v in h]);writer.writerows([[spreadsheet_safe(v) for v in row] for row in cleaned])
    return dict(profile=profile(h,cleaned),csv=out.getvalue(),removed=len(excluded),imputed=imputed)
def serve(port=8052):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,x,status=200,typ='application/json'):
            b=(json.dumps(x,allow_nan=False) if typ=='application/json' else x).encode()
            self.send_response(status);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path=='/':self.reply((ROOT/'index.html').read_text(),typ='text/html')
            elif self.path=='/api/demo':self.reply({'csv':DEMO})
            else:self.reply({'error':'Not found'},404)
        def do_POST(self):
            try:
                n=int(self.headers.get('Content-Length',0))
                if not 1<=n<=4_000_000:raise ValueError('Request size invalid.')
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict):raise ValueError('Expected JSON object.')
                source=body.get('csv')
                if self.path=='/api/profile':h,r=parse(source);self.reply(profile(h,r))
                elif self.path=='/api/clean':self.reply(clean(source,body.get('options',{})))
                else:self.reply({'error':'Not found'},404)
            except (ValueError,TypeError,UnicodeDecodeError,OverflowError) as e:self.reply({'error':str(e)},400)
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8052);a=p.parse_args()
    print(f'DataPrism running at http://127.0.0.1:{a.port}',flush=True);serve(a.port).serve_forever()
