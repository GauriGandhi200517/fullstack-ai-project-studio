import json,threading,urllib.request,urllib.error,unittest
from engine import analyze
from app import make_server
class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0);cls.port=cls.server.server_address[1]
        cls.base='http://127.0.0.1:'+str(cls.port)
        cls.t=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.t.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.t.join(2)
    def post(self,data,headers=None):
        h={'Content-Type':'application/json'};h.update(headers or {})
        return urllib.request.urlopen(urllib.request.Request(self.base+'/api/analyze',data=data,headers=h),timeout=3)
    def test_http_real_result(self):
        with urllib.request.urlopen(self.base+'/sample.json',timeout=3) as resp: sample=json.load(resp)
        with self.post(json.dumps(sample).encode()) as resp:
            d=json.load(resp);self.assertGreater(len(d['rows']),0);self.assertEqual(resp.status,200)
    def test_html_and_traversal(self):
        with urllib.request.urlopen(self.base+'/',timeout=3) as resp:
            self.assertIn("default-src 'none'",resp.headers['Content-Security-Policy']);self.assertIn(b'<textarea',resp.read())
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(self.base+'/engine.py',timeout=3)
        self.assertEqual(e.exception.code,404)
    def test_invalid_json(self):
        with self.assertRaises(urllib.error.HTTPError) as e: self.post(b'[]')
        self.assertEqual(e.exception.code,400)
    def test_foreign_origin_and_host(self):
        for headers in ({'Origin':'https://evil.example'},{'Host':'evil.example'}):
            with self.assertRaises(urllib.error.HTTPError) as e: self.post(b'{}',headers)
            self.assertEqual(e.exception.code,403)
    def test_input_bound(self):
        with self.assertRaises(urllib.error.HTTPError) as e: self.post(json.dumps({'text':'x'*25000}).encode())
        self.assertEqual(e.exception.code,400)
class EngineTests(unittest.TestCase):
    def test_multilabel(self):
        d=analyze('Slow search and confusing layout')
        self.assertIn('Search',d['rows'][0][1])
        self.assertIn('Performance',d['rows'][0][1])
        self.assertEqual(d['rows'][0][2],'Negative cue')
    def test_positive(self):
        self.assertEqual(analyze('Great and helpful support')['rows'][0][2],'Positive cue')
    def test_unknown(self):
        self.assertEqual(analyze('xyz')['rows'][0][1],'Other')
    def test_tie(self):
        self.assertEqual(analyze('fast but slow')['rows'][0][2],'Mixed / unclear')
