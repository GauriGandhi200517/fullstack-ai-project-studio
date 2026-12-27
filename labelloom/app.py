"""LabelLoom: local, dependency-free annotation and ML review."""
import argparse, csv, io, json, math, re, sqlite3
from collections import Counter
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).parent
LABELS=('bug','feature','billing')
SEED=[
('Checkout freezes when I click pay','bug'),('The mobile dashboard crashes on launch','bug'),('Search results disappear after reload','bug'),('Unable to open the account settings','bug'),
('Please add dark mode and keyboard shortcuts','feature'),('I would love a weekly summary email','feature'),('Add a custom export option to the dashboard','feature'),('Could you support shared workspaces','feature'),
('My invoice has a duplicate charge','billing'),('Please refund my subscription payment','billing'),('How do I change my billing address','billing'),('I need a receipt for my monthly plan','billing'),
('Payment was charged twice',None),('The settings page crashes',None),('Can you add a calendar view?',None),('Where is my invoice?',None),('The report fails on refresh',None),('Please support scheduled exports',None),('Change my plan and subscription',None)]
def tokens(value): return re.findall(r"[a-z0-9]+",value.lower())
def fit(rows):
    docs=[(tokens(r['text']),r['label']) for r in rows if r['label'] in LABELS]
    classes=sorted(set(c for _,c in docs))
    if len(classes)<2:return None
    vocab=sorted(set(w for words,_ in docs for w in words))
    if not vocab:return None
    df=Counter(w for words,_ in docs for w in set(words))
    idf={w:1+math.log((1+len(docs))/(1+df[w])) for w in vocab}
    counts={c:Counter() for c in classes}; totals=Counter(); priors=Counter()
    for words,c in docs:
        priors[c]+=1
        for w,n in Counter(words).items():
            value=n*idf[w]; counts[c][w]+=value; totals[c]+=value
    def predict(text):
        weighted={w:n*idf[w] for w,n in Counter(tokens(text)).items() if w in idf}
        scores={c:math.log(priors[c]/len(docs))+sum(v*math.log((counts[c][w]+1)/(totals[c]+len(vocab))) for w,v in weighted.items()) for c in classes}
        top=max(scores.values()); exp={c:math.exp(v-top) for c,v in scores.items()}; total=sum(exp.values())
        probs={c:round(v/total,6) for c,v in exp.items()}
        winner=max(probs,key=probs.get)
        return dict(label=winner,confidence=probs[winner],probabilities=probs,known_terms=len(weighted))
    return predict
def evaluate(rows):
    train=[];test=[]
    for c in LABELS:
        group=[r for r in rows if r['label']==c]
        if len(group)>=2: train.extend(group[:-1]);test.append(group[-1])
        else: train.extend(group)
    model=fit(train)
    if not model or not test:return dict(total=0,correct=0,accuracy=None)
    correct=sum(model(r['text'])['label']==r['label'] for r in test)
    return dict(total=len(test),correct=correct,accuracy=round(correct/len(test)*100,1))
def connect(path):
    db=sqlite3.connect(path,timeout=5)
    db.row_factory=sqlite3.Row
    return db
def init(path):
    with connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, text TEXT NOT NULL UNIQUE, label TEXT)')
        db.executemany('INSERT OR IGNORE INTO items(text,label) VALUES (?,?)',SEED)
def rows(path):
    with connect(path) as db:return [dict(r) for r in db.execute('SELECT * FROM items ORDER BY id')]
def state(path):
    data=rows(path); model=fit(data)
    for r in data:r['prediction']=model(r['text']) if model else None
    return dict(items=data,evaluation=evaluate(data),labels=LABELS,
        counts={c:sum(r['label']==c for r in data) for c in (*LABELS,None)})
def insert(path,body):
    items=body.get('items')
    if not isinstance(items,list) or len(items)>500 or not items:raise ValueError('Import 1–500 rows.')
    clean=[]
    for row in items:
        if not isinstance(row,dict) or not isinstance(row.get('text'),str) or not 1<=len(row['text'].strip())<=2000 or row.get('label') not in (*LABELS,None,''):raise ValueError('Invalid row: text must be 1–2000 characters and label must be bug, feature, billing or blank.')
        clean.append((row['text'].strip(),row.get('label') or None))
    with connect(path) as db:
        before=db.total_changes
        db.executemany('INSERT OR IGNORE INTO items(text,label) VALUES (?,?)',clean)
        return db.total_changes-before
def change(path,body):
    if type(body.get('id')) is not int or body.get('label') not in (*LABELS,None):raise ValueError('Invalid label or ID.')
    with connect(path) as db:
        if not db.execute('UPDATE items SET label=? WHERE id=?',(body['label'],body['id'])).rowcount:raise ValueError('Unknown item.')
def export(path):
    out=io.StringIO();w=csv.writer(out);w.writerow(['text','label'])
    for r in rows(path):w.writerow([("'"+r['text']) if r['text'].lstrip().startswith(('=','+','-','@')) or r['text'].startswith(('\t','\r','\n')) else r['text'],r['label'] or ''])
    return out.getvalue()
def serve(path,port=8051):
    init(path)
    class Handler(BaseHTTPRequestHandler):
        def reply(self,data,status=200,typ='application/json'):
            b=(json.dumps(data) if typ=='application/json' else data).encode();self.send_response(status)
            self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path=='/api/state': self.reply(state(path))
            elif self.path=='/api/export': self.reply(export(path),typ='text/csv')
            elif self.path=='/': self.reply((ROOT/'index.html').read_text(),typ='text/html')
            else:self.reply({'error':'Not found'},404)
        def do_POST(self):
            try:
                length=int(self.headers.get('Content-Length',0))
                if length<1 or length>1_200_000:raise ValueError('Invalid request size.')
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict):raise ValueError('Expected JSON object.')
                if self.path=='/api/label':change(path,body);self.reply(state(path))
                elif self.path=='/api/import':added=insert(path,body);self.reply({'added':added,**state(path)})
                else:self.reply({'error':'Not found'},404)
            except (ValueError,TypeError,UnicodeDecodeError) as e:self.reply({'error':str(e)},400)
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8051);p.add_argument('--db',default=str(ROOT/'labels.sqlite3'));a=p.parse_args()
    print(f'LabelLoom running at http://127.0.0.1:{a.port}',flush=True);serve(a.db,a.port).serve_forever()
