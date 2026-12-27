import json, os, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import engine

ROOT=Path(__file__).resolve().parent
APP=ROOT.name
LOCK=threading.Lock()
HISTORY=[]
SEEN=set()
def create_server(port=8080):
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,data,mime="application/json"):
            body=json.dumps(data,ensure_ascii=False).encode() if mime=="application/json" else data
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            files={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css"),"/app.js":("app.js","text/javascript")}
            if self.path=="/api/health": return self.send(200,{"status":"ok"})
            if self.path=="/api/history" and APP=="hookreplay":
                with LOCK: return self.send(200,list(HISTORY))
            if self.path in files:
                path,mime=files[self.path]; return self.send(200,(ROOT/"public"/path).read_bytes(),mime)
            self.send(404,{"error":"Not found"})
        def do_POST(self):
            try:
                if self.path!="/api/run": return self.send(404,{"error":"Not found"})
                if self.headers.get_content_type()!="application/json": return self.send(415,{"error":"Use JSON content type"})
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=250000: return self.send(413,{"error":"Request must be 1–250000 bytes"})
                d=json.loads(self.rfile.read(n))
                with LOCK:
                    if APP=="hookreplay":
                        result=engine.replay(d,SEEN)
                        HISTORY.insert(0,result); del HISTORY[100:]
                        if len(SEEN)>10000: SEEN.clear()
                    else: result=engine.compare(d["old"],d["new"])
                self.send(200,result)
            except (ValueError,KeyError,TypeError,AttributeError,RecursionError,UnicodeDecodeError) as e:
                self.send(400,{"error":"Invalid input: "+str(e)[:250]})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    print("Local workspace: http://127.0.0.1:"+os.environ.get("PORT","8080"),flush=True)
    create_server(int(os.environ.get("PORT","8080"))).serve_forever()
