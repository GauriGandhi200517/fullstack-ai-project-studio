"""Offline and local integration tests; no external provider or GitHub calls."""
import io,json,os,re,subprocess,sys,tempfile,threading,time,unittest,urllib.request,urllib.error,zipfile
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import core, server, ai_provider
from templates.engine import validate_blueprint,evaluate
DUMMY_OR='sk-or-v1-'+'x'*32
DUMMY_GH='github_'+'pat_'+'x'*32
def make(name='TestUnique',idea='Track books and assignments',mode='auto'):
    return core.plan_idea(name,idea,mode)
class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=patch.object(core,'DATA',Path(self.temp.name));self.p.start()
    def tearDown(self):self.p.stop();self.temp.cleanup()
    def test_tracker_plan_and_row_count(self):
        b=make();self.assertEqual(b['mode'],'tracker');r=evaluate(b,b['sample_rows']);self.assertEqual(r['metrics']['records'],2)
    def test_calculator_profit(self):
        b=make('Calc Test','Calculate profit from revenue and cost')
        self.assertEqual(b['operation']['kind'],'subtract');self.assertEqual(evaluate(b,b['sample_rows'])['values'],[90,55])
    def test_calculator_zero_division(self):
        b=make('Calc Test','Calculate conversion ratio');rows=b['sample_rows'];rows[0]['b']=0
        self.assertIsNone(evaluate(b,rows)['values'][0])
    def test_tiny_denominator_is_unavailable(self):
        for kind in ('divide','percent'):
            b=make('Calc Test','Calculate conversion ratio')
            b['operation']['kind']=kind
            result=evaluate(b,[dict(b['sample_rows'][0],a=1e6,b=1e-320)])
            self.assertEqual(result['values'],[None])
            self.assertIsNone(result['metrics']['mean_result'])
            self.assertEqual(result['metrics']['unavailable'],1)
            json.dumps(result,allow_nan=False)
    def test_large_finite_mean_avoids_overflow(self):
        b=make('Calc Test','Calculate conversion ratio')
        b['operation']['kind']='divide'
        row=dict(b['sample_rows'][0],a=1e6,b=1e-302)
        result=evaluate(b,[row]*3)
        self.assertAlmostEqual(result['metrics']['mean_result']/1e308,1)
        self.assertEqual(result['metrics']['unavailable'],0)
        json.dumps(result,allow_nan=False)
    def test_scoring_normalizes_weights(self):
        b=make('Score Test','Rank options by impact');self.assertAlmostEqual(evaluate(b,b['sample_rows'])['values'][0],73.2)
    def test_types_strict(self):
        b=make('Calc Test','Calculate pricing')
        rows=b['sample_rows'];rows[0]['a']=True
        with self.assertRaises(ValueError):evaluate(b,rows)
    def test_nonfinite_and_huge_int(self):
        b=make('Calc Test','Calculate pricing')
        for value in [float('nan'),float('inf'),10**1000]:
            rows=[dict(b['sample_rows'][0],a=value)]
            with self.assertRaises(ValueError):evaluate(b,rows)
    def test_date_invalid(self):
        b=make();rows=[dict(b['sample_rows'][0],date='2026-02-31')]
        with self.assertRaises(ValueError):evaluate(b,rows)
    def test_reject_duplicate_and_magic_keys(self):
        b=make();b['fields'][0]['key']='constructor'
        with self.assertRaises(ValueError):validate_blueprint(b)
        b=make();b['fields'][1]['key']=b['fields'][0]['key']
        with self.assertRaises(ValueError):validate_blueprint(b)
    def test_arbitrary_executable_spec_rejected(self):
        b=make();b['python_code']='print(123)'
        with self.assertRaises(ValueError):validate_blueprint(b)
    def test_name_dedup_known_normalization(self):
        self.assertTrue(core.exists_name('Demo Ledger'))
        self.assertTrue(core.exists_name('SampleBalance-Studio'))
        self.assertTrue(core.exists_name('Launchforge Studio'))
    def test_local_unique_persistence(self):
        b=make();core.generate(b);self.assertEqual(len(core.projects()),1)
        with self.assertRaises(ValueError):core.generate(make('Test-Unique'))
        self.assertEqual(core.get_project('testunique')['name'],'TestUnique')
    def test_path_traversal_reserved(self):
        with self.assertRaises(ValueError):core.get_project('../../secrets')
        with self.assertRaises(ValueError):make('CON')
    def test_private_contact_or_secret_blocked(self):
        for bad in ['email x@y.com','call +91 1234567890','https://example.com','secret = "'+DUMMY_OR+'"']:
            with self.assertRaises(ValueError):make('Contact Test',bad)
    def test_publication_safe_kit_disclosure_and_limits(self):
        b=make('Long Test','l'*600);k=core.export_kit(b)
        self.assertLessEqual(len(k['upwork']['title']),70)
        self.assertLessEqual(len(k['upwork']['role']),100)
        self.assertLessEqual(len(k['upwork']['description']),600)
        self.assertLessEqual(len(k['upwork']['skills']),5)
        self.assertIn('AI assistance',k['upwork']['description'])
        self.assertIn('public hosting not verified',k['upwork']['description'])
        self.assertFalse(k['upwork']['live_url'])
        self.assertIn('your assistant',k['dot_handoff'])
    def test_zip_independently_run(self):
        b=make()
        with zipfile.ZipFile(io.BytesIO(core.make_zip(b))) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('start.cmd',z.namelist());self.assertIn('ADVANCED-BRIEF.md',z.namelist());self.assertIn('server.py',z.namelist());self.assertEqual(json.loads(z.read('blueprint.json')),b)
            # Extraction is safe because files are generated from fixed known paths.
            with tempfile.TemporaryDirectory() as dest:
                z.extractall(dest)
                result=subprocess.run([sys.executable,'-m','unittest','test_app.py'],cwd=dest,timeout=15,capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
    def test_public_source_subset_and_adapter_validates(self):
        files=core.public_files(make())
        self.assertNotIn('start.cmd',files);self.assertNotIn('portfolio-drafts.json',files);self.assertNotIn('ADVANCED-BRIEF.md',files)
        server.gh._files(files,DUMMY_GH)
    def test_advanced_brief(self):
        r=core.advanced_brief('Advanced Test','Make a visual game')
        self.assertIn('actual domain-specific features',r);self.assertIn('no unsupported apis',r.lower())
    def test_bounded_rows(self):
        b=make()
        with self.assertRaises(ValueError):evaluate(b,b['sample_rows']*126)
    def test_ai_requires_consent(self):
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':DUMMY_OR}):
            with self.assertRaises(ai_provider.AIError):ai_provider.request_blueprint('AI Test','Track tasks','auto','indigo',False,transport=lambda r:self.fail('Should not call'))
    def test_ai_free_router_mock_and_validation(self):
        b=make('AI Test','Track tasks')
        def mock(req):
            self.assertEqual(req.full_url,ai_provider.URL)
            payload=json.loads(req.data)
            self.assertEqual(payload['model'],'openrouter/free')
            self.assertFalse(payload['provider']['allow_fallbacks'])
            self.assertNotIn('tools',payload)
            return json.dumps({'choices':[{'message':{'content':json.dumps(b)}}],'usage':{'cost':0}}).encode()
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':DUMMY_OR}):
            self.assertEqual(ai_provider.request_blueprint('AI Test','Track tasks','auto','indigo',True,transport=mock),b)
    def test_ai_nonzero_cost_and_untrusted_code_fail_closed(self):
        for payload in [{'usage':{'cost':1},'choices':[]},{'choices':[{'message':{'content':'{"python_code":"exec"}'}}]}]:
            with patch.dict(os.environ,{'OPENROUTER_API_KEY':DUMMY_OR}):
                with self.assertRaises(ai_provider.AIError):ai_provider.request_blueprint('AI Test','Track tasks','auto','indigo',True,transport=lambda r:json.dumps(payload).encode())

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        cls.thread=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.thread.start();cls.base=f'http://127.0.0.1:{cls.s.server_port}'
    @classmethod
    def tearDownClass(cls):cls.s.shutdown();cls.s.server_close();cls.thread.join()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=patch.object(core,'DATA',Path(self.temp.name));self.p.start()
        self.csrf=self.request('/api/session')[1]['csrf']
    def tearDown(self):self.p.stop();self.temp.cleanup()
    def request(self,path,body=None,headers=None,raw=False):
        h={'Origin':self.base}
        if body is not None:h.update({'Content-Type':'application/json','X-CSRF-Token':getattr(self,'csrf','')})
        h.update(headers or {})
        data=body if isinstance(body,bytes) else json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(self.base+path,data=data,headers=h)
        try:r=urllib.request.urlopen(req,timeout=5)
        except urllib.error.HTTPError as e:r=e
        with r:
            value=r.read();return r.status,value if raw else json.loads(value)
    def generated(self,name='Synthetic Unique'):
        x={'name':name,'idea':'Track study topics','mode':'auto','palette':'teal'}
        st,p=self.request('/api/plan',x);self.assertEqual(st,200)
        st,p=self.request('/api/generate',{'blueprint':p['blueprint']});self.assertEqual(st,200);return p
    def test_health_and_assets(self):
        self.assertEqual(self.request('/health')[1]['status'],'ok')
        st,html=self.request('/',raw=True);self.assertEqual(st,200);self.assertIn(b'LaunchForge Studio',html)
        self.assertEqual(self.request('/app.js',raw=True)[0],200)
    def test_wrong_host(self):
        self.assertEqual(self.request('/health',headers={'Host':'localhost:8091'})[0],403)
    def test_csrf_and_origin_rejection(self):
        body={'name':'Other','idea':'Track topics','mode':'auto','palette':'teal'}
        self.assertEqual(self.request('/api/plan',body,{'X-CSRF-Token':'wrong'})[0],403)
        self.assertEqual(self.request('/api/plan',body,{'Origin':'https://example.com'})[0],403)
    def test_duplicate_json(self):
        self.assertEqual(self.request('/api/plan',b'{"name":"one","name":"two"}')[0],400)
    def test_generated_preview_and_actual_backend(self):
        p=self.generated();self.assertEqual(p['slug'],'synthetic-unique')
        preview=p['preview'];self.assertEqual(self.request(preview,raw=True)[0],200)
        self.assertEqual(self.request(preview+'api/session')[1]['csrf'],self.csrf)
        b=self.request(preview+'blueprint.json')[1]
        st,r=self.request(preview+'api/evaluate',{'rows':b['sample_rows']})
        self.assertEqual(st,200);self.assertEqual(r['metrics']['records'],2)
        self.assertEqual(self.request(preview+'api/evaluate',{'rows':[{'bad':1}]})[0],400)
        self.assertEqual(self.request('/api/projects')[1]['projects'][0]['name'],b['name'])
        self.assertEqual(self.request('/api/generate',{'blueprint':b})[0],400)
        st,z=self.request(p['zip'],raw=True);self.assertEqual(st,200)
        with zipfile.ZipFile(io.BytesIO(z)) as f:self.assertIsNone(f.testzip())
    def test_ai_consent_no_network(self):
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':DUMMY_OR}):
            self.assertEqual(self.request('/api/ai-plan',{'name':'AI Test','idea':'Track tasks','mode':'auto','palette':'teal','consent':False})[0],400)
    def test_advanced_brief_route(self):
        st,r=self.request('/api/advanced-brief',{'name':'Advanced Test','idea':'Make a visual game'})
        self.assertEqual(st,200);self.assertIn('Do not claim',r['brief'] if 'Do not claim' in r['brief'] else r['brief'].replace('do not claim','Do not claim'))
    def test_github_mock_two_step_approval(self):
        p=self.generated();plan={'visibility':'public','target':'generated-apps/synthetic-unique','file_count':10,'manifest':[],'approval_digest':'mock'}
        with patch.dict(os.environ,{'GITHUB_TOKEN':DUMMY_GH}),patch.object(server.gh,'plan_upload',return_value=plan) as pre,patch.object(server.gh,'commit_upload',return_value={'status':'verified','html_url':'https://github.com/GauriGandhi200517/fullstack-ai-project-studio/tree/main/generated-apps/synthetic-unique'}) as commit:
            st,r=self.request('/api/github/plan',{'slug':p['slug'],'branch':'main'});self.assertEqual(st,200)
            self.assertEqual(pre.call_args.args[:4],(server.OWNER,server.REPO,'main',p['slug']))
            self.assertNotIn('portfolio-drafts.json',pre.call_args.args[4])
            self.assertFalse(commit.called)
            self.assertEqual(self.request('/api/github/commit',{'id':r['id'],'approval':'bad'})[0],400)
            self.assertFalse(commit.called)
            self.assertEqual(self.request('/api/github/commit',{'id':r['id'],'approval':r['approval_phrase']})[0],200)
            self.assertEqual(self.request('/api/github/commit',{'id':r['id'],'approval':r['approval_phrase']})[0],400)
            self.assertEqual(commit.call_count,1)
    def test_generated_standalone_actual_http(self):
        p=self.generated();z=self.request(p['zip'],raw=True)[1]
        with tempfile.TemporaryDirectory() as dest:
            with zipfile.ZipFile(io.BytesIO(z)) as f:f.extractall(dest)
            # Execute fixed trusted template server with synthetic validated blueprint.
            # Port 0 asks OS for an available loopback port; output contains the chosen port.
            proc=subprocess.Popen([sys.executable,'-u','server.py','--port','0'],cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                line=proc.stdout.readline().strip();self.assertRegex(line,r'^Open http://127\.0\.0\.1:\d+$')
                base=line.split()[-1];header={'Origin':base}
                with urllib.request.urlopen(base+'/api/session',timeout=5) as r:csrf=json.load(r)['csrf']
                with urllib.request.urlopen(base+'/blueprint.json',timeout=5) as r:b=json.load(r)
                header.update({'Content-Type':'application/json','X-CSRF-Token':csrf})
                req=urllib.request.Request(base+'/api/evaluate',headers=header,data=json.dumps({'rows':b['sample_rows']}).encode())
                with urllib.request.urlopen(req,timeout=5) as r:self.assertEqual(json.load(r)['metrics']['records'],2)
            finally:
                proc.terminate();proc.wait(timeout=5);proc.stdout.close();proc.stderr.close()
if __name__=='__main__':unittest.main()
