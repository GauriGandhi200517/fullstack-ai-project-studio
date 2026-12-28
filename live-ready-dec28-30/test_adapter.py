import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from serve import App, ROUTES, MANIFEST, MAX_BODY, MAX_RESPONSE
HOST='example-demo.onrender.com'
ORIGIN='https://'+HOST
FIXTURES=json.loads(Path('fixtures.json').read_text())
class AdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self): self.app=App(public=True,host=HOST)
    async def request(self,path,method='GET',obj=None,body=None,origin=ORIGIN,host=HOST,extras=(),raw_path=None,gate=None,entered=None):
        if body is None: body=json.dumps(obj).encode() if obj is not None else b''
        headers=[(b'host',host.encode())]
        if origin is not None: headers.append((b'origin',origin.encode()))
        if method=='POST': headers.extend([(b'content-type',b'application/json'),(b'content-length',str(len(body)).encode())])
        messages=[]
        async def send(msg): messages.append(msg)
        async def receive():
            if entered: entered.set()
            if gate: await gate.wait()
            return {'type':'http.request','body':body,'more_body':False}
        await self.app({'type':'http','method':method,'path':path,'raw_path':raw_path or path.encode(),'headers':headers+list(extras)},receive,send)
        return messages[0]['status'],dict(messages[0]['headers']),messages[1]['body']
    async def test_gallery_and_health(self):
        status,h,body=await self.request('/')
        self.assertEqual(status,200); self.assertEqual(body.count(b'<li>'),30)
        self.assertEqual((await self.request('/health'))[0],200)
        self.assertEqual((await self.request('/health','HEAD'))[2],b'')
        self.assertEqual((await self.request('/gallery.css'))[1][b'content-type'],b'text/css; charset=utf-8')
    async def test_all_assets_and_path_isolation(self):
        for slug,(module,_) in ROUTES.items():
            status,h,body=await self.request('/'+slug+'/')
            self.assertEqual(status,200); self.assertIn(b'frame-ancestors',h[b'content-security-policy']); self.assertIn(b'Demo only',body); self.assertEqual(h[b'content-type'],b'text/html; charset=utf-8')
            for asset in Path(module.__file__).parent.iterdir():
                if asset.suffix in ('.css','.js','.json','.svg'):
                    self.assertEqual((await self.request('/'+slug+'/'+asset.name))[0],200)
            for path in ('engine.py','__init__.py','../serve.py','../routes.json','../fixtures.json','%2e%2e/serve.py','other-app/app.js','api/analyze'):
                self.assertEqual((await self.request('/'+slug+'/'+path))[0],404)
            self.assertEqual((await self.request('/'+slug))[0],307)
            self.assertEqual((await self.request('//'+slug))[0],404)
        self.assertEqual((await self.request('/fixtures.json'))[0],404)
        self.assertEqual((await self.request('/routes.json'))[0],404)
        self.assertEqual((await self.request('/apps/freight_lens/engine.py'))[0],404)
    async def test_thirty_real_original_engine_results(self):
        self.assertEqual(len(FIXTURES),30)
        for slug,fixture in FIXTURES.items():
            status,h,body=await self.request('/'+slug+'/api/analyze','POST',fixture['payload'])
            self.assertEqual(status,200,(slug,body)); self.assertEqual(json.loads(body),fixture['expected'])
            self.assertEqual(h[b'content-type'],b'application/json; charset=utf-8')
    async def test_security_and_per_app_input_limits(self):
        for slug,meta in MANIFEST.items():
            route='/'+slug+'/api/analyze'
            self.assertEqual((await self.request(route,'POST',{},origin='https://evil.example'))[0],403)
            self.assertEqual((await self.request(route,'POST',{},origin=None))[0],403)
            self.assertEqual((await self.request(route,'POST',{},host='evil.example'))[0],400)
            self.assertEqual((await self.request(route,'POST',body=b'x'*(meta['limit']+1)))[0],413)
        route='/freight-lens/api/analyze'
        self.assertEqual((await self.request(route,'OPTIONS'))[0],405)
        self.assertEqual((await self.request(route,'POST',body=b'{"data":"x","data":"y"}'))[0],400)
        self.assertEqual((await self.request(route,'POST',body=b'{"data":NaN}'))[0],400)
        self.assertEqual((await self.request(route,'POST',{},extras=[(b'host',b'evil.example')]))[0],400)
        self.assertEqual((await self.request(route,'POST',{},extras=[(b'transfer-encoding',b'chunked')]))[0],400)
    async def test_concurrency_and_recovery(self):
        route='/freight-lens/api/analyze'
        gate=asyncio.Event(); enter=[asyncio.Event(),asyncio.Event()]
        tasks=[asyncio.create_task(self.request(route,'POST',FIXTURES['freight-lens']['payload'],gate=gate,entered=e)) for e in enter]
        try:
            await asyncio.wait_for(asyncio.gather(*(e.wait() for e in enter)),2)
            self.assertEqual((await self.request('/test-matrix/api/analyze','POST',{}))[0],429)
        finally:
            gate.set()
            self.assertEqual([r[0] for r in await asyncio.gather(*tasks)],[200,200])
        self.assertEqual(self.app.busy,0)
        self.assertEqual((await self.request(route,'POST',FIXTURES['freight-lens']['payload']))[0],200)
    async def test_response_size_limit(self):
        slug='freight-lens'
        with patch.dict(ROUTES,{slug:(ROUTES[slug][0],lambda *a: {'huge':'x'*MAX_RESPONSE})}):
            self.assertEqual((await self.request('/'+slug+'/api/analyze','POST',FIXTURES[slug]['payload']))[0],413)
    async def test_rate_limit_shared_and_reset_independent(self):
        for _ in range(60):
            self.assertEqual((await self.request('/freight-lens/api/analyze','POST',{}))[0],400)
        self.assertEqual((await self.request('/test-matrix/api/analyze','POST',{}))[0],429)
        self.assertEqual((await self.request('/health'))[0],200)
    def test_host_config_fails_closed(self):
        for invalid in ('',None,'evil.example','example.onrender.com.evil.example'):
            with self.assertRaises(RuntimeError): App(public=True,host=invalid)
        self.assertEqual(App(port=8088).origins['localhost:8088'],'http://localhost:8088')
if __name__=='__main__': unittest.main()
