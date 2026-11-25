import copy
import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.codex_history import CodexHistory, HistoryUnavailable, public_page, user_text
from app.server import create_app

THREAD = '01a1fac3-22e2-7f82-8baf-11691b1c70cb'


def fixture():
    return {'source': 'codex', 'thread_id': THREAD, 'title': 'New voice chat', 'messages': [
        {'id': 'source-u1', 'role': 'user', 'body': 'Связать этот разговор', 'blocks': [], 'created_at': '', 'status': 'done'},
        {'id': 'source-a1', 'role': 'assistant', 'body': 'История доступна.', 'blocks': [], 'created_at': '', 'status': 'done'}],
        'synced_at': '2026-11-20T20:00:00+00:00', 'stale': False, 'can_send': False,
        'open_url': 'codex://threads/' + THREAD, 'next_cursor': 'older-page', 'mode': 'saved-history-mirror'}


class PublicHistoryTests(unittest.TestCase):
    def test_public_projection_excludes_tools_reasoning_and_internal_paths(self):
        thread = {'id': THREAD, 'name': 'New voice chat', 'path': '/private/rollout'}
        page = {'data': [{'id': 'turn', 'items': [
            {'type': 'reasoning', 'text': 'HIDDEN_THINKING'},
            {'type': 'commandExecution', 'aggregatedOutput': 'PRIVATE_AUTH'},
            {'type': 'userMessage', 'id': 'u', 'content': [{'type': 'text', 'text': '<realtime_delegation><input>Привет</input><transcript_delta>duplicate</transcript_delta></realtime_delegation>'}]},
            {'type': 'agentMessage', 'id': 'a', 'text': 'Ответ', 'startedAtMs': 1795200000000},
        ]}], 'nextCursor': 'opaque'}
        result = public_page(thread, page)
        self.assertEqual([x['body'] for x in result['messages']], ['Привет', 'Ответ'])
        self.assertFalse(result['can_send'])
        self.assertEqual(result['next_cursor'], 'opaque')
        for secret in ['HIDDEN_THINKING', 'PRIVATE_AUTH', '/private/rollout', 'duplicate']:
            self.assertNotIn(secret, json.dumps(result))

    def test_voice_answer_normalization_and_tail_deduplication(self):
        text='<send_user_message_question_reply>[{"answer":"Да, подключить"}]</send_user_message_question_reply>'
        self.assertEqual(user_text([{'type':'text','text':text}]), 'Да, подключить')
        self.assertEqual(user_text([{'type':'text','text':'<source>transcript_tail_flush</source>duplicate'}]), '')

    def test_reader_cannot_resume_send_start_steer_or_use_arbitrary_ids(self):
        reader=CodexHistory()
        for method in ['thread/resume','thread/start','turn/start','turn/steer']:
            with self.assertRaises(ValueError): reader._request(method,{})
        with self.assertRaises(ValueError): reader.read('../../rollout')


class LinkedHistoryAPITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'synthetic.sqlite3'
        self.app=create_app(self.path)
        self.app.state.alpha.event_file=Path(self.temp.name)/'events.jsonl'
        self.ctx=TestClient(self.app,base_url='http://127.0.0.1')
        self.client=self.ctx.__enter__()
        csrf=self.client.get('/auth/status').json()['csrf']
        r=self.client.post('/auth/setup',json={'password':'synthetic-link-password'},headers={'X-LifeOS-CSRF':csrf})
        self.headers={'X-LifeOS-CSRF':r.json()['csrf']}
        self.app.state.alpha.history.read=lambda *args,**kwargs:copy.deepcopy(fixture())

    def tearDown(self):
        self.ctx.__exit__(None,None,None)
        self.temp.cleanup()

    def link(self):
        return self.client.post('/api/v1/alpha/codex/link',json={'thread_id':THREAD},headers=self.headers)

    def test_link_is_authenticated_durable_and_preserves_independent_chat(self):
        with self.app.state.storage.core.database() as c:
            c.execute("INSERT INTO ws_alpha_messages VALUES('local-only','user','Existing Life OS history','done','2026-11-20','[]')")
        self.assertEqual(self.client.post('/api/v1/alpha/codex/link',json={'thread_id':THREAD}).status_code,403)
        self.assertEqual(TestClient(self.app,base_url='http://127.0.0.1').get('/api/v1/alpha/codex/history').status_code,401)
        self.assertEqual(self.link().status_code,200)
        self.assertEqual(self.client.get('/api/v1/alpha/state').json()['linked']['thread_id'],THREAD)
        result=self.client.get('/api/v1/alpha/codex/history').json()
        self.assertEqual(result['messages'][0]['id'],'source-u1')
        self.assertEqual(self.client.get('/api/v1/alpha/state').json()['messages'][0]['body'],'Existing Life OS history')
        with self.app.state.storage.core.database() as c:
            self.assertEqual(c.execute('SELECT thread_id FROM ws_alpha_codex_link').fetchone()[0],THREAD)

    def test_disconnect_preserves_snapshot_with_stale_label_and_timestamp(self):
        self.link()
        def unavailable(*args,**kwargs):raise HistoryUnavailable('disconnected')
        self.app.state.alpha.history.read=unavailable
        data=self.client.get('/api/v1/alpha/codex/history').json()
        self.assertTrue(data['stale'])
        self.assertEqual(data['synced_at'],fixture()['synced_at'])
        self.assertEqual(len(data['messages']),2)
        self.assertEqual(self.client.get('/api/v1/alpha/codex/history?cursor=older-page').status_code,503)

    def test_failed_link_does_not_replace_existing_reference(self):
        self.link()
        def unavailable(*args,**kwargs):raise HistoryUnavailable('unavailable')
        self.app.state.alpha.history.read=unavailable
        self.assertEqual(self.link().status_code,503)
        self.assertEqual(self.client.get('/api/v1/alpha/state').json()['linked']['thread_id'],THREAD)

    def test_absent_link_does_not_fabricate_history(self):
        self.assertEqual(self.client.get('/api/v1/alpha/codex/history').status_code,422)
