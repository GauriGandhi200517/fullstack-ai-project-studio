import unittest, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app import analyze,Handler
SAMPLE='January,56000,47000\nFebruary,49000,65000\nMarch,72000,59000\nApril,67000,51000\nMay,42000,63000\nJune,71000,55000'
SETTING='15000'
class Tests(unittest.TestCase):
    def test_computation(self):
        result=analyze(SAMPLE,SETTING)
        self.assertTrue(result["rows"])
        self.assertIn('Closing cash',json.dumps(result))
    def test_exact_cash(self):
        r=analyze("P1,40,60\nP2,30,5","10")
        self.assertEqual(r['metrics'],[['Closing cash',15.0],['Lowest cash',-10.0],['Negative periods',1]])
        self.assertEqual([row[4] for row in r['rows']],[-10.0,15.0])
    def test_cents_exact(self):
        r=analyze("P1,0.10,0.20\nP2,0.30,0.10","0.30")
        self.assertEqual(r['metrics'][0],['Closing cash',0.4])
        with self.assertRaises(ValueError):analyze("P1,0.001,0","0")
    def test_invalid_shape(self):
        with self.assertRaises(ValueError):analyze("one_field",SETTING)
    def test_invalid_setting(self):
        with self.assertRaises(ValueError):analyze(SAMPLE,'nan')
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
