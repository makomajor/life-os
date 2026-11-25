import tempfile
import sqlite3
import unittest
from datetime import date, timedelta
from pathlib import Path

from app import lifeos


class LifeOSTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = lifeos.DB_PATH
        self.original_backup_dir = lifeos.BACKUP_DIR
        root = Path(self.temp_dir.name)
        lifeos.DB_PATH = root / "life.sqlite3"
        lifeos.BACKUP_DIR = root / "backups"
        lifeos.init_db()

    def tearDown(self):
        lifeos.DB_PATH = self.original_db_path
        lifeos.BACKUP_DIR = self.original_backup_dir
        self.temp_dir.cleanup()

    def create_scheduled_item(self, item_type: str, name: str):
        return lifeos.create_item(
            {
                "type": item_type,
                "name": name,
                "area": "body",
                "frequency": "daily",
                "time_of_day": "morning",
                "start_date": "2026-08-01",
                "metadata": {},
            }
        )

    def test_dashboard_and_check_toggle(self):
        routine = self.create_scheduled_item("routine", "Вода")
        self.create_scheduled_item("supplement", "Магний")

        dashboard = lifeos.dashboard_payload("2026-08-03")
        self.assertEqual(dashboard["task_summary"], {"total": 2, "done": 0, "skipped": 0})
        self.assertEqual(dashboard["score"], 0)

        result = lifeos.toggle_check(
            {
                "item_id": routine["id"],
                "type": "routine_done",
                "log_date": "2026-08-03",
            }
        )
        self.assertTrue(result["done"])
        self.assertEqual(lifeos.dashboard_payload("2026-08-03")["score"], 50)

        result = lifeos.toggle_check(
            {
                "item_id": routine["id"],
                "type": "routine_done",
                "log_date": "2026-08-03",
            }
        )
        self.assertFalse(result["done"])
        self.assertEqual(lifeos.dashboard_payload("2026-08-03")["score"], 0)

    def test_daily_guidance_follows_current_state(self):
        today = date.today().isoformat()
        empty = lifeos.dashboard_payload(today)
        self.assertEqual(empty["guidance"]["kind"], "empty_start")
        self.assertEqual(empty["guidance"]["action"]["kind"], "add_action")

        lifeos.create_item({
            "type": "goal", "name": "Вернуть ритм", "area": "growth", "frequency": "none",
            "metadata": {"primary": True},
        })
        routine = lifeos.create_item({
            "type": "routine", "name": "Разобрать стол", "area": "home", "frequency": "daily",
            "time_of_day": "anytime", "start_date": today, "metadata": {},
        })
        pending = lifeos.dashboard_payload(today)
        self.assertEqual(pending["guidance"]["kind"], "next_task")
        self.assertIn("Разобрать стол", pending["guidance"]["title"])

        lifeos.set_task_state({"item_id": routine["id"], "log_date": today, "state": "done"})
        complete = lifeos.dashboard_payload(today)
        self.assertEqual(complete["guidance"]["kind"], "day_complete_checkin")
        self.assertEqual(complete["guidance"]["action"]["kind"], "add_checkin")
        lifeos.create_log({
            "type": "checkin", "title": "Состояние", "log_date": today,
            "metadata": {"energy": 4, "mood": 4},
        })
        complete = lifeos.dashboard_payload(today)
        self.assertEqual(complete["guidance"]["kind"], "day_complete")
        self.assertEqual(complete["guidance"]["action"]["kind"], "add_note")

        previous = lifeos.dashboard_payload((date.today() - timedelta(days=1)).isoformat())
        self.assertEqual(previous["guidance"]["kind"], "past_day")

    def test_daily_guidance_does_not_require_a_goal(self):
        today = date.today().isoformat()
        routine = lifeos.create_item({
            "type": "routine", "name": "Убрать на кухне", "area": "home",
            "frequency": "daily", "time_of_day": "evening", "start_date": today, "metadata": {},
        })
        pending = lifeos.dashboard_payload(today)
        self.assertIsNone(pending["focus_goal"])
        self.assertEqual(pending["guidance"]["kind"], "next_task")
        self.assertIn(routine["name"], pending["guidance"]["title"])

        lifeos.set_task_state({"item_id": routine["id"], "log_date": today, "state": "done"})
        closed = lifeos.dashboard_payload(today)
        self.assertEqual(closed["guidance"]["kind"], "day_complete_checkin")
        lifeos.create_log({
            "type": "checkin", "title": "Состояние", "log_date": today,
            "metadata": {"energy": 4},
        })
        reviewed = lifeos.dashboard_payload(today)
        self.assertEqual(reviewed["guidance"]["kind"], "day_complete")

    def test_search_finds_active_archived_and_historical_data(self):
        goal = lifeos.create_item({
            "type": "goal", "name": "Собрать спокойную систему", "area": "growth",
            "frequency": "none", "notes": "Маленькие последовательные шаги", "metadata": {},
        })
        book = lifeos.create_item({
            "type": "book", "name": "Сила маленьких шагов", "area": "growth",
            "frequency": "none", "notes": "Про устойчивые изменения",
            "metadata": {"author": "Неизвестный автор", "reading_status": "started"},
        })
        lifeos.archive_item(book["id"])
        note = lifeos.create_log({
            "type": "note", "title": "Решение недели", "log_date": "2026-08-03",
            "notes": "Делать один маленький шаг каждый день", "metadata": {},
        })

        by_phrase = lifeos.search_payload("МАЛЕНЬКИЙ шаг")
        self.assertEqual(by_phrase["count"], 1)
        self.assertEqual(by_phrase["results"][0]["id"], note["id"])
        self.assertEqual(by_phrase["results"][0]["kind"], "log")

        by_title = lifeos.search_payload("маленьк шаг")
        matches = {(result["kind"], result["id"]) for result in by_title["results"]}
        self.assertIn(("item", goal["id"]), matches)
        self.assertIn(("item", book["id"]), matches)
        self.assertIn(("log", note["id"]), matches)
        archived = next(result for result in by_title["results"] if result["id"] == book["id"])
        self.assertEqual(archived["status"], "archived")

        self.assertEqual(lifeos.search_payload("м")["results"], [])
        self.assertEqual(len(lifeos.search_payload("шаг", limit=1)["results"]), 1)

    def test_one_time_action_lifecycle_and_overdue_carry_over(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        goal = lifeos.create_item({
            "type": "goal", "name": "Подготовить запуск", "area": "work", "frequency": "none",
            "metadata": {"primary": True},
        })
        action = lifeos.create_item({
            "type": "action", "name": "Собрать список рисков", "area": "work", "frequency": "daily",
            "time_of_day": "morning", "start_date": yesterday.isoformat(), "metadata": {"goal_id": goal["id"]},
        })
        self.assertEqual(action["frequency"], "none")
        self.assertEqual(action["time_of_day"], "morning")

        planned_day = lifeos.dashboard_payload(yesterday.isoformat())
        self.assertEqual(planned_day["tasks"][0]["state"], "pending")
        current = lifeos.dashboard_payload(today.isoformat())
        self.assertTrue(current["tasks"][0]["overdue"])
        self.assertEqual(current["tasks"][0]["goal_name"], goal["name"])

        done = lifeos.set_task_state({"item_id": action["id"], "log_date": today.isoformat(), "state": "done"})
        self.assertEqual(done["state"], "done")
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, action["id"])["status"], "archived")
        completed_today = lifeos.dashboard_payload(today.isoformat())
        self.assertEqual(completed_today["tasks"][0]["state"], "done")
        self.assertEqual(completed_today["tasks"][0]["resolved_date"], today.isoformat())
        self.assertEqual(lifeos.dashboard_payload(tomorrow.isoformat())["tasks"], [])
        self.assertEqual(lifeos.dashboard_payload(yesterday.isoformat())["tasks"][0]["state"], "pending")

        pending = lifeos.set_task_state({"item_id": action["id"], "log_date": today.isoformat(), "state": "pending"})
        self.assertEqual(pending["state"], "pending")
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, action["id"])["status"], "active")
            self.assertEqual(len([log for log in lifeos.log_rows(conn) if log["type"].startswith("action_")]), 0)

        skipped = lifeos.set_task_state({"item_id": action["id"], "log_date": today.isoformat(), "state": "skipped"})
        self.assertEqual(skipped["state"], "skipped")
        self.assertEqual(lifeos.dashboard_payload(today.isoformat())["tasks"][0]["state"], "skipped")
        rhythm_today = lifeos.insights_payload()["days"][-1]
        self.assertEqual((rhythm_today["due"], rhythm_today["skipped"]), (1, 1))
        exported = lifeos.export_json_payload()
        self.assertEqual(lifeos.preview_import(exported)["items"], 2)
        with self.assertRaisesRegex(lifeos.ValidationError, "Связанная цель"):
            lifeos.create_item({
                "type": "action", "name": "Неверная связь", "area": "work", "frequency": "none",
                "start_date": today.isoformat(), "metadata": {"goal_id": 9999},
            })

    def test_task_skip_state_and_routine_stats(self):
        routine = self.create_scheduled_item("routine", "Чтение утром")
        selected = date.today().isoformat()

        skipped = lifeos.set_task_state({"item_id": routine["id"], "log_date": selected, "state": "skipped"})
        self.assertEqual(skipped["state"], "skipped")
        dashboard = lifeos.dashboard_payload(selected)
        self.assertEqual(dashboard["tasks"][0]["state"], "skipped")
        self.assertEqual(dashboard["task_summary"], {"total": 1, "done": 0, "skipped": 1})

        done = lifeos.set_task_state({"item_id": routine["id"], "log_date": selected, "state": "done"})
        self.assertEqual(done["state"], "done")
        with lifeos.database() as conn:
            state_logs = [log for log in lifeos.log_rows(conn) if log["type"] in lifeos.TASK_STATE_LOG_TYPES]
        self.assertEqual(len(state_logs), 1)
        self.assertEqual(state_logs[0]["type"], "routine_done")

        insights = lifeos.insights_payload()
        stats = insights["routine_stats"][0]
        self.assertEqual(stats["done"], 1)
        self.assertEqual(stats["streak"], 1)
        self.assertEqual(insights["days"][-1]["logs"], 0)

        pending = lifeos.set_task_state({"item_id": routine["id"], "log_date": selected, "state": "pending"})
        self.assertEqual(pending["state"], "pending")
        with lifeos.database() as conn:
            self.assertEqual(len([log for log in lifeos.log_rows(conn) if log["type"] in lifeos.TASK_STATE_LOG_TYPES]), 0)

    def test_goal_roles_are_independent_and_unique(self):
        focus = lifeos.create_item(
            {
                "type": "goal",
                "name": "Запустить проект",
                "area": "work",
                "frequency": "none",
                "metadata": {"primary": True, "nutrition_target": False},
            }
        )
        nutrition = lifeos.create_item(
            {
                "type": "goal",
                "name": "Стабильное питание",
                "area": "body",
                "frequency": "none",
                "metadata": {"primary": False, "nutrition_target": True, "calorie_target": 2200, "protein_target": 150},
            }
        )
        dashboard = lifeos.dashboard_payload("2026-08-03")
        self.assertEqual(dashboard["focus_goal"]["id"], focus["id"])
        self.assertEqual(dashboard["nutrition"]["target"]["calories"], 2200)
        self.assertEqual(dashboard["nutrition"]["target"]["protein"], 150)

        promoted = lifeos.update_item(nutrition["id"], {"metadata": {**nutrition["metadata"], "primary": True}})
        self.assertTrue(promoted["metadata"]["primary"])
        with lifeos.database() as conn:
            previous = lifeos.get_item(conn, focus["id"])
        self.assertNotIn("primary", previous["metadata"])
        self.assertEqual(lifeos.dashboard_payload("2026-08-03")["focus_goal"]["id"], nutrition["id"])

        second_nutrition = lifeos.create_item(
            {
                "type": "goal",
                "name": "Новый ориентир",
                "area": "body",
                "frequency": "none",
                "metadata": {"nutrition_target": True, "calorie_target": 2000},
            }
        )
        with lifeos.database() as conn:
            previous_nutrition = lifeos.get_item(conn, nutrition["id"])
        self.assertNotIn("nutrition_target", previous_nutrition["metadata"])
        self.assertEqual(lifeos.dashboard_payload("2026-08-03")["nutrition"]["target"]["calories"], 2000)
        self.assertEqual(second_nutrition["metadata"]["nutrition_target"], True)

    def test_weekday_and_interval_schedules(self):
        weekday_item = self.create_scheduled_item("routine", "Понедельник")
        weekday_item.update({"frequency": "weekdays", "weekdays": [0]})
        self.assertTrue(lifeos.item_is_due(weekday_item, date(2026, 8, 3)))
        self.assertFalse(lifeos.item_is_due(weekday_item, date(2026, 8, 4)))

        interval_item = self.create_scheduled_item("supplement", "Через день")
        interval_item.update({"frequency": "interval", "frequency_interval": 2})
        self.assertTrue(lifeos.item_is_due(interval_item, date(2026, 8, 3)))
        self.assertFalse(lifeos.item_is_due(interval_item, date(2026, 8, 4)))

    def test_exact_times_are_validated_sorted_and_used_by_guidance(self):
        with self.assertRaisesRegex(lifeos.ValidationError, "Неверное время"):
            lifeos.create_item({
                "type": "routine", "name": "Неверное время", "area": "body",
                "frequency": "daily", "scheduled_time": "24:30", "metadata": {},
            })

        today = date.today().isoformat()
        lifeos.create_item({
            "type": "goal", "name": "Спокойный день", "area": "growth",
            "frequency": "none", "metadata": {"primary": True},
        })
        evening = lifeos.create_item({
            "type": "routine", "name": "Вечерний итог", "area": "mind",
            "frequency": "daily", "time_of_day": "morning", "scheduled_time": "20:30",
            "start_date": today, "metadata": {},
        })
        morning = lifeos.create_item({
            "type": "routine", "name": "Стакан воды", "area": "body",
            "frequency": "daily", "time_of_day": "evening", "scheduled_time": "08:15",
            "start_date": today, "metadata": {},
        })
        daytime = lifeos.create_item({
            "type": "supplement", "name": "Добавка", "area": "body",
            "frequency": "daily", "scheduled_time": "13:00", "start_date": today, "metadata": {},
        })
        self.assertEqual(morning["time_of_day"], "morning")
        self.assertEqual(daytime["time_of_day"], "anytime")
        self.assertEqual(evening["time_of_day"], "evening")

        dashboard = lifeos.dashboard_payload(today)
        self.assertEqual([task["name"] for task in dashboard["tasks"]], ["Стакан воды", "Добавка", "Вечерний итог"])
        self.assertIn("08:15", dashboard["guidance"]["title"])
        self.assertIn("Стакан воды", dashboard["guidance"]["title"])
        exported_item = next(item for item in lifeos.export_json_payload()["items"] if item["id"] == morning["id"])
        self.assertEqual(exported_item["scheduled_time"], "08:15")
        csv_export = lifeos.export_csv_text()
        self.assertIn("scheduled_time", csv_export.splitlines()[0])
        self.assertIn("20:30", csv_export)

        updated = lifeos.update_item(morning["id"], {"scheduled_time": None, "time_of_day": "evening"})
        self.assertIsNone(updated["scheduled_time"])
        self.assertEqual(updated["time_of_day"], "evening")

    def test_schedule_validation_and_item_normalization(self):
        with self.assertRaisesRegex(lifeos.ValidationError, "хотя бы один день"):
            lifeos.create_item({
                "type": "routine", "name": "Пустое расписание", "area": "body",
                "frequency": "weekdays", "weekdays": [], "metadata": {},
            })

        goal = lifeos.create_item({
            "type": "goal", "name": "Фокус", "area": "growth",
            "frequency": "daily", "weekdays": [0, 1], "time_of_day": "morning", "metadata": {},
        })
        self.assertEqual(goal["frequency"], "none")
        self.assertEqual(goal["weekdays"], [])
        self.assertEqual(goal["time_of_day"], "anytime")
        self.assertIsNone(goal["scheduled_time"])

        routine = self.create_scheduled_item("routine", "Тренировка")
        with self.assertRaisesRegex(lifeos.ValidationError, "хотя бы один день"):
            lifeos.update_item(routine["id"], {"frequency": "weekdays", "weekdays": []})
        updated = lifeos.update_item(routine["id"], {"frequency": "weekdays", "weekdays": [2, 4]})
        self.assertEqual(updated["weekdays"], [2, 4])
        self.assertEqual(updated["frequency_interval"], 1)
        with self.assertRaisesRegex(lifeos.ValidationError, "Тип созданного элемента"):
            lifeos.update_item(routine["id"], {"type": "action"})

    def test_log_lifecycle_and_latest_weight(self):
        entry = lifeos.create_log(
            {
                "type": "weight",
                "title": "Вес",
                "log_date": "2026-08-02",
                "value": 82.4,
                "unit": "кг",
                "metadata": {},
            }
        )
        updated = lifeos.update_log(entry["id"], {"value": 82.1})
        self.assertEqual(updated["value"], 82.1)
        self.assertEqual(lifeos.dashboard_payload("2026-08-03")["weight"]["value"], 82.1)

        lifeos.delete_log(entry["id"])
        self.assertIsNone(lifeos.dashboard_payload("2026-08-03")["weight"])

    def test_daily_checkin_is_unique_editable_and_summarized(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        first = lifeos.create_log({
            "type": "checkin", "title": "Состояние", "log_date": yesterday.isoformat(),
            "notes": "Спокойное утро",
            "metadata": {"sleep_hours": 7.5, "sleep_quality": 4, "energy": 3, "mood": 4},
        })
        self.assertEqual(first["metadata"]["sleep_hours"], 7.5)
        with self.assertRaisesRegex(lifeos.ValidationError, "уже записано"):
            lifeos.create_log({
                "type": "checkin", "title": "Состояние", "log_date": yesterday.isoformat(),
                "metadata": {"energy": 2},
            })
        with self.assertRaisesRegex(lifeos.ValidationError, "целыми числами"):
            lifeos.create_log({
                "type": "checkin", "title": "Состояние", "log_date": today.isoformat(),
                "metadata": {"mood": 3.5},
            })

        updated = lifeos.update_log(first["id"], {"metadata": {**first["metadata"], "energy": 4}})
        self.assertEqual(updated["metadata"]["energy"], 4)
        cleared = lifeos.update_log(first["id"], {"metadata": {"sleep_hours": 7.5, "mood": 4}})
        self.assertNotIn("sleep_quality", cleared["metadata"])
        self.assertNotIn("energy", cleared["metadata"])
        with self.assertRaisesRegex(lifeos.ValidationError, "Тип созданной записи"):
            lifeos.update_log(first["id"], {"type": "note"})

        lifeos.create_log({
            "type": "checkin", "title": "Состояние", "log_date": today.isoformat(),
            "metadata": {"sleep_hours": 6.5, "sleep_quality": 3, "energy": 2, "mood": 3},
        })
        dashboard = lifeos.dashboard_payload(today.isoformat())
        self.assertEqual(dashboard["checkin"]["metadata"]["mood"], 3)
        summary = lifeos.insights_payload()["checkin_summary"]
        self.assertEqual(summary["logged_days"], 2)
        self.assertEqual(summary["average"], {"sleep_hours": 7.0, "sleep_quality": 3.0, "energy": 2.0, "mood": 3.5})

    def test_manual_task_order_overrides_default_priority_and_is_scoped_to_one_day(self):
        selected = date.today().isoformat()
        old = (date.today() - timedelta(days=1)).isoformat()
        a = lifeos.create_item({"type": "action", "name": "Overdue", "start_date": old})
        b = self.create_scheduled_item("routine", "Morning")
        c = lifeos.create_item({"type": "routine", "name": "Evening", "time_of_day": "evening", "start_date": "2026-08-01"})
        previous_day = [task["id"] for task in lifeos.dashboard_payload(old)["tasks"]]
        order = [c["id"], a["id"], b["id"]]
        lifeos.reorder_tasks({"date": selected, "item_ids": order})
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], order)
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(old)["tasks"]], previous_day)
        lifeos.set_task_state({"item_id": b["id"], "state": "done", "log_date": selected})
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], order)
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, c["id"])["time_of_day"], "evening")
            self.assertEqual(len(lifeos.log_rows(conn)), 1)

    def test_task_order_rejects_invalid_or_stale_lists_without_replacing_saved_order(self):
        a = self.create_scheduled_item("routine", "A")
        b = self.create_scheduled_item("routine", "B")
        selected = date.today().isoformat()
        order = [b["id"], a["id"]]
        lifeos.reorder_tasks({"date": selected, "item_ids": order})
        for invalid in (None, {}, [a["id"], a["id"]], [True, b["id"]], [str(a["id"]), b["id"]], [], [a["id"]], [a["id"], b["id"], 999999]):
            with self.subTest(invalid=invalid), self.assertRaises(lifeos.ValidationError):
                lifeos.reorder_tasks({"date": selected, "item_ids": invalid})
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], order)

    def test_new_and_deleted_steps_do_not_break_a_saved_task_order(self):
        selected = date.today().isoformat()
        a = self.create_scheduled_item("routine", "A")
        b = self.create_scheduled_item("routine", "B")
        lifeos.reorder_tasks({"date": selected, "item_ids": [b["id"], a["id"]]})
        c = self.create_scheduled_item("routine", "New")
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], [b["id"], a["id"], c["id"]])
        lifeos.permanently_delete_task(b["id"], confirmed=True)
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], [a["id"], c["id"]])

    def test_task_order_survives_export_and_import(self):
        selected = date.today().isoformat()
        a = self.create_scheduled_item("routine", "A")
        b = self.create_scheduled_item("routine", "B")
        order = [b["id"], a["id"]]
        lifeos.reorder_tasks({"date": selected, "item_ids": order})
        lifeos.replace_from_import(lifeos.export_json_payload())
        self.assertEqual([task["id"] for task in lifeos.dashboard_payload(selected)["tasks"]], order)

    def test_permanent_task_deletion_requires_explicit_confirmation_and_task_type(self):
        action = self.create_scheduled_item("action", "Delete me")
        for confirmation in (False, None, "true", 1):
            with self.assertRaises(lifeos.ValidationError):
                lifeos.permanently_delete_task(action["id"], confirmed=confirmation)
        book = lifeos.create_item({"type": "book", "name": "Keep me"})
        with self.assertRaises(lifeos.ValidationError):
            lifeos.permanently_delete_task(book["id"], confirmed=True)
        with lifeos.database() as conn:
            self.assertIsNotNone(lifeos.get_item(conn, action["id"]))
            self.assertIsNotNone(lifeos.get_item(conn, book["id"]))

    def test_permanent_deletion_clears_all_task_types_and_marks_but_keeps_journal_notes(self):
        for item_type in ("action", "routine", "supplement"):
            with self.subTest(item_type=item_type):
                item = self.create_scheduled_item(item_type, "Disposable step")
                other = self.create_scheduled_item("routine", "Keep this step")
                lifeos.set_task_state({"item_id": item["id"], "state": "done", "log_date": "2026-10-25"})
                if item_type != "action":
                    lifeos.set_task_state({"item_id": item["id"], "state": "skipped", "log_date": "2026-10-26"})
                lifeos.set_task_state({"item_id": other["id"], "state": "done", "log_date": "2026-10-25"})
                note = lifeos.create_log({"item_id": item["id"], "type": "note", "title": "A useful note", "notes": "Keep this text", "log_date": "2026-10-25"})
                result = lifeos.permanently_delete_task(item["id"], confirmed=True)
                self.assertTrue(result["deleted"])
                self.assertEqual(result["deleted_states"], 1 if item_type == "action" else 2)
                with lifeos.database() as conn:
                    self.assertIsNone(lifeos.get_item(conn, item["id"]))
                    saved = lifeos.get_log(conn, note["id"])
                    self.assertIsNone(saved["item_id"])
                    self.assertEqual(saved["notes"], "Keep this text")
                    self.assertTrue(any(row["item_id"] == other["id"] for row in lifeos.log_rows(conn)))
                    self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
                for day in ("2026-10-25", lifeos.today_iso()):
                    dashboard = lifeos.dashboard_payload(day)
                    self.assertNotIn(item["id"], [task["id"] for task in dashboard["tasks"]])
                    self.assertNotIn(item["id"], [task["id"] for task in dashboard["related_items"]])
                with self.assertRaises(LookupError):
                    lifeos.update_item(item["id"], {"status": "active"})
                lifeos.preview_import(lifeos.export_json_payload())

    def test_permanent_deletion_unlinks_current_and_historical_habit_chains(self):
        first = self.create_scheduled_item("routine", "First")
        second = lifeos.create_item({"type": "routine", "name": "Second", "metadata": {"after_item_id": first["id"], "cue": "Coffee"}})
        second = lifeos.update_item(second["id"], {"metadata": {**second["metadata"], "cue": "Breakfast"}})
        self.assertTrue(second["metadata"]["_schedule_history"])
        lifeos.permanently_delete_task(first["id"], confirmed=True)
        with lifeos.database() as conn:
            remaining = lifeos.get_item(conn, second["id"])
        self.assertNotIn("after_item_id", remaining["metadata"])
        self.assertEqual(remaining["metadata"]["cue"], "Breakfast")
        for version in remaining["metadata"]["_schedule_history"]:
            self.assertNotIn("after_item_id", version["before"]["metadata"])
        lifeos.update_item(second["id"], {"name": "Still editable"})
        lifeos.preview_import(lifeos.export_json_payload())

    def test_deleted_habits_leave_adjustment_notes_editable_and_deletable(self):
        item = self.create_scheduled_item("routine", "Habit")
        adjustment = lifeos.create_adjustment({"item_id": item["id"], "field": "cue", "after": "After coffee", "criterion": "Three starts", "review_date": (date.today() + timedelta(days=7)).isoformat()})
        lifeos.permanently_delete_task(item["id"], confirmed=True)
        self.assertEqual(lifeos.adjustments_payload(lifeos.today_iso()), [])
        lifeos.update_log(adjustment["id"], {"notes": "Keep observations"})
        lifeos.delete_log(adjustment["id"])
        with lifeos.database() as conn:
            self.assertIsNone(lifeos.get_log(conn, adjustment["id"]))

    def test_permanent_delete_missing_task_returns_not_found(self):
        with self.assertRaises(LookupError):
            lifeos.permanently_delete_task(999999, confirmed=True)

    def test_archive_preserves_history_and_backup(self):
        item = self.create_scheduled_item("routine", "Прогулка")
        first_reading = lifeos.create_log(
            {
                "item_id": item["id"],
                "type": "routine_done",
                "title": "Прогулка",
                "log_date": "2026-08-03",
                "metadata": {},
            }
        )
        archived = lifeos.archive_item(item["id"])
        self.assertEqual(archived["status"], "archived")
        with lifeos.database() as conn:
            self.assertEqual(len(lifeos.log_rows(conn)), 1)

        backup = lifeos.create_backup()
        self.assertTrue((lifeos.BACKUP_DIR / backup["name"]).exists())
        self.assertEqual(backup["kind"], "manual")

    def test_archived_action_stays_out_of_plan_and_links_remain_available(self):
        today = date.today().isoformat()
        action = lifeos.create_item({"type": "action", "name": "Отменённый шаг", "start_date": today})
        lifeos.archive_item(action["id"])
        book = lifeos.create_item({"type": "book", "name": "Архивная книга"})
        reading = lifeos.create_log({
            "type": "reading", "title": book["name"], "item_id": book["id"], "value": 12, "log_date": today,
        })
        lifeos.archive_item(book["id"])
        payload = lifeos.dashboard_payload(today)
        self.assertEqual(payload["tasks"], [])
        self.assertIn(book["id"], {item["id"] for item in payload["related_items"]})
        self.assertEqual(payload["logs"][0]["item_id"], book["id"])
        updated = lifeos.update_log(reading["id"], {"notes": "Добавленная мысль"})
        self.assertEqual(updated["item_id"], book["id"])

    def test_one_time_actions_are_not_routine_statistics(self):
        self.create_scheduled_item("routine", "Регулярная прогулка")
        lifeos.create_item({"type": "action", "name": "Один звонок", "start_date": date.today().isoformat()})
        stats = lifeos.insights_payload()["routine_stats"]
        self.assertEqual([entry["name"] for entry in stats], ["Регулярная прогулка"])

    def test_book_page_count_and_manual_status_edits_update_dates(self):
        book = lifeos.create_item({
            "type": "book", "name": "Книга", "metadata": {"total_pages": 100, "reading_status": "started"},
        })
        lifeos.create_log({"type": "reading", "title": "Книга", "item_id": book["id"], "value": 80})
        with lifeos.database() as conn:
            metadata = lifeos.get_item(conn, book["id"])["metadata"]
        finished = lifeos.update_item(book["id"], {"metadata": {**metadata, "total_pages": 80}})
        self.assertEqual(finished["metadata"]["reading_status"], "done")
        self.assertIn("finished_at", finished["metadata"])
        reopened = lifeos.update_item(book["id"], {"metadata": {**finished["metadata"], "total_pages": 120}})
        self.assertEqual(reopened["metadata"]["reading_status"], "progress")
        self.assertNotIn("finished_at", reopened["metadata"])
        manual = lifeos.update_item(book["id"], {"metadata": {**reopened["metadata"], "reading_status": "done"}})
        self.assertIn("finished_at", manual["metadata"])
        manual_reopened = lifeos.update_item(book["id"], {"metadata": {**manual["metadata"], "reading_status": "progress"}})
        self.assertNotIn("finished_at", manual_reopened["metadata"])

    def test_restore_legacy_backup_migrates_without_settings_table(self):
        self.create_scheduled_item("routine", "Из старой версии")
        backup = lifeos.create_backup()
        with sqlite3.connect(lifeos.BACKUP_DIR / backup["name"]) as conn:
            conn.execute("DROP TABLE settings")
            conn.execute("DROP TABLE schema_meta")
        lifeos.create_item({"type": "goal", "name": "После копии"})
        lifeos.restore_backup(backup["name"])
        self.assertEqual(lifeos.database_schema_version(), lifeos.CURRENT_SCHEMA_VERSION)
        with lifeos.database() as conn:
            self.assertEqual([item["name"] for item in lifeos.item_rows(conn)], ["Из старой версии"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0], 0)

    def test_fractional_schedule_interval_is_rejected(self):
        with self.assertRaisesRegex(lifeos.ValidationError, "Интервал должен быть целым"):
            lifeos.create_item({"type": "routine", "name": "Шаг", "frequency": "interval", "frequency_interval": 1.5})

    def test_daily_and_migration_backups_are_labeled_and_retained(self):
        self.assertEqual(lifeos.list_backups(), [])
        self.create_scheduled_item("routine", "Защитить данные")

        automatic = lifeos.ensure_daily_backup()
        repeated = lifeos.ensure_daily_backup()
        self.assertEqual(automatic["kind"], "automatic")
        self.assertEqual(repeated["name"], automatic["name"])

        manual = lifeos.create_backup()
        safety = lifeos.create_backup("safety")
        for _ in range(3):
            lifeos.create_backup("automatic")
        lifeos.prune_automatic_backups(retention=2)
        backups = lifeos.list_backups()
        self.assertEqual(sum(entry["kind"] == "automatic" for entry in backups), 2)
        self.assertTrue((lifeos.BACKUP_DIR / manual["name"]).exists())
        self.assertTrue((lifeos.BACKUP_DIR / safety["name"]).exists())

        with lifeos.database() as conn:
            conn.execute("DELETE FROM schema_meta")
            conn.execute("INSERT INTO schema_meta(version, applied_at) VALUES (?, ?)", (3, lifeos.now_iso()))
        lifeos.init_db()
        migration_backups = [entry for entry in lifeos.list_backups() if entry["kind"] == "migration"]
        self.assertEqual(len(migration_backups), 1)
        self.assertEqual(lifeos.database_schema_version(), lifeos.CURRENT_SCHEMA_VERSION)
        lifeos.init_db()
        self.assertEqual(len([entry for entry in lifeos.list_backups() if entry["kind"] == "migration"]), 1)

    def test_export_import_round_trip_creates_safety_backup(self):
        routine = self.create_scheduled_item("routine", "Утренняя вода")
        second_reading = lifeos.create_log(
            {
                "item_id": routine["id"],
                "type": "routine_done",
                "title": routine["name"],
                "log_date": "2026-08-03",
                "metadata": {},
            }
        )
        with lifeos.database() as conn:
            conn.execute(
                "INSERT INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                ("locale", '"ru"', lifeos.now_iso()),
            )
        exported = lifeos.export_json_payload()
        lifeos.create_item({"type": "goal", "name": "Лишняя цель", "area": "growth", "frequency": "none", "metadata": {}})

        preview = lifeos.preview_import(exported)
        self.assertEqual(preview["items"], 1)
        self.assertEqual(preview["logs"], 1)
        result = lifeos.replace_from_import(exported)
        self.assertTrue((lifeos.BACKUP_DIR / result["backup"]["name"]).exists())
        self.assertEqual(result["backup"]["kind"], "safety")

        with lifeos.database() as conn:
            items = lifeos.item_rows(conn, status="all")
            logs = lifeos.log_rows(conn)
            settings = conn.execute("SELECT key, value_json FROM settings").fetchall()
        self.assertEqual([item["name"] for item in items], ["Утренняя вода"])
        self.assertEqual(len(logs), 1)
        self.assertEqual((settings[0]["key"], settings[0]["value_json"]), ("locale", '"ru"'))

    def test_invalid_import_does_not_change_data(self):
        self.create_scheduled_item("routine", "Сохранить меня")
        with self.assertRaisesRegex(lifeos.ValidationError, "не файл Life OS"):
            lifeos.replace_from_import({"format": "unknown", "version": 2, "items": [], "logs": []})
        self.assertEqual(lifeos.list_backups(), [])
        with lifeos.database() as conn:
            self.assertEqual([item["name"] for item in lifeos.item_rows(conn)], ["Сохранить меня"])

    def test_restore_backup_replaces_database_and_keeps_safety_copy(self):
        self.create_scheduled_item("routine", "До изменений")
        backup = lifeos.create_backup()
        lifeos.create_item({"type": "goal", "name": "После изменений", "area": "growth", "frequency": "none", "metadata": {}})

        result = lifeos.restore_backup(backup["name"])
        self.assertEqual(result["items"], 1)
        self.assertNotEqual(result["backup"]["name"], backup["name"])
        self.assertEqual(result["backup"]["kind"], "safety")
        with lifeos.database() as conn:
            self.assertEqual([item["name"] for item in lifeos.item_rows(conn, status="all")], ["До изменений"])

    def test_type_specific_log_validation_and_metadata(self):
        with self.assertRaisesRegex(lifeos.ValidationError, "вес больше нуля"):
            lifeos.create_log({"type": "weight", "title": "Вес", "log_date": "2026-08-03", "metadata": {}})

        with self.assertRaisesRegex(lifeos.ValidationError, "не может быть пустой"):
            lifeos.create_log({"type": "note", "title": "Заметка", "log_date": "2026-08-03", "metadata": {}})

        with self.assertRaisesRegex(lifeos.ValidationError, "повторов"):
            lifeos.create_log({"type": "workout_set", "title": "Присед", "log_date": "2026-08-03", "metadata": {}})

        nutrition = lifeos.create_log(
            {
                "type": "nutrition",
                "title": "Завтрак",
                "log_date": "2026-08-03",
                "metadata": {"amount_g": 180, "calories": 243.5, "protein": 12},
            }
        )
        self.assertEqual(nutrition["metadata"]["amount_g"], 180.0)
        self.assertEqual(nutrition["metadata"]["calories"], 243.5)

        with self.assertRaisesRegex(lifeos.ValidationError, "количество"):
            lifeos.create_log({"type": "nutrition", "title": "Пустой приём пищи", "log_date": "2026-08-03", "metadata": {}})
        noted_meal = lifeos.create_log({
            "type": "nutrition", "title": "Ужин вне дома", "log_date": "2026-08-03",
            "notes": "Без точного расчёта", "metadata": {},
        })
        self.assertEqual(noted_meal["notes"], "Без точного расчёта")

        with self.assertRaisesRegex(lifeos.ValidationError, "конечное число"):
            lifeos.create_log({"type": "weight", "title": "Вес", "value": float("inf"), "log_date": "2026-08-03", "metadata": {}})
        with self.assertRaisesRegex(lifeos.ValidationError, "целыми числами"):
            lifeos.create_log({"type": "workout_set", "title": "Присед", "log_date": "2026-08-03", "metadata": {"reps": 7.5}})

        goal = lifeos.create_item({"type": "goal", "name": "Цель", "area": "growth", "frequency": "none", "metadata": {}})
        with self.assertRaisesRegex(lifeos.ValidationError, "неподходящего типа"):
            lifeos.create_log({"type": "reading", "title": "Чтение", "item_id": goal["id"], "log_date": "2026-08-03", "value": 1, "metadata": {}})

    def test_nutrition_and_training_insights(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        lifeos.create_item({
            "type": "goal", "name": "Питание", "area": "body", "frequency": "none",
            "metadata": {"nutrition_target": True, "calorie_target": 2300, "protein_target": 140},
        })
        exercise = lifeos.create_item({"type": "exercise", "name": "Жим", "area": "body", "frequency": "none", "metadata": {}})
        for log_date, calories, protein in ((yesterday, 2000, 100), (today, 2200, 120)):
            lifeos.create_log({
                "type": "nutrition", "title": "Рацион", "log_date": log_date.isoformat(),
                "metadata": {"calories": calories, "protein": protein},
            })
        lifeos.create_log({
            "type": "workout_set", "title": "Жим", "item_id": exercise["id"], "log_date": yesterday.isoformat(),
            "metadata": {"weight": 60, "reps": 10, "set_number": 1},
        })
        lifeos.create_log({
            "type": "workout_set", "title": "Жим", "item_id": exercise["id"], "log_date": today.isoformat(),
            "metadata": {"weight": 65, "reps": 8, "set_number": 1},
        })

        insights = lifeos.insights_payload()
        nutrition = insights["nutrition_summary"]
        self.assertEqual(nutrition["logged_days"], 2)
        self.assertEqual(nutrition["average"]["calories"], 2100)
        self.assertEqual(nutrition["average"]["protein"], 110)
        self.assertEqual(nutrition["target"]["calories"], 2300)

        training = insights["training_summary"]
        self.assertEqual(training["sets"], 2)
        self.assertEqual(training["days"], 2)
        self.assertEqual(training["volume"], 1120)
        self.assertEqual(training["exercises"][0]["best_estimated_max"], 82.3)
        self.assertEqual(training["exercises"][0]["last"]["reps"], 8.0)

        with lifeos.database() as conn:
            recent = lifeos.log_rows(conn, log_type="workout_set", limit=1)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["log_date"], today.isoformat())

    def test_missing_nutrition_values_are_not_counted_as_zero(self):
        today = date.today().isoformat()
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        lifeos.create_log({"type": "nutrition", "title": "Завтрак", "log_date": today, "metadata": {"calories": 450, "protein": 20}})
        lifeos.create_log({"type": "nutrition", "title": "Еда без расчёта", "log_date": yesterday, "notes": "Вне дома"})
        summary = lifeos.insights_payload()["nutrition_summary"]
        self.assertEqual(summary["logged_days"], 2)
        self.assertEqual(summary["average"]["calories"], 450)
        self.assertEqual(summary["reported_days"]["calories"], 1)
        self.assertIsNone(summary["average"]["fat"])

    def test_products_meals_and_atomic_saved_meal(self):
        today = date.today().isoformat()
        meal = lifeos.create_item({
            "type": "food", "name": "Овсянка с ягодами", "area": "body", "frequency": "none",
            "metadata": {
                "nutrition_basis": "serving", "serving_label": "миска",
                "calories_per_serving": 460, "protein_per_serving": 24,
                "fat_per_serving": 14, "carbs_per_serving": 61,
            },
        })
        self.assertEqual(meal["metadata"]["nutrition_basis"], "serving")
        self.assertEqual(meal["metadata"]["serving_label"], "миска")

        entry = lifeos.create_log({
            "type": "nutrition", "title": meal["name"], "item_id": meal["id"], "log_date": today,
            "metadata": {"servings": 1.5, "serving_label": "миска", "calories": 690, "protein": 36},
        })
        self.assertEqual(entry["metadata"]["servings"], 1.5)
        self.assertEqual(lifeos.dashboard_payload(today)["nutrition"]["actual"]["calories"], 690)

        result = lifeos.create_nutrition_with_meal({
            "meal": {
                "type": "food", "name": "Домашний суп", "area": "body", "frequency": "none",
                "metadata": {"nutrition_basis": "serving", "serving_label": "тарелка", "calories_per_serving": 380, "protein_per_serving": 22},
            },
            "log": {
                "type": "nutrition", "title": "Домашний суп", "log_date": today,
                "metadata": {"servings": 1, "serving_label": "тарелка", "calories": 380, "protein": 22},
            },
        })
        self.assertEqual(result["item"]["metadata"]["calories_per_serving"], 380)
        self.assertEqual(result["log"]["item_id"], result["item"]["id"])

        with lifeos.database() as conn:
            before = (len(lifeos.item_rows(conn)), len(lifeos.log_rows(conn)))
        with self.assertRaises(lifeos.ValidationError):
            lifeos.create_nutrition_with_meal({
                "meal": {"type": "food", "name": "", "area": "body", "frequency": "none", "metadata": {"nutrition_basis": "serving"}},
                "log": {"type": "nutrition", "title": "Ошибка", "log_date": today, "metadata": {"calories": 1}},
            })
        with lifeos.database() as conn:
            self.assertEqual((len(lifeos.item_rows(conn)), len(lifeos.log_rows(conn))), before)

        with self.assertRaisesRegex(lifeos.ValidationError, "способ расчёта"):
            lifeos.create_item({
                "type": "food", "name": "Неверный продукт", "area": "body", "frequency": "none",
                "metadata": {"nutrition_basis": "unknown"},
            })

    def test_atomic_reading_creates_or_reuses_book(self):
        today = date.today().isoformat()
        payload = {
            "book": {
                "type": "book", "name": "Атомные привычки", "area": "growth", "frequency": "none",
                "metadata": {"reading_status": "started"},
            },
            "log": {
                "type": "reading", "title": "Атомные привычки", "log_date": today,
                "value": 25, "unit": "стр.", "notes": "Первый вывод", "metadata": {},
            },
        }
        created = lifeos.create_reading_with_book(payload)
        self.assertTrue(created["created"])
        self.assertEqual(created["log"]["item_id"], created["item"]["id"])
        self.assertEqual(created["item"]["metadata"]["reading_status"], "progress")

        repeated = lifeos.create_reading_with_book({
            **payload,
            "book": {**payload["book"], "name": "атомные привычки"},
            "log": {**payload["log"], "title": "атомные привычки", "value": 10},
        })
        self.assertFalse(repeated["created"])
        self.assertEqual(repeated["item"]["id"], created["item"]["id"])
        book = lifeos.books_payload()["books"][0]
        self.assertEqual(book["pages_read"], 35.0)
        self.assertEqual(book["reading_entries"], 2)

        with lifeos.database() as conn:
            before = (len(lifeos.item_rows(conn)), len(lifeos.log_rows(conn)))
        with self.assertRaisesRegex(lifeos.ValidationError, "страницы или заметку"):
            lifeos.create_reading_with_book({
                "book": {**payload["book"], "name": "Несохранённая книга"},
                "log": {**payload["log"], "title": "Несохранённая книга", "value": 0, "notes": None},
            })
        with lifeos.database() as conn:
            self.assertEqual((len(lifeos.item_rows(conn)), len(lifeos.log_rows(conn))), before)

    def test_review_signals_and_weekly_review(self):
        today = date.today()
        routine = lifeos.create_item({
            "type": "routine", "name": "Вечерний порядок", "area": "home", "frequency": "daily",
            "time_of_day": "evening", "start_date": (today - timedelta(days=5)).isoformat(), "metadata": {},
        })
        lifeos.create_item({"type": "exercise", "name": "Присед", "area": "body", "frequency": "none", "metadata": {}})

        insights = lifeos.insights_payload()
        kinds = {signal["kind"] for signal in insights["signals"]}
        self.assertIn("routine_attention", kinds)
        self.assertIn("training_empty", kinds)

        with self.assertRaisesRegex(lifeos.ValidationError, "хотя бы один вывод"):
            lifeos.create_log({
                "type": "weekly_review", "title": "Итог недели", "log_date": today.isoformat(),
                "metadata": {
                    "period_start": (today - timedelta(days=6)).isoformat(),
                    "period_end": today.isoformat(), "worked": "", "obstacle": "", "adjustment": "",
                },
            })

        review = lifeos.create_log({
            "type": "weekly_review", "title": "Итог недели", "log_date": today.isoformat(),
            "notes": "Изменить: уменьшить вечерний план",
            "metadata": {
                "period_start": (today - timedelta(days=6)).isoformat(),
                "period_end": today.isoformat(),
                "worked": "Короткий список", "obstacle": "Поздний старт", "adjustment": "Оставить одно действие",
            },
        })
        self.assertEqual(review["metadata"]["adjustment"], "Оставить одно действие")
        refreshed = lifeos.insights_payload()
        self.assertEqual(refreshed["weekly_reviews"][0]["id"], review["id"])

        updated = lifeos.update_log(review["id"], {
            "metadata": {**review["metadata"], "adjustment": "Начинать на час раньше"},
        })
        self.assertEqual(updated["metadata"]["adjustment"], "Начинать на час раньше")
        self.assertEqual(routine["name"], "Вечерний порядок")

    def test_books_status_progress_and_restore(self):
        book = lifeos.create_item(
            {
                "type": "book",
                "name": "Системное мышление",
                "area": "mind",
                "frequency": "none",
                "metadata": {"author": "Автор", "total_pages": 320, "reading_status": "started"},
            }
        )
        first_reading = lifeos.create_log(
            {
                "type": "reading",
                "title": book["name"],
                "item_id": book["id"],
                "log_date": "2026-08-03",
                "value": 40,
                "unit": "стр.",
                "notes": "Первая заметка",
                "metadata": {},
            }
        )
        payload = lifeos.books_payload()
        self.assertEqual(payload["summary"], {"started": 0, "progress": 1, "done": 0, "total": 1})
        self.assertEqual(payload["books"][0]["pages_read"], 40.0)
        self.assertEqual(payload["books"][0]["progress"], 12)
        self.assertIn("started_at", payload["books"][0]["metadata"])

        second_reading = lifeos.create_log(
            {
                "type": "reading",
                "title": book["name"],
                "item_id": book["id"],
                "log_date": "2026-08-04",
                "value": 280,
                "unit": "стр.",
                "metadata": {},
            }
        )
        completed = lifeos.books_payload()
        self.assertEqual(completed["summary"], {"started": 0, "progress": 0, "done": 1, "total": 1})
        self.assertEqual(completed["books"][0]["progress"], 100)
        self.assertIn("finished_at", completed["books"][0]["metadata"])

        lifeos.update_log(second_reading["id"], {"value": 100})
        corrected = lifeos.books_payload()
        self.assertEqual(corrected["books"][0]["pages_read"], 140.0)
        self.assertEqual(corrected["books"][0]["reading_status"], "progress")
        self.assertNotIn("finished_at", corrected["books"][0]["metadata"])

        other_book = lifeos.create_item({
            "type": "book", "name": "Вторая книга", "area": "mind", "frequency": "none",
            "metadata": {"total_pages": 200, "reading_status": "started"},
        })
        lifeos.update_log(first_reading["id"], {"item_id": other_book["id"], "title": other_book["name"]})
        moved = {entry["id"]: entry for entry in lifeos.books_payload()["books"]}
        self.assertEqual(moved[book["id"]]["pages_read"], 100.0)
        self.assertEqual(moved[other_book["id"]]["pages_read"], 40.0)
        self.assertEqual(moved[other_book["id"]]["reading_status"], "progress")

        lifeos.delete_log(second_reading["id"])
        reset = {entry["id"]: entry for entry in lifeos.books_payload()["books"]}[book["id"]]
        self.assertEqual(reset["reading_status"], "started")
        self.assertNotIn("started_at", reset["metadata"])
        self.assertNotIn("finished_at", reset["metadata"])

        with self.assertRaisesRegex(lifeos.ValidationError, "целым числом"):
            lifeos.create_log({
                "type": "reading", "title": other_book["name"], "item_id": other_book["id"],
                "log_date": "2026-08-05", "value": 1.5, "unit": "стр.", "metadata": {},
            })
        with self.assertRaisesRegex(lifeos.ValidationError, "страницы или заметку"):
            lifeos.create_log({
                "type": "reading", "title": other_book["name"], "item_id": other_book["id"],
                "log_date": "2026-08-05", "value": 0, "unit": "стр.", "metadata": {},
            })

        lifeos.archive_item(book["id"])
        restored = lifeos.update_item(book["id"], {"status": "active"})
        self.assertEqual(restored["status"], "active")


if __name__ == "__main__":
    unittest.main()
