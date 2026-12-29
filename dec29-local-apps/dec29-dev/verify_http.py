from pathlib import Path
import json, subprocess, time, urllib.request as u, urllib.error, sys
from contextlib import contextmanager
root=Path(__file__).parent
apps=["RegexHarbor","CacheClock","LicenseLedger","PayloadLens"]
report=[]
@contextmanager
def server(path,port):
 p=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=path,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for _ in range(40):
   try:
    with u.urlopen(f"http://127.0.0.1:{port}/health",timeout=.5) as r:
     if r.status==200:break
   except Exception:time.sleep(.08)
  else:raise RuntimeError("Server failed to start")
  yield
 finally:
  p.terminate()
  try:p.wait(timeout=3)
  except subprocess.TimeoutExpired:p.kill();p.wait()
def fetch(base,path="/",data=None,mime="application/json"):
 try:
  req=u.Request(base+path,data=data,headers={"Content-Type":mime} if data is not None else {})
  with u.urlopen(req,timeout=2) as r:return r.status,r.headers,r.read()
 except urllib.error.HTTPError as e:return e.code,e.headers,e.read()
for i,name in enumerate(apps):
 path=root/name;port=19830+i;base=f"http://127.0.0.1:{port}"
 case=json.loads((path/"example.json").read_text())
 with server(path,port):
  st,hd,b=fetch(base);assert st==200 and name.encode() in b and "default-src 'none'" in hd["Content-Security-Policy"]
  for asset in ("/app.js","/style.css"):assert fetch(base,asset)[0]==200
  assert fetch(base,"/health")[0]==200
  st,hd,b=fetch(base,"/api/analyze",json.dumps(case).encode());assert st==200, (name,b)
  result=json.loads(b);assert len(result["metrics"])==3 and len(result["rows"])>0
  assert fetch(base,"/api/analyze",b"{}")[0]==400
  assert fetch(base,"/api/analyze",b"not-json")[0]==400
  assert fetch(base,"/api/analyze",b"{}",mime="text/plain")[0]==415
  assert fetch(base,"/api/analyze",b"x"*80001)[0]==413
  assert fetch(base,"/unknown")[0]==404
  assert hd["Cache-Control"]=="no-store"
  row={"name":name,"http_checks":11,"metrics":result["metrics"],"rows":len(result["rows"])}
  report.append(row);print(row)
print("44 local HTTP smoke checks passed across 4 developer apps")
