"""Loopback-only prototype API. Run python server.py --port 8765."""
import argparse, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from logic import analyze

BASE = Path(__file__).resolve().parent
FILES = {"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","application/javascript; charset=utf-8"),
         "/style.css":("style.css","text/css; charset=utf-8")}
MAX_BODY = 65536

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args): pass  # No request content or addresses in logs.
    def send(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(content)
    def json(self,status,value):
        self.send(status,json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8"),"application/json; charset=utf-8")
    def allowed_host(self):
        port=self.server.server_address[1]
        return self.headers.get("Host") in {f"127.0.0.1:{port}",f"localhost:{port}"}
    def do_GET(self):
        if not self.allowed_host(): return self.json(403,{"error":"Invalid local host."})
        if self.path=="/health": return self.json(200,{"status":"ok","scope":"local prototype"})
        if self.path not in FILES: return self.json(404,{"error":"Not found."})
        filename,mime=FILES[self.path]
        return self.send(200,(BASE/filename).read_bytes(),mime)
    def do_POST(self):
        if not self.allowed_host(): return self.json(403,{"error":"Invalid local host."})
        if self.path!="/api/analyze": return self.json(404,{"error":"Not found."})
        origin=self.headers.get("Origin")
        if origin and origin!=f"http://{self.headers.get('Host')}": return self.json(403,{"error":"Cross-origin request blocked."})
        if self.headers.get("Content-Type","").split(";")[0].strip()!="application/json": return self.json(415,{"error":"JSON requests only."})
        try: length=int(self.headers.get("Content-Length","-1"))
        except ValueError: return self.json(400,{"error":"Invalid request length."})
        if length<0 or length>MAX_BODY: return self.json(413,{"error":"Request exceeds 64 KB limit."})
        self.connection.settimeout(4)
        try:
            raw=self.rfile.read(length)
            if len(raw)!=length: raise ValueError("Incomplete request.")
            data=json.loads(raw.decode("utf-8"),parse_constant=lambda s: (_ for _ in ()).throw(ValueError("Non-finite number.")))
            if not isinstance(data,dict): raise ValueError("Expected a JSON object.")
        except (ValueError,UnicodeError,TimeoutError,RecursionError): return self.json(400,{"error":"Invalid JSON payload."})
        try: result=analyze(data)
        except ValueError as exc: return self.json(400,{"error":str(exc)})
        except Exception: return self.json(500,{"error":"Analysis failed."})
        return self.json(200,result)

def create_server(port=0):
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    with create_server(args.port) as srv:
        print(f"Open http://127.0.0.1:{srv.server_address[1]} (loopback only)",flush=True)
        try: srv.serve_forever()
        except KeyboardInterrupt: pass
