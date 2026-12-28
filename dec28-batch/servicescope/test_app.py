import unittest, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app import analyze,Handler
SAMPLE='Technical support,28,24,4\nOnboarding,10,50,2\nBilling,22,15,2\nCustomer success,15,30,2'
SETTING='6'
class Tests(unittest.TestCase):
    def test_computation(self):
        result=analyze(SAMPLE,SETTING)
        self.assertTrue(result["rows"])
        self.assertIn('Extra agents',json.dumps(result))
    def test_exact_capacity(self):
        r=analyze("Queue,18,30,1\nIdle,0,20,0","6")
        self.assertEqual(r['metrics'],[['Work hours',9.0],['Staffed hours',6.0],['Queues short',1]])
        self.assertEqual(r['rows'][0],['Queue',9.0,6.0,150.0,3.0,1])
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
