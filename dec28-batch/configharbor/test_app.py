import json,unittest
from pathlib import Path
from logic import *
SAMPLE=json.loads((Path(__file__).parent/'sample.json').read_text())
class LogicTest(unittest.TestCase):
    def test_sample(self):
     d=analyze(SAMPLE);self.assertEqual(d['metrics'][1]['value'],1);self.assertEqual(d['metrics'][2]['value'],1);self.assertNotIn('staging-demo',str(d))
    def test_invalid(self):
     with self.assertRaises(ValueError):analyze({'before':{'api_key':'fake'},'after':{},'required':[]})
    def test_equal(self):
     d=analyze({'before':{'x':1},'after':{'x':1},'required':['x']});self.assertEqual(d['metrics'][0]['value'],0)

class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from server import Handler,ThreadingHTTPServer
        import threading
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path='/',method='GET',data=None,headers=None):
        from http.client import HTTPConnection
        c=HTTPConnection('127.0.0.1',self.server.server_port,timeout=3)
        c.request(method,path,body=data,headers=headers or {})
        r=c.getresponse(); out=(r.status,r.read(),dict(r.getheaders()));c.close();return out
    def test_home_and_sample(self):
        status,body,headers=self.request();self.assertEqual(status,200);self.assertIn(b'<form',body);self.assertIn('Content-Security-Policy',headers)
        self.assertEqual(self.request('/sample.json')[0],200)
    def test_api(self):
        body=json.dumps({'input':SAMPLE});status,out,_=self.request('/api/analyze','POST',body,{'Content-Type':'application/json'})
        self.assertEqual(status,200);self.assertEqual(json.loads(out),analyze(SAMPLE))
    def test_cross_site(self):
        self.assertEqual(self.request('/',headers={'Host':'evil.example'})[0],403)
        self.assertEqual(self.request('/api/analyze','POST','{}',{'Content-Type':'application/json','Origin':'https://evil.example'})[0],403)
    def test_type_size_and_path(self):
        self.assertEqual(self.request('/api/analyze','POST','{}',{'Content-Type':'text/plain'})[0],415)
        self.assertEqual(self.request('/api/analyze','POST','x'*120001,{'Content-Type':'application/json'})[0],413)
        self.assertEqual(self.request('/../../etc/passwd')[0],404)
