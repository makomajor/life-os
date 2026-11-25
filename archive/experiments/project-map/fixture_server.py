"""Temporary synthetic browser fixture; never opens the working Life OS database."""
import json
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'staged'))
import uvicorn
from app.server import create_app
from app.server_commands import apply

with tempfile.TemporaryDirectory(prefix='alpha-project-map-') as tmp:
    app = create_app(Path(tmp) / 'fixture.sqlite3')
    storage = app.state.storage
    storage.initialize()
    app.state.auth.setup('synthetic-project-map-2026')
    state = storage.state(storage.core.today_iso())
    commands = [
        {'kind':'project.upsert','data':{'id':'fixture-p1','title':'Карта проекта','outcome':'Временные данные для проверки связей','status':'active'}},
        {'kind':'project.upsert','data':{'id':'fixture-p2','title':'Публикация','outcome':'Связанный проект','status':'later'}},
        {'kind':'task.upsert','data':{'id':'fixture-t1','project':'fixture-p1','title':'Проверить сценарий','done':False}},
        {'kind':'note.upsert','data':{'id':'fixture-n1','title':'Замысел','body':'Настоящая заметка в SQLite. [[Источники]]','archived':False}},
        {'kind':'note.upsert','data':{'id':'fixture-n2','title':'Источники','body':'Исходные материалы и решения.','archived':False}},
        {'kind':'relation.upsert','data':{'id':'fixture-r1','source_type':'note','source_id':'fixture-n1','target_type':'project','target_id':'fixture-p1','kind':'part_of'}},
        {'kind':'relation.upsert','data':{'id':'fixture-r2','source_type':'project','source_id':'fixture-p2','target_type':'project','target_id':'fixture-p1','kind':'depends_on'}},
    ]
    apply(storage, {'operation_id':str(uuid.uuid4()),'space':state['space'],'generation':state['generation'],'expected_revision':state['revision'],'date':storage.core.today_iso(),'commands':commands})
    print('Synthetic project-map fixture: http://localhost:8893/?view=map', flush=True)
    uvicorn.run(app,host='127.0.0.1',port=8893,log_level='warning',access_log=False)
