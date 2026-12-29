"""Private local demonstration server; standard library only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json, argparse, math
from engine import analyze

BASE=Path(__file__).resolve().parent
MAX_BODY=80_000
def no_constant(s): raise ValueError("JSON numbers must be finite")
class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,mime):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
    def reply(self,status,obj):
        self.send(status,json.dumps(obj,ensure_ascii=True,allow_nan=False).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        p=urlsplit(self.path).path
        if p=="/health": return self.reply(200,{"ok":True})
        files={"/":("index.html","text/html"),"/app.js":("app.js","application/javascript"),"/style.css":("style.css","text/css")}
        if p not in files:return self.reply(404,{"error":"Not found"})
        f,mime=files[p]
        self.send(200,(BASE/f).read_bytes(),mime+"; charset=utf-8")
    def do_POST(self):
        if urlsplit(self.path).path!="/api/analyze":return self.reply(404,{"error":"Not found"})
        if self.headers.get_content_type()!="application/json":return self.reply(415,{"error":"Use application/json"})
        try:n=int(self.headers.get("Content-Length","-1"))
        except ValueError:return self.reply(400,{"error":"Invalid length"})
        if n<0:return self.reply(411,{"error":"Length required"})
        if n>MAX_BODY:return self.reply(413,{"error":"Request too large"})
        try:
            payload=json.loads(self.rfile.read(n).decode("utf-8"),parse_constant=no_constant)
            if not isinstance(payload,dict):raise ValueError("Expected an object")
            result=analyze(payload)
            return self.reply(200,result)
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError) as e:
            return self.reply(400,{"error":str(e)[:220] or "Invalid input"})
    def log_message(self,*a):pass

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    httpd=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    print("Local demo:",args.port,flush=True)
    httpd.serve_forever()
