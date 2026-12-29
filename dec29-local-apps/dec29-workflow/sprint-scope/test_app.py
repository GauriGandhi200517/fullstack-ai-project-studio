import copy,json,threading,unittest,urllib.request,urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from engine import calculate,Invalid
from app import Handler
SAMPLE=json.loads((Path(__file__).parent/'sample.json').read_text())
clone=copy.deepcopy
class WorkflowTests(unittest.TestCase):
    def bad(self,data):
        with self.assertRaises(Invalid): calculate(data)

    def test_sample(self):
        r=calculate(SAMPLE); self.assertEqual(r['usable'],20); self.assertEqual(r['committed'],18); self.assertEqual(r['reserved'],4); self.assertEqual(len(r['next']),2)
    def test_must_priority(self):
        r=calculate({'capacity':3,'buffer':0,'rows':[{'title':'optional','points':3,'tier':'Could'},{'title':'required','points':3,'tier':'Must'}]}); self.assertEqual(r['current'][0]['title'],'required');self.assertEqual(r['next'][0]['title'],'optional')
    def test_oversize(self):
        r=calculate({'capacity':3,'buffer':0,'rows':[{'title':'huge','points':8,'tier':'Must'}]});self.assertEqual(r['must_spill'],1);self.assertEqual(len(r['later']),1)
    def test_buffer(self):
        r=calculate({'capacity':1,'buffer':50,'rows':[{'title':'x','points':1,'tier':'Must'}]});self.assertEqual(r['usable'],0)
    def test_invalid_tier(self):
        q=clone(SAMPLE);q['rows'][0]['tier']='Priority';self.bad(q)
    def test_negative_points(self):
        q=clone(SAMPLE);q['rows'][0]['points']=-1;self.bad(q)
    def test_invalid_cap(self):
        q=clone(SAMPLE);q['capacity']=201;self.bad(q)

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url=f'http://127.0.0.1:{cls.server.server_address[1]}'
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close();cls.thread.join()
    def request(self,path,body=None,mime='application/json'):
        req=urllib.request.Request(self.url+path,data=body,headers={'Content-Type':mime} if body is not None else {})
        try:
            with urllib.request.urlopen(req,timeout=3) as r:return r.status,r.read(),r.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def test_index_and_static(self):
        status,body,h=self.request('/');self.assertEqual(status,200);self.assertIn(b'id="form"',body);self.assertIn("frame-ancestors 'none'",h['Content-Security-Policy']);self.assertEqual(self.request('/app.js')[0],200)
    def test_real_analyze(self):
        status,body,h=self.request('/api/analyze',json.dumps(SAMPLE).encode());self.assertEqual(status,200);self.assertEqual(json.loads(body),calculate(SAMPLE));self.assertEqual(h['Cache-Control'],'no-store')
    def test_bad_request(self):
        self.assertEqual(self.request('/api/analyze',b'{"rows": []}')[0],400)
    def test_invalid_json(self):
        self.assertEqual(self.request('/api/analyze',b'{')[0],400)
    def test_limit(self):
        self.assertEqual(self.request('/api/analyze',b'x'*65537)[0],413)
    def test_no_traversal(self):
        self.assertEqual(self.request('/../engine.py')[0],404)
    def test_wrong_mime(self):
        self.assertEqual(self.request('/api/analyze',b'{}','text/plain')[0],415)
    def test_health(self):
        self.assertEqual(json.loads(self.request('/health')[1]),{'status':'ok'})
if __name__=='__main__':unittest.main(verbosity=2)
