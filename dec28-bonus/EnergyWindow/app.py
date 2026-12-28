from pathlib import Path
import json
import os
import re
from wsgiref.simple_server import make_server
from urllib.parse import urlsplit
from logic import analyze

ROOT=Path(__file__).resolve().parent
MAX_BODY=65536
STATIC={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/icon.svg':('icon.svg','image/svg+xml')}
SECURITY=[('Content-Security-Policy',"default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('X-Frame-Options','DENY'),('Permissions-Policy','camera=(), microphone=(), geolocation=()'),('Cache-Control','no-store')]
def respond(start,status,data,mime='application/json; charset=utf-8'):
    if isinstance(data,(dict,list)):
        data=json.dumps(data,allow_nan=False,separators=(',',':')).encode('utf8')
    start(status,[('Content-Type',mime),('Content-Length',str(len(data)))]+SECURITY)
    return [data]
def fail(start,status,detail): return respond(start,status,{'error':detail})
def allowed_host(host):
    if host in {'localhost','127.0.0.1','[::1]'}: return True
    if re.fullmatch(r'(localhost|127\.0\.0\.1|\[::1\]):[0-9]{1,5}',host): return True
    public={x.strip().lower() for x in os.environ.get('APP_ALLOWED_HOSTS','').split(',') if x.strip()}
    return host in public
def application(environ,start_response):
    host=environ.get('HTTP_HOST','').lower()
    if not allowed_host(host): return fail(start_response,'403 Forbidden','Host not allowed')
    path=environ.get('PATH_INFO','')
    method=environ.get('REQUEST_METHOD')
    if path in STATIC and method=='GET':
        name,mime=STATIC[path]
        return respond(start_response,'200 OK',(ROOT/name).read_bytes(),mime)
    if path=='/health' and method=='GET':return respond(start_response,'200 OK',{'status':'ok'})
    if path!='/api/analyze':return fail(start_response,'404 Not Found','Not found')
    if method!='POST':return fail(start_response,'405 Method Not Allowed','POST required')
    origin=environ.get('HTTP_ORIGIN')
    if origin:
        try:
            u=urlsplit(origin)
            local=bool(re.fullmatch(r'(localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?',host))
            if u.scheme not in ({'http','https'} if local else {'https'}) or u.netloc.lower()!=host or u.path or u.query or u.fragment or u.username:raise ValueError()
        except ValueError:
            return fail(start_response,'403 Forbidden','Origin not allowed')
    if environ.get('CONTENT_TYPE','').split(';',1)[0].strip().lower()!='application/json':
        return fail(start_response,'415 Unsupported Media Type','JSON required')
    length=environ.get('CONTENT_LENGTH','')
    try: n=int(length)
    except ValueError: return fail(start_response,'411 Length Required','Content-Length required')
    if not 1<=n<=MAX_BODY:return fail(start_response,'413 Payload Too Large','Body must be 1–65536 bytes')
    try:
        body=json.loads(environ['wsgi.input'].read(n).decode('utf8'),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Non-finite JSON number')))
        if not isinstance(body,dict):raise ValueError('JSON object required')
        result=analyze(body)
        return respond(start_response,'200 OK',result)
    except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError):
        return fail(start_response,'400 Bad Request','Invalid or out-of-range input; check documented field formats and limits')
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Local-only synthetic portfolio prototype')
    p.add_argument('--port',type=int,default=8000)
    a=p.parse_args()
    if not 0<=a.port<=65535:p.error('Invalid port')
    with make_server('127.0.0.1',a.port,application) as server:
        print(f'Local URL: http://127.0.0.1:{server.server_port}',flush=True)
        server.serve_forever()
