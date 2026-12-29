"""LaunchForge Studio. Local-only explicit approval gate; no auto-publishing."""
import argparse,json,os,re,secrets,time,threading,socket
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import core
from templates.engine import evaluate,validate_blueprint
from ai_provider import request_blueprint,AIError
HERE=Path(__file__).resolve().parent
CSRF=secrets.token_urlsafe(32)
PLANS={};PLAN_LOCK=threading.Lock()
MAX_BODY=350000
MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.svg':'image/svg+xml; charset=utf-8','.zip':'application/zip'}
STATIC={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/style.css':'style.css'}
OWNER='GauriGandhi200517';REPO='fullstack-ai-project-studio'
try:import github_publish as gh
except ImportError:gh=None
def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError('Duplicate JSON key')
        d[k]=v
    return d
def reject(_):raise ValueError('Non-finite JSON number')
def clean_request_id(s):
    if not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9_-]{20,80}',s):raise ValueError('Invalid plan ID')
    return s
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup();self.connection.settimeout(12)
    def log_message(self,*_):pass
    def origin(self):return 'http://127.0.0.1:'+str(self.server.server_address[1])
    def validhost(self):return self.headers.get_all('Host')==[self.origin()[7:]]
    def sameorigin(self):return self.headers.get('Origin') in (None,self.origin())
    def data(self,data,status=200,mime='application/json; charset=utf-8',filename=None):
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data: blob:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'");self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        if filename:self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        self.end_headers();self.wfile.write(data)
    def js(self,out,status=200):return self.data(json.dumps(out,ensure_ascii=False,allow_nan=False).encode(),status)
    def do_GET(self):
        if not self.validhost() or not self.sameorigin():return self.js({'error':'Exact loopback Host/Origin required'},403)
        if self.path=='/health':return self.js({'status':'ok'})
        if self.path=='/api/session':return self.js({'csrf':CSRF,'ai_key_configured':bool(os.environ.get('OPENROUTER_API_KEY')),'github_key_configured':bool(os.environ.get('GITHUB_TOKEN')),'github_adapter_available':gh is not None,'repo':OWNER+'/'+REPO,'known_names':len(core.KNOWN)})
        if self.path=='/api/projects':return self.js({'projects':core.projects()})
        f=STATIC.get(self.path)
        if f:return self.data((HERE/'static'/f).read_bytes(),mime=MIME[Path(f).suffix])
        m=re.fullmatch(r'/api/project/([a-z0-9-]{1,49})/(zip|kit)',self.path)
        if m:
            try:
                b=core.get_project(m[1])
                if m[2]=='zip':return self.data(core.make_zip(b),mime=MIME['.zip'],filename=m[1]+'.zip')
                return self.js(core.export_kit(b))
            except ValueError:return self.js({'error':'Project not found'},404)
        m=re.fullmatch(r'/preview/([a-z0-9-]{1,49})/(|index.html|app.js|style.css|blueprint.json|computed-cover.svg|api/session)',self.path)
        if m:
            try:
                b=core.get_project(m[1]);f=m[2] or 'index.html'
                if f=='api/session':return self.js({'csrf':CSRF})
                return self.data(core.build_files(b)[f].encode(),mime=MIME[Path(f).suffix])
            except (ValueError,KeyError):return self.js({'error':'Project not found'},404)
        return self.js({'error':'Not found'},404)
    def read(self):
        if self.headers.get('Transfer-Encoding') or self.headers.get('Content-Type','').split(';')[0].strip()!='application/json':raise ValueError('JSON body required')
        lengths=self.headers.get_all('Content-Length')
        if not lengths or len(lengths)!=1 or not lengths[0].isdigit():raise ValueError('Invalid content length')
        n=int(lengths[0])
        if not 0<n<=MAX_BODY:raise ValueError('Body outside allowed size')
        p=json.loads(self.rfile.read(n).decode(),object_pairs_hook=pairs,parse_constant=reject)
        if not isinstance(p,dict):raise ValueError('Expected JSON object')
        return p
    def do_POST(self):
        if not self.validhost() or not self.sameorigin() or not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),CSRF):return self.js({'error':'Request rejected'},403)
        try:p=self.read()
        except (ValueError,TypeError,RecursionError,UnicodeError,socket.timeout):return self.js({'error':'Invalid or oversized JSON payload'},400)
        try:
            if self.path in ('/api/plan','/api/ai-plan'):
                allowed={'name','idea','mode','palette'}|({'consent'} if self.path=='/api/ai-plan' else set())
                if set(p)!=allowed:raise ValueError('Unexpected planning parameters')
                core.check_name(p['name']);core.require_public_safe([p['name'],p['idea']])
                if core.exists_name(p['name']):raise ValueError('Name duplicates existing project inventory')
                b=request_blueprint(**p) if self.path=='/api/ai-plan' else core.plan_idea(**p)
                return self.js({'blueprint':b,'method':'OpenRouter free-router blueprint' if self.path=='/api/ai-plan' else 'Offline workflow suggestion'})
            if self.path=='/api/advanced-brief':
                if set(p)!={'name','idea'}:raise ValueError('Expected idea and name')
                return self.js({'brief':core.advanced_brief(**p)})
            if self.path=='/api/generate':
                if set(p)!={'blueprint'}:raise ValueError('Expected blueprint')
                b=core.generate(p['blueprint']);s=core.slug(b['name'])
                return self.js({'slug':s,'blueprint':b,'preview':'/preview/'+s+'/','zip':'/api/project/'+s+'/zip','kit':core.export_kit(b),'sample_result':evaluate(b,b['sample_rows'])})
            m=re.fullmatch(r'/preview/([a-z0-9-]{1,49})/api/evaluate',self.path)
            if m:
                if set(p)!={'rows'}:raise ValueError('Expected rows')
                return self.js(evaluate(core.get_project(m[1]),p['rows']))
            if self.path=='/api/github/plan':
                if set(p)!={'slug','branch'}:raise ValueError('Expected project and branch')
                if gh is None:raise ValueError('GitHub adapter not included')
                t=os.environ.get('GITHUB_TOKEN','')
                if not t:raise ValueError('Set GITHUB_TOKEN privately in the launch terminal first')
                b=core.get_project(p['slug']);files=core.public_files(b)
                plan=gh.plan_upload(OWNER,REPO,p['branch'],p['slug'],files,t)
                pid=secrets.token_urlsafe(24)
                with PLAN_LOCK:
                    for k in list(PLANS):
                        if PLANS[k]['expires']<time.monotonic():del PLANS[k]
                    if len(PLANS)>=12:raise ValueError('Too many pending upload plans; wait for expiration')
                    PLANS[pid]={'plan':plan,'slug':p['slug'],'branch':p['branch'],'expires':time.monotonic()+300}
                return self.js({'id':pid,'plan':plan,'approval_phrase':'PUBLISH '+p['slug'],'expires_seconds':300})
            if self.path=='/api/github/commit':
                if set(p)!={'id','approval'}:raise ValueError('Expected plan and approval phrase')
                pid=clean_request_id(p['id'])
                with PLAN_LOCK:
                    item=PLANS.get(pid)
                    if not item or item['expires']<time.monotonic():raise ValueError('Preflight expired or missing; create new plan')
                    if p['approval']!='PUBLISH '+item['slug']:raise ValueError('Type the exact approval phrase after reviewing plan')
                    del PLANS[pid]
                t=os.environ.get('GITHUB_TOKEN','')
                if gh is None or not t:raise ValueError('GitHub adapter/key unavailable')
                b=core.get_project(item['slug'])
                result=gh.commit_upload(OWNER,REPO,item['branch'],item['slug'],core.public_files(b),t,item['plan'])
                return self.js({'result':result})
            return self.js({'error':'Not found'},404)
        except AIError as e:return self.js({'error':str(e)},400)
        except ValueError as e:
            # Our own validated messages contain no secrets or raw input. Provider wrappers sanitize.
            if gh is not None and isinstance(e,getattr(gh,'PublishError',())):return self.js({'error':str(e)},400)
            return self.js({'error':str(e)[:250] if not isinstance(e,UnicodeError) else 'Invalid data'},400)
        except (TypeError,KeyError,OSError,RecursionError,AttributeError):return self.js({'error':'Invalid request or local storage unavailable'},400)
        except Exception as e:
            if gh is not None and isinstance(e,getattr(gh,'PublishError',())):return self.js({'error':str(e)},400)
            return self.js({'error':'Operation stopped; no success verified.'},500)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8091);a=p.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',a.port),Handler) as s:
        print('LaunchForge Studio: http://127.0.0.1:'+str(s.server_port)+' (Ctrl+C to stop)',flush=True);s.serve_forever()
