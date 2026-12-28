import unittest, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from app import analyze,Handler
SAMPLE='M-201,A12,Water leak,High,2\nM-202,B03,Lighting,Low,6\nM-203,C09,Heating,High,4\nM-204,A05,Painting,Low,12\nM-205,B11,Lock,Medium,1'
SETTING='5'
class Tests(unittest.TestCase):
    def test_computation(self):
        result=analyze(SAMPLE,SETTING)
        self.assertTrue(result["rows"])
        self.assertIn('Escalate',json.dumps(result))
    def test_exact_sort_review(self):
        r=analyze("A,U1,Lock,High,1\nB,U2,Paint,Low,8\nC,U3,Light,Low,1","5")
        self.assertEqual(r['metrics'],[['Requests',3],['Needs review',2],['Oldest days',8]])
        self.assertEqual([row[0] for row in r['rows']],['A','B','C'])
        self.assertEqual(r['rows'][0][5],31)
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
