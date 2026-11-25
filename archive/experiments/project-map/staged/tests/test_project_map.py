"""Project-map persistence and semantic command invariants, temporary data only."""
import copy
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from pydantic import ValidationError

from app.server_commands import apply, Conflict
from app.server_storage import Storage


class ProjectMapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "synthetic.sqlite3"
        self.storage = Storage(self.path)
        self.storage.initialize()
        self.day = self.storage.core.today_iso()

    def tearDown(self):
        self.temp.cleanup()

    def state(self):
        return self.storage.state(self.day)

    def envelope(self, commands, state=None):
        state = state or self.state()
        return dict(operation_id=str(uuid.uuid4()), space=state["space"],
                    generation=state["generation"], expected_revision=state["revision"],
                    date=self.day, commands=commands)

    def command(self, command_kind, **data):
        return apply(self.storage, self.envelope([dict(kind=command_kind, data=data)]))["state"]

    def seed(self):
        return apply(self.storage, self.envelope([
            dict(kind="project.upsert", data=dict(id="p", title="Real project", outcome="A result")),
            dict(kind="task.upsert", data=dict(id="t", project="p", title="Real task")),
            dict(kind="note.upsert", data=dict(id="n", title="Real note", body="  markdown\n\n[[Other]]  ")),
        ]))["state"]

    def relation(self, ident="r", kind="related", **overrides):
        data=dict(id=ident, source_type="project", source_id="p", target_type="note", target_id="n", kind=kind)
        data.update(overrides)
        return data

    def test_notes_relations_positions_survive_reopen_and_export_state(self):
        before = self.seed()
        self.command("relation.upsert", **self.relation())
        self.command("map.position", type="note", id="n", x=213.5, y=-61)
        self.storage = Storage(self.path)
        self.storage.initialize()
        state = self.storage.state(self.day, full_history=True)
        self.assertEqual(state["notes"][0]["body"], "  markdown\n\n[[Other]]  ")
        self.assertFalse(state["notes"][0]["archived"])
        self.assertEqual(state["mapPositions"], [dict(type="note", id="n", x=213.5, y=-61.0)])
        self.assertEqual(len(state["relations"]), 1)
        self.assertEqual(state["projects"], before["projects"])
        self.assertTrue(state["notes"][0]["created_at"])
        self.assertTrue(list(self.storage.core.BACKUP_DIR.glob("life-auto-*.sqlite3")))

    def test_additive_initialization_preserves_historical_workspace(self):
        self.command("project.upsert", id="existing", title="Existing", status="later")
        self.command("task.upsert", id="old-task", project="existing", title="Old task")
        original = self.state()
        # Model a pre-feature database with all legacy/workspace tables intact.
        with sqlite3.connect(self.path) as conn:
            for table in ("ws_notes", "ws_relations", "ws_map_positions"):
                conn.execute(f"DROP TABLE {table}")
        self.storage.initialize()
        self.storage.initialize()
        state = self.state()
        for key in ("projects", "space", "generation", "revision", "focus"):
            self.assertEqual(state[key], original[key])
        self.assertEqual(state["notes"], [])
        self.assertEqual(state["relations"], [])
        self.assertEqual(state["mapPositions"], [])

    def test_missing_reference_rolls_back_whole_batch_and_revision(self):
        self.seed()
        before = self.state()
        envelope = self.envelope([
            dict(kind="note.upsert", data=dict(id="rollback", title="Not persisted")),
            dict(kind="relation.upsert", data=self.relation(target_id="absent")),
        ])
        with self.assertRaises(ValueError):
            apply(self.storage, envelope)
        self.assertEqual(self.state(), before)
        with sqlite3.connect(self.path) as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM ws_receipts WHERE id=?", (envelope["operation_id"],)).fetchone())

    def test_undirected_duplicates_reverse_edges_and_self_reference(self):
        self.seed()
        state = self.command("relation.upsert", **self.relation())
        self.assertEqual(state["relations"][0]["source_type"], "note")
        with self.assertRaisesRegex(ValueError, "bereits"):
            self.command("relation.upsert", **self.relation("r2", source_type="note", source_id="n", target_type="project", target_id="p"))
        self.assertEqual(len(self.state()["relations"]), 1)
        with self.assertRaisesRegex(ValueError, "Selbst"):
            self.command("relation.upsert", **self.relation(source_type="note", source_id="n"))
        # Updating the same related edge is valid, not a duplicate.
        self.command("relation.upsert", **self.relation())
        self.assertEqual(len(self.state()["relations"]), 1)

    def test_directed_relationships_and_typed_id_collisions(self):
        self.command("project.upsert", id="same", title="Project")
        self.command("note.upsert", id="same", title="Note")
        state = self.command("relation.upsert", id="cross-type", source_type="project", source_id="same", target_type="note", target_id="same", kind="depends_on")
        self.assertEqual(state["relations"][0]["source_type"], "project")
        self.command("map.position", type="project", id="same", x=1, y=2)
        state = self.command("map.position", type="note", id="same", x=3, y=4)
        self.assertEqual(len(state["mapPositions"]), 2)
        self.command("relation.upsert", id="reverse", source_type="note", source_id="same", target_type="project", target_id="same", kind="depends_on")
        self.assertEqual(len(self.state()["relations"]), 2)

    def test_note_archive_and_relation_remove_keep_content(self):
        self.seed()
        self.command("relation.upsert", **self.relation())
        before = self.state()["notes"][0]
        state = self.command("note.upsert", id="n", title=before["title"], body=before["body"], archived=True)
        self.assertTrue(state["notes"][0]["archived"])
        self.assertEqual(state["notes"][0]["body"], before["body"])
        self.assertEqual(len(state["relations"]), 1)
        state = self.command("relation.remove", id="r")
        self.assertEqual(state["relations"], [])
        self.assertEqual(len(state["notes"]), 1)

    def test_revision_conflicts_receipt_retry_and_changed_intent(self):
        before = self.seed()
        envelope = self.envelope([dict(kind="note.upsert", data=dict(id="saved", title="Once"))], before)
        result = apply(self.storage, envelope)
        replay = apply(self.storage, envelope)
        self.assertEqual(replay["applied_revision"], result["applied_revision"])
        self.assertEqual(len(replay["state"]["notes"]), 2)
        changed = copy.deepcopy(envelope)
        changed["commands"][0]["data"]["body"] = "Different intent"
        with self.assertRaises(Conflict):
            apply(self.storage, changed)
        with self.assertRaises(Conflict):
            apply(self.storage, self.envelope([dict(kind="map.position", data=dict(type="note", id="n", x=1, y=2))], before))

    def test_position_and_note_limits_and_whitespace(self):
        self.seed()
        for x in (float("nan"), float("inf"), 100001, -100001, True, "12"):
            with self.subTest(x=x), self.assertRaises(ValidationError):
                self.command("map.position", type="note", id="n", x=x, y=0)
        with self.assertRaises(ValueError):
            self.command("map.position", type="note", id="missing", x=0, y=0)
        for data in (dict(id="n2", title=" "), dict(id="n2", title="x"*181), dict(id="n2", title="Valid", body="x"*20001)):
            with self.subTest(data=str(data)[:80]), self.assertRaises(ValidationError):
                self.command("note.upsert", **data)
        state = self.command("note.upsert", id="max", title="x"*180, body="x"*20000)
        self.assertEqual(len(next(n for n in state["notes"] if n["id"]=="max")["body"]), 20000)

    def test_undo_inbox_conversion_cleans_only_task_map_objects(self):
        self.seed()
        self.command("inbox.upsert", id="idea", title="Idea")
        apply(self.storage, self.envelope([
            dict(kind="task.upsert", data=dict(id="from-idea", project="p", title="Idea")),
            dict(kind="inbox.upsert", data=dict(id="idea", title="Idea", state="task", project="p")),
        ]))
        self.command("relation.upsert", **self.relation(source_type="task", source_id="from-idea"))
        self.command("map.position", type="task", id="from-idea", x=12, y=24)
        self.command("map.position", type="note", id="n", x=34, y=56)
        apply(self.storage, self.envelope([
            dict(kind="task.remove", data=dict(id="from-idea")),
            dict(kind="inbox.upsert", data=dict(id="idea", title="Idea", state="new", project=None)),
        ]))
        state = self.state()
        self.assertEqual(state["relations"], [])
        self.assertEqual(state["mapPositions"], [dict(type="note", id="n", x=34.0, y=56.0)])
        self.assertEqual(state["projects"][0]["tasks"][0]["id"], "t")


if __name__ == "__main__":
    unittest.main()
