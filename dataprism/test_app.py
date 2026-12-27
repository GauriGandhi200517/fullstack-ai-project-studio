import json,threading,unittest,urllib.request,urllib.error
from app import parse,profile,clean,serve,DEMO
class TestApp(unittest.TestCase):
    def test_profile(self):
        h,r=parse(DEMO);p=profile(h,r)
        self.assertEqual((p['rows'],p['fields'],p['missing'],p['duplicate_rows']), (12,4,2,1))
        self.assertIn(9,p['anomaly_rows']);self.assertGreaterEqual(p['anomaly_count'],2)
    def test_clean(self):
        result=clean(DEMO,{'duplicates':True,'impute':True,'outliers':True})
        self.assertEqual(result['removed'],2);self.assertEqual(result['imputed'],1)
        self.assertEqual(result['profile']['rows'],10);self.assertEqual(result['profile']['missing'],1)
    def test_quoted_and_invalid(self):
        self.assertEqual(parse('a,b\n"x,y",2')[1],[['x,y','2']])
        for s in ('a,a\n1,2','a,b\n1','a\n"bad'):
            with self.assertRaises(ValueError):parse(s)
    def test_zero_mad_and_finite(self):
        p=profile(*parse('value\n1\n1\n1\n2\n99'));self.assertEqual(p['anomalies'][0]['value'],'99')
        self.assertEqual(profile(*parse('value\nNaN\n2'))['columns'][0]['kind'],'text')
    def test_safe_export(self):
        result=clean('field,value\n=1+1,-5\n@foo,2',{})
        self.assertIn("'=1+1,-5",result['csv'])
        self.assertIn("'@foo,2",result['csv'])
    def test_http(self):
        server=serve(0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f'http://127.0.0.1:{server.server_port}'
        try:
            self.assertIn(b'DataPrism',urllib.request.urlopen(url).read())
            def post(path,body):return urllib.request.urlopen(urllib.request.Request(url+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}))
            self.assertEqual(json.load(post('/api/profile',{'csv':DEMO}))['rows'],12)
            self.assertEqual(json.load(post('/api/clean',{'csv':DEMO,'options':{'duplicates':True}}))['removed'],1)
            with self.assertRaises(urllib.error.HTTPError):post('/api/profile',{'csv':'bad'})
        finally:server.shutdown();server.server_close();thread.join()
