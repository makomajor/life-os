"""Read-only Codex history adapter. No resume/start/steer calls or rollout edits."""
from __future__ import annotations

import json
import queue
import re
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone


class HistoryUnavailable(RuntimeError):
    pass


def user_text(content):
    text = '\n'.join(x.get('text', '') for x in content if isinstance(x, dict) and x.get('type') == 'text')
    if '<source>transcript_tail_flush</source>' in text:
        return ''  # This item repeats the voice transcript already delivered in prior items.
    match = re.search(r'<realtime_delegation>.*?<input>(.*?)</input>', text, re.S)
    if match:
        text = match.group(1).strip()
    match = re.search(r'<send_user_message_question_reply>\s*(.*?)\s*</send_user_message_question_reply>', text, re.S)
    if match:
        try:
            replies = json.loads(match.group(1))
            text = '\n'.join(str(x['answer']) for x in replies if isinstance(x, dict) and 'answer' in x)
        except (ValueError, TypeError):
            pass
    return text.strip()[:40000]


def public_page(thread, page):
    """Keep only user/assistant text; never expose reasoning, tool payloads or auth."""
    messages = []
    for turn in reversed(page.get('data', [])):
        for item in turn.get('items', []):
            kind = item.get('type')
            if kind not in ('userMessage', 'agentMessage'):
                continue
            body = user_text(item.get('content', [])) if kind == 'userMessage' else item.get('text', '').strip()
            if kind == 'agentMessage':
                body = re.sub(r'^::[a-z][\w-]*(?:\{[^\n]*\})?\s*$', '', body, flags=re.M).strip()
            if not body:
                continue
            stamp = item.get('startedAtMs') or item.get('completedAtMs')
            created = datetime.fromtimestamp(stamp / 1000, timezone.utc).isoformat() if isinstance(stamp, (int, float)) else ''
            messages.append({'id': str(item.get('id', '')), 'role': 'user' if kind == 'userMessage' else 'assistant',
                             'body': body[:40000], 'status': 'done', 'created_at': created, 'blocks': [],
                             'source': 'codex', 'turn_id': turn.get('id'), 'phase': item.get('phase')})
    return {'source': 'codex', 'thread_id': thread['id'], 'title': thread.get('name') or 'Codex',
            'messages': messages, 'next_cursor': page.get('nextCursor'), 'synced_at': datetime.now(timezone.utc).isoformat(),
            'stale': False, 'can_send': False, 'mode': 'saved-history-mirror',
            'open_url': 'codex://threads/' + thread['id']}


class CodexHistory:
    ALLOWED = frozenset(('initialize', 'thread/read', 'thread/turns/list'))

    def __init__(self):
        self.lock = threading.RLock()
        self.process = None
        self.inbox = queue.Queue()
        self.sequence = 0
        self.cache = {}

    def _start(self):
        if self.process and self.process.poll() is None:
            return
        executable = shutil.which('codex')
        if not executable:
            raise HistoryUnavailable('Codex CLI не найден. История недоступна.')
        self.inbox = queue.Queue()
        self.process = subprocess.Popen([executable, '--no-daemon', 'app-server',
                                         '-c', 'features.apps=false', '-c', 'features.plugins=false'],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        text=True, bufsize=1)
        current, inbox = self.process, self.inbox
        def read():
            for line in current.stdout:
                try:
                    inbox.put(json.loads(line))
                except ValueError:
                    pass
            inbox.put(None)
        threading.Thread(target=read, daemon=True).start()
        self._request('initialize', {'clientInfo': {'name': 'lifeos_alpha_history', 'title': 'Life OS ALPHA history', 'version': '1.0'},
                                     'capabilities': {'experimentalApi': True}})
        current.stdin.write('{"method":"initialized","params":{}}\n')
        current.stdin.flush()

    def _request(self, method, params):
        if method not in self.ALLOWED:
            raise ValueError('This adapter is read-only')
        self.sequence += 1
        ident = self.sequence
        self.process.stdin.write(json.dumps({'id': ident, 'method': method, 'params': params}) + '\n')
        self.process.stdin.flush()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                message = self.inbox.get(timeout=max(.01, deadline - time.monotonic()))
            except queue.Empty:
                break
            if message is None:
                break
            if message.get('id') == ident and 'method' not in message:
                if 'error' in message:
                    raise HistoryUnavailable('Codex не вернул историю указанного разговора.')
                return message['result']
        raise HistoryUnavailable('Нет ответа от сервиса истории Codex.')

    def read(self, thread_id, cursor=None, force=False):
        try:
            if str(uuid.UUID(thread_id)) != thread_id:
                raise ValueError()
        except (ValueError, TypeError, AttributeError):
            raise ValueError('Некорректный ID разговора Codex')
        if cursor is not None and (not isinstance(cursor, str) or len(cursor) > 8000):
            raise ValueError('Некорректный курсор истории')
        key = (thread_id, cursor)
        with self.lock:
            cached = self.cache.get(key)
            if not force and cached and time.monotonic() - cached[0] < 4:
                return cached[1]
            try:
                self._start()
                thread = self._request('thread/read', {'threadId': thread_id, 'includeTurns': False})['thread']
                if thread.get('id') != thread_id:
                    raise HistoryUnavailable('Codex вернул другой разговор; связь не изменена.')
                params = {'threadId': thread_id, 'limit': 10, 'sortDirection': 'desc', 'itemsView': 'full'}
                if cursor:
                    params['cursor'] = cursor
                page = self._request('thread/turns/list', params)
                result = public_page(thread, page)
                self.cache[key] = (time.monotonic(), result)
                # Only retain a few cursor pages in process memory.
                if len(self.cache) > 8:
                    self.cache.pop(next(iter(self.cache)))
                return result
            except (HistoryUnavailable, OSError, ValueError, KeyError, TypeError):
                self.close()
                raise HistoryUnavailable('История Codex временно недоступна. Предыдущая копия сохранена; продолжи в приложении Codex.')

    def close(self):
        with self.lock:
            p, self.process = self.process, None
            if not p:
                return
            try:
                p.stdin.close()
                p.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                p.terminate()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=2)
            finally:
                for f in (p.stdout, p.stdin):
                    if f:
                        f.close()
