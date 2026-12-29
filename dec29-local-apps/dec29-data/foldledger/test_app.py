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

class FoldTests(unittest.TestCase):
    def simple(self):
        p={"csv":"date,value\n"+"\n".join(f"2026-01-{i:02d},{i}" for i in range(1,11)),"mode":"expanding","train":3,"horizon":2,"gap":1,"step":2}
        return p
    def test_timeline(self):
        d=analyze(self.simple());fold=d["tables"][0]["rows"][0]
        self.assertEqual(fold[:8],[1,"2026-01-01","2026-01-03",3,1,"2026-01-05","2026-01-06",2])
        self.assertEqual(fold[8:],[2.5,3.5]);self.assertEqual(d["metrics"][0]["value"],3)
    def test_rolling(self):
        p=self.simple();p["mode"]="rolling";d=analyze(p)
        second=d["tables"][0]["rows"][1];self.assertEqual(second[1],"2026-01-03");self.assertEqual(second[3],3)
    def test_no_future_fit(self):
        p=self.simple();d=analyze(p)
        for row in d["tables"][1]["rows"][:2]:self.assertEqual(row[3:5],[3,2])
    def test_sort(self):
        p=self.simple();x=p["csv"].splitlines();p["csv"]="\n".join(x[:1]+x[1:][::-1])
        self.assertEqual(analyze(p),analyze(self.simple()))
    def test_overlap(self):
        p=self.simple();p["step"]=1
        self.assertTrue(any("multiple folds" in w for w in analyze(p)["warnings"]))
    def test_duplicate_dates(self):
        p=self.simple();p["csv"]+="\n2026-01-01,2"
        with self.assertRaises(InputError):analyze(p)
    def test_insufficient(self):
        p=self.simple();p["train"]=10
        with self.assertRaises(InputError):analyze(p)
    def test_nonfinite(self):
        p=self.simple();p["csv"]+="\n2026-02-01,Inf"
        with self.assertRaises(InputError):analyze(p)

if __name__=="__main__": unittest.main()
