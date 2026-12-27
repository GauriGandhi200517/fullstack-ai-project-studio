import unittest,json,threading,urllib.request
from engine import replay
from server import create_server
class TestReplay(unittest.TestCase):
    def test_trace_mapping_and_dedup(self):
        d={"payload":{"x":{"y":"test"}},"mapping":{"z":"x.y"},"required":["z"],"key":"k","failures":1}
        seen=set(); r=replay(d,seen)
        self.assertEqual(r["mapped"],{"z":"test"}); self.assertEqual([x["code"] for x in r["trace"]],[503,200])
        self.assertEqual(replay(d,seen)["status"],"duplicate")
    def test_invalid_and_exhausted(self):
        d={"payload":{},"required":["x"],"key":"k"}
        self.assertEqual(replay(d,set())["status"],"invalid")
        d.update(required=[],failures=4)
        self.assertEqual(replay(d,set())["status"],"exhausted")
    def test_http(self):
        s=create_server(0); t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        base=f"http://127.0.0.1:{s.server_port}"
        try:
            self.assertIn(b"HookReplay",urllib.request.urlopen(base).read())
            req=urllib.request.Request(base+"/api/run",data=json.dumps({"payload":{"a":1},"key":"http-test"}).encode(),headers={"Content-Type":"application/json"})
            self.assertEqual(json.load(urllib.request.urlopen(req))["status"],"delivered")
            self.assertTrue(json.load(urllib.request.urlopen(base+"/api/history")))
        finally:s.shutdown();s.server_close()
