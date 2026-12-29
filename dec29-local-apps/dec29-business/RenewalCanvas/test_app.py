import unittest,json,copy,threading,urllib.request,urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from engine import calculate
from server import Handler
SAMPLE=json.loads((Path(__file__).with_name('sample.json')).read_text())
class EngineTests(unittest.TestCase):
    def sample(self): return copy.deepcopy(SAMPLE)
    def test_empty_invalid(self):
        p=self.sample();p['items']=[]
        with self.assertRaises(ValueError):calculate(p)
    def test_invalid_type(self):
        with self.assertRaises(ValueError):calculate([])
    def test_duplicate_names(self):
        p=self.sample();p['items'].append(copy.deepcopy(p['items'][0]))
        with self.assertRaises(ValueError):calculate(p)
    def test_large_input(self):
        p=self.sample();p['items']=[p['items'][0]]*101
        with self.assertRaises(ValueError):calculate(p)
    def test_reference_sample(self):
        r=calculate(self.sample());self.assertEqual(r['metrics'][0]['value'],263.96);self.assertEqual(r['metrics'][1]['value'],11);self.assertEqual(r['metrics'][-1]['value'],1)
    def test_end_of_month_no_drift(self):
        p={'today':'2027-01-31','horizon':65,'items':[dict(name='A',amount=1,next='2027-01-31',frequency='Monthly',notice=2)]};self.assertEqual([r['renewal'] for r in calculate(p)['records']],['2027-01-31','2027-02-28','2027-03-31'])
    def test_leap_day(self):
        p=dict(today='2028-02-01',horizon=365,items=[dict(name='A',amount='10.01',next='2028-02-29',frequency='Yearly',notice=0)]);self.assertEqual(calculate(p)['records'][0]['renewal'],'2028-02-29')
    def test_past_anchor(self):
        p=dict(today='2027-01-01',horizon=35,items=[dict(name='A',amount='10.01',next='2025-11-12',frequency='Monthly',notice=0)]);self.assertEqual(calculate(p)['records'][0]['renewal'],'2027-01-12')
    def test_bad_date(self):
        p=self.sample();p['today']='2027-02-30'
        with self.assertRaises(ValueError):calculate(p)
    def test_invalid_frequency(self):
        p=self.sample();p['items'][0]['frequency']='Daily'
        with self.assertRaises(ValueError):calculate(p)
class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.base=f'http://127.0.0.1:{cls.server.server_address[1]}'
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def get(self,path):return urllib.request.urlopen(self.base+path,timeout=3)
    def post(self,data,ctype='application/json'):
        req=urllib.request.Request(self.base+'/api/calculate',data=data,headers={'Content-Type':ctype});return urllib.request.urlopen(req,timeout=3)
    def test_health(self):
        with self.get('/health') as r:self.assertEqual(json.load(r),{'status':'ok'})
    def test_entrypoint_assets_security(self):
        with self.get('/') as r:
            self.assertIn(b'Scenario builder',r.read());self.assertIn("default-src 'none'",r.headers['Content-Security-Policy']);self.assertEqual(r.headers['X-Content-Type-Options'],'nosniff')
        for path in ('/style.css','/config.js','/app.js'):
            with self.get(path) as r:self.assertEqual(r.status,200);self.assertTrue(r.read())
    def test_real_post_matches_engine(self):
        with self.post(json.dumps(SAMPLE).encode()) as r:self.assertEqual(json.load(r),calculate(SAMPLE))
    def test_validation_400(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.post(b'{"items":[]}')
        self.assertEqual(cm.exception.code,400)
    def test_invalid_json(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.post(b'{broken')
        self.assertEqual(cm.exception.code,400)
    def test_content_type_guard(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.post(b'{}','text/plain')
        self.assertEqual(cm.exception.code,415)
    def test_body_limit_guard(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.post(b'x'*65537)
        self.assertEqual(cm.exception.code,413)
    def test_private_file_not_served(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.get('/engine.py')
        self.assertEqual(cm.exception.code,404)
    def test_html_name_remains_literal(self):
        p=copy.deepcopy(SAMPLE);key='sku' if 'sku' in p['items'][0] else 'name';p['items'][0][key]='<img src=x onerror=alert(1)>'
        with self.post(json.dumps(p).encode()) as r: self.assertTrue(any(x['name']==p['items'][0][key] for x in json.load(r)['records']))
if __name__=='__main__':unittest.main()
