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

class SplitTests(unittest.TestCase):
    def test_grouped_leakage(self):
        d=analyze(sample()); rows=d["tables"][1]["rows"]; group_sets={}
        for _,_,g,split in rows:group_sets.setdefault(g,set()).add(split)
        self.assertTrue(all(len(s)==1 for s in group_sets.values()))
        self.assertEqual(len(rows),16)
        self.assertEqual(d["metrics"][2]["value"],0)
        self.assertEqual(d["metrics"][0]["value"]+d["metrics"][1]["value"],16)
    def test_repeatable(self):
        self.assertEqual(analyze(sample()),analyze(sample()))
    def test_individual_coverage(self):
        p=sample();p["grouped"]="no";d=analyze(p)
        self.assertTrue(all(r[1]>0 and r[2]>0 for r in d["tables"][0]["rows"]))
    def test_duplicate(self):
        p=sample();p["csv"]+="\nA01,positive,a"
        with self.assertRaises(InputError):analyze(p)
    def test_single_group(self):
        p=sample();p["csv"]="sample_id,label,group\na,x,g\nb,x,g\nc,y,g\nd,y,g"
        with self.assertRaises(InputError):analyze(p)
    def test_seed_bounds(self):
        p=sample();p["seed"]="nan"
        with self.assertRaises(InputError):analyze(p)
    def test_singleton_warning(self):
        p=sample();p.update(csv="sample_id,label,group\na,x,g1\nb,x,g1\nc,x,g2\nd,y,g3",grouped="no")
        d=analyze(p);self.assertTrue(any("missing" in w for w in d["warnings"]))
    def test_group_name_escaped_as_text(self):
        p=sample();p["csv"]=p["csv"].replace("case-a","<script>alert(1)</script>")
        self.assertIn("<script>alert(1)</script>",str(analyze(p)))

if __name__=="__main__": unittest.main()
