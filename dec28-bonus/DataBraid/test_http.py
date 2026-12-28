import json, threading, unittest, urllib.request, urllib.error
from server import create_server
from test_logic import BASE

class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv=create_server(0); cls.base=f"http://127.0.0.1:{cls.srv.server_address[1]}"; cls.thread=threading.Thread(target=cls.srv.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown();cls.srv.server_close();cls.thread.join(timeout=3)
    def test_home_and_csp(self):
        with urllib.request.urlopen(self.base+"/",timeout=5) as r:
            self.assertEqual(r.status,200); self.assertIn("default-src 'none'",r.headers["Content-Security-Policy"]); self.assertIn(b"/app.js",r.read())
    def test_health(self):
        with urllib.request.urlopen(self.base+"/health",timeout=5) as r: self.assertEqual(json.load(r)["status"],"ok")
    def test_real_api(self):
        req=urllib.request.Request(self.base+"/api/analyze",data=json.dumps(BASE).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=5) as r: self.assertIsInstance(json.load(r),dict)
    def error(self,path,status,data=None,headers=None):
        req=urllib.request.Request(self.base+path,data=data,headers=headers or {})
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req,timeout=5)
        self.assertEqual(e.exception.code,status); self.assertIn("error",json.load(e.exception))
    def test_path_traversal_blocked(self): self.error("/../logic.py",404)
    def test_bad_json(self): self.error("/api/analyze",400,b"not json",{"Content-Type":"application/json"})
    def test_wrong_content_type(self): self.error("/api/analyze",415,b"{}")
    def test_origin_rejected(self): self.error("/api/analyze",403,b"{}",{"Content-Type":"application/json","Origin":"https://example.invalid"})
    def test_wrong_host(self): self.error("/health",403,headers={"Host":"untrusted.invalid"})
    def test_body_bound(self): self.error("/api/analyze",413,b"x"*65537,{"Content-Type":"application/json"})
