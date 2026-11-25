"""Local password, revocable server sessions and a per-session CSRF token."""
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import deque
from pathlib import Path

COOKIE = "lifeos_session"


class Auth:
    def __init__(self, storage, path: Path):
        self.storage = storage
        self.path = Path(path)
        self.failures = deque()
        self.bootstrap = secrets.token_urlsafe(32)

    def configured(self):
        return self.path.is_file()

    def setup(self, password):
        if not isinstance(password, str) or not 10 <= len(password) <= 1000:
            raise ValueError("Mindestens 10 Zeichen / Не менее 10 символов")
        salt = secrets.token_hex(16)
        data = {"version": 1, "salt": salt, "hash": self.hash_password(password, salt)}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation prevents concurrent setup from replacing credentials.
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as file:
            json.dump(data, file)
            file.flush()
            os.fsync(file.fileno())

    @staticmethod
    def hash_password(password, salt):
        return hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()

    def verify(self, password):
        if not self.configured():
            return False
        cfg = json.loads(self.path.read_text())
        return hmac.compare_digest(self.hash_password(password, cfg["salt"]), cfg["hash"])

    def rate_limited(self):
        now = time.monotonic()
        while self.failures and now - self.failures[0] > 60:
            self.failures.popleft()
        return len(self.failures) >= 10

    def create_session(self):
        token, csrf = secrets.token_urlsafe(40), secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.storage.core.database() as conn:
            conn.execute("DELETE FROM ws_sessions WHERE expires < ?", (int(time.time()),))
            conn.execute("INSERT INTO ws_sessions VALUES(?,?,?)", (digest, csrf, int(time.time()) + 86400 * 7))
        return token, csrf

    def session(self, token):
        if not token:
            return None
        with self.storage.core.database() as conn:
            return conn.execute("SELECT * FROM ws_sessions WHERE hash=? AND expires>?",
                                (hashlib.sha256(token.encode()).hexdigest(), int(time.time()))).fetchone()

    def logout(self, token):
        if token:
            with self.storage.core.database() as conn:
                conn.execute("DELETE FROM ws_sessions WHERE hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
