"""Regression coverage for the November audit; all writes use a temporary DB."""
import copy
import io
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import lifeos


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original = lifeos.DB_PATH, lifeos.BACKUP_DIR
        lifeos.DB_PATH = Path(self.temp.name) / "life.sqlite3"
        lifeos.BACKUP_DIR = Path(self.temp.name) / "backups"
        lifeos.init_db()

    def tearDown(self):
        lifeos.DB_PATH, lifeos.BACKUP_DIR = self.original
        self.temp.cleanup()

    def habit(self, **kwargs):
        return lifeos.create_item({"type": "routine", "name": "Practice", "start_date": "2026-01-01", **kwargs})

    def test_import_preview_rejects_cycles_missing_links_and_duplicate_goal_roles(self):
        first = self.habit()
        second = self.habit(metadata={"after_item_id": first["id"]})
        exported = lifeos.export_json_payload()
        for predecessor in (second["id"], 999):
            bad = copy.deepcopy(exported)
            next(item for item in bad["items"] if item["id"] == first["id"])["metadata"]["after_item_id"] = predecessor
            with self.subTest(predecessor=predecessor), self.assertRaises(lifeos.ValidationError):
                lifeos.preview_import(bad)
        for role in ("primary", "nutrition_target"):
            bad = copy.deepcopy(exported)
            bad["items"] += [dict(id=10 + i, type="goal", name="Goal", metadata={role: True}) for i in range(2)]
            with self.subTest(role=role), self.assertRaises(lifeos.ValidationError):
                lifeos.preview_import(bad)
        self.assertEqual(lifeos.list_backups(), [])
        self.assertEqual(lifeos.export_json_payload()["items"], exported["items"])

    def test_identifiers_never_coerce_boolean_fraction_or_overflow_to_another_record(self):
        habit = self.habit()
        for bad_id in (True, 1.5, "1.5", "-1", 2**64):
            with self.subTest(value=bad_id):
                with self.assertRaises(lifeos.ValidationError):
                    lifeos.set_task_state({"item_id": bad_id, "state": "done"})
                bad = lifeos.export_json_payload()
                bad["items"][0]["id"] = bad_id
                with self.assertRaises(lifeos.ValidationError):
                    lifeos.preview_import(bad)
        self.assertEqual(lifeos.dashboard_payload()["tasks"][0]["id"], habit["id"])
        self.assertEqual(lifeos.dashboard_payload()["tasks"][0]["state"], "pending")

    def test_malformed_schedule_history_is_rejected_before_it_can_break_the_dashboard(self):
        habit = self.habit()
        for history in ({}, [{"effective_from": "bad", "before": {}}], [{"effective_from": lifeos.today_iso(), "before": {"metadata": []}}]):
            with self.subTest(history=history), self.assertRaises(lifeos.ValidationError):
                lifeos.update_item(habit["id"], {"metadata": {"_schedule_history": history}})
        self.assertEqual(len(lifeos.dashboard_payload()["tasks"]), 1)

    def test_import_preview_rejects_duplicate_or_malformed_active_experiments(self):
        habit = self.habit()
        lifeos.create_adjustment({"item_id": habit["id"], "field": "cue", "after": "Dinner",
                                  "criterion": "Start readily", "review_date": lifeos.today_iso()})
        exported = lifeos.export_json_payload()
        duplicate = copy.deepcopy(exported)
        duplicate["logs"].append({**copy.deepcopy(duplicate["logs"][0]), "id": 100})
        with self.assertRaises(lifeos.ValidationError):
            lifeos.preview_import(duplicate)
        for key, value in (("start_date", "invalid"), ("baseline", []), ("status", "invalid")):
            bad = copy.deepcopy(exported)
            bad["logs"][0]["metadata"][key] = value
            with self.subTest(key=key), self.assertRaises(lifeos.ValidationError):
                lifeos.preview_import(bad)

    def test_backup_preparation_migrates_only_the_private_copy(self):
        self.habit()
        backup = lifeos.create_backup()
        path = lifeos.BACKUP_DIR / backup["name"]
        with sqlite3.connect(path) as conn:
            conn.execute("DROP TABLE settings")
            conn.execute("DROP TABLE schema_meta")
        original_bytes = path.read_bytes()
        self.assertEqual(lifeos.inspect_backup(path), {"items": 1, "logs": 0})
        self.assertEqual(path.read_bytes(), original_bytes)
        lifeos.restore_backup(path.name)
        self.assertEqual(path.read_bytes(), original_bytes)
        self.assertEqual(lifeos.database_schema_version(), lifeos.CURRENT_SCHEMA_VERSION)

    def test_experiment_before_measurement_start_has_no_due_days(self):
        habit = self.habit()
        lifeos.set_task_state({"item_id": habit["id"], "state": "done"})
        lifeos.create_adjustment({"item_id": habit["id"], "field": "cue", "after": "Dinner",
                                  "criterion": "Start readily", "review_date": lifeos.today_iso()})
        entry = lifeos.adjustments_payload(lifeos.today_iso())[0]
        self.assertEqual(entry["current"]["due"], 0)
        self.assertEqual(entry["current"]["missed"], 0)
        self.assertIsNone(entry["measurement_period"]["end"])
        self.assertEqual(entry["measurement_period"]["start"], (date.today() + timedelta(days=1)).isoformat())

    def test_long_experiment_keeps_early_results_instead_of_truncating_at_90_days(self):
        start = date.today() - timedelta(days=100)
        habit = self.habit(start_date=(start - timedelta(days=7)).isoformat())
        with patch.object(lifeos, "today_iso", return_value=start.isoformat()):
            lifeos.create_adjustment({"item_id": habit["id"], "field": "cue", "after": "Dinner",
                                      "criterion": "Start readily", "review_date": lifeos.today_iso()})
        lifeos.set_task_state({"item_id": habit["id"], "state": "done", "log_date": start.isoformat()})
        entry = lifeos.adjustments_payload(lifeos.today_iso())[0]
        self.assertEqual(entry["current"]["done"], 1)
        self.assertEqual(entry["current"]["due"], 100)
        self.assertEqual(entry["measurement_period"]["start"], start.isoformat())

    def test_invalid_backup_is_rejected_without_replacing_live_data_or_creating_safety_copy(self):
        self.habit()
        before = lifeos.export_json_payload()
        lifeos.BACKUP_DIR.mkdir()
        bad = lifeos.BACKUP_DIR / "life-invalid.sqlite3"
        with sqlite3.connect(bad) as conn:
            conn.executescript("CREATE TABLE items(id INTEGER); CREATE TABLE logs(id INTEGER);")
        with self.assertRaises(lifeos.ValidationError):
            lifeos.restore_backup(bad.name)
        self.assertEqual(lifeos.export_json_payload()["items"], before["items"])
        self.assertFalse(list(lifeos.BACKUP_DIR.glob("life-safety-*")))

    def test_backup_rejects_broken_relations_and_non_object_metadata(self):
        self.habit()
        for mutation in ("INSERT INTO logs(type,log_date,title,item_id,created_at) VALUES('routine_done','2026-01-01','Bad',999,'2026-01-01')",
                         "UPDATE items SET metadata_json = '[]'"):
            backup = lifeos.create_backup()
            with sqlite3.connect(lifeos.BACKUP_DIR / backup["name"]) as conn:
                conn.execute(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(lifeos.ValidationError):
                lifeos.restore_backup(backup["name"])
        self.assertEqual(len(lifeos.dashboard_payload()["tasks"]), 1)

    def test_startup_refuses_newer_schema_without_changing_it(self):
        self.habit()
        with lifeos.database() as conn:
            conn.execute("INSERT INTO schema_meta VALUES (?, ?)", (lifeos.CURRENT_SCHEMA_VERSION + 1, lifeos.now_iso()))
        with self.assertRaises(lifeos.ValidationError):
            lifeos.init_db()
        self.assertEqual(lifeos.database_schema_version(), lifeos.CURRENT_SCHEMA_VERSION + 1)
        self.assertEqual(lifeos.list_backups(), [])

    def test_request_parser_rejects_invalid_lengths_and_utf8(self):
        for length, body in (("-1", b"{}"), ("bad", b"{}"), ("2", b"\xff\xff")):
            with self.subTest(length=length), self.assertRaises(lifeos.ValidationError):
                lifeos.read_json(SimpleNamespace(headers={"Content-Length": length}, rfile=io.BytesIO(body)))

    def test_import_safety_backup_and_replacement_exclude_concurrent_writes(self):
        self.habit()
        payload = lifeos.export_json_payload()
        copying, release, writer_started, writer_done = (threading.Event() for _ in range(4))
        original_backup = lifeos.create_backup

        def backup(kind):
            copying.set()
            if not release.wait(3):
                raise RuntimeError("Test timed out")
            return original_backup(kind)

        def write():
            writer_started.set()
            self.habit(name="Concurrent write")
            writer_done.set()

        with patch.object(lifeos, "create_backup", side_effect=backup), ThreadPoolExecutor(max_workers=2) as pool:
            importing = pool.submit(lifeos.replace_from_import, payload)
            try:
                self.assertTrue(copying.wait(2))
                writing = pool.submit(write)
                self.assertTrue(writer_started.wait(2))
                self.assertFalse(writer_done.wait(0.1))
            finally:
                release.set()
            importing.result(timeout=3)
            writing.result(timeout=3)
        self.assertEqual(len(lifeos.export_json_payload()["items"]), 2)

    def test_http_serves_app_and_returns_400_for_invalid_input(self):
        server = lifeos.ThreadingHTTPServer(("127.0.0.1", 0), lifeos.LifeOSHandler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            connection = HTTPConnection(*server.server_address, timeout=3)
            for path in ("/", "/app.js", "/api/dashboard", "/api/insights", "/api/export.json"):
                connection.request("GET", path)
                response = connection.getresponse()
                self.assertEqual(response.status, 200, path)
                self.assertTrue(response.read())
            connection.request("POST", "/api/task-state", json.dumps({"item_id": 1.5, "state": "done"}), {"Content-Type": "application/json"})
            response = connection.getresponse()
            self.assertEqual(response.status, 400)
            self.assertIn("error", json.loads(response.read()))
            connection.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)
