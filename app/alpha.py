"""Persistent ALPHA conversation, structured output and observable read-only Codex bridge."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse
from .codex_history import CodexHistory, HistoryUnavailable

WEB = Path(__file__).resolve().parents[1] / 'web_workspace'
DEFAULT_WORKSPACE = Path.home() / 'Workspace/Projekte/Alpha StarNet v1.0'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS ws_alpha_messages (
 id TEXT PRIMARY KEY, role TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
 created_at TEXT NOT NULL, blocks TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS ws_alpha_runs (
 id TEXT PRIMARY KEY, status TEXT NOT NULL, created_at TEXT NOT NULL, finished_at TEXT);
CREATE TABLE IF NOT EXISTS ws_alpha_codex_link (
 id INTEGER PRIMARY KEY CHECK(id=1), thread_id TEXT NOT NULL, title TEXT NOT NULL,
 linked_at TEXT NOT NULL, last_synced TEXT, snapshot TEXT NOT NULL DEFAULT '{}');
'''


def now():
    return datetime.now(timezone.utc).isoformat()


class Alpha:
    def __init__(self, storage, workspace=None):
        self.storage = storage
        self.workspace = Path(workspace or os.environ.get('LIFEOS_ALPHA_WORKSPACE', DEFAULT_WORKSPACE))
        self.event_file = self.workspace / 'Projects/ALPHA/live/events.jsonl'
        self.lock = threading.Lock()
        self.process_lock = threading.Lock()
        self.processes = {}
        self.provider = self.codex
        self.history = CodexHistory()

    def initialize(self):
        with self.storage.core.database() as conn:
            exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='ws_alpha_codex_link'").fetchone()
        if not exists and self.storage.db.exists():
            self.storage.core.create_backup('manual')
        with self.storage.core.database() as conn:
            conn.executescript(SCHEMA)
            conn.execute("UPDATE ws_alpha_runs SET status='interrupted',finished_at=? WHERE status='running'", (now(),))
            conn.execute("UPDATE ws_alpha_messages SET status='error',body=? WHERE status='running'",
                         ('Ответ прерван перезапуском сервера. Сообщение сохранено; автоматического повторного запроса не было.',))

    def event(self, kind, title, detail=''):
        if not self.event_file.parent.is_dir():
            return
        row = dict(time=now(), kind=kind, title=title, detail=str(detail)[:20000])
        try:
            with self.event_file.open('a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
        except OSError:
            pass

    def linked_thread(self):
        with self.storage.core.database() as conn:
            row = conn.execute('SELECT thread_id,title,linked_at,last_synced FROM ws_alpha_codex_link WHERE id=1').fetchone()
        if not row:
            return None
        return {**dict(row), 'can_send': False, 'mode': 'saved-history-mirror',
                'open_url': 'codex://threads/' + row['thread_id']}

    def link_thread(self, thread_id):
        snapshot = self.history.read(thread_id, force=True)
        self.storage.core.ensure_daily_backup()
        with self.storage.core.database() as conn:
            conn.execute("INSERT INTO ws_alpha_codex_link(id,thread_id,title,linked_at,last_synced,snapshot) VALUES(1,?,?,?,?,?) "
                         "ON CONFLICT(id) DO UPDATE SET thread_id=excluded.thread_id,title=excluded.title,"
                         "linked_at=excluded.linked_at,last_synced=excluded.last_synced,snapshot=excluded.snapshot",
                         (thread_id, snapshot['title'], now(), snapshot['synced_at'], json.dumps(snapshot, ensure_ascii=False)))
        self.event('result', 'Разговор Codex связан с Life OS',
                   'ID: ' + thread_id + '. Обновляемая сохранённая история; продолжение через тот же чат Codex. Прямая отправка из Life OS не включена.')
        return self.linked_thread()

    def linked_history(self, cursor=None):
        link = self.linked_thread()
        if not link:
            raise ValueError('Разговор Codex ещё не связан')
        try:
            result = self.history.read(link['thread_id'], cursor=cursor)
            if not cursor:
                with self.storage.core.database() as conn:
                    conn.execute('UPDATE ws_alpha_codex_link SET title=?,last_synced=?,snapshot=? WHERE id=1 AND thread_id=?',
                                 (result['title'], result['synced_at'], json.dumps(result, ensure_ascii=False), link['thread_id']))
            return result
        except HistoryUnavailable as exc:
            if cursor:
                raise
            with self.storage.core.database() as conn:
                row = conn.execute('SELECT snapshot FROM ws_alpha_codex_link WHERE id=1 AND thread_id=?', (link['thread_id'],)).fetchone()
            cached = json.loads(row['snapshot']) if row else {}
            if not cached.get('thread_id'):
                raise
            return {**cached, 'stale': True, 'error': str(exc)}

    def documents(self):
        sources = {
            'project': ('Проект ALPHA', self.workspace / 'Projects/ALPHA/README.md'),
            'identity': ('Роль и образ', self.workspace / 'Crew/alpha-identity.md'),
            'dossier': ('Досье и архитектура', self.workspace / 'Projects/ALPHA/DOSSIER.md'),
            'state': ('Состояние и настройка', self.workspace / 'Projects/ALPHA/STATE.md'),
            'skill': ('Будущий скилл', self.workspace / 'Projects/ALPHA/SKILL_SPEC.md'),
            'voice': ('Аватар, голос и dashboard', self.workspace / 'Projects/ALPHA/VOICE_AND_DASHBOARD.md'),
            'sources': ('Источники', self.workspace / 'Projects/ALPHA/SOURCES.md'),
            'implementation': ('Реализация в Life OS', WEB.parent / 'docs/ALPHA_WORKSPACE.md'),
        }
        return {key: (title, path) for key, (title, path) in sources.items() if path.is_file()}

    def activity(self):
        if not self.event_file.exists():
            return []
        rows = []
        try:
            # Bound both bytes read and number of visible events.
            with self.event_file.open('rb') as f:
                f.seek(max(0, self.event_file.stat().st_size - 1_000_000))
                lines = f.read().decode('utf-8', errors='replace').splitlines()
            for line in lines[-150:]:
                try:
                    x = json.loads(line)
                    rows.append({k: x.get(k, '') for k in ('time', 'kind', 'title', 'detail')})
                except ValueError:
                    pass
        except OSError:
            pass
        return rows

    def state(self):
        with self.storage.core.database() as conn:
            rows = conn.execute('SELECT * FROM (SELECT rowid,* FROM ws_alpha_messages ORDER BY rowid DESC LIMIT 100) ORDER BY rowid').fetchall()
            messages = [dict(id=r['id'], role=r['role'], body=r['body'], status=r['status'],
                             created_at=r['created_at'], blocks=json.loads(r['blocks'])) for r in rows]
            running = conn.execute("SELECT id FROM ws_alpha_runs WHERE status='running'").fetchone()
        return dict(protocol='alpha-message-v1', messages=messages,
                    running=running['id'] if running else None,
                    codex_installed=bool(shutil.which('codex')), mode='read-only',
                    workspace_available=self.workspace.is_dir(), linked=self.linked_thread())

    def submit(self, body):
        if not isinstance(body, dict) or set(body) - {'id', 'body', 'include_context', 'date'}:
            raise ValueError('Ожидаются id, body, include_context и date')
        ident, text = body.get('id'), body.get('body')
        try:
            uuid.UUID(ident)
        except (ValueError, TypeError, AttributeError):
            raise ValueError('Некорректный идентификатор сообщения')
        if not isinstance(text, str) or not text.strip() or len(text) > 12000:
            raise ValueError('Сообщение должно содержать от 1 до 12000 символов')
        if not isinstance(body.get('include_context', False), bool):
            raise ValueError('Некорректный флаг контекста')
        selected_date = body.get('date') or self.storage.core.today_iso()
        from datetime import date
        if not isinstance(selected_date, str) or date.fromisoformat(selected_date).isoformat() != selected_date:
            raise ValueError('Некорректная дата')
        with self.storage.core.database() as conn:
            old = conn.execute('SELECT body FROM ws_alpha_messages WHERE id=?', (ident,)).fetchone()
            if old:
                if old['body'] != text.strip():
                    raise ValueError('Этот ID уже принадлежит другому сообщению')
                return {'id': ident, 'replayed': True}
        if not self.lock.acquire(blocking=False):
            return None
        try:
            self.storage.core.ensure_daily_backup()
            with self.storage.core.database() as conn:
                conn.execute('INSERT INTO ws_alpha_messages(id,role,body,status,created_at) VALUES(?,?,?,?,?)',
                             (ident, 'user', text.strip(), 'done', now()))
                conn.execute('INSERT INTO ws_alpha_messages(id,role,body,status,created_at) VALUES(?,?,?,?,?)',
                             ('reply-' + ident, 'assistant', '', 'running', now()))
                conn.execute('INSERT INTO ws_alpha_runs(id,status,created_at) VALUES(?,?,?)', (ident, 'running', now()))
            # Explicitly selected context is read-only and never modifies Life OS objects.
            context = self.context(selected_date) if body.get('include_context') else None
            self.event('command', 'ALPHA формирует ответ через Codex', 'Режим чтения. Личные данные Life OS включены: ' + ('да' if context else 'нет'))
            threading.Thread(target=self.respond, args=(ident, context), daemon=True).start()
            return {'id': ident, 'replayed': False}
        except Exception:
            self.lock.release()
            raise

    def context(self, day):
        s = self.storage.state(day)
        return {'date': day, 'focus': s.get('focus'), 'projects': s.get('projects', []),
                'habits': s.get('habits', []), 'day': s.get('days', {}).get(day),
                'review': s.get('reviews', {}).get(day)}

    def respond(self, ident, context):
        try:
            data = self.provider(ident, context)
            if not isinstance(data, dict) or set(data) != {'reply', 'decisions', 'results', 'next_actions'}:
                raise ValueError('Неверный формат ответа Codex')
            if not isinstance(data['reply'], str) or not data['reply'].strip() or len(data['reply']) > 40000:
                raise ValueError('Пустой или слишком большой ответ Codex')
            blocks = []
            for key, kind in [('decisions', 'decision'), ('results', 'result'), ('next_actions', 'next_action')]:
                items = data[key]
                if not isinstance(items, list) or len(items) > 12 or any(not isinstance(x, str) or len(x) > 4000 for x in items):
                    raise ValueError('Неверный формат разделов Codex')
                blocks.extend(dict(kind=kind, body=x, status='proposed' if kind != 'result' else 'reported') for x in items)
            with self.storage.core.database() as conn:
                run = conn.execute('SELECT status FROM ws_alpha_runs WHERE id=?', (ident,)).fetchone()
                if run and run['status'] == 'cancelled':
                    return
                conn.execute("UPDATE ws_alpha_messages SET body=?,blocks=?,status='done' WHERE id=?",
                             (data['reply'], json.dumps(blocks, ensure_ascii=False), 'reply-' + ident))
                conn.execute("UPDATE ws_alpha_runs SET status='done',finished_at=? WHERE id=?", (now(), ident))
            self.event('result', 'Ответ ALPHA сохранён', 'Сообщение и структурированные разделы записаны в SQLite. Изменения проектов не выполнялись.')
        except Exception as e:
            # Never leak provider stderr, environment, auth state or hidden reasoning.
            message = str(e) if isinstance(e, ValueError) else 'Codex не ответил. Проверь вход Codex CLI и подключение к сети. Автоматического повтора нет.'
            with self.storage.core.database() as conn:
                run = conn.execute('SELECT status FROM ws_alpha_runs WHERE id=?', (ident,)).fetchone()
                if run and run['status'] != 'cancelled':
                    conn.execute("UPDATE ws_alpha_messages SET status='error',body=? WHERE id=?", (message, 'reply-' + ident))
                    conn.execute("UPDATE ws_alpha_runs SET status='error',finished_at=? WHERE id=?", (now(), ident))
            self.event('error', 'Ответ ALPHA не завершён', message)
        finally:
            self.lock.release()

    def cancel(self, ident):
        with self.storage.core.database() as conn:
            conn.execute("UPDATE ws_alpha_runs SET status='cancelled',finished_at=? WHERE id=? AND status='running'", (now(), ident))
            conn.execute("UPDATE ws_alpha_messages SET status='error',body=? WHERE id=? AND status='running'",
                         ('Ответ остановлен Commander.', 'reply-' + ident))
        with self.process_lock:
            process = self.processes.get(ident)
            if process and process.poll() is None:
                process.terminate()
        self.event('result', 'Генерация ответа остановлена')

    def codex(self, ident, context):
        executable = shutil.which('codex')
        if not executable:
            raise ValueError('Codex CLI не найден. Этот чат не подключён к модели.')
        with self.storage.core.database() as conn:
            rows = conn.execute("SELECT role,body FROM ws_alpha_messages WHERE status='done' ORDER BY rowid DESC LIMIT 24").fetchall()
        identity = self.workspace / 'Crew/alpha-identity.md'
        profile = identity.read_text()[:9000] if identity.exists() else 'ALPHA — правая рука Commander. Общайся на русском.'
        implementation = WEB.parent / 'docs/ALPHA_WORKSPACE.md'
        profile += '\nДокумент текущей реализации (источник, не память о выполненных действиях):\n' + (implementation.read_text()[:9000] if implementation.is_file() else '')
        prompt = ('Ты ALPHA в Life OS. Это отдельный диалог, история передана ниже. '
                  'Отвечай по данному контексту, не используй инструменты и не выполняй команды. '
                  'Ты в режиме чтения: решения и следующие шаги — предложения, а не выполненные действия. '
                  'Не выдумывай доступ к этому чату Codex, файлам, памяти, выполненным операциям или инструментальным проверкам. '
                  'Пиши естественно, по-русски. Соблюдай JSON schema.\nПрофиль:\n' + profile +
                  '\nИстория:\n' + json.dumps([dict(r) for r in reversed(rows)], ensure_ascii=False) +
                  '\nВыбранный контекст Life OS:\n' + json.dumps(context, ensure_ascii=False))
        command = [executable, 'exec', '--ignore-user-config', '--ephemeral', '--json',
                   '--skip-git-repo-check', '--sandbox', 'read-only', '-C', str(self.workspace if self.workspace.is_dir() else WEB.parent),
                   '--output-schema', str(Path(__file__).with_name('alpha-response.schema.json'))]
        for feature in ('shell_tool', 'apps', 'browser_use', 'computer_use', 'plugins', 'multi_agent', 'goals', 'image_generation', 'view_image', 'sleep_tool'):
            command.extend(['--disable', feature])
        command.append('-')
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   text=True, cwd=WEB.parent, env={k: v for k, v in os.environ.items() if k not in ('OPENAI_API_KEY',)})
        with self.process_lock:
            self.processes[ident] = process
            with self.storage.core.database() as conn:
                run = conn.execute('SELECT status FROM ws_alpha_runs WHERE id=?', (ident,)).fetchone()
                if run and run['status'] == 'cancelled':
                    process.terminate()
        try:
            stdout, _ = process.communicate(prompt, timeout=150)
            if process.returncode:
                raise RuntimeError('provider failed')
            final = None
            for line in stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                item = event.get('item', {})
                if event.get('type') == 'item.completed' and item.get('type') == 'agent_message':
                    final = item.get('text')
            if not final:
                raise ValueError('Codex завершился без сообщения. Ответ не подменён.')
            return json.loads(final)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise ValueError('Codex не ответил за 150 секунд. Сообщение сохранено; повтор не запускался.')
        finally:
            with self.process_lock:
                self.processes.pop(ident, None)


def routes(alpha):
    router = APIRouter(prefix='/api/v1/alpha')

    @router.get('/state')
    def state(): return alpha.state()

    @router.get('/codex/history')
    def linked_history(cursor: str | None = None):
        try:
            return alpha.linked_history(cursor)
        except ValueError as exc:
            return JSONResponse({'error': str(exc)}, 422)
        except HistoryUnavailable as exc:
            return JSONResponse({'error': str(exc)}, 503)

    @router.post('/codex/link')
    async def link_thread(request: Request):
        try:
            data = await request.json()
            if not isinstance(data, dict) or set(data) != {'thread_id'}:
                raise ValueError('Ожидается только thread_id')
            from starlette.concurrency import run_in_threadpool
            return await run_in_threadpool(alpha.link_thread, data['thread_id'])
        except (ValueError, TypeError) as exc:
            return JSONResponse({'error': str(exc)}, 422)
        except HistoryUnavailable as exc:
            return JSONResponse({'error': str(exc)}, 503)

    @router.get('/context')
    def documents():
        return {'documents': [{'id': key, 'title': title, 'path': str(path)} for key, (title, path) in alpha.documents().items()]}

    @router.get('/context/{key}')
    def document(key: str):
        item = alpha.documents().get(key)
        if not item:
            return JSONResponse({'error': 'Документ не найден'}, 404)
        title, path = item
        return {'title': title, 'path': str(path), 'body': path.read_text(encoding='utf-8')[:80000]}

    @router.get('/activity')
    def activity(): return {'events': alpha.activity()}

    @router.post('/messages')
    async def messages(request: Request):
        try:
            result = alpha.submit(await request.json())
            return JSONResponse(result, 202) if result else JSONResponse({'error': 'ALPHA уже отвечает. Дождись ответа или останови его.'}, 409)
        except (ValueError, TypeError) as e:
            return JSONResponse({'error': str(e)}, 422)

    @router.post('/runs/{ident}/cancel')
    def cancel(ident: str):
        alpha.cancel(ident)
        return {'ok': True}

    return router
