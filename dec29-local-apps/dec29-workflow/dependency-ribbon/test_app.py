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

    def test_example(self):
        r=calculate(SAMPLE); self.assertEqual(r['duration'],18); self.assertEqual(r['critical'],4); self.assertEqual(r['flexible'],2); self.assertEqual(next(x for x in r['timeline'] if x['id']=='C')['slack'],2)
    def test_parallel_ties(self):
        r=calculate({'rows':[{'id':'x','name':'X','duration':2,'deps':[]},{'id':'y','name':'Y','duration':2,'deps':[]}]}); self.assertEqual(r['critical'],2); self.assertEqual(r['duration'],2)
    def test_cycle(self):
        self.bad({'rows':[{'id':'x','name':'X','duration':1,'deps':['y']},{'id':'y','name':'Y','duration':1,'deps':['x']}]})
    def test_unknown(self):
        q=clone(SAMPLE); q['rows'][0]['deps']=['Z']; self.bad(q)
    def test_duplicate(self):
        q=clone(SAMPLE); q['rows'][1]['id']='A'; self.bad(q)
    def test_duration(self):
        q=clone(SAMPLE); q['rows'][0]['duration']=False; self.bad(q)
    def test_self(self):
        q=clone(SAMPLE); q['rows'][0]['deps']=['A']; self.bad(q)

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
