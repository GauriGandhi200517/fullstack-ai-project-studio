import json, unittest, threading, http.client
from pathlib import Path
from engine import analyze
from server import Handler
from http.server import ThreadingHTTPServer
SAMPLE=json.loads(Path(__file__).with_name('sample.json').read_text())
class EngineTest(unittest.TestCase):
    def test_unknown_field(self):
        with self.assertRaises(ValueError):analyze({**SAMPLE,'unexpected':'x'})
    def test_nonobject(self):
        with self.assertRaises(ValueError):analyze([])
    def test_sample(self):
        r=analyze(SAMPLE);self.assertEqual(r['metrics'][2]['value'],'+0.100 pp');self.assertIn('Review for next stage',r['summary']);self.assertIn([25,'Next review'],r['rows'])
    def test_error_regression(self):
        self.assertIn('error regression',analyze({**SAMPLE,'candidate_errors':100})['summary'])
    def test_small_sample(self):
        self.assertIn('insufficient samples',analyze({**SAMPLE,'min_sample':5000})['summary'])
    def test_bad_stage(self):
        with self.assertRaises(ValueError):analyze({**SAMPLE,'stage':15})
    def test_invalid_counts(self):
        with self.assertRaises(ValueError):analyze({**SAMPLE,'candidate_errors':3000})
class HTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.port=cls.s.server_address[1]
        cls.worker=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.worker.start()
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close();cls.worker.join()
    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5)
        c.request(method,path,body=body,headers=headers or {})
        r=c.getresponse();result=r.status,r.read(),dict(r.getheaders());c.close();return result
    def test_entrypoint(self):
        for path in ('/','/app.js','/style.css'):
            status,data,headers=self.request('GET',path)
            self.assertEqual(status,200);self.assertGreater(len(data),100);self.assertIn('default-src',headers['Content-Security-Policy'])
    def test_health(self):
        status,body,_=self.request('GET','/health');self.assertEqual((status,json.loads(body)),(200,{'status':'ok'}))
    def test_analysis(self):
        status,body,_=self.request('POST','/api/analyze',json.dumps(SAMPLE),{'Content-Type':'application/json'})
        self.assertEqual(status,200);self.assertEqual(json.loads(body),analyze(SAMPLE))
    def test_oversize(self):
        status,_,_=self.request('POST','/api/analyze','x'*95001,{'Content-Type':'application/json'});self.assertEqual(status,413)
    def test_cross_origin(self):
        status,_,_=self.request('POST','/api/analyze','{}',{'Content-Type':'application/json','Origin':'https://unwanted.example'});self.assertEqual(status,403)
    def test_bad_json(self):
        for data in ('{','{"x":NaN}','{"x":1,"x":2}','[]'):
            self.assertEqual(self.request('POST','/api/analyze',data,{'Content-Type':'application/json'})[0],400)
    def test_malformed_csv(self):
        if 'csv' in SAMPLE:
            status,_,_=self.request('POST','/api/analyze',json.dumps({**SAMPLE,'csv':'"unterminated'}),{'Content-Type':'application/json'});self.assertEqual(status,400)
        else:
            self.assertEqual(self.request('POST','/api/analyze','{"stable_requests": "bad"}',{'Content-Type':'application/json'})[0],400)
    def test_wrong_mime(self):
        self.assertEqual(self.request('POST','/api/analyze','{}',{'Content-Type':'text/plain'})[0],415)
    def test_path_traversal(self):
        self.assertEqual(self.request('GET','/../engine.py')[0],404)
