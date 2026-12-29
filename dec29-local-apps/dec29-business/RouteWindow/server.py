"""Tiny, stateless, dependency-free local HTTP service."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse,json
from engine import calculate
ROOT=Path(__file__).resolve().parent
MAX_BODY=65536
CSP="default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
class Handler(BaseHTTPRequestHandler):
    server_version="StudioPrototype/1.0"
    def send_data(self,status,data,kind):
        self.send_response(status); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Content-Security-Policy",CSP); self.send_header("Referrer-Policy","no-referrer"); self.send_header("X-Frame-Options","DENY"); self.end_headers(); self.wfile.write(data)
    def json(self,status,data): self.send_data(status,json.dumps(data,allow_nan=False).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/health": self.json(200,{"status":"ok"});return
        files={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/config.js":("config.js","text/javascript; charset=utf-8")}
        if path not in files: self.json(404,{"error":"Not found"});return
        name,ctype=files[path];self.send_data(200,(ROOT/name).read_bytes(),ctype)
    def do_POST(self):
        if urlsplit(self.path).path!="/api/calculate": self.json(404,{"error":"Not found"});return
        if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":self.json(415,{"error":"Expected JSON"});return
        try: size=int(self.headers.get("Content-Length",""))
        except ValueError:self.json(400,{"error":"Invalid length"});return
        if not 1<=size<=MAX_BODY:self.json(413,{"error":"Request is too large or empty"});return
        try:
            payload=json.loads(self.rfile.read(size).decode("utf-8"),parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid number")))
            result=calculate(payload)
            self.json(200,result)
        except (ValueError,UnicodeDecodeError,KeyError,TypeError,ArithmeticError,OverflowError,RecursionError) as e:
            self.json(400,{"error":str(e)[:180] if isinstance(e,ValueError) else "Invalid or missing input."})
    def log_message(self,*args): pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8000);a=p.parse_args()
    ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
