import unittest,json,threading,urllib.request
from engine import compare
from server import create_server
class TestCompare(unittest.TestCase):
    def test_rules(self):
        a={"type":"object","properties":{"x":{"enum":[1,2]}}}
        b={"type":"object","required":["z"],"properties":{"x":{"enum":[2]},"z":{"type":"string"},"y":{}}}
        r=compare(a,b)
        self.assertEqual(r["counts"]["breaking"],2); self.assertEqual(r["counts"]["compatible"],1)
    def test_openapi(self):
        a={"openapi":"3.0.0","paths":{"/test":{"get":{}}}}
        b={"openapi":"3.0.0","paths":{"/test":{}}}
        self.assertEqual(compare(a,b)["counts"]["breaking"],1)
    def test_http(self):
        s=create_server(0); t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        base=f"http://127.0.0.1:{s.server_port}"
        try:
            self.assertIn(b"SchemaPulse",urllib.request.urlopen(base).read())
            req=urllib.request.Request(base+"/api/run",data=json.dumps({"old":{"type":"string"},"new":{"type":"number"}}).encode(),headers={"Content-Type":"application/json"})
            self.assertEqual(json.load(urllib.request.urlopen(req))["counts"]["breaking"],1)
        finally:s.shutdown();s.server_close()
