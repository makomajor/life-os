"""One authenticated server for the new workspace and the existing Life OS UI."""
from __future__ import annotations

import io
import json
import secrets
import sqlite3
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date
from email.message import Message
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import ValidationError as ModelError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ownership import DatabaseLease
from .server_auth import Auth, COOKIE
from .server_commands import apply, Conflict
from .server_storage import Storage
from .alpha import Alpha, routes as alpha_routes

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web_workspace"


def create_app(database: Path, *, backups: Path | None = None, auth_path: Path | None = None):
    storage = Storage(database, backups)
    auth = Auth(storage, auth_path or Path(str(storage.db) + ".auth.json"))
    alpha = Alpha(storage)

    @asynccontextmanager
    async def lifespan(app):
        with DatabaseLease(storage.db):
            # A full pre-upgrade SQLite backup includes all legacy data.
            if storage.db.exists():
                with sqlite3.connect(storage.db) as source:
                    workspace_exists = source.execute("SELECT 1 FROM sqlite_master WHERE name='ws_meta'").fetchone()
                if not workspace_exists:
                    storage.core.create_backup("manual")
            storage.initialize()
            alpha.initialize()
            with storage.core.database() as conn:
                conn.execute("UPDATE ws_meta SET revision=revision+1 WHERE id=1")
            try:
                yield
            finally:
                alpha.history.close()

    app = FastAPI(title="Life OS", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.storage = storage
    app.state.auth = auth
    app.state.alpha = alpha
    app.include_router(alpha_routes(alpha))
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    def error(text, code=400):
        return JSONResponse({"error": text}, status_code=code)

    def selected_date(request):
        raw = request.query_params.get("date") or storage.core.today_iso()
        value = date.fromisoformat(raw)
        if value.isoformat() != raw:
            raise ValueError("Ungültiges Datum / Неверная дата")
        return raw

    @app.middleware("http")
    async def boundary(request, call_next):
        path = request.url.path
        public = path in {"/api/health", "/auth/status", "/auth/login", "/auth/setup", "/",
                          "/index.html", "/workspace.css", "/workspace.js", "/server-client.js", "/favicon.ico"}
        try:
            session = auth.session(request.cookies.get(COOKIE)) if auth.configured() else None
            if not public and not session:
                return error("Anmeldung erforderlich / Войдите в Life OS", 401)
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                origin = request.headers.get("origin")
                if origin and origin != str(request.base_url).rstrip("/"):
                    return error("Origin nicht erlaubt", 403)
                expected = session["csrf"] if session else auth.bootstrap
                supplied = request.headers.get("x-lifeos-csrf", "")
                if not secrets.compare_digest(supplied, expected):
                    return error("CSRF-Prüfung fehlgeschlagen. Bitte neu laden / Обновите страницу", 403)
                limit = storage.core.MAX_IMPORT_BYTES if path in {"/api/import", "/api/import/preview"} else 2_000_000
                if int(request.headers.get("content-length", "0")) > limit:
                    return error("Anfrage zu groß", 413)
            language_token = storage.core.LANGUAGE.set(storage.core.resolve_language(request.headers.get("x-lifeos-language")))
            try:
                response = await call_next(request)
            finally:
                storage.core.LANGUAGE.reset(language_token)
        except (ValueError, storage.core.ValidationError) as exc:
            return error(str(exc))
        except LookupError as exc:
            return error(str(exc), 404)
        except sqlite3.Error:
            return error("Speichern derzeit nicht möglich. Bitte erneut versuchen / Хранилище недоступно. Повторите попытку", 503)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "SAMEORIGIN" if path == "/alpha" else "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        if path == "/alpha":
            response.headers["Content-Security-Policy"] = response.headers["Content-Security-Policy"].replace("frame-ancestors 'none'", "frame-ancestors 'self'")
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health")
    def health():
        return {**storage.core.health_payload(), "server": "workspace-v1"}

    @app.get("/auth/status")
    def auth_status(request: Request):
        session = auth.session(request.cookies.get(COOKIE)) if auth.configured() else None
        return {"setup_required": not auth.configured(), "authenticated": bool(session),
                "csrf": session["csrf"] if session else auth.bootstrap}

    @app.post("/auth/setup")
    async def setup(request: Request):
        try:
            payload = await request.json()
            if not isinstance(payload, dict):
                return error("JSON-Objekt erwartet", 422)
            auth.setup(payload.get("password"))
        except FileExistsError:
            return error("Passwort bereits eingerichtet / Пароль уже задан", 409)
        except (ValueError, TypeError):
            return error("Passwort: mindestens 10 Zeichen / Пароль: не менее 10 символов")
        return login_response()

    def login_response():
        token, csrf = auth.create_session()
        response = JSONResponse({"ok": True, "csrf": csrf})
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=86400 * 7, path="/")
        # This release binds only loopback HTTP; Secure is required before LAN/TLS.
        return response

    @app.post("/auth/login")
    async def login(request: Request):
        if auth.rate_limited():
            return error("Zu viele Versuche. Eine Minute warten / Подождите минуту", 429)
        payload = await request.json()
        if not isinstance(payload, dict):
            return error("JSON-Objekt erwartet", 422)
        password = payload.get("password", "")
        if not isinstance(password, str) or len(password) > 1000 or not auth.verify(password):
            auth.failures.append(time.monotonic())
            return error("Passwort falsch / Неверный пароль", 401)
        auth.failures.clear()
        return login_response()

    @app.post("/auth/logout")
    def logout(request: Request):
        auth.logout(request.cookies.get(COOKIE))
        r = JSONResponse({"ok": True})
        r.delete_cookie(COOKIE)
        return r

    @app.get("/api/v1/today")
    def today(request: Request):
        day = selected_date(request)
        return storage.core.dashboard_payload(day)

    @app.get("/api/v1/state")
    def workspace(request: Request):
        return storage.state(selected_date(request))

    @app.post("/api/v1/commands")
    async def commands(request: Request):
        body = await request.body()
        if len(body) > 2_000_000:
            return error("Anfrage zu groß", 413)
        try:
            payload = json.loads(body)
            return await run_in_threadpool(apply, storage, payload)
        except (ModelError, ValueError, storage.core.ValidationError) as exc:
            return error(str(exc), 422)
        except LookupError as exc:
            return error(str(exc), 404)
        except Conflict as exc:
            return error(str(exc), 409)

    @app.get("/api/v1/export")
    def export(request: Request):
        with storage.core.BACKUP_LOCK:
            return {"format": "life-os-workspace-v1", "workspace": storage.state(selected_date(request), full_history=True),
                    "legacy": storage.core.export_json_payload()}

    @app.post("/api/v1/backup")
    def backup():
        return storage.core.create_backup("manual")

    @app.get("/")
    @app.get("/index.html")
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/workspace.css")
    @app.get("/workspace.js")
    @app.get("/server-client.js")
    @app.get("/legacy-auth.js")
    def assets(request: Request):
        return FileResponse(WEB / request.url.path.lstrip("/"))

    @app.get("/alpha")
    @app.get("/alpha-activity")
    @app.get("/alpha-companion")
    def alpha_page():
        return FileResponse(WEB / "alpha.html")

    @app.get("/alpha.js")
    @app.get("/alpha.css")
    @app.get("/alpha-avatar.png")
    @app.get("/alpha-avatar3d.js")
    @app.get("/alpha-avatar.glb")
    def alpha_asset(request: Request):
        return FileResponse(WEB / request.url.path.lstrip("/"),
                            media_type="model/gltf-binary" if request.url.path.endswith(".glb") else None)

    @app.api_route("/{path:path}", methods=["GET", "HEAD", "POST", "PATCH", "DELETE"])
    async def legacy(request: Request, path: str):
        body = await request.body()
        limit = storage.core.MAX_IMPORT_BYTES if request.url.path in {"/api/import", "/api/import/preview"} else 2_000_000
        if len(body) > limit:
            return error("Anfrage zu groß", 413)
        # Legacy pages use relative URLs against their original API; all routes
        # remain inside the same authenticated boundary.
        return await run_in_threadpool(legacy_response, storage, request.method,
                                      request.url.path, request.url.query, dict(request.headers), body)

    return app


def legacy_response(storage, method, path, query, headers, body):
    core = storage.core
    class Handler(core.LifeOSHandler):
        def send_response(self, status, message=None):
            self.status = status
        def send_header(self, key, value):
            if key.lower() != "content-length":
                self.response_headers[key] = value
        def end_headers(self):
            pass
    handler = object.__new__(Handler)
    handler.status, handler.response_headers = 200, {}
    handler.command, handler.request_version = method, "HTTP/1.1"
    handler.requestline = f"{method} {path} HTTP/1.1"
    handler.client_address = ("127.0.0.1", 0)
    handler.headers = Message()
    for k, v in headers.items():
        handler.headers[k] = v
    handler.rfile, handler.wfile = io.BytesIO(body), io.BytesIO()
    handler.path = ("/index.html" if path in {"/legacy", "/legacy/"} else path) + ("?" + query if query else "")
    with core.BACKUP_LOCK:
        # JSON legacy replacement has no knowledge of project/occurrence IDs.
        if path == "/api/import" and method == "POST":
            with core.database() as conn:
                occupied = sum(conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                               for t in ("ws_projects", "ws_occurrences", "ws_inbox", "ws_reviews"))
            if occupied:
                return JSONResponse({"error": "Workspace-Daten vorhanden. Für vollständige Wiederherstellung eine SQLite-Sicherung verwenden. / Для восстановления используйте полную SQLite-копию."}, 409)
        if path.endswith("/restore") and method == "POST":
            with core.database() as conn:
                active = conn.execute("SELECT 1 FROM ws_alpha_runs WHERE status='running' LIMIT 1").fetchone()
            if active:
                return JSONResponse({"error": "Bitte zuerst ALPHA stoppen / Сначала остановите ответ ALPHA"}, 409)
            # Don't silently drop new tables when restoring an old backup.
            import sqlite3
            source = core.backup_path(path.split("/")[-2])
            with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as conn:
                has_workspace = conn.execute("SELECT 1 FROM sqlite_master WHERE name='ws_meta'").fetchone()
            if not has_workspace:
                return JSONResponse({"error": "Diese Sicherung enthält keine Workspace-Daten. Bitte separat migrieren."}, 409)
        token = core.LANGUAGE.set("de")
        try:
            getattr(handler, "do_" + method)()
        finally:
            core.LANGUAGE.reset(token)
        if method not in {"GET", "HEAD"} and handler.status < 400:
            storage.initialize()
            if path.endswith("/restore"):
                Alpha(storage).initialize()
            with core.database() as conn:
                conn.execute("UPDATE ws_meta SET revision=revision+1 WHERE id=1")
                if path.endswith("/restore"):
                    conn.execute("UPDATE ws_meta SET generation=? WHERE id=1", (str(uuid.uuid4()),))
                    conn.execute("DELETE FROM ws_sessions")
                elif path == "/api/import":
                    conn.execute("DELETE FROM ws_identity")
                    conn.execute("DELETE FROM ws_receipts")
                    conn.execute("UPDATE ws_meta SET generation=? WHERE id=1", (str(uuid.uuid4()),))
    output = handler.wfile.getvalue()
    if path in {"/legacy", "/legacy/"} and handler.status == 200:
        output = output.replace(b"<head>", b'<head><script src="/legacy-auth.js"></script>', 1)
    return Response(output, status_code=handler.status, headers=handler.response_headers)
