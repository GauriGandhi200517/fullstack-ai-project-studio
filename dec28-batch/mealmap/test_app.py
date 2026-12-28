import json, threading, unittest, http.client
from app import SPEC, analyze, Handler, ThreadingHTTPServer
def fixture():
    keys=[x[0] for x in SPEC["fields"]]
    data={"rows":[dict(zip(keys,row)) for row in SPEC["sample"]]}
    if SPEC.get("date"): data["as_of"]="2026-12-28"
    if SPEC.get("budget"): data["budget"]="250.00"
    if SPEC.get("capacity"):data.update(tables="3",capacity="4")
    return data
class TestPlanner(unittest.TestCase):
    def test_sample_analysis(self):
        r=analyze(fixture())
        self.assertEqual(r['metrics'][0]['value'],2); self.assertEqual(r['rows'][0]['status'],'Date passed'); self.assertEqual(r['secondary'][0]['name'],'Tomato spinach salad')
    def test_wrong_keys(self):
        data=fixture();data["rows"][0]["unknown"]="bad"
        with self.assertRaises(ValueError):analyze(data)
    def test_empty_rows(self):
        data=fixture();data["rows"]=[]
        with self.assertRaises(ValueError):analyze(data)
    def test_long_input(self):
        data=fixture();data["rows"][0][SPEC["fields"][0][0]]="x"*121
        with self.assertRaises(ValueError): analyze(data)
    def test_http(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
        try:
            conn.request("GET","/");res=conn.getresponse();self.assertEqual(res.status,200);self.assertIn(SPEC["slug"],res.read().decode())
            conn.request("GET","/health");res=conn.getresponse();self.assertEqual(res.status,200);self.assertEqual(json.loads(res.read())["status"],"ok")
            body=json.dumps(fixture())
            conn.request("POST","/api/analyze",body,{"Content-Type":"application/json"});res=conn.getresponse();self.assertEqual(res.status,200);self.assertEqual(json.loads(res.read()),analyze(fixture()))
            conn.request("POST","/api/analyze","{}",{"Content-Type":"application/json"});res=conn.getresponse();self.assertEqual(res.status,400);res.read()
            conn.request("POST","/api/analyze","{}",{"Content-Type":"application/json","Transfer-Encoding":"chunked"});res=conn.getresponse();self.assertEqual(res.status,400);res.read()
            conn.request("GET","/health",headers={"Host":"evil.example"});res=conn.getresponse();self.assertEqual(res.status,403);res.read()
            conn.request("POST","/api/analyze",body,{"Content-Type":"application/json","Origin":"https://evil.example"});res=conn.getresponse();self.assertEqual(res.status,403);res.read()
        finally:conn.close(); server.shutdown();server.server_close();thread.join(timeout=3)
if __name__=="__main__":unittest.main()
