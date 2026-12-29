import unittest
import json
import threading
import urllib.request
import urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from app import analyze, InputError, Handler, MAX_BODY

def sample():
    raw=Path(__file__).with_name("config.js").read_text()
    cfg=json.loads(raw.split("=",1)[1].strip().removesuffix(";"))
    return {"csv":cfg["csv"], **{f["name"]:f["value"] for f in cfg["fields"]}}

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.base="http://127.0.0.1:"+str(cls.server.server_port)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def req(self,path,payload=None,content="application/json"):
        if payload is None:r=urllib.request.Request(self.base+path)
        else:
            body=payload if isinstance(payload,bytes) else json.dumps(payload).encode()
            r=urllib.request.Request(self.base+path,data=body,method="POST",headers={"Content-Type":content})
        try:
            with urllib.request.urlopen(r,timeout=4) as response:return response.status,response.read(),response.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def test_entrypoint(self):
        status,body,headers=self.req("/")
        self.assertEqual(status,200)
        self.assertIn(b'id="run"',body)
        self.assertIn("default-src 'none'",headers["Content-Security-Policy"])
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertEqual(self.req("/app.js")[0],200)
        self.assertEqual(self.req("/config.js")[0],200)
        self.assertEqual(self.req("/style.css")[0],200)
    def test_health(self):
        status,body,_=self.req("/health")
        self.assertEqual((status,json.loads(body)),(200,{"status":"ok"}))
    def test_real_analysis(self):
        payload=sample()
        status,body,headers=self.req("/api/analyze",payload)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),analyze(payload))
        self.assertEqual(headers["X-Content-Type-Options"],"nosniff")
    def test_bad_input(self):
        status,body,_=self.req("/api/analyze",{"csv":"wrong"})
        self.assertEqual(status,400);self.assertIn("error",json.loads(body))
        self.assertEqual(self.req("/api/analyze",b"{bad")[0],400)
    def test_bad_type(self):
        self.assertEqual(self.req("/api/analyze",b"hello","text/plain")[0],415)
    def test_oversize(self):
        self.assertEqual(self.req("/api/analyze",b"x"*(MAX_BODY+1))[0],413)
    def test_routes(self):
        self.assertEqual(self.req("/app.py")[0],404)
        self.assertEqual(self.req("/../app.py")[0],404)
        self.assertEqual(self.req("/unknown")[0],404)
        self.assertEqual(self.req("/unknown",{})[0],404)

class DriftTests(unittest.TestCase):
    def simple(self):
        return {"csv":"period,feature,value\nreference,x,0\nreference,x,1\nreference,x,2\nreference,x,3\ncurrent,x,0\ncurrent,x,1\ncurrent,x,2\ncurrent,x,3","bins":2,"smoothing":.5}
    def test_identical_zero(self):
        d=analyze(self.simple());self.assertEqual(d["metrics"][1]["value"],0);self.assertEqual(d["metrics"][2]["value"],0)
    def test_changed_distribution(self):
        p=self.simple();p["csv"]=p["csv"].replace("current,x,0","current,x,10").replace("current,x,1","current,x,20")
        d=analyze(p);self.assertGreater(d["metrics"][1]["value"],0);self.assertGreater(d["metrics"][2]["value"],0)
    def test_tail_count(self):
        p=self.simple();p["csv"]+="\ncurrent,x,-999\ncurrent,x,999"
        d=analyze(p);self.assertEqual(sum(r[3] for r in d["tables"][1]["rows"]),6)
    def test_constant_reference(self):
        p=self.simple();p["csv"]=p["csv"].replace("reference,x,1","reference,x,0").replace("reference,x,2","reference,x,0").replace("reference,x,3","reference,x,0")
        d=analyze(p);self.assertTrue(any("constant" in w for w in d["warnings"]))
    def test_constant_upward_shift(self):
        p=self.simple();p["csv"]="period,feature,value\nreference,x,0\nreference,x,0\ncurrent,x,1\ncurrent,x,1"
        d=analyze(p);self.assertGreater(d["metrics"][1]["value"],0)
        self.assertEqual(d["tables"][1]["rows"][2][3],2)
    def test_missing_period(self):
        p=self.simple();p["csv"]+="\nreference,y,1\nreference,y,2"
        with self.assertRaises(InputError):analyze(p)
    def test_nonfinite(self):
        p=self.simple();p["csv"]+="\ncurrent,x,NaN"
        with self.assertRaises(InputError):analyze(p)
    def test_invalid_smoothing(self):
        p=self.simple();p["smoothing"]=0
        with self.assertRaises(InputError):analyze(p)
    def test_positive_divergence_bounds(self):
        d=analyze(sample())
        for r in d["tables"][0]["rows"]:
            self.assertGreaterEqual(r[4],0);self.assertGreaterEqual(r[5],0);self.assertLessEqual(r[5],0.693148)

if __name__=="__main__": unittest.main()
