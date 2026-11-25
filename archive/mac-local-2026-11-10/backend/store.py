import json, os, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from .models import State
ROOT=Path(__file__).resolve().parent.parent
DATA=Path(os.environ.get('LIFE_OS_DATA',ROOT/'data')).resolve()
class Conflict(Exception): pass

def connect():
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    c=sqlite3.connect(DATA/'life-os.sqlite3',timeout=10,isolation_level=None)
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, data TEXT NOT NULL)')
    return c

def read():
    with connect() as c:
        row=c.execute('SELECT data FROM records WHERE id=?',('life-os',)).fetchone()
    return State.model_validate_json(row[0]) if row else State.model_validate_json((ROOT/'seed.json').read_text())

def save(next_state:State,expected:int):
    c=connect()
    try:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT data FROM records WHERE id=?',('life-os',)).fetchone()
        current=State.model_validate_json(row[0]) if row else read()
        if expected!=current.revision: raise Conflict('Neuere Änderungen vorhanden. Bitte neu laden.')
        result=State.model_validate({**next_state.model_dump(),'revision':current.revision+1})
        c.execute('INSERT INTO records VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data',('life-os',result.model_dump_json()))
        c.execute('COMMIT')
        return result
    except Exception:
        if c.in_transaction:c.execute('ROLLBACK')
        raise
    finally:c.close()

def backup():
    state=read()
    path=DATA/'backups'
    path.mkdir(mode=0o700,exist_ok=True)
    name=path/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    name.write_text(state.model_dump_json(indent=2))
    name.chmod(0o600)
    return name
