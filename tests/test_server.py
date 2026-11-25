import json
import sqlite3
import tempfile
import unittest
import uuid
from datetime import timedelta, date
from pathlib import Path

from fastapi.testclient import TestClient
from app.server import create_app
from app.server_auth import COOKIE


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "life.sqlite3"
        self.app = create_app(self.path)
        self.context = TestClient(self.app, base_url="http://127.0.0.1:8870")
        self.client = self.context.__enter__()
        self.csrf = self.client.get("/auth/status").json()["csrf"]
        result = self.client.post("/auth/setup", json={"password": "synthetic-password-123"}, headers=self.headers())
        self.assertEqual(result.status_code, 200, result.text)
        self.csrf = result.json()["csrf"]
        self.today = self.app.state.storage.core.today_iso()

    def tearDown(self):
        self.context.__exit__(None, None, None)
        self.temp.cleanup()

    def headers(self):
        return {"X-LifeOS-CSRF": self.csrf}

    def state(self):
        r = self.client.get("/api/v1/state", params={"date": self.today})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def envelope(self, commands, state=None):
        s = state or self.state()
        return {"operation_id": str(uuid.uuid4()), "space": s["space"], "generation": s["generation"],
                "expected_revision": s["revision"], "date": self.today, "commands": commands}

    def post(self, envelope):
        return self.client.post("/api/v1/commands", json=envelope, headers=self.headers())

    def command(self, kind, data):
        r = self.post(self.envelope([{"kind": kind, "data": data}]))
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["state"]

    def create_habit(self, title="Ritual"):
        h = {"id": str(uuid.uuid4()), "title": title, "phase": "Morgen", "cue": "Nach Kaffee",
             "minimum": "Eine Minute", "duration": "1 min", "days": list(range(7)), "archived": False}
        self.command("habit.upsert", h)
        return h

    def test_auth_csrf_and_session_revocation(self):
        guest = TestClient(self.app, base_url="http://127.0.0.1:8870")
        for path in ["/api/v1/state", "/api/dashboard", "/api/export.json", "/api/backups", "/legacy"]:
            self.assertEqual(guest.get(path).status_code, 401, path)
        self.assertEqual(self.client.post("/api/v1/commands", json={}).status_code, 403)
        self.assertEqual(self.client.post("/api/v1/commands", json={}, headers={**self.headers(), "Origin": "https://evil.example"}).status_code, 403)
        token = self.client.cookies.get(COOKIE)
        self.assertEqual(self.client.post("/auth/logout", headers=self.headers()).status_code, 200)
        self.assertEqual(guest.get("/api/v1/state", headers={"Cookie": COOKIE + "=" + token}).status_code, 401)
        self.csrf = self.client.get("/auth/status").json()["csrf"]
        self.assertEqual(self.client.post("/auth/login", json=[], headers=self.headers()).status_code, 422)

    def test_projects_focus_tasks_and_durable_reopen(self):
        s = self.command("project.upsert", {"id": "p1", "title": "Eigenes Projekt", "outcome": "Ein Ergebnis", "status": "later"})
        self.command("task.upsert", {"id": "t1", "project": "p1", "title": "Ein Schritt", "scheduled": self.today, "done": True})
        s = self.command("focus.set", {"id": "p1"})
        self.assertEqual(s["focus"], "p1")
        self.assertEqual(s["projects"][0]["tasks"][0]["doneAt"], self.today)
        other = create_app(Path(self.temp.name) / "other.sqlite3")
        with TestClient(other, base_url="http://127.0.0.1") as client:
            self.assertTrue(client.get("/auth/status").json()["setup_required"])
        # Reopen after releasing the ownership lease, no shared module globals.
        cookies = self.client.cookies
        self.context.__exit__(None, None, None)
        self.context = TestClient(create_app(self.path), base_url="http://127.0.0.1", cookies=cookies)
        self.client = self.context.__enter__()
        self.assertEqual(self.state()["projects"][0]["title"], "Eigenes Projekt")

    def test_receipt_replay_conflict_and_transaction_rollback(self):
        initial = self.state()
        e = self.envelope([{"kind": "project.upsert", "data": {"id": "p", "title": "One"}}], initial)
        first = self.post(e)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(self.post(e).json()["applied_revision"], first.json()["applied_revision"])
        self.assertEqual(len(self.state()["projects"]), 1)
        changed = json.loads(json.dumps(e)); changed["commands"][0]["data"]["title"] = "Other"
        self.assertEqual(self.post(changed).status_code, 409)
        stale = self.envelope([{"kind": "focus.set", "data": {"id": None}}], initial)
        self.assertEqual(self.post(stale).status_code, 409)
        bad = self.envelope([{"kind": "project.upsert", "data": {"id": "rollback", "title": "Should rollback"}},
                             {"kind": "task.upsert", "data": {"id": "bad", "title": "Bad", "project": "missing"}}])
        self.assertEqual(self.post(bad).status_code, 422)
        self.assertFalse(any(p["id"] == "rollback" for p in self.state()["projects"]))

    def test_habit_marks_undo_and_historical_definition(self):
        h = self.create_habit("Original")
        s = self.command("occurrence.mark", {"id": h["id"], "date": self.today, "status": "done"})
        self.assertEqual(s["days"][self.today]["entries"][0]["status"], "done")
        self.command("habit.upsert", {**h, "title": "Changed"})
        s = self.state()
        self.assertEqual(s["habits"][0]["title"], "Changed")
        self.assertEqual(s["days"][self.today]["entries"][0]["title"], "Original")
        s = self.command("occurrence.mark", {"id": h["id"], "date": self.today, "status": "pending"})
        self.assertEqual(s["days"][self.today]["entries"][0]["status"], "pending")

    def test_read_is_not_a_write_and_dates_are_validated(self):
        h = self.create_habit()
        def counts():
            with sqlite3.connect(self.path) as c:
                return [c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ["items", "logs", "ws_occurrences", "ws_receipts"]]
        before = counts()
        for _ in range(2):
            self.assertEqual(self.client.get("/api/v1/today", params={"date": self.today}).status_code, 200)
            self.state()
        self.assertEqual(counts(), before)
        self.assertEqual(self.client.get("/api/v1/today?date=2026-99-99").status_code, 400)
        r = self.post(self.envelope([{"kind": "task.upsert", "data": {"id": "t", "project": "p", "title": "T", "scheduled": "2026-99-99"}}]))
        self.assertEqual(r.status_code, 422)

    def test_legacy_access_and_full_sqlite_backup(self):
        self.create_habit()
        old = self.client.get("/legacy")
        self.assertEqual(old.status_code, 200)
        self.assertIn("/legacy-auth.js", old.text)
        r = self.client.post("/api/items", json={"type": "book", "name": "Testbuch"}, headers=self.headers())
        self.assertEqual(r.status_code, 201, r.text)
        r = self.client.post("/api/v1/backup", headers=self.headers())
        self.assertEqual(r.status_code, 200, r.text)
        exported = self.client.get("/api/v1/export").json()
        self.assertEqual(exported["format"], "life-os-workspace-v1")
        self.assertTrue(exported["legacy"]["items"])

    def test_inbox_conversion_and_review(self):
        self.command("project.upsert", {"id": "p", "title": "Project"})
        self.command("inbox.upsert", {"id": "n", "title": "Idea"})
        e = self.envelope([{"kind": "task.upsert", "data": {"id": "from-n", "project": "p", "title": "Idea"}},
                           {"kind": "inbox.upsert", "data": {"id": "n", "title": "Idea", "state": "task", "project": "p"}}])
        self.assertEqual(self.post(e).status_code, 200)
        self.assertEqual(len(self.state()["projects"][0]["tasks"]), 1)
        e = self.envelope([{"kind": "task.remove", "data": {"id": "from-n"}},
                           {"kind": "inbox.upsert", "data": {"id": "n", "title": "Idea", "state": "new"}}])
        self.assertEqual(self.post(e).status_code, 200)
        s = self.command("review.save", {"date": self.today, "change": "One small change"})
        self.assertEqual(s["reviews"][self.today]["change"], "One small change")

    def test_second_owner_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "bereits"):
            with TestClient(create_app(self.path), base_url="http://127.0.0.1"):
                pass

    def test_restore_contains_workspace_and_revokes_sessions(self):
        self.command("project.upsert", {"id": "p", "title": "Before backup"})
        generation = self.state()["generation"]
        backup = self.client.post("/api/v1/backup", headers=self.headers()).json()
        self.command("project.upsert", {"id": "p", "title": "After backup"})
        r = self.client.post(f"/api/backups/{backup['name']}/restore", json={"confirm": True}, headers=self.headers())
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.client.get("/api/v1/state").status_code, 401)
        self.csrf = self.client.get("/auth/status").json()["csrf"]
        r = self.client.post("/auth/login", json={"password": "synthetic-password-123"}, headers=self.headers())
        self.assertEqual(r.status_code, 200, r.text)
        self.csrf = r.json()["csrf"]
        self.assertEqual(self.state()["projects"][0]["title"], "Before backup")
        self.assertNotEqual(self.state()["generation"], generation)

    def test_legacy_interval_survives_edit_and_past_fact_keeps_snapshot(self):
        yesterday = (date.today() - timedelta(days=10)).isoformat()
        r = self.client.post("/api/items", json={"type": "routine", "name": "Old title", "frequency": "interval", "frequency_interval": 2, "start_date": yesterday}, headers=self.headers())
        self.assertEqual(r.status_code, 201, r.text)
        item = r.json()
        r = self.client.post("/api/task-state", json={"item_id": item["id"], "log_date": yesterday, "state": "done"}, headers=self.headers())
        self.assertEqual(r.status_code, 200, r.text)
        habit = self.state()["habits"][0]
        data = {key: habit[key] for key in ["id", "title", "phase", "cue", "minimum", "duration", "days", "archived"]}
        self.command("habit.upsert", {**data, "title": "New title"})
        state = self.state()
        self.assertEqual(state["habits"][0]["frequency"], "interval")
        self.assertNotIn(yesterday, state["days"])
        historical = self.client.get("/api/v1/state", params={"date": yesterday}).json()
        self.assertEqual(historical["days"][yesterday]["entries"][0]["title"], "Old title")
        exported = self.client.get("/api/v1/export").json()["workspace"]
        self.assertEqual(exported["days"][yesterday]["entries"][0]["title"], "Old title")
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT frequency_interval FROM items WHERE id=?", (item["id"],)).fetchone()[0], 2)

    def test_workspace_only_data_gets_daily_backup_and_future_facts_rejected(self):
        self.command("project.upsert", {"id": "p", "title": "Only workspace"})
        backups = list(self.app.state.storage.core.BACKUP_DIR.glob("life-auto-*.sqlite3"))
        self.assertTrue(backups)
        future = self.envelope([{"kind": "task.upsert", "data": {"id": "t", "project": "p", "title": "Fact", "done": True}}])
        future["date"] = (date.today() + timedelta(days=1)).isoformat()
        self.assertEqual(self.post(future).status_code, 422)


if __name__ == "__main__":
    unittest.main()
