"""Thirty separate portfolio applications; stateless, same-origin ASGI demo."""
import argparse
import asyncio
import csv
import json
import os
import re
import time
from collections import deque
from pathlib import Path
from importlib import import_module

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT/'routes.json').read_text())
ROUTES = {}
for slug, meta in MANIFEST.items():
    module = import_module('apps.' + meta['module'])
    engine = import_module('apps.' + meta['module'] + '.engine')
    ROUTES[slug] = (module, engine.analyze)
ASSETS = {'index.html': 'text/html; charset=utf-8', 'style.css': 'text/css; charset=utf-8',
          'styles.css': 'text/css; charset=utf-8', 'app.js': 'text/javascript; charset=utf-8',
          'sample.json': 'application/json; charset=utf-8', 'spec.json': 'application/json; charset=utf-8', 'icon.svg': 'image/svg+xml'}
SEC = [(b'cache-control', b'no-store'), (b'x-content-type-options', b'nosniff'),
       (b'x-frame-options', b'DENY'), (b'referrer-policy', b'no-referrer'),
       (b'permissions-policy', b'camera=(), microphone=(), geolocation=()'),
       (b'content-security-policy', b"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
MAX_BODY = 128 * 1024
MAX_RESPONSE = 512 * 1024
def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out: raise ValueError('Duplicate JSON key.')
        out[key] = value
    return out
def bad_constant(_):
    raise ValueError('Non-finite JSON number.')
def validate(slug, payload):
    if not isinstance(payload, dict): raise ValueError('Expected JSON object.')
    kind = MANIFEST[slug]['kind']
    if kind == 'knowledge':
        if set(payload) != {'text'} or not isinstance(payload['text'], str): raise ValueError('Expected text string.')
        return (payload['text'],)
    if kind == 'business':
        if set(payload) != {'data','setting'} or not all(isinstance(payload[k], str) for k in payload): raise ValueError('Expected data and setting strings.')
        return payload['data'], payload['setting']
    if kind == 'direct-json':
        if set(payload)!=set(MANIFEST[slug]['keys']): raise ValueError('Expected exact demo fields.')
        return (payload,)
    if kind == 'everyday':
        if 'rows' not in payload or set(payload)-{'rows','as_of','budget','tables','capacity'}: raise ValueError('Expected planner fields.')
        if not isinstance(payload['rows'],list) or any(not isinstance(v,str) for k,v in payload.items() if k!='rows'): raise ValueError('Invalid planner fields.')
        return (payload,)
    expected = str if kind=='developer-text' else dict
    if set(payload) != {'input'} or not isinstance(payload['input'],expected): raise ValueError('Expected input field.')
    return (payload['input'],)
class App:
    def __init__(self, *, public=False, host=None, port=8088):
        if public:
            if not host or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com', host): raise RuntimeError('Valid Render service hostname required.')
            self.origins = {host: 'https://' + host}
        else:
            self.origins = {f'{h}:{port}': f'http://{h}:{port}' for h in ('localhost','127.0.0.1')}
        self.rate = deque()
        self.busy = 0
        self.public = public
    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http': return
        method, path = scope['method'], scope['path']
        async def respond(code, body, ctype='application/json; charset=utf-8', extra=()):
            if isinstance(body, dict): body = json.dumps(body, ensure_ascii=True, allow_nan=False).encode()
            elif isinstance(body, str): body = body.encode()
            if len(body) > MAX_RESPONSE:
                code, body, ctype = 413, b'{"error":"Result limit exceeded."}', 'application/json; charset=utf-8'
            headers = SEC + [(b'content-type',ctype.encode()),(b'content-length',str(len(body)).encode())] + list(extra)
            if self.public: headers += [(b'strict-transport-security', b'max-age=31536000')]
            await send({'type':'http.response.start','status':code,'headers':headers})
            await send({'type':'http.response.body','body':b'' if method=='HEAD' else body})
        async def error(code, message): await respond(code, {'error':message})
        headers = {}
        for k,v in scope['headers']:
            key = k.lower().decode('ascii')
            if key in ('host','origin','content-type','content-length','transfer-encoding') and key in headers:
                return await error(400,'Duplicate request header.')
            headers[key] = v.decode('latin1')
        if '%' in scope.get('raw_path',b'').decode('latin1'): return await error(404,'Not found.')
        host = headers.get('host')
        if host not in self.origins: return await error(400,'Invalid host.')
        origin = headers.get('origin')
        if origin is not None and origin != self.origins[host]: return await error(403,'Invalid origin.')
        if method not in ('GET','HEAD','POST'): return await error(405,'Unsupported method.')
        if method in ('GET','HEAD'):
            if path == '/health': return await respond(200, {'status':'ok'})
            if path == '/': return await respond(200, (ROOT/'index.html').read_bytes(), ASSETS['index.html'])
            if path == '/gallery.css': return await respond(200, (ROOT/'gallery.css').read_bytes(), ASSETS['style.css'])
            if path.startswith('/') and path[1:] in ROUTES:
                return await respond(307, b'', extra=[(b'location',(path+'/').encode())])
            parts = path.split('/')
            if len(parts)!=3 or parts[1] not in ROUTES: return await error(404,'Not found.')
            asset = parts[2] or 'index.html'
            if asset not in ASSETS: return await error(404,'Not found.')
            module,_ = ROUTES[parts[1]]
            file = Path(module.__file__).parent/asset
            if not file.is_file(): return await error(404,'Not found.')
            return await respond(200, file.read_bytes(), ASSETS[asset])
        parts=path.split('/')
        if len(parts)!=4 or parts[1] not in ROUTES or parts[2:]!=['api','analyze']: return await error(404,'Not found.')
        if origin != self.origins[host]: return await error(403,'Same-origin request required.')
        if 'transfer-encoding' in headers: return await error(400,'Unsupported transfer encoding.')
        if headers.get('content-type','').split(';')[0].strip().lower()!='application/json': return await error(415,'JSON required.')
        length=headers.get('content-length','')
        if not re.fullmatch(r'[0-9]{1,7}',length): return await error(411,'Content length required.')
        size=int(length)
        if not 0<size<=MANIFEST[parts[1]]['limit']: return await error(413,'Input limit exceeded.')
        now=time.monotonic()
        while self.rate and self.rate[0]+60<=now: self.rate.popleft()
        if len(self.rate)>=60 or self.busy>=2: return await error(429,'Demo busy; retry in a minute.')
        self.rate.append(now)
        self.busy+=1
        try:
            body=bytearray()
            try:
                async with asyncio.timeout(5):
                    while True:
                        msg=await receive()
                        if msg['type']!='http.request': return
                        body.extend(msg.get('body',b''))
                        if len(body)>size: return await error(413,'Input limit exceeded.')
                        if not msg.get('more_body'): break
            except TimeoutError: return await error(408,'Request timeout.')
            if len(body)!=size: return await error(400,'Invalid body length.')
            try:
                payload=json.loads(body.decode('utf-8'),object_pairs_hook=strict_object,parse_constant=bad_constant)
                args=validate(parts[1],payload)
                result=await asyncio.to_thread(ROUTES[parts[1]][1],*args)
                encoded=json.dumps(result,ensure_ascii=True,allow_nan=False).encode()
            except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError, csv.Error, KeyError):
                return await error(400,'Invalid input. Check format and demo limits.')
            except Exception:
                return await error(500,'Analysis failed.')
            return await respond(200, encoded)
        finally: self.busy-=1

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--render',action='store_true')
    p.add_argument('--port',type=int,default=8088)
    opts=p.parse_args()
    import uvicorn
    if opts.render:
        app=App(public=True,host=os.environ.get('RENDER_EXTERNAL_HOSTNAME'))
        bind='0.0.0.0'; port=int(os.environ['PORT'])
    else:
        if os.environ.get('RENDER_EXTERNAL_HOSTNAME'): raise SystemExit('Render requires explicit --render.')
        app=App(port=opts.port); bind='127.0.0.1'; port=opts.port
    uvicorn.run(app,host=bind,port=port,workers=1,access_log=False,proxy_headers=False,limit_concurrency=16,timeout_keep_alive=3,server_header=False,lifespan='off',http='h11')
if __name__=='__main__': main()
