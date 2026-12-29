"""Launch temporary local Studio and execute mock DOM QA (Node optional for tests only)."""
import os,subprocess,sys,tempfile
from pathlib import Path
import re
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    env=dict(os.environ,LAUNCHFORGE_DATA=d)
    env.pop('OPENROUTER_API_KEY',None);env.pop('GITHUB_TOKEN',None)
    proc=subprocess.Popen([sys.executable,'-u','server.py','--port','0'],cwd=here,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        line=proc.stdout.readline()
        address=re.search(r'http://127\.0\.0\.1:\d+',line).group()
        subprocess.run(['node','test_dom.cjs',address],cwd=here,check=True,timeout=30)
    finally:
        proc.terminate();proc.wait(timeout=5);proc.stdout.close();proc.stderr.close()
