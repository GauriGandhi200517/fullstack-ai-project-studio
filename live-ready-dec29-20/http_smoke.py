"""Exercise the actual gallery and routes on the same ASGI entrypoint used for deployment."""
import subprocess,sys,socket,time,json,copy,re
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from serve import ROUTES, MANIFEST
ROOT=Path(__file__).parent
fixtures=json.loads((ROOT/'fixtures.json').read_text())
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
proc=subprocess.Popen([sys.executable,'-B','serve.py','--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
checks=0
def get(path,expected=200,headers=None,body=None,method=None):
    global checks
    req=Request(url+path,data=body,headers=headers or {},method=method)
    try:
        with urlopen(req,timeout=10) as r:status=r.status;data=r.read();h=r.headers
    except HTTPError as e:status=e.code;data=e.read();h=e.headers
    assert status==expected,(path,status,expected,data[:200])
    assert h.get('X-Content-Type-Options')=='nosniff',(path,h)
    assert h.get('Cache-Control')=='no-store'
    checks+=1
    return data,h
def post(path,payload,expected=200,headers=None):
    return get(path,expected,headers or {'Origin':url,'Content-Type':'application/json'},json.dumps(payload).encode(),'POST')
changes={'classbalance-studio':('test_pct','45'),'metricmosaic':('threshold','0.8'),'driftquartz':('bins','3'),'foldledger':('horizon','2'),'margintally':('returnLift',10),'routewindow':('speed',15),'renewalcanvas':('horizon',30),'purchasegrid':('maxPrice',1000),'regexharbor':('text','ERR-111'),'cacheclock':('capacity',1),'licenseledger':('packages',[{'name':'sample','version':'1.0','license':'MIT'}]),'payloadlens':('raw','{"a":1}'),'recallgarden':('today','2026-12-30'),'surveypulse':('responses',[{'respondent':'R-01','item':'Clarity','rating':'1'}]),'experimentforge':('ratio',75),'dependency-ribbon':('rows',[{'id':'A','name':'Standalone','duration':2,'deps':[]}]),'sprint-scope':('capacity',10),'logwindow':('min_count',100),'releaserollout':('candidate_errors',100),'storagebudget':('retention_days',7)}
def ui_payload(slug,payload):
    if MANIFEST[slug]['group']!='business': return payload
    return {k:[{x:(str(y) if not isinstance(y,bool) else y) for x,y in r.items()} for r in v] if k=='items' else (v if isinstance(v,bool) else str(v)) for k,v in payload.items()}
try:
    for _ in range(100):
        try:
            with urlopen(url+'/health',timeout=1) as r:
                if r.status==200:break
        except OSError: time.sleep(.05)
    else:raise RuntimeError('Service failed startup')
    gallery,_=get('/')
    assert all(('/'+slug+'/').encode() in gallery for slug in ROUTES)
    for slug,(module,engine) in ROUTES.items():
        meta=MANIFEST[slug];route='/'+slug+'/'; path=route+'api/'+meta['api']
        page,headers=get(route);assert b'Public portfolio demo' in page and headers.get_content_type()=='text/html'
        assert b'frame-ancestors' not in page;assert "frame-ancestors 'none'" in headers['Content-Security-Policy']
        for asset in re.findall(rb'(?:href|src)="([^"]+)"',page):
            if asset==b'/':continue
            assert not asset.startswith(b'/'),(slug,asset)
            get(route+asset.decode())
        script,headers=get(route+'app.js');assert headers.get_content_type()=='text/javascript'
        assert ('fetch(\'api/'+meta['api']+'\'').encode() in script or ('fetch("api/'+meta['api']+'"').encode() in script,(slug,script[:100])
        if meta['group']=='research':get(route+'config.json')
        fixture=fixtures[slug]; payload=ui_payload(slug,fixture['input'])
        result=json.loads(post(path,payload)[0])
        assert result==engine(payload),slug
        if 'expected' in fixture:assert result==fixture['expected'],slug
        elif slug=='dependency-ribbon':assert (result['duration'],result['critical'],result['flexible'])==(18,4,2),result
        elif slug=='sprint-scope':assert (result['usable'],result['committed'],result['reserved'],len(result['next']))==(20,18,4,2),result
        modified=copy.deepcopy(fixture['input']);key,value=changes[slug];modified[key]=value;modified=ui_payload(slug,modified)
        changed=json.loads(post(path,modified)[0]);assert changed==engine(modified),slug
        assert changed!=result,slug
        post(path,{},400)
        get(route+'engine.py',404);get(route+'%2e%2e/serve.py',404)
        print(slug, 'PASS: original page + assets, original reference sample result, edited-input computed change, invalid input 400, source/traversal blocked')
    # Security on actual HTTP request paths: strict Origin/Host, body/content type/JSON, routing.
    target='/regexharbor/api/analyze'
    get(target,403,{'Content-Type':'application/json'},b'{}','POST')
    get(target,403,{'Content-Type':'application/json','Origin':'https://fake.example'},b'{}','POST')
    get('/',400,{'Host':'fake.example'})
    get(target,415,{'Content-Type':'text/plain','Origin':url},b'{}','POST')
    get(target,413,{'Content-Type':'application/json','Origin':url},b'x'*80001,'POST')
    get(target,400,{'Content-Type':'application/json','Origin':url},b'{"text":"x","text":"y","pattern":"x"}','POST')
    get(target,400,{'Content-Type':'application/json','Origin':url},b'{"text":"x","pattern":1e400}','POST')
    get('/not-a-project/',404);get('/fixtures.json',404);get('/regexharbor/api/calculate',404,{'Origin':url,'Content-Type':'application/json'},b'{}','POST')
    print(f'ALL 20 app HTTP workflows passed; {checks} actual checked HTTP responses, including security rejection tests.')
finally:
    proc.terminate();proc.wait(timeout=5)
