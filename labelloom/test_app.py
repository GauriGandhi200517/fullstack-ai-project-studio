import json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from app import fit, evaluate, serve, SEED
class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.s=serve(Path(self.tmp.name)/'test.db',0);self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start();self.url=f'http://127.0.0.1:{self.s.server_port}'
    def tearDown(self): self.s.shutdown();self.s.server_close();self.t.join();self.tmp.cleanup()
    def req(self,path,body=None):
        r=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'});return urllib.request.urlopen(r)
    def test_page(self):self.assertIn(b'LabelLoom',self.req('/').read())
    def test_queue_and_label(self):
        d=json.load(self.req('/api/state')); item=next(x for x in d['items'] if x['label'] is None)
        self.assertIsNotNone(item['prediction']);self.assertEqual(d['evaluation']['total'],3)
        d=json.load(self.req('/api/label',{'id':item['id'],'label':'billing'}))
        self.assertEqual(next(x for x in d['items'] if x['id']==item['id'])['label'],'billing')
    def test_import_validation_and_export(self):
        value={'items':[{'text':'unique test','label':'bug'}]}
        self.assertEqual(json.load(self.req('/api/import',value))['added'],1)
        self.assertEqual(json.load(self.req('/api/import',value))['added'],0)
        with self.assertRaises(urllib.error.HTTPError):self.req('/api/import',{'items':[{'text':'bad','label':'wrong'}]})
        self.assertIn(b'unique test,bug',self.req('/api/export').read())
    def test_model(self):
        model=fit([{'text':t,'label':c} for t,c in SEED]);p=model('refund invoice payment')
        self.assertEqual(p['label'],'billing');self.assertAlmostEqual(sum(p['probabilities'].values()),1,places=5)
        self.assertIsNone(fit([{'text':'sample','label':'bug'}]))
