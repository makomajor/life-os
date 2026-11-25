import json
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path
from fastapi.testclient import TestClient
from app.server import create_app


class ProjectMapHTTPTests(unittest.TestCase):
    def test_notes_relations_positions_export_and_backup_stay_authenticated(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(Path(tmp) / 'fixture.sqlite3')
            with TestClient(app, base_url='http://127.0.0.1') as client:
                bootstrap = client.get('/auth/status').json()['csrf']
                response = client.post('/auth/setup',json={'password':'synthetic-map-test-2026'},headers={'X-LifeOS-CSRF':bootstrap})
                self.assertEqual(response.status_code,200,response.text)
                headers={'X-LifeOS-CSRF':response.json()['csrf']}
                state=client.get('/api/v1/state').json()
                payload={'operation_id':str(uuid.uuid4()),'space':state['space'],'generation':state['generation'],'expected_revision':state['revision'],'date':app.state.storage.core.today_iso(),'commands':[
                    {'kind':'project.upsert','data':{'id':'p','title':'Fixture'}},
                    {'kind':'note.upsert','data':{'id':'n','title':'Actual note','body':'  [[Other]]\nBody\n'}},
                    {'kind':'relation.upsert','data':{'id':'r','source_type':'note','source_id':'n','target_type':'project','target_id':'p','kind':'part_of'}},
                    {'kind':'map.position','data':{'type':'note','id':'n','x':125,'y':-40}},
                ]}
                self.assertEqual(client.post('/api/v1/commands',json=payload).status_code,403)
                result=client.post('/api/v1/commands',json=payload,headers=headers)
                self.assertEqual(result.status_code,200,result.text)
                exported=client.get('/api/v1/export').json()['workspace']
                self.assertEqual(exported['notes'][0]['body'],'  [[Other]]\nBody\n')
                self.assertEqual(exported['relations'][0]['target_id'],'p')
                self.assertEqual(exported['mapPositions'][0]['x'],125)
                backup=client.post('/api/v1/backup',headers=headers)
                self.assertEqual(backup.status_code,200,backup.text)
                backup_files=list(app.state.storage.core.BACKUP_DIR.glob('*.sqlite3'))
                self.assertTrue(backup_files)
                verified=False
                for backup_path in backup_files:
                    with sqlite3.connect(backup_path) as conn:
                        try:
                            if conn.execute('SELECT body FROM ws_notes WHERE id=?',('n',)).fetchone()==('  [[Other]]\nBody\n',):
                                self.assertEqual(conn.execute('SELECT count(*) FROM ws_relations').fetchone()[0],1)
                                self.assertEqual(conn.execute('SELECT count(*) FROM ws_map_positions').fetchone()[0],1)
                                verified=True
                        except sqlite3.OperationalError:
                            continue
                self.assertTrue(verified,'A complete backup must include the saved graph')
                guest=TestClient(app,base_url='http://127.0.0.1')
                self.assertEqual(guest.get('/api/v1/export').status_code,401)
                self.assertEqual(guest.post('/api/v1/commands',json=payload,headers=headers).status_code,401)


if __name__=='__main__':
    unittest.main()
