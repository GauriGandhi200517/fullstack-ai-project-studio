import http.client, json, pathlib, re, subprocess, sys, threading, unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit
import serve
class PageLinks(HTMLParser):
    def __init__(self): super().__init__();self.assets=[]
    def handle_starttag(self,tag,attrs):
        v=dict(attrs)
        if tag in ("link","script","a"):
            target=v.get("href") or v.get("src")
            if target:self.assets.append(target)
class Integration(unittest.TestCase):
    requests=0
    @classmethod
    def setUpClass(cls):
        cls.srv=serve.Server(("127.0.0.1",0))
        cls.port=cls.srv.server_port;cls.origin=f"http://127.0.0.1:{cls.port}"
        cls.thread=threading.Thread(target=cls.srv.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown();cls.thread.join();cls.srv.server_close();print(f"{cls.requests} actual localhost HTTP requests completed",flush=True)
    def call(self,method,path,body=None,headers=None):
        type(self).requests+=1
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=12)
        try:
            conn.request(method,path,body,headers or {})
            result=conn.getresponse();output=result.read()
            return result.status,{k.lower():v for k,v in result.getheaders()},output
        finally:conn.close()
    def test_workflows(self):
        self.assertEqual(len(serve.WORKFLOWS),24)
        seen=set()
        for app in serve.WORKFLOWS:
            with self.subTest(app=app["name"]):
                self.assertNotIn(app["route"],seen);seen.add(app["route"])
                status,headers,page=self.call("GET",app["route"])
                self.assertEqual(status,200)
                self.assertIn("text/html",headers["content-type"])
                self.assertEqual(headers["x-content-type-options"],"nosniff");self.assertEqual(headers["cache-control"],"no-store")
                parser=PageLinks();parser.feed(page.decode())
                for target in parser.assets:
                    self.assertTrue(target=="/" or target.startswith("/"+app["group"]+"/"),target)
                    self.assertEqual(self.call("GET",target)[0],200,target)
                status,h,data=self.call("GET",app["fixture_route"])
                self.assertEqual(status,200)
                sample_data=json.loads(data)
                actual_fixture=sample_data["sample"] if app["group"]=="ops" else sample_data["input"] if app["group"]=="ml" else sample_data
                self.assertEqual(actual_fixture,app["fixture"])
                payload=serve.dump(app["fixture"])
                status,h,raw=self.call("POST",app["api"],payload,{"Content-Type":"application/json","Origin":self.origin})
                self.assertEqual(status,200,raw)
                self.assertEqual(json.loads(raw),next(a["expected"] for a in json.loads((serve.ROOT/"routes.json").read_text()) if a["slug"]==app["slug"]))
                self.assertEqual(h["cache-control"],"no-store")
                self.assertEqual(self.call("POST",app["api"],payload,{"Content-Type":"application/json","Origin":"https://foreign.example"})[0],403)
                self.assertEqual(self.call("POST",app["api"],b"[]",{"Content-Type":"application/json"})[0],400)
                self.assertEqual(self.call("POST",app["api"],payload,{"Content-Type":"application/json","Sec-Fetch-Site":"cross-site"})[0],403)
                print(app["name"]+" — route + linked assets + fixture + exact report + foreign-origin block passed",flush=True)
    def test_hub(self):
        for route in ("/","/ml/","/design/","/learning/","/ops/","/eng/","/business/"):
            status,h,raw=self.call("GET",route);self.assertEqual(status,200)
            parser=PageLinks();parser.feed(raw.decode())
            for path in parser.assets:
                self.assertEqual(self.call("GET",path)[0],200,path)
        self.assertEqual(json.loads(self.call("GET","/health")[2])["workflows"],24)
    def test_security(self):
        api=serve.WORKFLOWS[0]["api"]
        for path in ("/source/ml/engine.py","/../serve.py","/ml/%2e%2e/serve.py","/ml/app.js?x=1","//etc/passwd","/eng/sample/unknown/"):
            self.assertEqual(self.call("GET",path)[0],404)
        self.assertEqual(self.call("GET","/",headers={"Host":"foreign.example"})[0],403)
        self.assertEqual(self.call("GET","/health",headers={"Host":"internal"})[0],200)
        self.assertEqual(self.call("POST",api,b'{}',{"Content-Type":"text/plain"})[0],415)
        self.assertEqual(self.call("POST",api,b'{"x":1,"x":2}',{"Content-Type":"application/json"})[0],400)
        self.assertEqual(self.call("POST",api,b'{"x":NaN}',{"Content-Type":"application/json"})[0],400)
        self.assertEqual(self.call("POST",api,b'{"x":1e999}',{"Content-Type":"application/json"})[0],400)
        self.assertEqual(self.call("POST",api,b'x'*262145,{"Content-Type":"application/json"})[0],413)
        self.assertEqual(self.call("POST",api,b'[]',{"Content-Type":"application/json"})[0],400)
        self.assertEqual(self.call("OPTIONS",api)[0],405)
        self.assertEqual(self.call("PUT",api,b'{}')[0],405)
        self.assertEqual(self.call("POST",api,b'{}',{"Transfer-Encoding":"chunked","Content-Type":"application/json"})[0],400)
    def test_script_syntax(self):
        for path,(raw,ctype,_) in serve.ASSETS.items():
            if ctype.startswith("text/javascript"):
                checked=subprocess.run(["node","--check"],input=raw,capture_output=True)
                self.assertEqual(checked.returncode,0,path+str(checked.stderr))
                self.assertNotRegex(raw.decode(),r'fetch\([\x27\x22]/(?:api|sample|config)')
if __name__=="__main__":unittest.main(verbosity=2)
