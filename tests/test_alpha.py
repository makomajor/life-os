import json
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from app.server import create_app


class AlphaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'life.sqlite3'
        self.app = create_app(self.path)
        self.app.state.alpha.event_file = Path(self.temp.name) / 'events.jsonl'
        self.ctx = TestClient(self.app, base_url='http://127.0.0.1:8870')
        self.client = self.ctx.__enter__()
        csrf = self.client.get('/auth/status').json()['csrf']
        r = self.client.post('/auth/setup', json={'password': 'synthetic-alpha-password'}, headers={'X-LifeOS-CSRF': csrf})
        self.headers = {'X-LifeOS-CSRF': r.json()['csrf']}

    def tearDown(self):
        self.ctx.__exit__(None, None, None)
        self.temp.cleanup()

    def message(self, text='Привет', ident=None, **kwargs):
        return self.client.post('/api/v1/alpha/messages', json={'id': ident or str(uuid.uuid4()), 'body': text, **kwargs}, headers=self.headers)

    def wait(self):
        for _ in range(100):
            data = self.client.get('/api/v1/alpha/state').json()
            if not data['running']:
                return data
            time.sleep(.01)
        self.fail('provider did not finish')

    def test_authentication_csrf_and_static_assets(self):
        guest = TestClient(self.app, base_url='http://127.0.0.1')
        for path in ['/alpha', '/alpha-activity', '/alpha-companion', '/alpha-avatar3d.js', '/alpha-avatar.glb', '/api/v1/alpha/state', '/api/v1/alpha/activity']:
            self.assertEqual(guest.get(path).status_code, 401, path)
        self.assertEqual(self.client.post('/api/v1/alpha/messages', json={}).status_code, 403)
        self.assertEqual(self.client.post('/api/v1/alpha/messages', json={}, headers={**self.headers, 'Origin': 'https://other.test'}).status_code, 403)
        self.assertEqual(self.client.get('/alpha').headers['x-frame-options'], 'SAMEORIGIN')
        self.assertIn("frame-ancestors 'self'", self.client.get('/alpha').headers['content-security-policy'])
        self.assertEqual(self.client.get('/').headers['x-frame-options'], 'DENY')
        self.assertEqual(self.client.get('/alpha-companion').headers['x-frame-options'], 'DENY')
        self.assertIn("frame-ancestors 'none'", self.client.get('/alpha-companion').headers['content-security-policy'])
        for path in ['/alpha', '/alpha-companion', '/alpha.js', '/alpha.css', '/alpha-avatar.png', '/alpha-avatar3d.js', '/alpha-avatar.glb']:
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_model_asset_content_type(self):
        self.assertEqual(self.client.get("/alpha-avatar.glb").headers["content-type"], "model/gltf-binary")

    def test_persistent_protocol_replay_and_no_automatic_workspace_changes(self):
        calls = []
        def provider(ident, context):
            calls.append(context)
            return {'reply': 'Привет, Commander.', 'decisions': ['Предлагаю обсудить интерфейс.'], 'results': [], 'next_actions': ['Проверить макет.']}
        self.app.state.alpha.provider = provider
        ident = str(uuid.uuid4())
        before = self.client.get('/api/v1/state').json()
        self.assertEqual(self.message(ident=ident).status_code, 202)
        data = self.wait()
        self.assertEqual(data['protocol'], 'alpha-message-v1')
        self.assertEqual(len(data['messages']), 2)
        self.assertEqual(data['messages'][1]['body'], 'Привет, Commander.')
        self.assertEqual(data['messages'][1]['blocks'][0]['status'], 'proposed')
        self.assertEqual(calls, [None])
        self.assertTrue(self.message(ident=ident).json()['replayed'])
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.message(text='changed', ident=ident).status_code, 422)
        after = self.client.get('/api/v1/state').json()
        self.assertEqual(before['projects'], after['projects'])
        self.assertEqual(before['revision'], after['revision'])
        with self.app.state.storage.core.database() as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM ws_alpha_messages').fetchone()[0], 2)

    def test_provider_failure_is_visible_without_fabricated_answer(self):
        def provider(*args): raise RuntimeError('PRIVATE_AUTH_DIAGNOSTIC')
        self.app.state.alpha.provider = provider
        self.message()
        data = self.wait()
        self.assertEqual(data['messages'][1]['status'], 'error')
        self.assertNotIn('PRIVATE_AUTH_DIAGNOSTIC', json.dumps(data))
        self.assertEqual(data['messages'][1]['blocks'], [])

    def test_context_is_explicit_and_validation_rejects_bad_input(self):
        seen=[]
        def provider(ident, context):
            seen.append(context)
            return {'reply':'Получен только разрешённый контекст.', 'decisions':[], 'results':[], 'next_actions':[]}
        self.app.state.alpha.provider=provider
        self.assertEqual(self.message(include_context=True).status_code, 202)
        self.wait()
        self.assertIn('projects',seen[0])
        self.assertEqual(self.message(text='').status_code,422)
        self.assertEqual(self.message(include_context='yes').status_code,422)
        self.assertEqual(self.message(date='invalid').status_code,422)

    def test_cancellation_keeps_user_message_and_does_not_accept_late_reply(self):
        entered, release = threading.Event(), threading.Event()
        def provider(*args):
            entered.set(); release.wait(2)
            return {'reply':'late reply', 'decisions':[], 'results':[], 'next_actions':[]}
        self.app.state.alpha.provider=provider
        ident=str(uuid.uuid4())
        self.message(ident=ident)
        self.assertTrue(entered.wait(1))
        self.client.post('/api/v1/alpha/runs/'+ident+'/cancel', json={}, headers=self.headers)
        release.set()
        for _ in range(100):
            if not self.app.state.alpha.lock.locked(): break
            time.sleep(.01)
        data=self.client.get('/api/v1/alpha/state').json()
        self.assertIsNone(data['running'])
        self.assertEqual(data['messages'][0]['body'],'Привет')
        self.assertNotEqual(data['messages'][1]['body'],'late reply')

    def test_legacy_write_does_not_interrupt_running_chat(self):
        entered, release = threading.Event(), threading.Event()
        def provider(*args):
            entered.set(); release.wait(2)
            return {'reply':'Продолжаю разговор.', 'decisions':[], 'results':[], 'next_actions':[]}
        self.app.state.alpha.provider=provider
        self.message()
        self.assertTrue(entered.wait(1))
        r=self.client.post('/api/items',json={'type':'book','name':'Synthetic book'},headers=self.headers)
        self.assertEqual(r.status_code,201,r.text)
        self.assertIsNotNone(self.client.get('/api/v1/alpha/state').json()['running'])
        release.set()
        self.assertEqual(self.wait()['messages'][-1]['status'],'done')

    def test_context_documents_are_allowlisted_and_read_only(self):
        r=self.client.get('/api/v1/alpha/context')
        self.assertEqual(r.status_code,200)
        self.assertTrue(any(x['id']=='implementation' for x in r.json()['documents']))
        r=self.client.get('/api/v1/alpha/context/implementation')
        self.assertEqual(r.status_code,200)
        self.assertIn('ALPHA',r.json()['body'])
        self.assertEqual(self.client.get('/api/v1/alpha/context/secret-file').status_code,404)
        self.assertEqual(self.client.get('/api/v1/alpha/context/.env').status_code,404)

    def test_activity_renders_plain_data_and_limits_invalid_lines(self):
        a=self.app.state.alpha
        a.event_file.write_text('invalid\n'+json.dumps({'title':'<script>unsafe</script>','kind':'file','detail':'example','time':'2026-11-20T00:00:00Z'})+'\n')
        events=self.client.get('/api/v1/alpha/activity').json()['events']
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['title'],'<script>unsafe</script>')


if __name__ == '__main__': unittest.main()
