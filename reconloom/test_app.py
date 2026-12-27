import unittest, threading, urllib.request, urllib.error, json
from app import *
class Test(unittest.TestCase):
    def test_demo(self):
        r=match(INV,PAY); self.assertEqual(len(r['suggestions']),3); self.assertEqual(sum(x['state']=='Ambiguous' for x in r['suggestions']),2);self.assertEqual(r['unmatched_invoices'],['I-103']);self.assertEqual(r['unmatched_payments'],['P-202'])
    def test_export(self):
        self.assertIn('I-100,P-200,120.00',export(INV,PAY,[['I-100','P-200']]))
        with self.assertRaises(ValueError): export(INV,PAY,[['I-101','P-201'],['I-102','P-201']])
        with self.assertRaises(ValueError): export(INV,PAY,[['I-100','P-202']])
    def test_bad(self):
        for raw in ['id,date,amount,reference\na,2026-01-01,NaN,x','id,date,amount,reference\na,2026-01-01,1.001,x','id,date,amount,reference\na,2026-01-01,1,x\na,2026-01-01,2,y']:
            with self.assertRaises(ValueError):parse(raw)
    def test_http(self):
        s=ThreadingHTTPServer(('127.0.0.1',0),Handler); t=threading.Thread(target=s.serve_forever,daemon=True); t.start();base='http://127.0.0.1:'+str(s.server_port)
        try:
            self.assertIn(b'ReconLoom',urllib.request.urlopen(base).read()); d=json.load(urllib.request.urlopen(base+'/demo'))
            def post(path,data):return urllib.request.urlopen(urllib.request.Request(base+path,data=json.dumps(data).encode(),method='POST'))
            self.assertEqual(len(json.load(post('/match',d))['suggestions']),3)
            self.assertIn(b'Manually approved',post('/export',{**d,'approved':[['I-100','P-200']]}).read())
            with self.assertRaises(urllib.error.HTTPError):post('/export',{**d,'approved':[['I-101','P-201'],['I-102','P-201']]})
        finally:s.shutdown();s.server_close();t.join()
if __name__=='__main__': unittest.main()
