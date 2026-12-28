import unittest, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app import analyze,Handler
SAMPLE='FX-120,Delayed,18,5\nFX-121,In transit,3,0\nFX-122,At risk,9,2\nFX-123,Delivered,0,0\nFX-124,At risk,12,8'
SETTING='60'
class Tests(unittest.TestCase):
    def test_computation(self):
        result=analyze(SAMPLE,SETTING)
        self.assertTrue(result["rows"])
        self.assertIn('Critical',json.dumps(result))
    def test_exact_score_order(self):
        r=analyze("A,Delayed,18,5\nB,Delivered,100,50\nC,At risk,10,2","60")
        self.assertEqual(r['metrics'],[['Shipments',3],['Critical',1],['Highest score',81]])
        self.assertEqual([row[:4] for row in r['rows']],[['A','Delayed',81,'Critical'],['C','At risk',42,'Monitor'],['B','Delivered',0,'Low']])
    def test_invalid_shape(self):
        with self.assertRaises(ValueError):analyze("one_field",SETTING)
    def test_invalid_setting(self):
        with self.assertRaises(ValueError):analyze(SAMPLE,'0')
    def test_rows_limit(self):
        with self.assertRaises(ValueError):analyze("\n".join([SAMPLE.splitlines()[0]]*101),SETTING)
    def test_http(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler); thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(base+"/") as response:self.assertEqual(response.status,200);self.assertIn("frame-ancestors",response.headers["Content-Security-Policy"])
            payload=json.dumps({"data":SAMPLE,"setting":SETTING}).encode()
            req=urllib.request.Request(base+"/api/analyze",data=payload,headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req) as response:self.assertEqual(json.load(response),analyze(SAMPLE,SETTING))
            hostile=urllib.request.Request(base+"/api/analyze",data=payload,headers={"Content-Type":"application/json","Origin":"https://example.invalid"})
            with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(hostile)
            self.assertEqual(err.exception.code,403)
            badhost=urllib.request.Request(base+"/health",headers={"Host":"evil.invalid"})
            with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(badhost)
            self.assertEqual(err.exception.code,403)
        finally:server.shutdown();server.server_close();thread.join()
if __name__=="__main__":unittest.main()
