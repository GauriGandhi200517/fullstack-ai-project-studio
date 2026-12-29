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

class MetricTests(unittest.TestCase):
    def simple(self):
        return {"csv":"id,actual,score\na,1,0.9\nb,0,0.8\nc,0,0.3\nd,1,0.1","threshold":0.5,"bins":2}
    def test_confusion(self):
        d=analyze(self.simple());self.assertEqual([x["value"] for x in d["metrics"][:4]],[1,1,1,1]);self.assertEqual(d["metrics"][5]["value"],.5)
    def test_brier(self):
        d=analyze(self.simple());self.assertAlmostEqual(d["metrics"][6]["value"],(.01+.64+.09+.81)/4,places=6)
    def test_boundary_scores_counted(self):
        p=self.simple();p["csv"]="id,actual,score\na,1,1\nb,0,0\nc,1,0.5"
        d=analyze(p);self.assertEqual(sum(r[1] for r in d["tables"][1]["rows"]),3)
        self.assertEqual(d["metrics"][0]["value"],2)
    def test_threshold_zero_denominator(self):
        p=self.simple();p["threshold"]=1;d=analyze(p)
        self.assertIsNone(d["tables"][-1]["rows"][0][0])
    def test_invalid_probability(self):
        p=self.simple();p["csv"]=p["csv"].replace("0.9","1.2")
        with self.assertRaises(InputError):analyze(p)
    def test_invalid_actual(self):
        p=self.simple();p["csv"]=p["csv"].replace("a,1","a,yes")
        with self.assertRaises(InputError):analyze(p)
    def test_duplicate(self):
        p=self.simple();p["csv"]+="\na,1,0.2"
        with self.assertRaises(InputError):analyze(p)
    def test_nonfinite(self):
        p=self.simple();p["threshold"]="NaN"
        with self.assertRaises(InputError):analyze(p)

if __name__=="__main__": unittest.main()
