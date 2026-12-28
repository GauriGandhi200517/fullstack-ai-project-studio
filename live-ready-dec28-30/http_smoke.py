"""Actual HTTP loopback server, compare all thirty responses to original engine reference fixtures."""
import subprocess, sys, socket, time, json
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from pathlib import Path
from serve import ROUTES, MANIFEST
fixtures=json.loads(Path('fixtures.json').read_text())
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
p=subprocess.Popen([sys.executable,'-B','serve.py','--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            with urlopen(url+'/health',timeout=1) as r:
                if r.status==200: break
        except OSError: time.sleep(.05)
    else: raise RuntimeError('Local server did not start.')
    for slug,(module,engine) in ROUTES.items():
        route=url+'/'+slug+'/'
        with urlopen(route) as r: assert r.status==200 and r.headers.get_content_type()=='text/html'
        with urlopen(route+'app.js') as r: assert b'./api/analyze' in r.read() and r.headers.get_content_type()=='text/javascript'
        for asset in ('spec.json','sample.json','style.css','styles.css','icon.svg'):
            if (Path(module.__file__).parent/asset).exists():
                with urlopen(route+asset) as r: assert r.status==200
        request=Request(route+'api/analyze',data=json.dumps(fixtures[slug]['payload']).encode(),headers={'Content-Type':'application/json','Origin':url})
        with urlopen(request) as r:
            assert r.status==200 and r.headers.get_content_type()=='application/json'
            assert json.loads(r.read())==fixtures[slug]['expected'],slug
        for path in ('engine.py','%2e%2e/serve.py'):
            try: urlopen(route+path)
            except HTTPError as e: assert e.code==404
            else: raise AssertionError('Source was exposed')
        print(slug,'HTTP 200, result identical to original engine reference; source blocked')
    print('All thirty HTTP workflows passed.')
finally:
    p.terminate(); p.wait(timeout=5)
