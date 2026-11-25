"""Validated semantic commands, an atomic revision and durable retry receipts."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Conflict(Exception):
    pass


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Project(Model):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=180)
    outcome: str = Field(default="", max_length=2000)
    status: Literal["active", "waiting", "later", "complete", "archived"] = "active"


class Task(Model):
    id: str = Field(min_length=1, max_length=100)
    project: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=180)
    scheduled: date | None = None
    done: bool = False


class Habit(Model):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=180)
    phase: str = Field(min_length=1, max_length=180)
    cue: str = Field(default="", max_length=600)
    minimum: str = Field(default="", max_length=600)
    duration: str = Field(default="", max_length=180)
    days: list[int] = Field(max_length=7)
    archived: bool = False


class Inbox(Model):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=240)
    state: Literal["new", "idea", "task"] = "new"
    project: str | None = Field(default=None, max_length=100)


class Mark(Model):
    id: str = Field(min_length=1, max_length=100)
    date: date
    status: Literal["pending", "done", "skipped"]
    note: str = Field(default="", max_length=1200)


class Review(Model):
    date: date
    whatworked: str = Field(default="", max_length=1200)
    whatblocked: str = Field(default="", max_length=1200)
    change: str = Field(default="", max_length=1200)


class Focus(Model):
    id: str | None = Field(default=None, max_length=100)


class Order(Model):
    ids: list[str] = Field(max_length=1000)


class RemoveTask(Model):
    id: str = Field(min_length=1, max_length=100)


class Command(Model):
    kind: Literal["project.upsert", "task.upsert", "task.remove", "habit.upsert", "habit.order",
                  "occurrence.mark", "inbox.upsert", "review.save", "focus.set"]
    data: dict


class Envelope(Model):
    operation_id: str = Field(min_length=16, max_length=100)
    space: str
    generation: str
    expected_revision: int = Field(ge=0)
    date: date
    commands: list[Command] = Field(min_length=1, max_length=100)


MODELS = {"project.upsert": Project, "task.upsert": Task, "task.remove": RemoveTask,
          "habit.upsert": Habit, "habit.order": Order, "occurrence.mark": Mark,
          "inbox.upsert": Inbox, "review.save": Review, "focus.set": Focus}


def apply(storage, raw):
    envelope = Envelope.model_validate(raw)
    validated = [(c.kind, MODELS[c.kind].model_validate(c.data)) for c in envelope.commands]
    for kind, data in validated:
        if kind in {"occurrence.mark", "review.save"} and data.date > date.today():
            raise ValueError("Zukünftige Fakten sind nicht erlaubt / Нельзя отмечать будущее")
        if kind == "habit.upsert" and (len(set(data.days)) != len(data.days) or any(d < 0 or d > 6 for d in data.days)):
            raise ValueError("Ungültige Wochentage / Неверные дни недели")
        if kind == "task.upsert" and data.done and envelope.date > date.today():
            raise ValueError("Zukünftige Fakten sind nicht erlaubt / Нельзя отмечать будущее")
    serialized = envelope.model_dump_json()
    request_hash = hashlib.sha256(serialized.encode()).hexdigest()
    storage.ensure_backup()
    with storage.transaction() as conn:
        meta = storage.meta(conn)
        if envelope.space != meta["space"] or envelope.generation != meta["generation"]:
            raise Conflict("Workspace geändert. Bitte neu laden / Пространство изменилось")
        receipt = conn.execute("SELECT * FROM ws_receipts WHERE id=?", (envelope.operation_id,)).fetchone()
        if receipt:
            if receipt["request_hash"] != request_hash:
                raise Conflict("Operation-ID bereits mit anderen Daten verwendet")
            revision = receipt["revision"]
        else:
            if envelope.expected_revision != meta["revision"]:
                raise Conflict("Neuere Änderungen vorhanden. Bitte prüfen / Есть более новые изменения")
            for kind, data in validated:
                dispatch(storage, conn, kind, data, envelope.date.isoformat())
            revision = meta["revision"] + 1
            conn.execute("UPDATE ws_meta SET revision=? WHERE id=1", (revision,))
            conn.execute("INSERT INTO ws_receipts VALUES(?,?,?)", (envelope.operation_id, request_hash, revision))
            conn.execute("INSERT INTO ws_history(operation,date,commands,created_at) VALUES(?,?,?,?)",
                         (envelope.operation_id, envelope.date.isoformat(), serialized, storage.core.now_iso()))
    return {"applied_revision": revision, "state": storage.state(envelope.date.isoformat())}


def dispatch(s, conn, kind, d, day):
    core = s.core
    now = core.now_iso()
    if kind == "project.upsert":
        conn.execute("INSERT INTO ws_projects VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,outcome=excluded.outcome,status=excluded.status,updated_at=excluded.updated_at",
                     (d.id, d.title, d.outcome, d.status, now, now))
        if d.status in {"archived", "complete"}:
            conn.execute("UPDATE ws_meta SET focus=NULL WHERE focus=?", (d.id,))
    elif kind == "task.upsert":
        if not conn.execute("SELECT 1 FROM ws_projects WHERE id=?", (d.project,)).fetchone():
            raise ValueError("Projekt nicht gefunden / Проект не найден")
        previous = conn.execute("SELECT project_id,done,done_on FROM ws_tasks WHERE id=?", (d.id,)).fetchone()
        if previous and previous["project_id"] != d.project:
            raise ValueError("Aufgabe gehört zu einem anderen Projekt")
        done_on = (previous["done_on"] if previous and previous["done"] else day) if d.done else None
        conn.execute("INSERT INTO ws_tasks VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,scheduled=excluded.scheduled,done=excluded.done,done_on=excluded.done_on",
                     (d.id, d.project, d.title, d.scheduled.isoformat() if d.scheduled else None, int(d.done), done_on))
    elif kind == "task.remove":
        # Only undo conversion of an inbox entry, never general deletion.
        if not d.id.startswith("from-") or not conn.execute("SELECT 1 FROM ws_inbox WHERE id=? AND state='task'", (d.id[5:],)).fetchone():
            raise ValueError("Nur die Umwandlung eines Eingangs kann zurückgenommen werden")
        conn.execute("DELETE FROM ws_tasks WHERE id=?", (d.id,))
    elif kind == "focus.set":
        if d.id is not None and not conn.execute("SELECT 1 FROM ws_projects WHERE id=? AND status NOT IN ('archived','complete')", (d.id,)).fetchone():
            raise ValueError("Projekt nicht gefunden / Проект не найден")
        conn.execute("UPDATE ws_meta SET focus=?,focus_override=1 WHERE id=1", (d.id,))
    elif kind == "habit.upsert":
        try:
            lid = s.legacy_id(conn, d.id)
            existing = core.get_item(conn, lid)
        except LookupError:
            existing = None
        if existing and existing["type"] not in {"routine", "supplement"}:
            raise ValueError("Dieses Element ist kein Ritual")
        # Freeze the current plan before changing a definition or archive state.
        history_dates = {r[0] for r in conn.execute("SELECT DISTINCT log_date FROM logs WHERE item_id=?", (lid,))} if existing else set()
        for historical_day in history_dates | {core.today_iso()}:
            s.snapshot_day(conn, historical_day)
        md = dict(existing["metadata"]) if existing else {}
        md.update(cue=d.cue, minimum=d.minimum, workspace_phase=d.phase, workspace_duration=d.duration)
        payload = {**(existing or {}), "type": existing["type"] if existing else "routine",
                   "name": d.title, "status": "archived" if d.archived else "active", "metadata": md,
                   "frequency": "weekdays" if d.days else "none", "weekdays": d.days,
                   "start_date": existing["start_date"] if existing else core.today_iso()}
        # Editing a title/archive must not flatten an existing interval schedule.
        if existing and sorted(d.days) == sorted(s.habit(conn, existing)["days"]):
            payload["frequency"] = existing["frequency"]
            payload["weekdays"] = existing["weekdays"]
        if existing:
            core.update_item(lid, payload)
        else:
            item = core.create_item(payload)
            conn.execute("INSERT INTO ws_identity VALUES(?,?)", (d.id, item["id"]))
            s.snapshot_day(conn, core.today_iso())
    elif kind == "habit.order":
        if len(set(d.ids)) != len(d.ids):
            raise ValueError("Doppelte Reihenfolge")
        for position, shared in enumerate(d.ids):
            lid = s.legacy_id(conn, shared)
            conn.execute("UPDATE items SET position=? WHERE id=? AND type IN ('routine','supplement')", (position, lid))
    elif kind == "occurrence.mark":
        lid = s.legacy_id(conn, d.id)
        selected = d.date.isoformat()
        allowed = next((e for e in s.entries(conn, selected) if e["id"] == d.id), None)
        if not allowed:
            raise ValueError("Kein geplanter Schritt an diesem Tag / Нет шага на этот день")
        s.snapshot_day(conn, selected)
        core.set_task_state({"item_id": lid, "log_date": selected, "state": d.status})
        conn.execute("UPDATE logs SET notes=? WHERE item_id=? AND log_date=? AND type IN ('routine_done','routine_skipped','supplement_taken','supplement_skipped','action_done','action_skipped')",
                     (d.note, lid, selected))
    elif kind == "inbox.upsert":
        if d.state == "task" and not conn.execute("SELECT 1 FROM ws_tasks WHERE id=? AND project_id=?", ("from-" + d.id, d.project)).fetchone():
            raise ValueError("Die verknüpfte Aufgabe fehlt")
        conn.execute("INSERT INTO ws_inbox VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,state=excluded.state,project=excluded.project",
                     (d.id, d.title, d.state, d.project))
    elif kind == "review.save":
        conn.execute("INSERT INTO ws_reviews VALUES(?,?) ON CONFLICT(date) DO UPDATE SET data=excluded.data",
                     (d.date.isoformat(), json.dumps(d.model_dump(exclude={"date"}), ensure_ascii=False)))
