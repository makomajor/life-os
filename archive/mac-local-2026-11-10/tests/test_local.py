import os,tempfile,unittest,json
from pathlib import Path
_testdir=tempfile.TemporaryDirectory()
os.environ['LIFE_OS_DATA']=_testdir.name
from fastapi.testclient import TestClient
from backend.main import app,failures
from backend import auth,store

class LocalTests(unittest.TestCase):
    def setUp(self):
        for p in Path(_testdir.name).rglob('*'):
            if p.is_file():p.unlink()
        failures.clear();auth.set_password('test-password-123')
        self.client=TestClient(app,base_url='http://127.0.0.1:8765')
    def login(self):
        r=self.client.post('/auth/login',json={'password':'test-password-123'});self.assertEqual(r.status_code,200)
    def test_auth_boundaries(self):
        self.assertEqual(self.client.get('/api/state').status_code,401)
        self.assertEqual(self.client.post('/auth/login',json={'password':'wrong'}).status_code,401)
        self.login();self.assertEqual(self.client.get('/api/state').status_code,200)
        self.assertEqual(self.client.put('/api/state',json={},headers={'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.get('/health',headers={'Host':'evil.example'}).status_code,400)
        self.client.post('/auth/logout');self.assertEqual(self.client.get('/api/state').status_code,401)
    def test_persistence_conflicts_import(self):
        self.login();s=self.client.get('/api/state').json();s['context']='Persistent context'
        self.assertEqual(self.client.put('/api/state',json=s).json()['revision'],1)
        self.assertEqual(self.client.put('/api/state',json=s).status_code,409)
        other=TestClient(app,base_url='http://127.0.0.1:8765');other.post('/auth/login',json={'password':'test-password-123'})
        self.assertEqual(other.get('/api/state').json()['context'],'Persistent context')
        s['context']='Restored context'
        self.assertEqual(self.client.post('/api/import',json={'state':s,'expected_revision':1}).status_code,200)
        self.assertTrue(list((store.DATA/'backups').glob('*.json')))
        self.assertEqual(self.client.get('/api/state').json()['context'],'Restored context')
        self.assertEqual(self.client.post('/api/import',json={'state':{'items':'invalid'},'expected_revision':2}).status_code,422)
    def test_mcp_and_shared_state(self):
        self.assertEqual(self.client.post('/mcp',json={}).status_code,401)
        token=(store.DATA/'mcp-token.txt').read_text()
        def rpc(method,params={}):
            r=self.client.post('/mcp',json={'jsonrpc':'2.0','id':1,'method':method,'params':params},headers={'Authorization':'Bearer '+token});self.assertEqual(r.status_code,200);return r.json()['result']
        def call(name,args={}):
            r=rpc('tools/call',{'name':name,'arguments':args});return r if r.get('isError') else json.loads(r['content'][0]['text'])
        self.assertEqual(len(rpc('tools/list')['tools']),6)
        self.assertEqual(call('life_os_overview')['revision'],0)
        r=call('life_os_create_entry',{'title':'Inbox test','area':'Life OS','type':'Idee','expected_revision':0});self.assertEqual(r['revision'],1);id=r['entry']['id']
        self.assertEqual(call('life_os_update_entry',{'id':id,'progress':50,'expected_revision':1})['revision'],2)
        self.assertTrue(call('life_os_update_entry',{'id':id,'progress':70,'expected_revision':0})['isError'])
        self.assertEqual(call('life_os_search',{'query':'Inbox test'})['items'][0]['progress'],50)
        self.assertTrue(call('life_os_create_entry',{'title':'x','area':'bad','type':'Idee','expected_revision':2})['isError'])
        r=call('life_os_add_journal',{'kind':'Wochenreview','text':'Week done','expected_revision':2});self.assertEqual(r['revision'],3)
        r=call('life_os_update_context',{'context':'From MCP','expected_revision':3});self.assertEqual(r['revision'],4)
        self.login();self.assertEqual(self.client.get('/api/state').json()['context'],'From MCP')
    def test_assets_and_rate_limit(self):
        self.assertEqual(self.client.get('/').status_code,200)
        r=self.client.get('/assets/app.js');self.assertEqual(r.status_code,200);self.assertIn("default-src 'self'",r.headers['content-security-policy'])
        for _ in range(10):self.client.post('/auth/login',json={'password':'wrong'})
        self.assertEqual(self.client.post('/auth/login',json={'password':'wrong'}).status_code,429)
if __name__=='__main__':unittest.main()
