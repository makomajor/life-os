from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import mimetypes
import os
import re
import sqlite3
import threading
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

try:
    from .i18n import CATALOGUE, LANGUAGE, resolve_language, tr, translate_error
except ImportError:
    from i18n import CATALOGUE, LANGUAGE, resolve_language, tr, translate_error


ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = ROOT / "web"
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.environ.get("LIFEOS_DB_PATH", DATA_DIR / "life.sqlite3"))
BACKUP_DIR = Path(os.environ.get("LIFEOS_BACKUP_DIR", DB_PATH.parent / "backups"))
SCHEMA_PATH = ROOT / "app" / "schema.sql"
PORT = int(os.environ.get("LIFEOS_PORT", "8765"))
CURRENT_SCHEMA_VERSION = 5
AUTO_BACKUP_RETENTION = 30
BACKUP_LOCK = threading.RLock()

ITEM_TYPES = {"goal", "action", "routine", "supplement", "exercise", "food", "book"}
LOG_TYPES = {
    "checkin",
    "weight",
    "nutrition",
    "workout_set",
    "routine_done",
    "routine_skipped",
    "action_done",
    "action_skipped",
    "supplement_taken",
    "supplement_skipped",
    "reading",
    "weekly_review",
    "note",
}
DONE_TYPES = {"routine_done", "action_done", "supplement_taken"}
SKIP_TYPES = {"routine_skipped", "action_skipped", "supplement_skipped"}
TASK_STATE_LOG_TYPES = DONE_TYPES | SKIP_TYPES
CHECK_TYPES = DONE_TYPES
TASK_DONE_TYPE = {"action": "action_done", "routine": "routine_done", "supplement": "supplement_taken"}
TASK_SKIP_TYPE = {"action": "action_skipped", "routine": "routine_skipped", "supplement": "supplement_skipped"}
AREAS = {"body", "mind", "work", "finance", "relationships", "home", "growth"}
FREQUENCIES = {"daily", "weekdays", "interval", "none"}
TIMES_OF_DAY = {"morning", "anytime", "evening"}
BOOK_STATUSES = {"started", "progress", "done"}
NUTRITION_BASES = {"100g", "serving"}
SKIP_REASONS = {
    "time": "Не хватило времени", "forgotten": "Забыл", "difficulty": "Слишком сложно",
    "environment": "Не было условий", "rest": "Отдых / восстановление", "other": "Другое",
}
HABIT_FIELDS = ("cue", "minimum", "environment", "reward", "next_step", "resource_url", "after_item_id")
SCHEDULE_FIELDS = ("name", "frequency", "frequency_interval", "weekdays", "time_of_day", "scheduled_time", "start_date", "target_value", "target_unit")
ADJUSTMENT_FIELDS = {"cue", "minimum", "environment", "next_step", "scheduled_time"}
MAX_IMPORT_BYTES = 20 * 1024 * 1024
MAX_IMPORT_RECORDS = 100_000


class ValidationError(ValueError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def today_iso() -> str:
    return date.today().isoformat()


def health_payload() -> dict[str, Any]:
    instance = hashlib.sha256(str(DB_PATH.resolve()).encode("utf-8")).hexdigest()[:20]
    return {"app": "life-os", "schema_version": CURRENT_SCHEMA_VERSION, "instance": instance}


def clean_text(value: Any, *, required: bool = False, limit: int = 2000) -> str | None:
    if value is None:
        if required:
            raise ValidationError("Поле обязательно")
        return None
    result = str(value).strip()
    if required and not result:
        raise ValidationError("Поле обязательно")
    if len(result) > limit:
        raise ValidationError(f"Слишком длинное значение, максимум {limit} символов")
    return result or None


def clean_number(value: Any, *, minimum: float | None = None, maximum: float | None = None) -> float | None:
    if value in (None, ""):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Ожидалось число") from exc
    if not math.isfinite(result):
        raise ValidationError("Ожидалось конечное число")
    if minimum is not None and result < minimum:
        raise ValidationError(f"Значение должно быть не меньше {minimum}")
    if maximum is not None and result > maximum:
        raise ValidationError(f"Значение должно быть не больше {maximum}")
    return result


def clean_id(value: Any) -> int:
    # Do not silently turn 1.5 or true into the identifier of another record.
    if isinstance(value, bool) or not re.fullmatch(r"[1-9]\d*", str(value)):
        raise ValidationError("Неверный идентификатор")
    result = int(value)
    if result > 2**63 - 1:
        raise ValidationError("Неверный идентификатор")
    return result


def compact_number(value: Any) -> str:
    result = format(round(float(value), 1), "g")
    return result.replace(".", ",") if LANGUAGE.get() in {"de", "ru"} else result


def clean_date(value: Any, *, fallback: str | None = None) -> str:
    candidate = clean_text(value) or fallback
    if not candidate:
        raise ValidationError("Дата обязательна")
    try:
        return date.fromisoformat(candidate).isoformat()
    except ValueError as exc:
        raise ValidationError("Неверная дата") from exc


def clean_time(value: Any) -> str | None:
    candidate = clean_text(value, limit=5)
    if candidate is None:
        return None
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", candidate):
        raise ValidationError("Неверное время")
    return candidate


def period_for_time(value: str) -> str:
    hour = int(value[:2])
    if hour < 12:
        return "morning"
    if hour >= 18:
        return "evening"
    return "anytime"


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


@contextmanager
def database():
    # Keep maintenance (safety copy + replacement) indivisible with respect to
    # requests from other tabs. The lock is reentrant for backup helpers.
    with BACKUP_LOCK:
        conn = connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def migrate_db(conn: sqlite3.Connection) -> None:
    item_columns = _column_names(conn, "items")
    item_additions = {
        "frequency": "TEXT NOT NULL DEFAULT 'daily'",
        "frequency_interval": "INTEGER NOT NULL DEFAULT 1",
        "weekdays": "TEXT",
        "time_of_day": "TEXT NOT NULL DEFAULT 'anytime'",
        "scheduled_time": "TEXT",
        "start_date": "TEXT",
        "position": "INTEGER NOT NULL DEFAULT 0",
    }
    for name, definition in item_additions.items():
        if name not in item_columns:
            conn.execute(f"ALTER TABLE items ADD COLUMN {name} {definition}")

    log_columns = _column_names(conn, "logs")
    if "updated_at" not in log_columns:
        conn.execute("ALTER TABLE logs ADD COLUMN updated_at TEXT")

    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_items_position ON items(position, created_at);
        DROP INDEX IF EXISTS idx_logs_daily_check;
        DROP INDEX IF EXISTS idx_logs_daily_state;
        CREATE UNIQUE INDEX idx_logs_daily_state
        ON logs(item_id, log_date)
        WHERE item_id IS NOT NULL AND type IN ('routine_done', 'routine_skipped', 'supplement_taken', 'supplement_skipped', 'action_done', 'action_skipped');
        CREATE UNIQUE INDEX IF NOT EXISTS idx_logs_action_state
        ON logs(item_id)
        WHERE item_id IS NOT NULL AND type IN ('action_done', 'action_skipped');
        CREATE UNIQUE INDEX IF NOT EXISTS idx_logs_daily_checkin
        ON logs(log_date)
        WHERE type = 'checkin';
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS schema_meta (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        "INSERT OR IGNORE INTO schema_meta(version, applied_at) VALUES (?, ?)",
        (CURRENT_SCHEMA_VERSION, now_iso()),
    )


def init_db() -> None:
    existing_version = database_schema_version()
    if existing_version > CURRENT_SCHEMA_VERSION:
        raise ValidationError("Копия создана более новой версией Life OS")
    if 0 < existing_version < CURRENT_SCHEMA_VERSION and database_has_user_data():
        day = datetime.now().strftime("%Y%m%d")
        if not any(BACKUP_DIR.glob(f"life-before-v{CURRENT_SCHEMA_VERSION}-{day}-*.sqlite3")):
            create_backup("migration")
    with database() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        migrate_db(conn)
        conn.commit()
    ensure_daily_backup()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    payload = dict(row)
    raw_metadata = payload.pop("metadata_json", "{}") or "{}"
    try:
        payload["metadata"] = json.loads(raw_metadata)
    except json.JSONDecodeError:
        payload["metadata"] = {}
    if "weekdays" in payload:
        payload["weekdays"] = [int(value) for value in (payload["weekdays"] or "").split(",") if value.isdigit()]
    return payload


def get_item(conn: sqlite3.Connection, item_id: int) -> dict[str, Any] | None:
    return row_to_dict(conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone())


def get_log(conn: sqlite3.Connection, log_id: int) -> dict[str, Any] | None:
    return row_to_dict(conn.execute("SELECT * FROM logs WHERE id = ?", (log_id,)).fetchone())


def item_rows(conn: sqlite3.Connection, *, status: str = "active", item_type: str | None = None) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if status != "all":
        clauses.append("status = ?")
        params.append(status)
    if item_type:
        clauses.append("type = ?")
        params.append(item_type)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        f"""
        SELECT * FROM items {where}
        ORDER BY CASE type
            WHEN 'goal' THEN 0 WHEN 'action' THEN 1 WHEN 'routine' THEN 2 WHEN 'supplement' THEN 3
            WHEN 'exercise' THEN 4 WHEN 'food' THEN 5 ELSE 6 END,
            position ASC, created_at DESC
        """,
        params,
    ).fetchall()
    return [row_to_dict(row) for row in rows]


def log_rows(
    conn: sqlite3.Connection,
    *,
    log_date: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    log_type: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if log_date:
        clauses.append("logs.log_date = ?")
        params.append(log_date)
    if start_date:
        clauses.append("logs.log_date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("logs.log_date <= ?")
        params.append(end_date)
    if log_type:
        clauses.append("logs.type = ?")
        params.append(log_type)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    limit_clause = ""
    if limit is not None:
        limit = min(max(int(limit), 1), 500)
        limit_clause = "LIMIT ?"
        params.append(limit)
    rows = conn.execute(
        f"""
        SELECT logs.*, items.name AS item_name, items.area AS item_area
        FROM logs LEFT JOIN items ON items.id = logs.item_id
        {where}
        ORDER BY logs.log_date DESC, logs.created_at DESC, logs.id DESC
        {limit_clause}
        """,
        params,
    ).fetchall()
    return [row_to_dict(row) for row in rows]


def search_payload(query: Any, limit: int = 30) -> dict[str, Any]:
    term = clean_text(query, limit=120) or ""
    limit = min(max(int(limit), 1), 80)
    if len(term) < 2:
        return {"query": term, "results": [], "count": 0}

    tokens = term.casefold().split()
    with database() as conn:
        items = item_rows(conn, status="all")
        logs = [log for log in log_rows(conn) if log["type"] not in TASK_STATE_LOG_TYPES]

    ranked: list[tuple[int, str, int, dict[str, Any]]] = []

    def match_score(title: str, haystack: str, *, active: bool = True) -> int | None:
        folded_title = title.casefold()
        folded_haystack = haystack.casefold()
        if not all(token in folded_haystack for token in tokens):
            return None
        score = 10
        if folded_title == term.casefold():
            score += 100
        elif folded_title.startswith(term.casefold()):
            score += 65
        elif all(token in folded_title for token in tokens):
            score += 35
        if active:
            score += 3
        return score

    for item in items:
        metadata_text = json.dumps(item.get("metadata") or {}, ensure_ascii=False)
        haystack = " ".join(filter(None, [item["name"], item.get("notes"), item.get("area"), metadata_text]))
        score = match_score(item["name"], haystack, active=item["status"] == "active")
        if score is None:
            continue
        ranked.append((score, item.get("updated_at") or item.get("created_at") or "", item["id"], {
            "kind": "item",
            "id": item["id"],
            "type": item["type"],
            "title": item["name"],
            "notes": item.get("notes"),
            "status": item["status"],
            "area": item.get("area"),
            "start_date": item.get("start_date"),
            "metadata": item.get("metadata") or {},
        }))

    for log in logs:
        metadata_text = json.dumps(log.get("metadata") or {}, ensure_ascii=False)
        haystack = " ".join(filter(None, [log["title"], log.get("notes"), log.get("item_name"), log.get("unit"), metadata_text]))
        score = match_score(log["title"], haystack)
        if score is None:
            continue
        ranked.append((score, log.get("updated_at") or log.get("created_at") or log["log_date"], log["id"], {
            "kind": "log",
            "id": log["id"],
            "type": log["type"],
            "title": log["title"],
            "notes": log.get("notes"),
            "log_date": log["log_date"],
            "item_id": log.get("item_id"),
            "item_name": log.get("item_name"),
            "value": log.get("value"),
            "unit": log.get("unit"),
            "metadata": log.get("metadata") or {},
        }))

    ranked.sort(key=lambda entry: (entry[0], entry[1], entry[2]), reverse=True)
    results = [entry[3] for entry in ranked[:limit]]
    return {"query": term, "results": results, "count": len(results)}


def item_for_date(item: dict[str, Any], selected: date) -> dict[str, Any]:
    """Reconstruct past conditions without applying today's schedule to old days."""
    result = {**item, "metadata": dict(item.get("metadata") or {})}
    history = result["metadata"].get("_schedule_history")
    for entry in reversed(history if isinstance(history, list) else []):
        if not isinstance(entry, dict) or not isinstance(entry.get("before"), dict):
            continue
        if str(entry.get("effective_from", "")) > selected.isoformat():
            before = entry["before"]
            result.update({key: before[key] for key in SCHEDULE_FIELDS if key in before})
            for key in HABIT_FIELDS:
                result["metadata"].pop(key, None)
            result["metadata"].update(before.get("metadata") or {})
    return result


def item_is_due(item: dict[str, Any], selected: date) -> bool:
    item = item_for_date(item, selected)
    frequency = item.get("frequency") or "daily"
    if frequency == "none":
        return False
    start_raw = item.get("start_date") or item.get("created_at", "")[:10]
    try:
        start = date.fromisoformat(start_raw)
    except (TypeError, ValueError):
        start = selected
    if selected < start:
        return False
    if frequency == "daily":
        return True
    if frequency == "weekdays":
        return selected.weekday() in set(item.get("weekdays") or [])
    if frequency == "interval":
        interval = max(int(item.get("frequency_interval") or 1), 1)
        return (selected - start).days % interval == 0
    return True


def focus_goal(goals: list[dict[str, Any]]) -> dict[str, Any] | None:
    return next((goal for goal in goals if goal["metadata"].get("primary")), goals[0] if goals else None)


def nutrition_targets(goals: list[dict[str, Any]]) -> dict[str, float]:
    nutrition_goal = next((goal for goal in goals if goal["metadata"].get("nutrition_target")), None)
    if nutrition_goal is None:
        nutrition_goal = next(
            (goal for goal in goals if any(goal["metadata"].get(key) for key in ("calorie_target", "protein_target", "fat_target", "carb_target"))),
            None,
        )
    metadata = nutrition_goal["metadata"] if nutrition_goal else {}
    return {
        "calories": float(metadata.get("calorie_target") or 0),
        "protein": float(metadata.get("protein_target") or 0),
        "fat": float(metadata.get("fat_target") or 0),
        "carbs": float(metadata.get("carb_target") or 0),
    }


def action_state_rows(conn: sqlite3.Connection) -> dict[int, dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM logs
        WHERE item_id IS NOT NULL AND type IN ('action_done', 'action_skipped')
        ORDER BY log_date DESC, created_at DESC, id DESC
        """
    ).fetchall()
    return {int(row["item_id"]): row_to_dict(row) for row in rows}


def action_for_day(
    item: dict[str, Any],
    state_log: dict[str, Any] | None,
    selected: date,
    *,
    carry_over: bool = False,
) -> dict[str, Any] | None:
    if item.get("status") == "archived" and state_log is None:
        return None
    try:
        planned = date.fromisoformat(item.get("start_date") or "")
    except ValueError:
        return None
    selected_date = selected.isoformat()
    resolved_on_selected = bool(state_log and state_log["log_date"] == selected_date)
    unresolved_overdue = carry_over and planned < selected and state_log is None and item.get("status") == "active"
    if planned != selected and not resolved_on_selected and not unresolved_overdue:
        return None
    state = "pending"
    if state_log and state_log["log_date"] <= selected_date:
        state = "done" if state_log["type"] == "action_done" else "skipped"
    return {
        **item,
        "check_type": "action_done",
        "state": state,
        "done": state == "done",
        "skipped": state == "skipped",
        "log_id": state_log["id"] if state != "pending" and state_log else None,
        "planned_date": planned.isoformat(),
        "resolved_date": state_log["log_date"] if state_log else None,
        "overdue": state == "pending" and planned < selected,
    }


def task_order_minutes(task: dict[str, Any]) -> int:
    scheduled_time = task.get("scheduled_time")
    if scheduled_time and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", scheduled_time):
        hour, minute = (int(part) for part in scheduled_time.split(":"))
        return hour * 60 + minute
    return {"morning": 8 * 60, "anytime": 13 * 60, "evening": 19 * 60}.get(task.get("time_of_day"), 13 * 60)


def dashboard_payload(log_date: str | None = None) -> dict[str, Any]:
    selected_date = clean_date(log_date, fallback=today_iso())
    selected = date.fromisoformat(selected_date)
    with database() as conn:
        order_row = conn.execute("SELECT value_json FROM settings WHERE key = ?", (f"task_order:{selected_date}",)).fetchone()
        try:
            manual_order = json.loads(order_row["value_json"]) if order_row else []
        except (ValueError, TypeError):
            manual_order = []
        if not isinstance(manual_order, list):
            manual_order = []
        all_items = item_rows(conn, status="all")
        items = [item for item in all_items if item["status"] == "active"]
        actions = item_rows(conn, status="all", item_type="action")
        action_states = action_state_rows(conn)
        logs = log_rows(conn, log_date=selected_date)
        # Evidence is a structured note, so existing history, search and exports
        # retain it without introducing a second store or migrating user data.
        growth_start = (selected - timedelta(days=89)).isoformat()
        evidence = [entry for entry in log_rows(conn, start_date=growth_start, end_date=selected_date, log_type="note")
                    if entry["metadata"].get("kind") == "evidence"]
        reviews = log_rows(conn, end_date=selected_date, log_type="weekly_review", limit=1)
        latest_weight = row_to_dict(
            conn.execute(
                """
                SELECT * FROM logs
                WHERE type = 'weight' AND log_date <= ?
                ORDER BY log_date DESC, created_at DESC, id DESC LIMIT 1
                """,
                (selected_date,),
            ).fetchone()
        )

    goals = [item for item in items if item["type"] == "goal"]
    current_focus = focus_goal(goals)
    due_items = [
        item for item in items
        if item["type"] in {"routine", "supplement"} and item_is_due(item, selected)
    ]
    state_by_item = {log.get("item_id"): log for log in logs if log["type"] in TASK_STATE_LOG_TYPES}
    tasks = []
    for item in due_items:
        item = item_for_date(item, selected)
        state_log = state_by_item.get(item["id"])
        state = "pending"
        if state_log:
            state = "done" if state_log["type"] in DONE_TYPES else "skipped"
        tasks.append({
            **item,
            "check_type": TASK_DONE_TYPE[item["type"]],
            "state": state,
            "done": state == "done",
            "skipped": state == "skipped",
            "log_id": state_log["id"] if state_log else None,
            "completion_mode": state_log["metadata"].get("completion_mode", "full") if state_log and state == "done" else None,
            "skip_reason": state_log["metadata"].get("reason") if state_log and state == "skipped" else None,
        })
    goal_names = {goal["id"]: goal["name"] for goal in goals}
    for task in tasks:
        task["goal_name"] = goal_names.get(task.get("metadata", {}).get("goal_id"))
    for action in actions:
        task = action_for_day(action, action_states.get(action["id"]), selected, carry_over=selected_date == today_iso())
        if task:
            goal_id = task.get("metadata", {}).get("goal_id")
            task["goal_name"] = goal_names.get(goal_id)
            tasks.append(task)
    done_ids = {task["id"] for task in tasks if task["done"]}
    tasks.sort(key=lambda task: (
        0 if task.get("overdue") else 1,
        0 if task.get("state") == "pending" and task.get("metadata", {}).get("after_item_id") in done_ids else 1,
        task_order_minutes(task),
        task.get("position", 0),
        task.get("created_at", ""),
    ))

    # Stable sorting preserves the default order for steps added after a manual reorder.
    ranks = {item_id: rank for rank, item_id in enumerate(manual_order) if type(item_id) is int}
    if ranks:
        tasks.sort(key=lambda task: ranks.get(task["id"], len(manual_order)))

    nutrition_logs = [log for log in logs if log["type"] == "nutrition"]
    workout_logs = [log for log in logs if log["type"] == "workout_set"]
    checkin_log = next((log for log in logs if log["type"] == "checkin"), None)
    actual = {
        key: round(sum(float(log["metadata"].get(key, 0) or 0) for log in nutrition_logs), 1)
        for key in ("calories", "protein", "fat", "carbs")
    }
    volume = sum(
        float(log["metadata"].get("weight", 0) or 0) * float(log["metadata"].get("reps", 0) or 0)
        for log in workout_logs
    )
    done_count = sum(1 for task in tasks if task["done"])
    skipped_count = sum(1 for task in tasks if task["skipped"])
    score = round(done_count / len(tasks) * 100) if tasks else None
    pending_tasks = [task for task in tasks if task["state"] == "pending"]
    if selected_date != today_iso():
        guidance = {
            "kind": "past_day",
            "title": tr("Итог выбранного дня"),
            "detail": tr("Выполнено {0} из {1}", done_count, len(tasks)) if tasks else tr("В этот день не было запланированных действий"),
            "action": None,
        }
    elif pending_tasks:
        next_task = pending_tasks[0]
        scheduled = next_task.get("scheduled_time")
        remaining = tr("{0} осталось в плане", len(pending_tasks)) if len(pending_tasks) > 1 else tr("Последнее незавершённое действие на сегодня")
        context = tr("Просроченный шаг") if next_task.get("overdue") else next_task.get("goal_name")
        guidance = {
            "kind": "next_task",
            "title": tr("Следующее{0}: {1}", tr(" в {0}", scheduled) if scheduled else '', next_task['name']),
            "detail": " · ".join(part for part in (context, remaining) if part),
            "action": {"kind": "show_plan", "label": tr("К плану")},
        }
    elif tasks and done_count == len(tasks) and not checkin_log:
        guidance = {
            "kind": "day_complete_checkin",
            "title": tr("План на сегодня выполнен"),
            "detail": tr("Закрыто {0} из {1} действий · можно отметить состояние", done_count, len(tasks)),
            "action": {"kind": "add_checkin", "label": tr("Состояние")},
        }
    elif tasks and done_count == len(tasks):
        guidance = {
            "kind": "day_complete",
            "title": tr("План на сегодня выполнен"),
            "detail": tr("Закрыто {0} из {1} действий", done_count, len(tasks)),
            "action": {"kind": "add_note", "label": tr("Зафиксировать итог")},
        }
    elif tasks and not checkin_log:
        guidance = {
            "kind": "day_closed_checkin",
            "title": tr("На сегодня не осталось действий"),
            "detail": tr("Выполнено {0}, пропущено {1} · можно отметить состояние", done_count, skipped_count),
            "action": {"kind": "add_checkin", "label": tr("Состояние")},
        }
    elif tasks:
        guidance = {
            "kind": "day_closed",
            "title": tr("На сегодня не осталось действий"),
            "detail": tr("Выполнено {0}, осознанно пропущено {1}", done_count, skipped_count),
            "action": {"kind": "add_note", "label": tr("Зафиксировать итог")},
        }
    else:
        guidance = {
            "kind": "empty_plan" if current_focus else "empty_start",
            "title": tr("На сегодня нет конкретного шага") if current_focus else tr("С чего стоит начать сегодня?"),
            "detail": tr("Главный фокус: {0}", current_focus['name']) if current_focus else tr("Добавьте один выполнимый шаг"),
            "action": {"kind": "add_action", "label": tr("Добавить действие")},
        }
    return {
        "date": selected_date,
        "score": score,
        "goals": goals,
        "focus_goal": current_focus,
        "tasks": tasks,
        "task_summary": {"total": len(tasks), "done": done_count, "skipped": skipped_count},
        "nutrition": {"entries": len(nutrition_logs), "actual": actual, "target": nutrition_targets(goals)},
        "training": {"sets": len(workout_logs), "volume": round(volume, 1)},
        "weight": latest_weight,
        "checkin": checkin_log,
        "logs": logs,
        "items": items,
        "related_items": [item for item in all_items if item["status"] == "archived"],
        "guidance": guidance,
        "growth": {"evidence": evidence, "evidence_since": growth_start, "latest_review": reviews[0] if reviews else None,
                   "adjustments": adjustments_payload(selected_date)},
    }


def routine_stats(items: list[dict[str, Any]], logs: list[dict[str, Any]], end: date, days: int = 30) -> list[dict[str, Any]]:
    start = end - timedelta(days=days - 1)
    state_by_key = {
        (log.get("item_id"), log["log_date"]): "done" if log["type"] in DONE_TYPES else "skipped"
        for log in logs if log["type"] in TASK_STATE_LOG_TYPES
    }
    result = []
    for item in items:
        if item["type"] not in {"routine", "supplement"}:
            continue
        due_dates = []
        cursor = start
        while cursor <= end:
            if item_is_due(item, cursor):
                due_dates.append(cursor)
            cursor += timedelta(days=1)
        closed_dates = [day for day in due_dates if day < end or (item["id"], day.isoformat()) in state_by_key]
        done = sum(1 for day in closed_dates if state_by_key.get((item["id"], day.isoformat())) == "done")
        closed_keys = {(item["id"], day.isoformat()) for day in closed_dates}
        minimum_done = sum(1 for entry in logs if entry["type"] == "routine_done"
                           and (entry.get("item_id"), entry["log_date"]) in closed_keys
                           and entry["metadata"].get("completion_mode") == "minimum")
        skip_reasons: dict[str, int] = {}
        for entry in logs:
            reason = entry["metadata"].get("reason")
            if entry["type"] == "routine_skipped" and (entry.get("item_id"), entry["log_date"]) in closed_keys and isinstance(reason, str) and reason in SKIP_REASONS:
                skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
        skipped = sum(1 for day in closed_dates if state_by_key.get((item["id"], day.isoformat())) == "skipped")
        missed = len(closed_dates) - done - skipped
        streak = 0
        for day in reversed(due_dates):
            state = state_by_key.get((item["id"], day.isoformat()))
            if day == end and state is None:
                continue
            if state == "done":
                streak += 1
                continue
            break
        result.append({
            "id": item["id"],
            "name": item["name"],
            "type": item["type"],
            "done": done,
            "minimum_done": minimum_done,
            "skip_reasons": skip_reasons,
            "skipped": skipped,
            "missed": missed,
            "due": len(closed_dates),
            "rate": round(done / len(closed_dates) * 100) if closed_dates else None,
            "streak": streak,
        })
    return result


def nutrition_summary(logs: list[dict[str, Any]], goals: list[dict[str, Any]]) -> dict[str, Any]:
    daily: dict[str, dict[str, float]] = {}
    for log in logs:
        if log["type"] != "nutrition":
            continue
        totals = daily.setdefault(log["log_date"], {})
        for key in ("calories", "protein", "fat", "carbs"):
            if log["metadata"].get(key) is not None:
                totals[key] = totals.get(key, 0.0) + float(log["metadata"][key])
    reported_days = {key: sum(key in values for values in daily.values()) for key in ("calories", "protein", "fat", "carbs")}
    averages = {
        key: round(sum(values.get(key, 0) for values in daily.values()) / reported_days[key], 1) if reported_days[key] else None
        for key in ("calories", "protein", "fat", "carbs")
    }
    return {
        "logged_days": len(daily),
        "entries": sum(1 for log in logs if log["type"] == "nutrition"),
        "average": averages,
        "reported_days": reported_days,
        "target": nutrition_targets(goals),
    }


def checkin_summary(logs: list[dict[str, Any]]) -> dict[str, Any]:
    entries = [log for log in logs if log["type"] == "checkin"]
    averages: dict[str, float | None] = {}
    for key in ("sleep_hours", "sleep_quality", "energy", "mood"):
        values = [float(log["metadata"][key]) for log in entries if log["metadata"].get(key) is not None]
        averages[key] = round(sum(values) / len(values), 1) if values else None
    return {"logged_days": len({log["log_date"] for log in entries}), "average": averages}


def training_stats(logs: list[dict[str, Any]]) -> dict[str, Any]:
    workout_logs = [log for log in logs if log["type"] == "workout_set"]
    groups: dict[tuple[str, Any], list[dict[str, Any]]] = {}
    for log in workout_logs:
        key = ("item", log["item_id"]) if log.get("item_id") is not None else ("title", log["title"].casefold())
        groups.setdefault(key, []).append(log)

    exercises = []
    for entries in groups.values():
        ordered = sorted(entries, key=lambda log: (log["log_date"], log.get("created_at") or "", log["id"]))
        last = ordered[-1]
        volume = sum(
            float(log["metadata"].get("weight", 0) or 0) * float(log["metadata"].get("reps", 0) or 0)
            for log in ordered
        )
        estimated_maxes = [
            float(log["metadata"].get("weight", 0) or 0) * (1 + float(log["metadata"].get("reps", 0) or 0) / 30)
            for log in ordered
            if float(log["metadata"].get("weight", 0) or 0) > 0 and float(log["metadata"].get("reps", 0) or 0) > 0
        ]
        exercises.append({
            "item_id": last.get("item_id"),
            "name": last.get("item_name") or last["title"],
            "sets": len(ordered),
            "sessions": len({log["log_date"] for log in ordered}),
            "volume": round(volume, 1),
            "best_estimated_max": round(max(estimated_maxes), 1) if estimated_maxes else None,
            "last": {
                "date": last["log_date"],
                "weight": last["metadata"].get("weight"),
                "reps": last["metadata"].get("reps"),
                "rpe": last["metadata"].get("rpe"),
            },
        })
    exercises.sort(key=lambda item: (item["last"]["date"], item["sets"]), reverse=True)
    return {
        "sets": len(workout_logs),
        "days": len({log["log_date"] for log in workout_logs}),
        "volume": round(sum(item["volume"] for item in exercises), 1),
        "exercises": exercises,
    }


def review_signals(
    items: list[dict[str, Any]],
    routines: list[dict[str, Any]],
    nutrition: dict[str, Any],
    training: dict[str, Any],
    weights: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    signals: list[dict[str, Any]] = []
    for item in sorted(routines, key=lambda value: (value["rate"] is None, value["rate"] or 0)):
        reasons = item.get("skip_reasons") or {}
        reason = max(reasons, key=reasons.get) if reasons else None
        if reason and reasons[reason] >= 2:
            suggestions = {
                "time": "Можно уменьшить объём или выбрать другое время.",
                "forgotten": "Можно привязать начало к регулярному действию или задать точное время.",
                "difficulty": "Можно уменьшить минимальный объём.",
                "environment": "Можно заранее подготовить необходимые условия.",
                "rest": "Можно пересмотреть расписание.",
                "other": "Можно пересмотреть условия выполнения.",
            }
            signals.append({"kind": "routine_friction", "tone": "neutral", "title": item["name"],
                            "detail": tr("За 30 дней: {0} — {1}. {2}", tr(SKIP_REASONS[reason]), reasons[reason], tr(suggestions[reason])),
                            "action": {"kind": "edit_item", "item_id": item["id"], "label": tr("Изменить условия")}})
        elif item["due"] >= 3 and item["rate"] is not None and item["rate"] < 60:
            signals.append({
                "kind": "routine_attention",
                "tone": "attention",
                "title": tr("{0}: выполнено {1}%", item['name'], item['rate']),
                "detail": tr("{0} без отметки, {1} осознанно пропущено за 30 дней", item['missed'], item['skipped']),
                "action": {"kind": "edit_item", "item_id": item["id"], "label": tr("Пересмотреть")},
            })
        elif item["due"] >= 5 and item["streak"] >= 5:
            signals.append({
                "kind": "routine_streak",
                "tone": "positive",
                "title": tr("{0}: серия {1}", item['name'], item['streak']),
                "detail": tr("Выполнено {0}% запланированных дней", item['rate']),
                "action": None,
            })
        if len(signals) >= 2:
            break

    if nutrition["logged_days"] >= 3:
        for key, label, unit in (("calories", tr("Калории"), tr("ккал")), ("protein", tr("Белок"), tr("г"))):
            if nutrition.get("reported_days", {}).get(key, 0) < 3:
                continue
            target = float(nutrition["target"].get(key, 0) or 0)
            average = float(nutrition["average"].get(key, 0) or 0)
            if target and abs(average - target) / target >= 0.15:
                signals.append({
                    "kind": f"nutrition_{key}",
                    "tone": "neutral",
                "title": tr("{0}: в среднем {1} {2}", label, compact_number(average), unit),
                "detail": tr("Ориентир {0} {1} · дней с записями: {2}", compact_number(target), unit, nutrition['logged_days']),
                    "action": {"kind": "open_log", "log_type": "nutrition", "label": tr("Записать питание")},
                })
                break

    exercises = [item for item in items if item["type"] == "exercise"]
    if training["days"] >= 2:
        signals.append({
            "kind": "training_consistency",
            "tone": "positive",
            "title": tr("Тренировочных дней за месяц: {0}", training['days']),
            "detail": tr("Подходов: {0} · общий объём {1} кг", training['sets'], compact_number(training['volume'])),
            "action": None,
        })
    elif exercises and training["sets"] == 0:
        signals.append({
            "kind": "training_empty",
            "tone": "neutral",
            "title": tr("Упражнения настроены, подходов пока нет"),
            "detail": tr("История прогрессии начнётся с первой записи"),
            "action": {"kind": "open_log", "log_type": "workout_set", "label": tr("Записать подход")},
        })

    if len(weights) >= 2:
        first = float(weights[0]["value"])
        last = float(weights[-1]["value"])
        delta = round(last - first, 1)
        if abs(delta) >= 0.5:
            direction = tr("выше") if delta > 0 else tr("ниже")
            signals.append({
                "kind": "weight_trend",
                "tone": "neutral",
                "title": tr("Вес на {0} кг {1}", compact_number(abs(delta)), direction),
                "detail": tr("С {0} по {1}", weights[0]['log_date'], weights[-1]['log_date']),
                "action": {"kind": "open_log", "log_type": "weight", "label": tr("Записать вес")},
            })
    return signals[:4]


def insights_payload(days: int = 7) -> dict[str, Any]:
    days = min(max(days, 7), 90)
    end = date.today()
    start = end - timedelta(days=days - 1)
    stats_start = end - timedelta(days=29)
    query_start = min(start, stats_start)
    with database() as conn:
        items = item_rows(conn)
        actions = item_rows(conn, status="all", item_type="action")
        action_states = action_state_rows(conn)
        all_logs = log_rows(conn, start_date=query_start.isoformat(), end_date=end.isoformat())
        weights = log_rows(conn, start_date=(end - timedelta(days=89)).isoformat(), end_date=end.isoformat(), log_type="weight")

    logs = [log for log in all_logs if log["log_date"] >= start.isoformat()]
    states = {
        (log.get("item_id"), log["log_date"]): "done" if log["type"] in DONE_TYPES else "skipped"
        for log in logs if log["type"] in TASK_STATE_LOG_TYPES
    }
    daily = []
    cursor = start
    while cursor <= end:
        due = [item for item in items if item["type"] in {"routine", "supplement"} and item_is_due(item, cursor)]
        due.extend(
            task for item in actions
            if (task := action_for_day(item, action_states.get(item["id"]), cursor, carry_over=cursor == end))
        )
        done = sum(
            1 for item in due
            if item.get("type") == "action" and item.get("state") == "done"
            or item.get("type") != "action" and states.get((item["id"], cursor.isoformat())) == "done"
        )
        skipped = sum(
            1 for item in due
            if item.get("type") == "action" and item.get("state") == "skipped"
            or item.get("type") != "action" and states.get((item["id"], cursor.isoformat())) == "skipped"
        )
        day_logs = [log for log in logs if log["log_date"] == cursor.isoformat() and log["type"] not in TASK_STATE_LOG_TYPES]
        daily.append({
            "date": cursor.isoformat(),
            "score": round(done / len(due) * 100) if due else None,
            "done": done,
            "skipped": skipped,
            "due": len(due),
            "logs": len(day_logs),
            "calories": round(sum(float(log["metadata"].get("calories", 0) or 0) for log in day_logs if log["type"] == "nutrition"), 1),
            "sets": sum(1 for log in day_logs if log["type"] == "workout_set"),
        })
        cursor += timedelta(days=1)
    routines = routine_stats(items, all_logs, end)
    nutrition = nutrition_summary(logs, goals=[item for item in items if item["type"] == "goal"])
    checkins = checkin_summary(logs)
    training = training_stats(all_logs)
    weekly_reviews = [log for log in all_logs if log["type"] == "weekly_review"][:8]
    return {
        "days": daily,
        "weights": list(reversed(weights)),
        "period": days,
        "routine_stats": routines,
        "nutrition_summary": nutrition,
        "checkin_summary": checkins,
        "training_summary": training,
        "signals": review_signals(items, routines, nutrition, training, list(reversed(weights))),
        "weekly_reviews": weekly_reviews,
        "adjustments": adjustments_payload(end.isoformat()),
        "growth_summary": {
            "evidence": [entry for entry in logs if entry["type"] == "note" and entry["metadata"].get("kind") == "evidence"],
            "minimum_done": sum(1 for entry in logs if entry["type"] == "routine_done" and entry["metadata"].get("completion_mode") == "minimum"),
            "practice_count": sum(1 for item in items if item["type"] == "routine"),
        },
    }


BOOK_STATUS_ORDER = {"progress": 0, "started": 1, "done": 2}


def books_payload(reading_status: str | None = None) -> dict[str, Any]:
    if reading_status and reading_status not in BOOK_STATUSES:
        raise ValidationError("Неизвестный статус книги")
    with database() as conn:
        books = item_rows(conn, status="active", item_type="book")
        reading_logs = log_rows(conn, log_type="reading")

    logs_by_book: dict[int, list[dict[str, Any]]] = {}
    for log in reading_logs:
        if log.get("item_id") is not None:
            logs_by_book.setdefault(int(log["item_id"]), []).append(log)

    result = []
    counts = {status: 0 for status in BOOK_STATUSES}
    for book in books:
        metadata = book.get("metadata") or {}
        status = metadata.get("reading_status") or "started"
        if status not in BOOK_STATUSES:
            status = "started"
        counts[status] += 1
        if reading_status and status != reading_status:
            continue
        logs = logs_by_book.get(int(book["id"]), [])
        pages_read = round(sum(float(log.get("value") or 0) for log in logs), 1)
        total_pages = float(metadata.get("total_pages") or 0)
        progress = min(round(pages_read / total_pages * 100), 100) if total_pages > 0 else None
        result.append(
            {
                **book,
                "reading_status": status,
                "author": metadata.get("author") or "",
                "total_pages": total_pages or None,
                "pages_read": pages_read,
                "progress": progress,
                "last_read": logs[0]["log_date"] if logs else None,
                "reading_entries": len(logs),
                "notes_count": sum(1 for log in logs if log.get("notes")),
            }
        )
    result.sort(key=lambda book: book["name"].lower())
    result.sort(key=lambda book: book.get("last_read") or "", reverse=True)
    result.sort(key=lambda book: BOOK_STATUS_ORDER[book["reading_status"]])
    return {"books": result, "summary": {**counts, "total": len(books)}}


def update_book_status(book_id: int, reading_status: str) -> dict[str, Any]:
    if reading_status not in BOOK_STATUSES:
        raise ValidationError("Неизвестный статус книги")
    with database() as conn:
        book = get_item(conn, book_id)
    if not book or book["type"] != "book":
        raise LookupError("Книга не найдена")
    metadata = dict(book.get("metadata") or {})
    metadata["reading_status"] = reading_status
    if reading_status == "progress" and not metadata.get("started_at"):
        metadata["started_at"] = today_iso()
    if reading_status == "done":
        metadata["finished_at"] = metadata.get("finished_at") or today_iso()
    else:
        metadata.pop("finished_at", None)
    return update_item(book_id, {"metadata": metadata})


def validate_item_payload(payload: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if not partial or "type" in payload:
        item_type = clean_text(payload.get("type"), required=True)
        if item_type not in ITEM_TYPES:
            raise ValidationError("Неизвестный тип элемента")
        result["type"] = item_type
    if not partial or "name" in payload:
        result["name"] = clean_text(payload.get("name"), required=True, limit=255)
    if "area" in payload or not partial:
        area = clean_text(payload.get("area"))
        result["area"] = area if area in AREAS else "growth"
    if "status" in payload:
        status = clean_text(payload.get("status"))
        if status not in {"active", "archived"}:
            raise ValidationError("Неизвестный статус")
        result["status"] = status
    for key in ("target_value",):
        if key in payload or not partial:
            result[key] = clean_number(payload.get(key), minimum=0)
    for key, limit in (("target_unit", 50), ("schedule", 255), ("notes", 2000)):
        if key in payload or not partial:
            result[key] = clean_text(payload.get(key), limit=limit)
    if "frequency" in payload or not partial:
        frequency = clean_text(payload.get("frequency")) or "daily"
        if frequency not in FREQUENCIES:
            raise ValidationError("Неизвестная частота")
        result["frequency"] = frequency
    if "frequency_interval" in payload or not partial:
        interval = clean_number(payload.get("frequency_interval"), minimum=1, maximum=365) or 1
        if not float(interval).is_integer():
            raise ValidationError("Интервал должен быть целым числом")
        result["frequency_interval"] = int(interval)
    if "weekdays" in payload or not partial:
        weekdays = payload.get("weekdays") or []
        if isinstance(weekdays, str):
            weekdays = [value for value in weekdays.split(",") if value != ""]
        cleaned_days = sorted({int(value) for value in weekdays if str(value).isdigit() and 0 <= int(value) <= 6})
        result["weekdays"] = ",".join(str(value) for value in cleaned_days) or None
    if "time_of_day" in payload or not partial:
        time_of_day = clean_text(payload.get("time_of_day")) or "anytime"
        if time_of_day not in TIMES_OF_DAY:
            raise ValidationError("Неизвестное время дня")
        result["time_of_day"] = time_of_day
    if "scheduled_time" in payload or not partial:
        result["scheduled_time"] = clean_time(payload.get("scheduled_time"))
    if "start_date" in payload or not partial:
        result["start_date"] = clean_date(payload.get("start_date"), fallback=today_iso())
    if "position" in payload:
        result["position"] = int(clean_number(payload.get("position"), minimum=0) or 0)
    if "metadata" in payload or not partial:
        metadata = payload.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ValidationError("Неверные дополнительные данные")
        cleaned_metadata = dict(metadata)
        for key in ("identity", "why", "cue", "minimum", "environment", "reward", "next_step"):
            if key in cleaned_metadata:
                cleaned_metadata[key] = clean_text(cleaned_metadata[key], limit=600) or ""
        if "resource_url" in cleaned_metadata:
            resource = clean_text(cleaned_metadata["resource_url"], limit=2000) or ""
            parsed_resource = urlparse(resource)
            if resource and (parsed_resource.scheme not in {"http", "https"} or not parsed_resource.netloc):
                raise ValidationError("Укажите ссылку http или https")
            cleaned_metadata["resource_url"] = resource
        if "after_item_id" in cleaned_metadata:
            predecessor = clean_number(cleaned_metadata["after_item_id"], minimum=1)
            if predecessor is not None and not float(predecessor).is_integer():
                raise ValidationError("Неверная связанная привычка")
            cleaned_metadata["after_item_id"] = int(predecessor) if predecessor is not None else None
        for key in (
            "calorie_target", "protein_target", "fat_target", "carb_target",
            "calories_per_100g", "protein_per_100g", "fat_per_100g", "carbs_per_100g",
            "calories_per_serving", "protein_per_serving", "fat_per_serving", "carbs_per_serving",
        ):
            if key in cleaned_metadata:
                cleaned_metadata[key] = clean_number(cleaned_metadata[key], minimum=0)
        if "total_pages" in cleaned_metadata:
            cleaned_metadata["total_pages"] = clean_number(cleaned_metadata["total_pages"], minimum=1)
            if cleaned_metadata["total_pages"] is not None and not float(cleaned_metadata["total_pages"]).is_integer():
                raise ValidationError("Количество страниц книги должно быть целым числом")
        if "goal_id" in cleaned_metadata:
            goal_id = cleaned_metadata.get("goal_id")
            if goal_id in (None, ""):
                cleaned_metadata.pop("goal_id", None)
            else:
                cleaned_metadata["goal_id"] = clean_id(goal_id)
        if "_schedule_history" in cleaned_metadata:
            history = cleaned_metadata["_schedule_history"]
            if not isinstance(history, list):
                raise ValidationError("Неверная история условий")
            normalized_history = []
            previous_date = ""
            for entry in history:
                if not isinstance(entry, dict) or not isinstance(entry.get("before"), dict):
                    raise ValidationError("Неверная история условий")
                effective = clean_date(entry.get("effective_from"))
                before = entry["before"]
                before_metadata = before.get("metadata")
                if (effective < previous_date or not isinstance(before_metadata, dict)
                        or "_schedule_history" in before_metadata
                        or not set(SCHEDULE_FIELDS).issubset(before)):
                    raise ValidationError("Неверная история условий")
                validated = validate_item_payload({**payload, **before, "metadata": before_metadata})
                snapshot = {key: validated[key] for key in SCHEDULE_FIELDS}
                snapshot["weekdays"] = [int(day) for day in (snapshot["weekdays"] or "").split(",") if day]
                snapshot["metadata"] = json.loads(validated["metadata_json"])
                normalized_history.append({**entry, "effective_from": effective, "before": snapshot})
                previous_date = effective
            cleaned_metadata["_schedule_history"] = normalized_history
        if "author" in cleaned_metadata:
            cleaned_metadata["author"] = clean_text(cleaned_metadata["author"], limit=255) or ""
        if result.get("type") == "food":
            nutrition_basis = clean_text(cleaned_metadata.get("nutrition_basis")) or "100g"
            if nutrition_basis not in NUTRITION_BASES:
                raise ValidationError("Неизвестный способ расчёта питания")
            cleaned_metadata["nutrition_basis"] = nutrition_basis
            cleaned_metadata["serving_label"] = clean_text(cleaned_metadata.get("serving_label"), limit=50) or "порция"
        if "reading_status" in cleaned_metadata and cleaned_metadata["reading_status"] not in BOOK_STATUSES:
            raise ValidationError("Неизвестный статус книги")
        for key in ("primary", "nutrition_target"):
            if key in cleaned_metadata and not isinstance(cleaned_metadata[key], bool):
                raise ValidationError("Неверный переключатель цели")
        result["metadata_json"] = json.dumps(cleaned_metadata, ensure_ascii=False)
    if not partial:
        if result["type"] not in {"action", "routine", "supplement"}:
            result["frequency"] = "none"
            result["frequency_interval"] = 1
            result["weekdays"] = None
            result["time_of_day"] = "anytime"
            result["scheduled_time"] = None
        elif result["type"] == "action":
            result["frequency"] = "none"
            result["frequency_interval"] = 1
            result["weekdays"] = None
        elif result["frequency"] == "weekdays" and not result["weekdays"]:
            raise ValidationError("Выберите хотя бы один день недели")
        elif result["frequency"] != "weekdays":
            result["weekdays"] = None
        if result["frequency"] != "interval":
            result["frequency_interval"] = 1
        if result["scheduled_time"]:
            result["time_of_day"] = period_for_time(result["scheduled_time"])
    return result


def validate_item_goal_link(conn: sqlite3.Connection, values: dict[str, Any]) -> None:
    metadata = json.loads(values.get("metadata_json") or "{}")
    goal_id = metadata.get("goal_id")
    if goal_id is None:
        return
    goal = get_item(conn, int(goal_id))
    if not goal or goal["type"] != "goal":
        raise ValidationError("Связанная цель не найдена")


def enforce_goal_roles(conn: sqlite3.Connection, item_id: int) -> None:
    item = get_item(conn, item_id)
    if not item or item["type"] != "goal" or item["status"] != "active":
        return
    active_roles = [role for role in ("primary", "nutrition_target") if item["metadata"].get(role)]
    if not active_roles:
        return
    rows = conn.execute("SELECT id, metadata_json FROM items WHERE type = 'goal' AND id != ?", (item_id,)).fetchall()
    for row in rows:
        try:
            metadata = json.loads(row["metadata_json"] or "{}")
        except json.JSONDecodeError:
            metadata = {}
        changed = False
        for role in active_roles:
            if metadata.pop(role, None) is not None:
                changed = True
        if changed:
            conn.execute(
                "UPDATE items SET metadata_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(metadata, ensure_ascii=False), now_iso(), row["id"]),
            )


def create_item(payload: dict[str, Any]) -> dict[str, Any]:
    values = validate_item_payload(payload)
    timestamp = now_iso()
    columns = list(values) + ["created_at", "updated_at"]
    params = [values[key] for key in values] + [timestamp, timestamp]
    with database() as conn:
        validate_item_goal_link(conn, values)
        validate_habit_link(conn, None, values)
        cursor = conn.execute(
            f"INSERT INTO items ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            params,
        )
        enforce_goal_roles(conn, cursor.lastrowid)
        conn.commit()
        return get_item(conn, cursor.lastrowid)


def validate_habit_link(conn: sqlite3.Connection, item_id: int | None, values: dict[str, Any]) -> None:
    metadata = json.loads(values.get("metadata_json") or "{}")
    predecessor = metadata.get("after_item_id")
    seen = {item_id} if item_id else set()
    while predecessor:
        if predecessor in seen:
            raise ValidationError("Привычки не могут образовывать замкнутую цепочку")
        seen.add(predecessor)
        linked = get_item(conn, predecessor)
        if not linked or linked["type"] != "routine":
            raise ValidationError("Неверная связанная привычка")
        predecessor = linked["metadata"].get("after_item_id")


def persist_item_update(conn: sqlite3.Connection, existing: dict[str, Any], values: dict[str, Any]) -> None:
    validate_item_goal_link(conn, values)
    validate_habit_link(conn, existing["id"], values)
    if existing["type"] in {"routine", "supplement"}:
        metadata = json.loads(values["metadata_json"])
        before = {key: existing.get(key) for key in SCHEDULE_FIELDS}
        before["metadata"] = {key: existing["metadata"][key] for key in HABIT_FIELDS if existing["metadata"].get(key) not in (None, "")}
        after = {key: values.get(key) for key in SCHEDULE_FIELDS}
        after["weekdays"] = [int(value) for value in (values.get("weekdays") or "").split(",") if value]
        after["metadata"] = {key: metadata[key] for key in HABIT_FIELDS if metadata.get(key) not in (None, "")}
        stored_history = existing["metadata"].get("_schedule_history")
        history = list(stored_history) if isinstance(stored_history, list) else []
        if before != after:
            history.append({"effective_from": today_iso(), "before": before})
        if history:
            metadata["_schedule_history"] = history
        values["metadata_json"] = json.dumps(metadata, ensure_ascii=False)
    values["updated_at"] = now_iso()
    assignments = ", ".join(f"{key} = ?" for key in values)
    conn.execute(f"UPDATE items SET {assignments} WHERE id = ?", [*values.values(), existing["id"]])


def update_item(item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    if not payload:
        raise ValidationError("Нет изменений")
    with database() as conn:
        existing = get_item(conn, item_id)
        if not existing:
            raise LookupError("Элемент не найден")
        if "type" in payload and payload.get("type") != existing["type"]:
            raise ValidationError("Тип созданного элемента нельзя изменить")
        merged = {
            key: existing.get(key)
            for key in (
                "type", "name", "area", "status", "target_value", "target_unit", "schedule",
                "frequency", "frequency_interval", "weekdays", "time_of_day", "scheduled_time", "start_date", "position", "notes",
            )
        }
        merged["metadata"] = existing.get("metadata") or {}
        merged.update(payload)
        values = validate_item_payload(merged)
        if existing["type"] == "book":
            metadata = json.loads(values["metadata_json"])
            reading_status = metadata.get("reading_status") or "started"
            if reading_status == "done":
                metadata["finished_at"] = metadata.get("finished_at") or today_iso()
            else:
                metadata.pop("finished_at", None)
            if reading_status == "progress":
                metadata["started_at"] = metadata.get("started_at") or today_iso()
            values["metadata_json"] = json.dumps(metadata, ensure_ascii=False)
        persist_item_update(conn, existing, values)
        if existing["type"] == "book":
            old_metadata = existing.get("metadata") or {}
            metadata = json.loads(values["metadata_json"])
            if metadata.get("total_pages") != old_metadata.get("total_pages") and metadata.get("reading_status") == old_metadata.get("reading_status"):
                recalculate_book_status(conn, item_id)
        enforce_goal_roles(conn, item_id)
        conn.commit()
        return get_item(conn, item_id)


def archive_item(item_id: int) -> dict[str, Any]:
    return update_item(item_id, {"status": "archived"})


def reorder_tasks(payload: dict[str, Any]) -> dict[str, Any]:
    selected_date = clean_date(payload.get("date"), fallback=today_iso())
    ids = payload.get("item_ids")
    if not isinstance(ids, list) or any(type(item_id) is not int or item_id <= 0 for item_id in ids) or len(ids) != len(set(ids)):
        raise ValidationError("Неверный порядок шагов")
    with database() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = dashboard_payload(selected_date)["tasks"]
        if set(ids) != {task["id"] for task in current}:
            raise ValidationError("Список шагов изменился. Обновите экран и повторите.")
        conn.execute("""INSERT INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)
                        ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at""",
                     (f"task_order:{selected_date}", json.dumps(ids), now_iso()))
    return {"date": selected_date, "item_ids": ids}


def permanently_delete_task(item_id: int, *, confirmed: bool = False) -> dict[str, Any]:
    if confirmed is not True:
        raise ValidationError("Удаление не подтверждено")
    with database() as conn:
        item = get_item(conn, item_id)
        if not item:
            raise LookupError("Элемент не найден")
        if item["type"] not in TASK_DONE_TYPE:
            raise ValidationError("Навсегда удалить можно только шаг")
        # Remove chain references, including historical schedules, before the item disappears.
        for other in item_rows(conn, status="all", item_type="routine"):
            if other["id"] == item_id:
                continue
            metadata = other["metadata"]
            changed = False
            snapshots = [metadata]
            history = metadata.get("_schedule_history")
            for version in history if isinstance(history, list) else []:
                before = version.get("before") if isinstance(version, dict) else None
                previous = before.get("metadata") if isinstance(before, dict) else None
                if isinstance(previous, dict):
                    snapshots.append(previous)
            for snapshot in snapshots:
                if snapshot.get("after_item_id") == item_id:
                    snapshot.pop("after_item_id")
                    changed = True
            if changed:
                conn.execute("UPDATE items SET metadata_json = ?, updated_at = ? WHERE id = ?",
                             (json.dumps(metadata, ensure_ascii=False), now_iso(), other["id"]))
        placeholders = ",".join("?" for _ in TASK_STATE_LOG_TYPES)
        cursor = conn.execute(f"DELETE FROM logs WHERE item_id = ? AND type IN ({placeholders})",
                              [item_id, *TASK_STATE_LOG_TYPES])
        # Journal entries remain; the foreign key detaches them from the deleted task.
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        return {"deleted": True, "deleted_states": cursor.rowcount}


def validate_log_payload(payload: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if not partial or "type" in payload:
        log_type = clean_text(payload.get("type"), required=True)
        if log_type not in LOG_TYPES:
            raise ValidationError("Неизвестный тип записи")
        result["type"] = log_type
    if not partial or "title" in payload:
        result["title"] = clean_text(payload.get("title"), required=True, limit=255)
    if "item_id" in payload or not partial:
        result["item_id"] = clean_id(payload["item_id"]) if payload.get("item_id") not in (None, "") else None
    if "log_date" in payload or not partial:
        result["log_date"] = clean_date(payload.get("log_date"), fallback=today_iso())
    if "value" in payload or not partial:
        result["value"] = clean_number(payload.get("value"))
    for key, limit in (("unit", 50), ("notes", 2000)):
        if key in payload or not partial:
            result[key] = clean_text(payload.get(key), limit=limit)
    if "metadata" in payload or not partial:
        metadata = payload.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ValidationError("Неверные дополнительные данные")
        cleaned_metadata = dict(metadata)
        bounds = {
            "amount_g": (0.01, None), "calories": (0, None), "protein": (0, None),
            "fat": (0, None), "carbs": (0, None), "weight": (0, None),
            "servings": (0.01, 1000), "reps": (1, None), "rpe": (1, 10), "set_number": (1, None),
            "sleep_hours": (0, 24), "sleep_quality": (1, 5), "energy": (1, 5), "mood": (1, 5),
        }
        for key, (minimum, maximum) in bounds.items():
            if key in cleaned_metadata:
                cleaned_metadata[key] = clean_number(cleaned_metadata[key], minimum=minimum, maximum=maximum)
        for key in ("reps", "set_number"):
            if cleaned_metadata.get(key) is not None and not float(cleaned_metadata[key]).is_integer():
                raise ValidationError("Повторы и номер подхода должны быть целыми числами")
        if cleaned_metadata.get("kind") == "evidence":
            cleaned_metadata["next_step"] = clean_text(cleaned_metadata.get("next_step"), limit=1200) or ""
        if cleaned_metadata.get("kind") == "adjustment":
            if (cleaned_metadata.get("field") not in ADJUSTMENT_FIELDS
                    or cleaned_metadata.get("status") not in {"testing", "keep", "revert", "adapt"}
                    or not isinstance(cleaned_metadata.get("baseline"), dict)):
                raise ValidationError("Неверные дополнительные данные")
            for key in ("start_date", "review_date"):
                cleaned_metadata[key] = clean_date(cleaned_metadata.get(key))
            for key in ("measurement_start", "resolved_date"):
                if cleaned_metadata.get(key) is not None:
                    cleaned_metadata[key] = clean_date(cleaned_metadata[key])
        for key in ("sleep_quality", "energy", "mood"):
            if cleaned_metadata.get(key) is not None and not float(cleaned_metadata[key]).is_integer():
                raise ValidationError("Оценки состояния должны быть целыми числами")
        if (result.get("type") or payload.get("type")) == "weekly_review":
            for key in ("worked", "obstacle", "adjustment", "success_signal", "experiment_result"):
                cleaned_metadata[key] = clean_text(cleaned_metadata.get(key), limit=1200) or ""
            cleaned_metadata["period_start"] = clean_date(cleaned_metadata.get("period_start"))
            cleaned_metadata["period_end"] = clean_date(cleaned_metadata.get("period_end"))
        if "serving_label" in cleaned_metadata:
            cleaned_metadata["serving_label"] = clean_text(cleaned_metadata.get("serving_label"), limit=50) or "порция"
        result["metadata_json"] = json.dumps(cleaned_metadata, ensure_ascii=False)
    if not partial:
        log_type = result["type"]
        metadata = json.loads(result["metadata_json"])
        if log_type == "weight" and (result.get("value") is None or result["value"] <= 0):
            raise ValidationError("Укажите вес больше нуля")
        if log_type == "note" and not result.get("notes"):
            raise ValidationError("Заметка не может быть пустой")
        if log_type == "nutrition":
            has_quantity = any(metadata.get(key) is not None for key in ("amount_g", "servings"))
            has_nutrition = any(metadata.get(key) is not None for key in ("calories", "protein", "fat", "carbs"))
            if not has_quantity and not has_nutrition and not result.get("notes"):
                raise ValidationError("Укажите количество, пищевую ценность или комментарий")
        if log_type == "reading":
            pages = result.get("value")
            if pages is not None and pages < 0:
                raise ValidationError("Количество страниц не может быть отрицательным")
            if pages is not None and not float(pages).is_integer():
                raise ValidationError("Количество страниц должно быть целым числом")
            if not pages and not result.get("notes"):
                raise ValidationError("Укажите страницы или заметку о чтении")
        if log_type == "checkin":
            if result.get("item_id") is not None:
                raise ValidationError("Состояние не связывается с элементом")
            if not any(metadata.get(key) is not None for key in ("sleep_hours", "sleep_quality", "energy", "mood")):
                raise ValidationError("Отметьте хотя бы один показатель состояния")
        if log_type == "workout_set" and metadata.get("reps") is None:
            raise ValidationError("Укажите количество повторов")
        if log_type == "weekly_review" and not any(metadata.get(key) for key in ("worked", "obstacle", "adjustment", "success_signal", "experiment_result")):
            raise ValidationError("Добавьте хотя бы один вывод недели")
    return result


def validate_linked_item(conn: sqlite3.Connection, log_type: str, item_id: int | None) -> None:
    if item_id is None:
        return
    item = get_item(conn, item_id)
    if not item:
        raise ValidationError("Связанный элемент не найден")
    expected_types = {
        "nutrition": "food", "workout_set": "exercise", "reading": "book",
        "routine_done": "routine", "routine_skipped": "routine",
        "action_done": "action", "action_skipped": "action",
        "supplement_taken": "supplement", "supplement_skipped": "supplement",
    }
    expected_type = expected_types.get(log_type)
    if expected_type and item["type"] != expected_type:
        raise ValidationError("Выбран элемент неподходящего типа")


def recalculate_book_status(conn: sqlite3.Connection, item_id: int | None) -> None:
    if item_id is None:
        return
    book = get_item(conn, item_id)
    if not book or book["type"] != "book":
        return
    metadata = dict(book.get("metadata") or {})
    current = metadata.get("reading_status") or "started"
    progress = conn.execute(
        "SELECT COUNT(*) AS entries, COALESCE(SUM(value), 0) AS pages FROM logs WHERE type = 'reading' AND item_id = ?",
        (item_id,),
    ).fetchone()
    entries = int(progress["entries"] or 0)
    pages = float(progress["pages"] or 0)
    total_pages = float(metadata.get("total_pages") or 0)
    if not entries:
        next_status = "started"
    elif total_pages > 0:
        next_status = "done" if pages >= total_pages else "progress"
    else:
        next_status = "done" if current == "done" else "progress"
    metadata["reading_status"] = next_status
    if entries:
        metadata["started_at"] = metadata.get("started_at") or today_iso()
    else:
        metadata.pop("started_at", None)
    if next_status == "done":
        metadata["finished_at"] = metadata.get("finished_at") or today_iso()
    else:
        metadata.pop("finished_at", None)
    if metadata == (book.get("metadata") or {}):
        return
    conn.execute(
        "UPDATE items SET metadata_json = ?, updated_at = ? WHERE id = ?",
        (json.dumps(metadata, ensure_ascii=False), now_iso(), item_id),
    )


def update_session_next_step(conn: sqlite3.Connection, values: dict[str, Any], payload: dict[str, Any]) -> None:
    if payload.get("update_next_step") is not True:
        return
    metadata = json.loads(values["metadata_json"])
    item = get_item(conn, values.get("item_id")) if values.get("item_id") else None
    if values["type"] != "note" or metadata.get("kind") != "evidence" or not item or item["type"] != "routine" or item["status"] != "active":
        raise ValidationError("Выберите активную привычку")
    item_metadata = {**item["metadata"], "next_step": metadata.get("next_step") or ""}
    persist_item_update(conn, item, validate_item_payload({**item, "metadata": item_metadata}))


def create_log(payload: dict[str, Any]) -> dict[str, Any]:
    values = validate_log_payload(payload)
    if json.loads(values["metadata_json"]).get("kind") == "adjustment":
        raise ValidationError("Изменение привычки редактируется через обзор")
    timestamp = now_iso()
    with database() as conn:
        validate_linked_item(conn, values["type"], values["item_id"])
        columns = list(values) + ["created_at", "updated_at"]
        params = [values[key] for key in values] + [timestamp, timestamp]
        try:
            cursor = conn.execute(
                f"INSERT INTO logs ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                params,
            )
        except sqlite3.IntegrityError as exc:
            if values["type"] == "checkin":
                raise ValidationError("Состояние за этот день уже записано") from exc
            raise
        if values["type"] == "reading":
            recalculate_book_status(conn, values["item_id"])
        update_session_next_step(conn, values, payload)
        conn.commit()
        return get_log(conn, cursor.lastrowid)


def create_nutrition_with_meal(payload: dict[str, Any]) -> dict[str, Any]:
    meal_payload = payload.get("meal")
    log_payload = payload.get("log")
    if not isinstance(meal_payload, dict) or not isinstance(log_payload, dict):
        raise ValidationError("Неверные данные блюда")
    meal_values = validate_item_payload(meal_payload)
    if meal_values["type"] != "food":
        raise ValidationError("Можно сохранить только блюдо")
    meal_metadata = json.loads(meal_values["metadata_json"])
    if meal_metadata.get("nutrition_basis") != "serving":
        raise ValidationError("Блюдо должно быть рассчитано на порцию")
    prepared_log = {**log_payload, "type": "nutrition", "item_id": None}
    log_values = validate_log_payload(prepared_log)
    timestamp = now_iso()
    with database() as conn:
        item_columns = list(meal_values) + ["created_at", "updated_at"]
        item_params = [meal_values[key] for key in meal_values] + [timestamp, timestamp]
        item_cursor = conn.execute(
            f"INSERT INTO items ({', '.join(item_columns)}) VALUES ({', '.join('?' for _ in item_columns)})",
            item_params,
        )
        log_values["item_id"] = item_cursor.lastrowid
        log_columns = list(log_values) + ["created_at", "updated_at"]
        log_params = [log_values[key] for key in log_values] + [timestamp, timestamp]
        log_cursor = conn.execute(
            f"INSERT INTO logs ({', '.join(log_columns)}) VALUES ({', '.join('?' for _ in log_columns)})",
            log_params,
        )
        return {"item": get_item(conn, item_cursor.lastrowid), "log": get_log(conn, log_cursor.lastrowid)}


def create_reading_with_book(payload: dict[str, Any]) -> dict[str, Any]:
    book_payload = payload.get("book")
    log_payload = payload.get("log")
    if not isinstance(book_payload, dict) or not isinstance(log_payload, dict):
        raise ValidationError("Неверные данные книги")
    book_values = validate_item_payload(book_payload)
    if book_values["type"] != "book":
        raise ValidationError("Можно сохранить только книгу")
    prepared_log = {**log_payload, "type": "reading", "item_id": None}
    log_values = validate_log_payload(prepared_log)
    timestamp = now_iso()
    with database() as conn:
        wanted_name = book_values["name"].casefold()
        existing = next(
            (
                row for row in conn.execute(
                    "SELECT id, name FROM items WHERE type = 'book' AND status = 'active' ORDER BY id"
                ).fetchall()
                if row["name"].casefold() == wanted_name
            ),
            None,
        )
        created = existing is None
        if created:
            item_columns = list(book_values) + ["created_at", "updated_at"]
            item_params = [book_values[key] for key in book_values] + [timestamp, timestamp]
            item_cursor = conn.execute(
                f"INSERT INTO items ({', '.join(item_columns)}) VALUES ({', '.join('?' for _ in item_columns)})",
                item_params,
            )
            book_id = int(item_cursor.lastrowid)
        else:
            book_id = int(existing["id"])
        log_values["item_id"] = book_id
        log_columns = list(log_values) + ["created_at", "updated_at"]
        log_params = [log_values[key] for key in log_values] + [timestamp, timestamp]
        log_cursor = conn.execute(
            f"INSERT INTO logs ({', '.join(log_columns)}) VALUES ({', '.join('?' for _ in log_columns)})",
            log_params,
        )
        recalculate_book_status(conn, book_id)
        return {"item": get_item(conn, book_id), "log": get_log(conn, log_cursor.lastrowid), "created": created}


def update_log(log_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    with database() as conn:
        existing = get_log(conn, log_id)
        if not existing:
            raise LookupError("Запись не найдена")
        if existing.get("item_id") is not None and existing["metadata"].get("kind") == "adjustment":
            raise ValidationError("Изменение привычки редактируется через обзор")
        if "type" in payload and payload.get("type") != existing["type"]:
            raise ValidationError("Тип созданной записи нельзя изменить")
        merged = {
            "type": existing["type"],
            "title": existing["title"],
            "item_id": existing.get("item_id"),
            "log_date": existing["log_date"],
            "value": existing.get("value"),
            "unit": existing.get("unit"),
            "notes": existing.get("notes"),
            "metadata": existing.get("metadata") or {},
            **payload,
        }
        values = validate_log_payload(merged)
        values["updated_at"] = now_iso()
        validate_linked_item(conn, values["type"], values.get("item_id"))
        assignments = ", ".join(f"{key} = ?" for key in values)
        try:
            conn.execute(f"UPDATE logs SET {assignments} WHERE id = ?", [*values.values(), log_id])
        except sqlite3.IntegrityError as exc:
            if values["type"] == "checkin":
                raise ValidationError("Состояние за этот день уже записано") from exc
            raise
        if values["type"] == "reading":
            previous_item_id = existing.get("item_id")
            recalculate_book_status(conn, previous_item_id)
            if values.get("item_id") != previous_item_id:
                recalculate_book_status(conn, values.get("item_id"))
        update_session_next_step(conn, values, payload)
        conn.commit()
        return get_log(conn, log_id)


def delete_log(log_id: int) -> None:
    with database() as conn:
        existing = get_log(conn, log_id)
        if not existing:
            raise LookupError("Запись не найдена")
        if existing.get("item_id") is not None and existing["metadata"].get("kind") == "adjustment" and existing["metadata"].get("status") == "testing":
            raise ValidationError("Сначала завершите проверку изменения")
        cursor = conn.execute("DELETE FROM logs WHERE id = ?", (log_id,))
        if existing["type"] == "reading":
            recalculate_book_status(conn, existing.get("item_id"))
        conn.commit()


def adjustment_value(item: dict[str, Any], field: str) -> str:
    return (item.get(field) if field == "scheduled_time" else item["metadata"].get(field)) or ""


def create_adjustment(payload: dict[str, Any]) -> dict[str, Any]:
    item_id = clean_id(payload.get("item_id"))
    field = clean_text(payload.get("field"), required=True)
    if field not in ADJUSTMENT_FIELDS:
        raise ValidationError("Неверные дополнительные данные")
    after = clean_text(payload.get("after"), required=True, limit=600)
    if field == "scheduled_time":
        after = clean_time(after)
    criterion = clean_text(payload.get("criterion"), required=True, limit=1200)
    obstacle = clean_text(payload.get("obstacle"), limit=1200) or ""
    review_date = clean_date(payload.get("review_date"))
    if review_date < today_iso():
        raise ValidationError("Дата проверки не может быть в прошлом")
    with database() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = get_item(conn, item_id)
        if not item or item["type"] != "routine" or item["status"] != "active":
            raise ValidationError("Выберите активную привычку")
        active = [entry for entry in log_rows(conn, log_type="note") if entry["item_id"] == item_id
                  and entry["metadata"].get("kind") == "adjustment" and entry["metadata"].get("status") == "testing"]
        if active:
            raise ValidationError("Сначала завершите текущую проверку этой привычки")
        before = adjustment_value(item, field)
        if before == after:
            raise ValidationError("Новый вариант совпадает с текущим")
        baseline_end = date.fromisoformat(today_iso()) - timedelta(days=1)
        baseline = routine_stats([item], log_rows(conn, start_date=(baseline_end - timedelta(days=6)).isoformat(), end_date=baseline_end.isoformat()), baseline_end, 7)[0]
        closed_today = any(entry["item_id"] == item_id and entry["type"] in {"routine_done", "routine_skipped"}
                           for entry in log_rows(conn, log_date=today_iso()))
        measurement_start = (date.fromisoformat(today_iso()) + timedelta(days=1)).isoformat() if closed_today else today_iso()
        changed = {**item, "metadata": dict(item["metadata"])}
        if field == "scheduled_time":
            changed[field] = after
        else:
            changed["metadata"][field] = after
        persist_item_update(conn, item, validate_item_payload(changed))
        metadata = {"kind": "adjustment", "field": field, "before": before, "after": after,
                    "before_period": item["time_of_day"],
                    "criterion": criterion, "obstacle": obstacle, "start_date": today_iso(),
                    "measurement_start": measurement_start, "review_date": review_date, "status": "testing", "baseline": baseline}
        values = validate_log_payload({"type": "note", "title": item["name"], "log_date": today_iso(),
                                       "item_id": item_id, "notes": criterion, "metadata": metadata})
        timestamp = now_iso()
        columns = list(values) + ["created_at", "updated_at"]
        cursor = conn.execute(f"INSERT INTO logs ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                              [*values.values(), timestamp, timestamp])
        return get_log(conn, cursor.lastrowid)


def resolve_adjustment(log_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    decision = clean_text(payload.get("decision"), required=True)
    if decision not in {"keep", "revert", "adapt"}:
        raise ValidationError("Неверные дополнительные данные")
    result = clean_text(payload.get("result"), limit=1200) or ""
    with database() as conn:
        conn.execute("BEGIN IMMEDIATE")
        entry = get_log(conn, log_id)
        if not entry or entry["metadata"].get("kind") != "adjustment":
            raise LookupError("Запись не найдена")
        metadata = dict(entry["metadata"])
        if metadata.get("status") != "testing":
            return entry
        item = get_item(conn, entry["item_id"])
        if not item:
            raise LookupError("Элемент не найден")
        if decision == "revert":
            field = metadata.get("field")
            if field not in ADJUSTMENT_FIELDS or adjustment_value(item, field) != metadata.get("after"):
                raise ValidationError("Настройка уже изменена. Пересмотрите её вручную")
            changed = {**item, "metadata": dict(item["metadata"])}
            if field == "scheduled_time":
                changed[field] = metadata.get("before") or None
                changed["time_of_day"] = metadata.get("before_period") or "anytime"
            else:
                changed["metadata"][field] = metadata.get("before") or ""
            persist_item_update(conn, item, validate_item_payload(changed))
        metadata.update({"status": decision, "result": result, "resolved_date": today_iso()})
        conn.execute("UPDATE logs SET metadata_json = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(metadata, ensure_ascii=False), now_iso(), log_id))
        return get_log(conn, log_id)


def adjustments_payload(selected_date: str) -> list[dict[str, Any]]:
    selected = date.fromisoformat(selected_date)
    with database() as conn:
        entries = [entry for entry in log_rows(conn, end_date=selected_date, log_type="note") if entry["metadata"].get("kind") == "adjustment"]
        items = {item["id"]: item for item in item_rows(conn, status="all")}
        # An experiment may last longer than the compact evidence history.
        logs = log_rows(conn, end_date=selected_date)
    result = []
    closed_count = 0
    for entry in entries:
        metadata = entry["metadata"]
        if metadata.get("status") != "testing":
            closed_count += 1
            if closed_count > 8:
                continue
        item = items.get(entry["item_id"])
        if not item:
            continue
        start = date.fromisoformat(metadata.get("measurement_start") or metadata.get("start_date") or entry["log_date"])
        stop = min(selected, date.fromisoformat(metadata.get("resolved_date") or selected_date))
        days = max((stop - start).days + 1, 0)
        current = routine_stats([item], [log for log in logs if start.isoformat() <= log["log_date"] <= stop.isoformat()], stop, days)[0]
        result.append({**entry, "current": current, "measurement_period": {
            "start": start.isoformat(), "end": stop.isoformat() if stop >= start else None,
        }})
    return result


def set_task_state(payload: dict[str, Any]) -> dict[str, Any]:
    item_id = clean_id(payload.get("item_id"))
    log_date = clean_date(payload.get("log_date"), fallback=today_iso())
    state = clean_text(payload.get("state"), required=True)
    if state not in {"pending", "done", "skipped"}:
        raise ValidationError("Неверное состояние действия")
    completion_mode = payload.get("completion_mode", "full")
    if completion_mode not in {"full", "minimum"}:
        raise ValidationError("Неверные дополнительные данные")
    reason = clean_text(payload.get("reason"), limit=30) or ""
    if reason and (reason not in SKIP_REASONS or state != "skipped"):
        raise ValidationError("Неверные дополнительные данные")
    with database() as conn:
        item = get_item(conn, item_id)
        if not item:
            raise LookupError("Элемент не найден")
        if item["type"] not in TASK_DONE_TYPE:
            raise ValidationError("Этот элемент нельзя отмечать")
        item = item_for_date(item, date.fromisoformat(log_date))
        if reason and item["type"] != "routine":
            raise ValidationError("Неверные дополнительные данные")
        if state == "done" and completion_mode == "minimum" and (item["type"] != "routine" or not item["metadata"].get("minimum")):
            raise ValidationError("Сначала задайте минимальную версию практики")
        if item["type"] == "action":
            existing = conn.execute(
                "SELECT id, type, log_date, metadata_json FROM logs WHERE item_id = ? AND type IN ('action_done', 'action_skipped')",
                (item_id,),
            ).fetchone()
        else:
            existing = conn.execute(
                "SELECT id, type, log_date, metadata_json FROM logs WHERE item_id = ? AND log_date = ? AND type IN ('routine_done', 'routine_skipped', 'supplement_taken', 'supplement_skipped')",
                (item_id, log_date),
            ).fetchone()
        current_state = "pending" if not existing else "done" if existing["type"] in DONE_TYPES else "skipped"
        existing_mode = json.loads(existing["metadata_json"]).get("completion_mode", "full") if existing else None
        if current_state == state and (state != "done" or existing_mode == completion_mode) and (not existing or item["type"] != "action" or existing["log_date"] == log_date):
            if existing and state == "skipped" and "reason" in payload:
                metadata = json.loads(existing["metadata_json"])
                if reason:
                    metadata["reason"] = reason
                else:
                    metadata.pop("reason", None)
                conn.execute("UPDATE logs SET metadata_json = ?, updated_at = ? WHERE id = ?",
                             (json.dumps(metadata, ensure_ascii=False), now_iso(), existing["id"]))
            return {"state": state, "done": state == "done", "skipped": state == "skipped", "log_id": existing["id"] if existing else None}
        if existing:
            conn.execute("DELETE FROM logs WHERE id = ?", (existing["id"],))
        if state == "pending":
            if item["type"] == "action":
                conn.execute("UPDATE items SET status = 'active', updated_at = ? WHERE id = ?", (now_iso(), item_id))
            return {"state": state, "done": False, "skipped": False, "log_id": None}
        log_type = TASK_DONE_TYPE[item["type"]] if state == "done" else TASK_SKIP_TYPE[item["type"]]
        metadata = {"completion_mode": completion_mode} if state == "done" and item["type"] == "routine" else {}
        if state == "skipped" and reason:
            metadata["reason"] = reason
        if state == "done" and metadata and completion_mode == "minimum":
            metadata["minimum_snapshot"] = item["metadata"]["minimum"]
        timestamp = now_iso()
        cursor = conn.execute(
            """
            INSERT INTO logs (item_id, type, log_date, title, value, unit, notes, metadata_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, NULL, NULL, NULL, ?, ?, ?)
            """,
            (item_id, log_type, log_date, item["name"], json.dumps(metadata, ensure_ascii=False), timestamp, timestamp),
        )
        if item["type"] == "action":
            conn.execute("UPDATE items SET status = 'archived', updated_at = ? WHERE id = ?", (timestamp, item_id))
        return {"state": state, "done": state == "done", "skipped": state == "skipped", "log_id": cursor.lastrowid}


def toggle_check(payload: dict[str, Any]) -> dict[str, Any]:
    item_id = clean_id(payload.get("item_id"))
    log_date = clean_date(payload.get("log_date"), fallback=today_iso())
    check_type = clean_text(payload.get("type"), required=True)
    if check_type not in DONE_TYPES:
        raise ValidationError("Неверный тип отметки")
    with database() as conn:
        item = get_item(conn, item_id)
        if not item:
            raise LookupError("Элемент не найден")
        if TASK_DONE_TYPE.get(item["type"]) != check_type:
            raise ValidationError("Неверный тип отметки")
        if item["type"] == "action":
            existing = conn.execute(
                "SELECT type FROM logs WHERE item_id = ? AND type IN ('action_done', 'action_skipped')",
                (item_id,),
            ).fetchone()
        else:
            existing = conn.execute(
                "SELECT type FROM logs WHERE item_id = ? AND log_date = ? AND type IN ('routine_done', 'routine_skipped', 'supplement_taken', 'supplement_skipped')",
                (item_id, log_date),
            ).fetchone()
    target = "pending" if existing and existing["type"] in DONE_TYPES else "done"
    return set_task_state({"item_id": item_id, "log_date": log_date, "state": target})


def export_json_payload() -> dict[str, Any]:
    with database() as conn:
        conn.execute("BEGIN")
        items = item_rows(conn, status="all")
        logs = log_rows(conn)
        settings = [dict(row) for row in conn.execute("SELECT * FROM settings ORDER BY key").fetchall()]
    return {"format": "life-os", "version": 2, "exported_at": now_iso(), "items": items, "logs": logs, "settings": settings}


ITEM_IMPORT_COLUMNS = (
    "id", "type", "name", "area", "status", "target_value", "target_unit", "schedule",
    "frequency", "frequency_interval", "weekdays", "time_of_day", "scheduled_time", "start_date", "position",
    "notes", "metadata_json", "created_at", "updated_at",
)
LOG_IMPORT_COLUMNS = (
    "id", "item_id", "type", "log_date", "title", "value", "unit", "notes",
    "metadata_json", "created_at", "updated_at",
)


def normalize_import_payload(payload: dict[str, Any]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    if payload.get("format") != "life-os":
        raise ValidationError("Это не файл Life OS")
    if payload.get("version") != 2:
        raise ValidationError("Версия файла не поддерживается")
    raw_items = payload.get("items")
    raw_logs = payload.get("logs")
    raw_settings = payload.get("settings", [])
    if not isinstance(raw_items, list) or not isinstance(raw_logs, list) or not isinstance(raw_settings, list):
        raise ValidationError("В файле повреждена структура данных")
    if len(raw_items) + len(raw_logs) + len(raw_settings) > MAX_IMPORT_RECORDS:
        raise ValidationError("В файле слишком много записей")

    items: list[dict[str, Any]] = []
    item_ids: set[int] = set()
    item_types: dict[int, str] = {}
    for raw in raw_items:
        if not isinstance(raw, dict):
            raise ValidationError("Повреждена запись элемента")
        item_id = clean_id(raw.get("id"))
        if item_id <= 0 or item_id in item_ids:
            raise ValidationError("В файле повторяется идентификатор элемента")
        values = validate_item_payload(raw)
        timestamp = now_iso()
        normalized = {
            "id": item_id,
            **values,
            "status": values.get("status", "active"),
            "position": values.get("position", 0),
            "created_at": clean_text(raw.get("created_at"), limit=80) or timestamp,
            "updated_at": clean_text(raw.get("updated_at"), limit=80) or timestamp,
        }
        items.append({key: normalized.get(key) for key in ITEM_IMPORT_COLUMNS})
        item_ids.add(item_id)
        item_types[item_id] = values["type"]

    items_by_id = {item["id"]: item for item in items}
    metadata_by_id = {item["id"]: json.loads(item["metadata_json"]) for item in items}
    roles: set[str] = set()
    for item in items:
        metadata = json.loads(item.get("metadata_json") or "{}")
        goal_id = metadata.get("goal_id")
        if goal_id is not None and (goal_id not in item_ids or item_types[goal_id] != "goal"):
            raise ValidationError("Элемент ссылается на отсутствующую цель")
        if item["type"] == "goal" and item["status"] == "active":
            for role in ("primary", "nutrition_target"):
                if metadata.get(role):
                    if role in roles:
                        raise ValidationError("В файле повторяется роль цели")
                    roles.add(role)
        seen = {item["id"]}
        predecessor = metadata.get("after_item_id")
        while predecessor:
            if predecessor in seen:
                raise ValidationError("Привычки не могут образовывать замкнутую цепочку")
            seen.add(predecessor)
            if predecessor not in items_by_id or item_types[predecessor] != "routine":
                raise ValidationError("Неверная связанная привычка")
            predecessor = metadata_by_id[predecessor].get("after_item_id")

    logs: list[dict[str, Any]] = []
    log_ids: set[int] = set()
    daily_checks: set[tuple[int, str]] = set()
    action_checks: set[int] = set()
    checkin_dates: set[str] = set()
    expected_item_types = {
        "nutrition": "food", "workout_set": "exercise", "reading": "book",
        "routine_done": "routine", "routine_skipped": "routine",
        "action_done": "action", "action_skipped": "action",
        "supplement_taken": "supplement", "supplement_skipped": "supplement",
    }
    testing_items: set[int] = set()
    for raw in raw_logs:
        if not isinstance(raw, dict):
            raise ValidationError("Повреждена запись журнала")
        log_id = clean_id(raw.get("id"))
        if log_id <= 0 or log_id in log_ids:
            raise ValidationError("В файле повторяется идентификатор записи")
        values = validate_log_payload(raw)
        item_id = values.get("item_id")
        if item_id is not None and item_id not in item_ids:
            raise ValidationError("Запись ссылается на отсутствующий элемент")
        expected_type = expected_item_types.get(values["type"])
        if item_id is not None and expected_type and item_types[item_id] != expected_type:
            raise ValidationError("Запись связана с элементом неподходящего типа")
        metadata = json.loads(values["metadata_json"])
        if metadata.get("kind") == "adjustment" and item_id is not None:
            if values["type"] != "note" or item_types[item_id] != "routine":
                raise ValidationError("Запись связана с элементом неподходящего типа")
            if metadata.get("status") == "testing":
                if item_id in testing_items:
                    raise ValidationError("Сначала завершите текущую проверку этой привычки")
                testing_items.add(item_id)
        if values["type"] == "checkin":
            if values["log_date"] in checkin_dates:
                raise ValidationError("В файле повторяется состояние за день")
            checkin_dates.add(values["log_date"])
        elif item_id is not None and values["type"] in {"action_done", "action_skipped"}:
            if item_id in action_checks:
                raise ValidationError("В файле повторяется состояние разового действия")
            action_checks.add(item_id)
        elif item_id is not None and values["type"] in TASK_STATE_LOG_TYPES:
            check_key = (item_id, values["log_date"])
            if check_key in daily_checks:
                raise ValidationError("В файле повторяется дневная отметка")
            daily_checks.add(check_key)
        timestamp = now_iso()
        normalized = {
            "id": log_id,
            **values,
            "created_at": clean_text(raw.get("created_at"), limit=80) or timestamp,
            "updated_at": clean_text(raw.get("updated_at"), limit=80),
        }
        logs.append({key: normalized.get(key) for key in LOG_IMPORT_COLUMNS})
        log_ids.add(log_id)

    settings: list[dict[str, Any]] = []
    setting_keys: set[str] = set()
    for raw in raw_settings:
        if not isinstance(raw, dict):
            raise ValidationError("Повреждена настройка")
        key = clean_text(raw.get("key"), required=True, limit=120)
        if key in setting_keys:
            raise ValidationError("В файле повторяется настройка")
        value_json = raw.get("value_json", "null")
        if not isinstance(value_json, str):
            value_json = json.dumps(value_json, ensure_ascii=False)
        try:
            json.loads(value_json)
        except json.JSONDecodeError as exc:
            raise ValidationError("В файле повреждена настройка") from exc
        settings.append({"key": key, "value_json": value_json, "updated_at": clean_text(raw.get("updated_at"), limit=80) or now_iso()})
        setting_keys.add(key)

    dates = [entry["log_date"] for entry in logs]
    summary = {
        "items": len(items),
        "logs": len(logs),
        "settings": len(settings),
        "first_date": min(dates) if dates else None,
        "last_date": max(dates) if dates else None,
        "exported_at": clean_text(payload.get("exported_at"), limit=80),
    }
    return {"items": items, "logs": logs, "settings": settings}, summary


def preview_import(payload: dict[str, Any]) -> dict[str, Any]:
    _, summary = normalize_import_payload(payload)
    return summary


def replace_from_import(payload: dict[str, Any]) -> dict[str, Any]:
    with BACKUP_LOCK:
        return _replace_from_import(payload)


def _replace_from_import(payload: dict[str, Any]) -> dict[str, Any]:
    normalized, summary = normalize_import_payload(payload)
    safety_backup = create_backup("safety")
    with database() as conn:
        conn.execute("DELETE FROM logs")
        conn.execute("DELETE FROM items")
        conn.execute("DELETE FROM settings")
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('items', 'logs')")
        for item in normalized["items"]:
            conn.execute(
                f"INSERT INTO items ({', '.join(ITEM_IMPORT_COLUMNS)}) VALUES ({', '.join('?' for _ in ITEM_IMPORT_COLUMNS)})",
                [item[key] for key in ITEM_IMPORT_COLUMNS],
            )
        for item in normalized["items"]:
            validate_habit_link(conn, item["id"], item)
        for log in normalized["logs"]:
            conn.execute(
                f"INSERT INTO logs ({', '.join(LOG_IMPORT_COLUMNS)}) VALUES ({', '.join('?' for _ in LOG_IMPORT_COLUMNS)})",
                [log[key] for key in LOG_IMPORT_COLUMNS],
            )
        for setting in normalized["settings"]:
            conn.execute(
                "INSERT INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                (setting["key"], setting["value_json"], setting["updated_at"]),
            )
    return {**summary, "backup": safety_backup}


def export_csv_text() -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["record", "id", "type", "date", "name", "area", "value", "unit", "status", "frequency", "weekdays", "time_of_day", "scheduled_time", "notes", "metadata"])
    with database() as conn:
        conn.execute("BEGIN")
        for item in item_rows(conn, status="all"):
            writer.writerow(["item", item["id"], item["type"], item["created_at"], item["name"], item.get("area"), item.get("target_value"), item.get("target_unit"), item.get("status"), item.get("frequency"), ",".join(str(day) for day in item.get("weekdays") or []), item.get("time_of_day"), item.get("scheduled_time"), item.get("notes"), json.dumps(item["metadata"], ensure_ascii=False)])
        for log in reversed(log_rows(conn)):
            writer.writerow(["log", log["id"], log["type"], log["log_date"], log["title"], log.get("item_area"), log.get("value"), log.get("unit"), "", "", "", "", "", log.get("notes"), json.dumps(log["metadata"], ensure_ascii=False)])
    return output.getvalue()


def database_schema_version() -> int:
    if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
        return 0
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            table = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'schema_meta'").fetchone()
            if not table:
                legacy = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name IN ('items', 'logs') LIMIT 1").fetchone()
                return 1 if legacy else 0
            row = conn.execute("SELECT MAX(version) FROM schema_meta").fetchone()
            return int(row[0] or 1)
    except sqlite3.DatabaseError:
        return 0


def database_has_user_data() -> bool:
    if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
        return False
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name IN ('items', 'logs')").fetchall()}
            return any(conn.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() for table in tables)
    except sqlite3.DatabaseError:
        return False


def backup_kind(name: str) -> str:
    if name.startswith("life-auto-"):
        return "automatic"
    if name.startswith("life-safety-"):
        return "safety"
    if name.startswith("life-before-v"):
        return "migration"
    return "manual"


def backup_record(path: Path) -> dict[str, Any]:
    return {
        "name": path.name,
        "kind": backup_kind(path.name),
        "size": path.stat().st_size,
        "created_at": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds"),
    }


def create_backup(kind: str = "manual") -> dict[str, Any]:
    prefixes = {
        "manual": "life",
        "automatic": "life-auto",
        "safety": "life-safety",
        "migration": f"life-before-v{CURRENT_SCHEMA_VERSION}",
    }
    if kind not in prefixes:
        raise ValidationError("Неизвестный тип резервной копии")
    with BACKUP_LOCK:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        target = BACKUP_DIR / f"{prefixes[kind]}-{stamp}.sqlite3"
        with database() as source, closing(sqlite3.connect(target)) as destination:
            source.backup(destination)
        return backup_record(target)


def prune_automatic_backups(retention: int = AUTO_BACKUP_RETENTION) -> None:
    automatic = sorted(BACKUP_DIR.glob("life-auto-*.sqlite3"), key=lambda path: path.stat().st_mtime, reverse=True)
    for path in automatic[max(1, retention):]:
        path.unlink(missing_ok=True)


def ensure_daily_backup() -> dict[str, Any] | None:
    if not database_has_user_data():
        return None
    with BACKUP_LOCK:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        day = datetime.now().strftime("%Y%m%d")
        existing = sorted(BACKUP_DIR.glob(f"life-auto-{day}-*.sqlite3"), key=lambda path: path.stat().st_mtime, reverse=True)
        if existing:
            return backup_record(existing[0])
        result = create_backup("automatic")
        prune_automatic_backups()
        return result


def list_backups() -> list[dict[str, Any]]:
    if not BACKUP_DIR.exists():
        return []
    paths = sorted(BACKUP_DIR.glob("life-*.sqlite3"), key=lambda path: path.stat().st_mtime, reverse=True)
    return [backup_record(path) for path in paths[:60]]


def backup_path(name: str) -> Path:
    clean_name = unquote(name)
    if Path(clean_name).name != clean_name or not re.fullmatch(r"life-[A-Za-z0-9._-]+\.sqlite3", clean_name):
        raise ValidationError("Неверное имя резервной копии")
    path = (BACKUP_DIR / clean_name).resolve()
    if path.parent != BACKUP_DIR.resolve() or not path.is_file():
        raise LookupError("Резервная копия не найдена")
    return path


@contextmanager
def prepared_backup(path: Path):
    """Migrate a private copy first; a bad backup never replaces the live DB."""
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as source, closing(sqlite3.connect(":memory:")) as conn:
            source.backup(conn)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}
            if integrity != "ok" or not {"items", "logs"}.issubset(tables):
                raise ValidationError("Резервная копия повреждена")
            if "schema_meta" in tables:
                version = int(conn.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0] or 1)
                if version > CURRENT_SCHEMA_VERSION:
                    raise ValidationError("Копия создана более новой версией Life OS")
            migrate_db(conn)
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            if (not set(ITEM_IMPORT_COLUMNS).issubset(_column_names(conn, "items"))
                    or not set(LOG_IMPORT_COLUMNS).issubset(_column_names(conn, "logs"))
                    or not {"key", "value_json", "updated_at"}.issubset(_column_names(conn, "settings"))
                    or conn.execute("PRAGMA foreign_key_check").fetchone()):
                raise ValidationError("Резервная копия повреждена")
            for table in ("items", "logs"):
                for row in conn.execute(f"SELECT metadata_json FROM {table}"):
                    if not isinstance(json.loads(row[0]), dict):
                        raise ValidationError("Резервная копия повреждена")
            for row in conn.execute("SELECT value_json FROM settings"):
                json.loads(row[0])
            conn.commit()
            yield conn
    except (sqlite3.DatabaseError, ValueError, TypeError) as exc:
        if isinstance(exc, ValidationError):
            raise
        raise ValidationError("Резервная копия повреждена") from exc


def inspect_backup(path: Path) -> dict[str, int]:
    with prepared_backup(path) as conn:
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("items", "logs")}


def restore_backup(name: str) -> dict[str, Any]:
    with BACKUP_LOCK:
        source_path = backup_path(name)
        with prepared_backup(source_path) as source:
            summary = {table: source.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("items", "logs")}
            safety_backup = create_backup("safety")
            with closing(sqlite3.connect(DB_PATH)) as destination:
                source.backup(destination)
        ensure_daily_backup()
        return {**summary, "restored": source_path.name, "backup": safety_backup}


def read_json(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    raw_length = handler.headers.get("Content-Length", "0")
    if not re.fullmatch(r"\d+", raw_length):
        raise ValidationError("Неверный JSON")
    length = int(raw_length)
    if length > MAX_IMPORT_BYTES:
        raise ValidationError("Файл слишком большой")
    raw = handler.rfile.read(length) if length else b"{}"
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValidationError("Неверный JSON") from exc
    if not isinstance(payload, dict):
        raise ValidationError("Ожидался объект")
    return payload


def send_json(handler: BaseHTTPRequestHandler, payload: Any, status: int = 200) -> None:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    if handler.command != "HEAD":
        handler.wfile.write(body)


def send_file(handler: BaseHTTPRequestHandler, path: Path) -> None:
    target = path.resolve()
    if not target.is_file() or not (target == WEB_ROOT.resolve() or WEB_ROOT.resolve() in target.parents):
        handler.send_error(404)
        return
    body = target.read_bytes()
    content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if content_type.startswith("text/") or target.suffix in {".js", ".json"}:
        content_type += "; charset=utf-8"
    handler.send_response(200)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-cache")
    handler.end_headers()
    if handler.command != "HEAD":
        handler.wfile.write(body)


def send_download(handler: BaseHTTPRequestHandler, path: Path, filename: str) -> None:
    body = path.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", "application/vnd.sqlite3")
    handler.send_header("Content-Disposition", f'attachment; filename="{filename}"')
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    if handler.command != "HEAD":
        handler.wfile.write(body)


class LifeOSHandler(BaseHTTPRequestHandler):
    def handle_one_request(self) -> None:
        token = LANGUAGE.set("de")
        try:
            super().handle_one_request()
        finally:
            LANGUAGE.reset(token)

    def _set_language(self) -> None:
        LANGUAGE.set(resolve_language(self.headers.get("X-LifeOS-Language")))

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _handle_error(self, exc: Exception) -> None:
        if isinstance(exc, ValidationError):
            send_json(self, {"error": translate_error(str(exc))}, 400)
        elif isinstance(exc, LookupError):
            send_json(self, {"error": translate_error(str(exc))}, 404)
        elif isinstance(exc, sqlite3.IntegrityError):
            send_json(self, {"error": tr("Такая запись уже существует")}, 409)
        else:
            print(f"Request error: {exc}")
            send_json(self, {"error": tr("Не удалось выполнить действие")}, 500)

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        self._set_language()
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/translations.js":
                body = ("globalThis.LIFE_TRANSLATIONS = " + json.dumps(CATALOGUE, ensure_ascii=False) + ";").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
            if parsed.path == "/api/health":
                send_json(self, health_payload())
                return
            if parsed.path == "/api/dashboard":
                send_json(self, dashboard_payload((query.get("date") or [None])[0]))
                return
            if parsed.path == "/api/items":
                with database() as conn:
                    result = item_rows(conn, status=(query.get("status") or ["active"])[0], item_type=(query.get("type") or [None])[0])
                send_json(self, result)
                return
            if parsed.path == "/api/logs":
                limit_raw = (query.get("limit") or [None])[0]
                with database() as conn:
                    result = log_rows(
                        conn,
                        log_date=(query.get("date") or [None])[0],
                        start_date=(query.get("from") or [None])[0],
                        end_date=(query.get("to") or [None])[0],
                        log_type=(query.get("type") or [None])[0],
                        limit=int(limit_raw) if limit_raw else None,
                    )
                send_json(self, result)
                return
            if parsed.path == "/api/search":
                limit_raw = (query.get("limit") or [30])[0]
                try:
                    limit = int(limit_raw)
                except (TypeError, ValueError) as exc:
                    raise ValidationError("Неверное ограничение поиска") from exc
                send_json(self, search_payload((query.get("q") or [""])[0], limit))
                return
            if parsed.path == "/api/books":
                send_json(self, books_payload((query.get("status") or [None])[0]))
                return
            if parsed.path == "/api/insights":
                send_json(self, insights_payload(int((query.get("days") or [7])[0])))
                return
            if parsed.path == "/api/backups":
                send_json(self, list_backups())
                return
            backup_match = re.fullmatch(r"/api/backups/([^/]+)", parsed.path)
            if backup_match:
                path = backup_path(backup_match.group(1))
                send_download(self, path, path.name)
                return
            if parsed.path == "/api/export.json":
                send_json(self, export_json_payload())
                return
            if parsed.path == "/api/export.csv":
                body = ("\ufeff" + export_csv_text()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", "attachment; filename=life-os-export.csv")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
            if parsed.path in {"/", "/index.html"}:
                send_file(self, WEB_ROOT / "index.html")
                return
            candidate = WEB_ROOT / parsed.path.lstrip("/")
            send_file(self, candidate)
        except Exception as exc:
            self._handle_error(exc)

    def do_POST(self) -> None:
        self._set_language()
        parsed = urlparse(self.path)
        try:
            if parsed.path in {"/api/items", "/api/logs", "/api/nutrition-with-meal", "/api/reading-with-book", "/api/checks", "/api/task-state"}:
                ensure_daily_backup()
            payload = read_json(self)
            if parsed.path == "/api/tasks/order":
                ensure_daily_backup()
                send_json(self, reorder_tasks(payload))
                return
            if parsed.path == "/api/adjustments":
                ensure_daily_backup()
                send_json(self, create_adjustment(payload), 201)
                return
            adjustment_match = re.fullmatch(r"/api/adjustments/(\d+)/resolve", parsed.path)
            if adjustment_match:
                ensure_daily_backup()
                send_json(self, resolve_adjustment(int(adjustment_match.group(1)), payload))
                return
            if parsed.path == "/api/items":
                send_json(self, create_item(payload), 201)
                return
            if parsed.path == "/api/logs":
                send_json(self, create_log(payload), 201)
                return
            if parsed.path == "/api/nutrition-with-meal":
                send_json(self, create_nutrition_with_meal(payload), 201)
                return
            if parsed.path == "/api/reading-with-book":
                send_json(self, create_reading_with_book(payload), 201)
                return
            if parsed.path == "/api/checks":
                send_json(self, toggle_check(payload))
                return
            if parsed.path == "/api/task-state":
                send_json(self, set_task_state(payload))
                return
            if parsed.path == "/api/backups":
                send_json(self, create_backup(), 201)
                return
            if parsed.path == "/api/import/preview":
                send_json(self, preview_import(payload))
                return
            if parsed.path == "/api/import":
                if payload.get("confirm") is not True or not isinstance(payload.get("data"), dict):
                    raise ValidationError("Импорт не подтверждён")
                send_json(self, replace_from_import(payload["data"]), 201)
                return
            restore_match = re.fullmatch(r"/api/backups/([^/]+)/restore", parsed.path)
            if restore_match:
                if payload.get("confirm") is not True:
                    raise ValidationError("Восстановление не подтверждено")
                send_json(self, restore_backup(restore_match.group(1)))
                return
            self.send_error(404)
        except Exception as exc:
            self._handle_error(exc)

    def do_PATCH(self) -> None:
        self._set_language()
        parsed = urlparse(self.path)
        try:
            ensure_daily_backup()
            payload = read_json(self)
            item_match = re.fullmatch(r"/api/items/(\d+)", parsed.path)
            log_match = re.fullmatch(r"/api/logs/(\d+)", parsed.path)
            book_status_match = re.fullmatch(r"/api/books/(\d+)/status", parsed.path)
            if book_status_match:
                status = clean_text(payload.get("status"), required=True)
                send_json(self, update_book_status(int(book_status_match.group(1)), status))
                return
            if item_match:
                send_json(self, update_item(int(item_match.group(1)), payload))
                return
            if log_match:
                send_json(self, update_log(int(log_match.group(1)), payload))
                return
            self.send_error(404)
        except Exception as exc:
            self._handle_error(exc)

    def do_DELETE(self) -> None:
        self._set_language()
        parsed = urlparse(self.path)
        try:
            ensure_daily_backup()
            permanent_match = re.fullmatch(r"/api/items/(\d+)/permanent", parsed.path)
            if permanent_match:
                payload = read_json(self)
                send_json(self, permanently_delete_task(int(permanent_match.group(1)), confirmed=payload.get("confirm")))
                return
            item_match = re.fullmatch(r"/api/items/(\d+)", parsed.path)
            log_match = re.fullmatch(r"/api/logs/(\d+)", parsed.path)
            if item_match:
                send_json(self, archive_item(int(item_match.group(1))))
                return
            if log_match:
                delete_log(int(log_match.group(1)))
                send_json(self, {"deleted": True})
                return
            self.send_error(404)
        except Exception as exc:
            self._handle_error(exc)


def _main_unlocked() -> None:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), LifeOSHandler)
    except OSError as exc:
        raise SystemExit(f"Port {PORT} konnte nicht geöffnet werden. Life OS läuft möglicherweise bereits. Öffnen Sie http://127.0.0.1:{PORT} oder setzen Sie einen anderen LIFEOS_PORT. ({exc})") from exc
    try:
        init_db()
    except Exception:
        server.server_close()
        raise
    print(f"Life OS läuft unter http://127.0.0.1:{PORT}")
    print(f"Datenbank: {DB_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    try:
        from .ownership import DatabaseLease
    except ImportError:
        from ownership import DatabaseLease
    with DatabaseLease(DB_PATH):
        _main_unlocked()


if __name__ == "__main__":
    main()
