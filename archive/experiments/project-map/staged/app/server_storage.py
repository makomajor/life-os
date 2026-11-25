"""Per-application legacy adapter and transactional workspace storage.

No module-global database path is switched while requests are in flight.
"""
from __future__ import annotations

import contextvars
import importlib.util
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path


class OwnedConnection(sqlite3.Connection):
    """Legacy helpers may commit; the outer command owns the real commit."""
    def commit(self):
        pass


SCHEMA = """
CREATE TABLE IF NOT EXISTS ws_meta (
 id INTEGER PRIMARY KEY CHECK(id=1), space TEXT NOT NULL, generation TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 0, focus TEXT, focus_override INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS ws_projects (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, outcome TEXT NOT NULL, status TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ws_tasks (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES ws_projects(id), title TEXT NOT NULL,
 scheduled TEXT, done INTEGER NOT NULL DEFAULT 0, done_on TEXT);
CREATE TABLE IF NOT EXISTS ws_identity (
 id TEXT PRIMARY KEY, legacy_id INTEGER UNIQUE REFERENCES items(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS ws_occurrences (
 date TEXT NOT NULL, entity TEXT NOT NULL, snapshot TEXT NOT NULL,
 PRIMARY KEY(date,entity));
CREATE TABLE IF NOT EXISTS ws_inbox (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, state TEXT NOT NULL, project TEXT REFERENCES ws_projects(id));
CREATE TABLE IF NOT EXISTS ws_reviews (date TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ws_receipts (
 id TEXT PRIMARY KEY, request_hash TEXT NOT NULL, revision INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ws_history (
 seq INTEGER PRIMARY KEY AUTOINCREMENT, operation TEXT NOT NULL, date TEXT NOT NULL,
 commands TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ws_sessions (
 hash TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ws_notes (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
 archived INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ws_relations (
 id TEXT PRIMARY KEY, source_type TEXT NOT NULL, source_id TEXT NOT NULL,
 target_type TEXT NOT NULL, target_id TEXT NOT NULL, kind TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(source_type,source_id,target_type,target_id,kind));
CREATE TABLE IF NOT EXISTS ws_map_positions (
 entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, x REAL NOT NULL, y REAL NOT NULL,
 PRIMARY KEY(entity_type,entity_id));
"""


class Storage:
    def __init__(self, db: Path, backups: Path | None = None):
        self.db = Path(db).resolve()
        name = f"app._lifeos_{uuid.uuid4().hex}"
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name("lifeos.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.DB_PATH = self.db
        module.BACKUP_DIR = Path(backups or self.db.parent / "backups").resolve()
        self.core = module
        self.bound = contextvars.ContextVar(name + "_connection", default=None)
        original = module.database

        @contextmanager
        def database():
            active = self.bound.get()
            if active is not None:
                yield active
            else:
                with original() as conn:
                    yield conn
        module.database = database

    def initialize(self):
        self.core.init_db()
        with self.core.database() as conn:
            conn.executescript(SCHEMA)
            conn.execute("INSERT OR IGNORE INTO ws_meta(id,space,generation) VALUES(1,?,?)",
                         (str(uuid.uuid4()), str(uuid.uuid4())))

    @contextmanager
    def transaction(self):
        with self.core.BACKUP_LOCK:
            conn = sqlite3.connect(self.db, timeout=10, factory=OwnedConnection)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("BEGIN IMMEDIATE")
            token = self.bound.set(conn)
            try:
                yield conn
                conn.execute("COMMIT")
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            finally:
                self.bound.reset(token)
                conn.close()

    def meta(self, conn):
        return dict(conn.execute("SELECT * FROM ws_meta WHERE id=1").fetchone())

    def shared_id(self, conn, legacy_id: int):
        row = conn.execute("SELECT id FROM ws_identity WHERE legacy_id=?", (legacy_id,)).fetchone()
        if row:
            return row[0]
        # Deterministic reads don't insert identity rows.
        return str(uuid.uuid5(uuid.UUID(self.meta(conn)["space"]), f"item:{legacy_id}"))

    def legacy_id(self, conn, shared: str):
        row = conn.execute("SELECT legacy_id FROM ws_identity WHERE id=?", (shared,)).fetchone()
        if row and row[0] is not None:
            return row[0]
        namespace = uuid.UUID(self.meta(conn)["space"])
        for item in conn.execute("SELECT id FROM items WHERE id NOT IN (SELECT legacy_id FROM ws_identity WHERE legacy_id IS NOT NULL)"):
            if str(uuid.uuid5(namespace, f"item:{item[0]}")) == shared:
                return item[0]
        raise LookupError("Element nicht gefunden / Элемент не найден")

    def habit(self, conn, item):
        md = item["metadata"]
        phase = md.get("workspace_phase") or {"morning": "Morgen", "evening": "Abend"}.get(item["time_of_day"], "Tag")
        return {"id": self.shared_id(conn, item["id"]), "title": item["name"], "phase": phase,
                "cue": md.get("cue", ""), "minimum": md.get("minimum", ""),
                "duration": md.get("workspace_duration", ""), "days": (item.get("weekdays") or []) if item["frequency"] == "weekdays" else list(range(7)) if item["frequency"] != "none" else [],
                "archived": item["status"] == "archived", "kind": item["type"],
                "frequency": item["frequency"]}

    def entries(self, conn, day):
        payload = self.core.dashboard_payload(day)
        entries = {}
        for task in payload["tasks"]:
            h = self.habit(conn, task)
            entries[h["id"]] = {**h, "status": task["state"], "note": ""}
        for row in conn.execute("SELECT entity,snapshot FROM ws_occurrences WHERE date=?", (day,)):
            entries[row["entity"]] = json.loads(row["snapshot"])
        facts = self.core.log_rows(conn, log_date=day)
        for entry in entries.values():
            try:
                lid = self.legacy_id(conn, entry["id"])
            except LookupError:
                continue
            fact = next((x for x in facts if x["item_id"] == lid and x["type"] in self.core.TASK_STATE_LOG_TYPES), None)
            entry["status"] = "pending" if not fact else "done" if fact["type"] in self.core.DONE_TYPES else "skipped"
            entry["note"] = fact.get("notes") or "" if fact else ""
        return list(entries.values())

    def snapshot_day(self, conn, day):
        for entry in self.entries(conn, day):
            conn.execute("INSERT OR IGNORE INTO ws_occurrences VALUES(?,?,?)",
                         (day, entry["id"], json.dumps(entry, ensure_ascii=False)))

    def ensure_backup(self):
        # Workspace projects can exist before any legacy item has been created.
        with self.core.BACKUP_LOCK:
            stamp = self.core.datetime.now().strftime("%Y%m%d")
            if not list(self.core.BACKUP_DIR.glob(f"life-auto-{stamp}-*.sqlite3")):
                self.core.create_backup("automatic")
                self.core.prune_automatic_backups()

    @contextmanager
    def read_transaction(self):
        with self.core.database() as conn:
            conn.execute("BEGIN")
            token = self.bound.set(conn)
            try:
                yield conn
            finally:
                self.bound.reset(token)

    def state(self, day: str, *, full_history=False):
        with self.read_transaction() as conn:
            meta = self.meta(conn)
            projects = []
            for row in conn.execute("SELECT * FROM ws_projects ORDER BY created_at,id"):
                p = dict(row)
                p["tasks"] = [{"id": t["id"], "title": t["title"], "scheduled": t["scheduled"],
                               "done": bool(t["done"]), "doneAt": t["done_on"]}
                              for t in conn.execute("SELECT * FROM ws_tasks WHERE project_id=? ORDER BY rowid", (p["id"],))]
                projects.append(p)
            items = self.core.item_rows(conn, status="all")
            habits = [self.habit(conn, i) for i in items if i["type"] in {"routine", "supplement"}]
            # Ordinary navigation loads one week, irrespective of years of use.
            lower = (date.fromisoformat(day) - timedelta(days=6)).isoformat()
            bounds = () if full_history else (lower, day)
            where = "" if full_history else " WHERE date BETWEEN ? AND ?"
            dates = {row[0] for row in conn.execute("SELECT DISTINCT date FROM ws_occurrences" + where, bounds)}
            where = "" if full_history else " AND log_date BETWEEN ? AND ?"
            dates.update(row[0] for row in conn.execute("SELECT DISTINCT log_date FROM logs WHERE type IN ('routine_done','routine_skipped','action_done','action_skipped','supplement_taken','supplement_skipped')" + where, bounds))
            dates.add(day)
            daily = {d: {"entries": self.entries(conn, d), "selected": None} for d in sorted(dates)}
            old_focus = self.core.focus_goal([i for i in items if i["type"] == "goal" and i["status"] == "active"])
            return {"version": 1, "space": meta["space"], "generation": meta["generation"],
                    "revision": meta["revision"], "focus": meta["focus"],
                    "focusOverride": bool(meta["focus_override"]),
                    "legacyFocus": {"id": f"legacy-goal-{old_focus['id']}", "title": old_focus["name"], "outcome": old_focus.get("notes") or ""} if old_focus else None,
                    "projects": projects, "habits": habits,
                    "notes": [{**dict(r), "archived": bool(r["archived"])}
                              for r in conn.execute("SELECT * FROM ws_notes ORDER BY created_at,id")],
                    "relations": [dict(r) for r in conn.execute("SELECT * FROM ws_relations ORDER BY created_at,id")],
                    "mapPositions": [{"type": r["entity_type"], "id": r["entity_id"], "x": r["x"], "y": r["y"]}
                                     for r in conn.execute("SELECT * FROM ws_map_positions ORDER BY entity_type,entity_id")],
                    "inbox": [dict(r) for r in conn.execute("SELECT * FROM ws_inbox ORDER BY rowid DESC")],
                    "days": daily, "reviews": {r["date"]: json.loads(r["data"]) for r in conn.execute("SELECT * FROM ws_reviews")}}
