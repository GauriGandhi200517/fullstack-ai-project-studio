import json, threading, unittest, urllib.request, urllib.error
from wsgiref.simple_server import make_server,WSGIRequestHandler
from app import application
from test_logic import __dict__ as logic_test
from pathlib import Path
class Quiet(WSGIRequestHandler):
    def log_message(self, *args): pass
class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server('127.0.0.1',0,application,handler_class=Quiet)
        cls.host=f'127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        name=Path(__file__).resolve().parent.name
        payloads={
           'EnergyWindow':{'loads':[[17,2,1]],'peak_start':16,'peak_end':20,'peak_rate':10,'off_rate':5,'shift_to':1},
           'LabFit':{'points':[[0,1],[1,3],[2,5]],'tolerance':.01,'predict':1.5},
           'SpacePack':{'width':9,'height':9,'gap':1,'pieces':[['A',4,4,4,False]]},
           'ReadabilityForge':{'text':'A short sentence. Another short sentence.','limit':10},
           'ChoiceRunoff':{'choices':['Workshop','Garden'],'ballots':[{'weight':3,'ranking':['Workshop']},{'weight':1,'ranking':['Garden']}]},
        }
        cls.payload=payloads[name]
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path='/',data=None,headers=None):
        req=urllib.request.Request('http://'+self.host+path,data=data,headers=headers or {},method='POST' if data is not None else 'GET')
        try: r=urllib.request.urlopen(req,timeout=4)
        except urllib.error.HTTPError as e: r=e
        with r: return r.status,r.headers,r.read()
    def test_html_and_assets(self):
        s,h,b=self.request();self.assertEqual(s,200);self.assertIn(b'<form',b);self.assertIn("script-src 'self'",h['Content-Security-Policy']);self.assertEqual(self.request('/app.js')[0],200);self.assertEqual(self.request('/style.css')[0],200);self.assertEqual(self.request('/icon.svg')[0],200)
    def test_health(self):
        s,h,b=self.request('/health');self.assertEqual(s,200);self.assertEqual(json.loads(b),{'status':'ok'})
    def test_live_http_computation(self):
        from logic import analyze
        s,h,b=self.request('/api/analyze',json.dumps(self.payload).encode(),{'Content-Type':'application/json','Origin':'http://'+self.host})
        self.assertEqual(s,200);self.assertEqual(json.loads(b),analyze(self.payload))
    def test_cross_origin(self):
        s,_,_=self.request('/api/analyze',b'{}',{'Content-Type':'application/json','Origin':'https://example.invalid'});self.assertEqual(s,403)
    def test_bad_host(self):
        s,_,_=self.request('/',headers={'Host':'evil.invalid'});self.assertEqual(s,403)
    def test_bad_json(self):
        s,_,_=self.request('/api/analyze',b'{"x": NaN}',{'Content-Type':'application/json'});self.assertEqual(s,400)
    def test_bad_content_type(self):
        self.assertEqual(self.request('/api/analyze',b'{}',{'Content-Type':'text/plain'})[0],415)
    def test_bound_body(self):
        self.assertEqual(self.request('/api/analyze',b'a'*66000,{'Content-Type':'application/json'})[0],413)
    def test_no_source_disclosure(self):
        self.assertEqual(self.request('/logic.py')[0],404);self.assertEqual(self.request('/../README.md')[0],404)
