import json, threading, unittest
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from app_logic import analyze
from common import ValidationError
from server import server
C=json.loads(Path(__file__).with_name('config.json').read_text());DEMO=C['demo']
class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=server(port=0);cls.base=f'http://127.0.0.1:{cls.s.server_port}'
        cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
    @classmethod
    def tearDownClass(cls):cls.s.shutdown();cls.s.server_close();cls.t.join()
    def req(self,path='/',data=None,headers=None):
        req=Request(self.base+path,data=data,headers=headers or {})
        try:
            with urlopen(req,timeout=4) as r:return r.status,r.headers,r.read()
        except HTTPError as e:return e.code,e.headers,e.read()
    def test_entrypoint_assets(self):
        for path in ['/','/app.js','/styles.css','/config.json','/health']:
            with self.subTest(path=path):
                status,h,body=self.req(path);self.assertEqual(status,200);self.assertTrue(body);self.assertIn("frame-ancestors 'none'",h['Content-Security-Policy']);self.assertEqual(h['X-Content-Type-Options'],'nosniff')
    def test_exact_demo_workflow(self):
        status,h,body=self.req('/api/analyze',json.dumps(DEMO).encode(),{'Content-Type':'application/json'})
        self.assertEqual(status,200);self.assertEqual(json.loads(body),analyze(DEMO))
    def test_unknown_fields_and_malformed(self):
        for data in [b'{"unexpected":true}',b'not json',b'{"a":1,"a":2}',b'NaN',b'null']:
            with self.subTest(data=data):self.assertEqual(self.req('/api/analyze',data,{'Content-Type':'application/json'})[0],400)
    def test_wrong_content_type(self):self.assertEqual(self.req('/api/analyze',b'{}',{'Content-Type':'text/plain'})[0],415)
    def test_oversize(self):self.assertEqual(self.req('/api/analyze',b' '*65537,{'Content-Type':'application/json'})[0],413)
    def test_cross_origin(self):self.assertEqual(self.req('/api/analyze',b'{}',{'Content-Type':'application/json','Origin':'https://fake.example'})[0],403)
    def test_no_path_traversal(self):self.assertEqual(self.req('/../../etc/passwd')[0],404)
    def test_unknown_endpoint(self):self.assertEqual(self.req('/api/private',b'{}',{'Content-Type':'application/json'})[0],404)
