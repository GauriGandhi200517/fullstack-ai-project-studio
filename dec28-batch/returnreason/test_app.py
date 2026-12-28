import unittest, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app import analyze,Handler
SAMPLE='R-101,The size was too small\nR-102,Arrived cracked and damaged\nR-103,Wrong item delivered\nR-104,Changed my mind\nR-105,Does not work and battery broken\nR-106,Not as described'
SETTING='1'
class Tests(unittest.TestCase):
    def test_computation(self):
        result=analyze(SAMPLE,SETTING)
        self.assertTrue(result["rows"])
        self.assertIn('Damage',json.dumps(result))
    def test_exact_category_tie_and_evidence(self):
        r=analyze("A,too small\nB,damaged and wrong item\nC,unknown reason","1")
        self.assertEqual([row[2] for row in r['rows']],['Sizing','Review','Review'])
        self.assertIn('small',r['rows'][0][3])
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
