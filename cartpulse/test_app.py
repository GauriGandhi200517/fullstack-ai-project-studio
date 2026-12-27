import unittest, threading, urllib.request, urllib.error, json
from app import analyze, DEMO, Handler, ThreadingHTTPServer
class Test(unittest.TestCase):
    def test_demo(self):
        rows=analyze(DEMO); self.assertEqual(len(rows),3); self.assertGreater(rows[1]['reorder'],0); self.assertEqual(rows[2]['risk'],'Healthy')
    def test_constant(self):
        raw='date,sku,units,stock\n2026-01-01,X,3,4\n2026-01-02,X,3,4\n2026-01-03,X,3,4'
        r=analyze(raw,2,2)[0]; self.assertEqual((r['forecast'],r['mae'],r['reorder']),(3,0,4))
    def test_invalid(self):
        for bad in ['a,b,c','date,sku,units,stock\n2026-01-01,x,-2,5']:
            with self.assertRaises(ValueError): analyze(bad)
    def test_http(self):
        s=ThreadingHTTPServer(('127.0.0.1',0),Handler); t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        base='http://127.0.0.1:'+str(s.server_port)
        try:
            self.assertIn(b'CartPulse',urllib.request.urlopen(base).read())
            raw=json.load(urllib.request.urlopen(base+'/demo'))['csv']
            rq=urllib.request.Request(base+'/analyze',data=json.dumps({'csv':raw}).encode(),method='POST')
            self.assertEqual(len(json.load(urllib.request.urlopen(rq))['items']),3)
            with self.assertRaises(urllib.error.HTTPError): urllib.request.urlopen(urllib.request.Request(base+'/analyze',data=b'{}',method='POST'))
        finally: s.shutdown();s.server_close();t.join()
if __name__=='__main__': unittest.main()
