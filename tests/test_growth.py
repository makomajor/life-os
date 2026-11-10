"""The growth loop reuses existing storage without losing historical facts."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app import lifeos


class GrowthSystemTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.paths = lifeos.DB_PATH, lifeos.BACKUP_DIR
        lifeos.DB_PATH = Path(self.temp.name) / 'life.sqlite3'
        lifeos.BACKUP_DIR = Path(self.temp.name) / 'backups'
        lifeos.init_db()

    def tearDown(self):
        lifeos.DB_PATH, lifeos.BACKUP_DIR = self.paths
        self.temp.cleanup()

    def practice(self, **metadata):
        return lifeos.create_item({
            'type': 'routine', 'name': 'Solve a problem', 'frequency': 'daily',
            'start_date': '2026-10-01', 'metadata': metadata,
        })

    def test_remove_habit_from_plan_preserves_history_and_can_be_restored(self):
        item = self.practice(cue='After coffee', minimum='One minute')
        lifeos.set_task_state({'item_id': item['id'], 'state': 'done', 'log_date': '2026-10-25'})
        lifeos.archive_item(item['id'])
        dashboard = lifeos.dashboard_payload(lifeos.today_iso())
        self.assertNotIn(item['id'], [row['id'] for row in dashboard['items']])
        self.assertNotIn(item['id'], [row['id'] for row in dashboard['tasks']])
        history = lifeos.dashboard_payload('2026-10-25')['logs']
        self.assertTrue(any(row['item_id'] == item['id'] and row['type'] == 'routine_done' for row in history))
        restored = lifeos.update_item(item['id'], {'status': 'active'})
        self.assertEqual(restored['metadata']['cue'], 'After coffee')
        self.assertEqual(restored['metadata']['minimum'], 'One minute')
        self.assertIn(item['id'], [row['id'] for row in lifeos.dashboard_payload(lifeos.today_iso())['items']])

    def test_minimum_and_full_are_distinct_reversible_and_preserve_snapshot(self):
        practice = self.practice(minimum='Write the first step', cue='After coffee')
        command = {'item_id': practice['id'], 'log_date': '2026-10-27', 'state': 'done', 'completion_mode': 'minimum'}
        first = lifeos.set_task_state(command)
        self.assertEqual(lifeos.set_task_state(command)['log_id'], first['log_id'])
        payload = lifeos.dashboard_payload('2026-10-27')
        self.assertEqual(payload['tasks'][0]['completion_mode'], 'minimum')
        self.assertEqual(payload['task_summary']['done'], 1)
        lifeos.update_item(practice['id'], {'metadata': {'minimum': 'Open the notebook'}})
        with lifeos.database() as conn:
            saved = lifeos.get_log(conn, first['log_id'])
            stats = lifeos.routine_stats(lifeos.item_rows(conn), lifeos.log_rows(conn), date(2026, 10, 27))
        self.assertEqual(saved['metadata']['minimum_snapshot'], 'Write the first step')
        self.assertEqual(stats[0]['minimum_done'], 1)
        lifeos.set_task_state({**command, 'completion_mode': 'full'})
        payload = lifeos.dashboard_payload('2026-10-27')
        self.assertEqual(payload['tasks'][0]['completion_mode'], 'full')
        self.assertEqual(len(payload['logs']), 1)
        lifeos.set_task_state({**command, 'state': 'pending'})
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['tasks'][0]['state'], 'pending')

    def test_invalid_minimum_does_not_replace_an_existing_completion(self):
        practice = self.practice()
        command = {'item_id': practice['id'], 'log_date': '2026-10-27', 'state': 'done'}
        first = lifeos.set_task_state(command)
        with self.assertRaises(lifeos.ValidationError):
            lifeos.set_task_state({**command, 'completion_mode': 'minimum'})
        self.assertEqual(lifeos.set_task_state(command)['log_id'], first['log_id'])
        action = lifeos.create_item({'type': 'action', 'name': 'One step'})
        pending = {'item_id': action['id'], 'log_date': '2026-10-27', 'state': 'pending'}
        self.assertEqual(lifeos.set_task_state(pending)['state'], 'pending')
        with self.assertRaises(lifeos.ValidationError):
            lifeos.set_task_state({**pending, 'state': 'done', 'completion_mode': 'minimum'})

    def test_evidence_window_respects_selected_day_and_keeps_archived_links(self):
        goal = lifeos.create_item({'type': 'goal', 'name': 'Build things', 'metadata': {'identity': 'I create', 'why': 'Curiosity'}})
        def evidence(day, kind='evidence'):
            return lifeos.create_log({'type': 'note', 'title': 'A working result', 'log_date': day,
                                     'notes': 'Explained the solution without notes', 'item_id': goal['id'],
                                     'metadata': {'kind': kind, 'next_step': 'Try a harder problem'}})
        current = evidence('2026-10-27')
        evidence('2026-10-28')
        evidence('2026-01-01')
        evidence('2026-10-27', kind='ordinary')
        lifeos.archive_item(goal['id'])
        payload = lifeos.dashboard_payload('2026-10-27')
        self.assertEqual([entry['id'] for entry in payload['growth']['evidence']], [current['id']])
        self.assertEqual(payload['growth']['evidence'][0]['item_name'], 'Build things')
        lifeos.update_log(current['id'], {'notes': 'Revised evidence'})
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['growth']['evidence'][0]['notes'], 'Revised evidence')
        lifeos.delete_log(current['id'])
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['growth']['evidence'], [])

    def test_growth_survives_export_import_without_a_schema_change(self):
        goal = lifeos.create_item({'type': 'goal', 'name': 'Build', 'metadata': {'identity': 'Maker', 'why': 'Meaning', 'custom': 7}})
        self.practice(minimum='Open notes', cue='After coffee', environment='Notebook ready', reward='Tea', goal_id=goal['id'])
        proof = lifeos.create_log({'type': 'note', 'title': 'Built a circuit', 'notes': 'LED responds to the switch',
                                  'log_date': '2026-10-27', 'item_id': goal['id'],
                                  'metadata': {'kind': 'evidence', 'next_step': 'Measure current'}})
        exported = lifeos.export_json_payload()
        lifeos.replace_from_import(exported)
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['growth']['evidence'][0]['id'], proof['id'])
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['goals'][0]['metadata']['custom'], 7)
        self.assertEqual(lifeos.database_schema_version(), 5)

    def test_review_retains_success_criterion_and_result_and_excludes_future_reviews(self):
        review = lifeos.create_log({'type': 'weekly_review', 'title': 'Review', 'log_date': '2026-10-27',
                                   'metadata': {'worked': 'Short sessions', 'adjustment': 'Prepare notebook',
                                                'success_signal': 'Start on three evenings', 'experiment_result': 'Keep the earlier cue',
                                                'period_start': '2026-10-21', 'period_end': '2026-10-27'}})
        lifeos.create_log({'type': 'weekly_review', 'title': 'Future', 'log_date': '2026-10-28',
                          'metadata': {'worked': 'Later', 'period_start': '2026-10-22', 'period_end': '2026-10-28'}})
        latest = lifeos.dashboard_payload('2026-10-27')['growth']['latest_review']
        self.assertEqual(latest['id'], review['id'])
        self.assertEqual(latest['metadata']['success_signal'], 'Start on three evenings')
        self.assertEqual(latest['metadata']['experiment_result'], 'Keep the earlier cue')
        with self.assertRaises(lifeos.ValidationError):
            lifeos.update_log(review['id'], {'metadata': {**review['metadata'], 'success_signal': 'x' * 1201}})
        with self.assertRaises(lifeos.ValidationError):
            self.practice(minimum='x' * 601)

    def test_skip_reason_is_optional_editable_and_counted_without_duplicate_logs(self):
        item = self.practice()
        command = {'item_id': item['id'], 'log_date': '2026-10-27', 'state': 'skipped'}
        first = lifeos.set_task_state(command)
        lifeos.set_task_state({**command, 'reason': 'time'})
        payload = lifeos.dashboard_payload('2026-10-27')
        self.assertEqual(payload['tasks'][0]['skip_reason'], 'time')
        self.assertEqual(len(payload['logs']), 1)
        self.assertEqual(payload['logs'][0]['id'], first['log_id'])
        with lifeos.database() as conn:
            stats = lifeos.routine_stats(lifeos.item_rows(conn), lifeos.log_rows(conn), date(2026, 10, 27))
        self.assertEqual(stats[0]['skip_reasons'], {'time': 1})
        with self.assertRaises(lifeos.ValidationError):
            lifeos.set_task_state({**command, 'reason': 'invalid'})
        self.assertEqual(lifeos.dashboard_payload('2026-10-27')['tasks'][0]['skip_reason'], 'time')
        lifeos.set_task_state({**command, 'reason': ''})
        self.assertIsNone(lifeos.dashboard_payload('2026-10-27')['tasks'][0]['skip_reason'])

    def test_past_schedule_and_conditions_survive_multiple_edits_and_export_import(self):
        from unittest.mock import patch
        item = self.practice(cue='After breakfast', minimum='Open notes')
        with patch.object(lifeos, 'today_iso', return_value='2026-10-20'):
            item = lifeos.update_item(item['id'], {'frequency': 'weekdays', 'weekdays': [0],
                                                 'metadata': {**item['metadata'], 'cue': 'After dinner'}})
        with patch.object(lifeos, 'today_iso', return_value='2026-10-27'):
            item = lifeos.update_item(item['id'], {'frequency': 'none'})
        self.assertTrue(lifeos.item_is_due(item, date(2026, 10, 15)))
        self.assertFalse(lifeos.item_is_due(item, date(2026, 10, 21)))
        self.assertTrue(lifeos.item_is_due(item, date(2026, 10, 26)))
        self.assertFalse(lifeos.item_is_due(item, date(2026, 10, 28)))
        self.assertEqual(lifeos.item_for_date(item, date(2026, 10, 15))['metadata']['cue'], 'After breakfast')
        lifeos.replace_from_import(lifeos.export_json_payload())
        with lifeos.database() as conn:
            restored = lifeos.get_item(conn, item['id'])
        self.assertTrue(lifeos.item_is_due(restored, date(2026, 10, 15)))
        self.assertFalse(lifeos.item_is_due(restored, date(2026, 10, 28)))

    def test_habit_chains_reject_cycles_and_prioritize_a_ready_successor(self):
        first = self.practice()
        second = self.practice(after_item_id=first['id'])
        with self.assertRaises(lifeos.ValidationError):
            lifeos.update_item(first['id'], {'metadata': {'after_item_id': second['id']}})
        with self.assertRaises(lifeos.ValidationError):
            lifeos.update_item(first['id'], {'metadata': {'resource_url': 'javascript:alert(1)'}})
        lifeos.set_task_state({'item_id': first['id'], 'log_date': lifeos.today_iso(), 'state': 'done'})
        self.assertEqual(lifeos.dashboard_payload()['tasks'][0]['id'], second['id'])

    def test_session_updates_next_step_atomically_and_retains_unrelated_settings(self):
        item = self.practice(cue='After breakfast', next_step='Problem 3')
        payload = {'type': 'note', 'title': 'Session', 'notes': 'Solved problem 3', 'item_id': item['id'],
                   'log_date': lifeos.today_iso(), 'metadata': {'kind': 'evidence', 'next_step': 'Problem 4'},
                   'update_next_step': True}
        lifeos.create_log(payload)
        with lifeos.database() as conn:
            saved = lifeos.get_item(conn, item['id'])
            count = len(lifeos.log_rows(conn))
        self.assertEqual(saved['metadata']['next_step'], 'Problem 4')
        self.assertEqual(saved['metadata']['cue'], 'After breakfast')
        with self.assertRaises(lifeos.ValidationError):
            lifeos.create_log({**payload, 'metadata': {'kind': 'evidence', 'next_step': 'x' * 601}})
        with lifeos.database() as conn:
            self.assertEqual(len(lifeos.log_rows(conn)), count)
            self.assertEqual(lifeos.get_item(conn, item['id'])['metadata']['next_step'], 'Problem 4')

    def test_adjustment_applies_once_and_reverts_without_losing_history(self):
        item = self.practice(cue='Breakfast', next_step='Problem 3')
        payload = {'item_id': item['id'], 'field': 'cue', 'after': 'Dinner', 'criterion': 'Start 3 sessions',
                   'review_date': lifeos.today_iso()}
        entry = lifeos.create_adjustment(payload)
        with self.assertRaises(lifeos.ValidationError):
            lifeos.create_adjustment({**payload, 'after': 'Lunch'})
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, item['id'])['metadata']['cue'], 'Dinner')
        result = lifeos.resolve_adjustment(entry['id'], {'decision': 'revert', 'result': 'Return to the earlier time'})
        self.assertEqual(result['metadata']['status'], 'revert')
        with lifeos.database() as conn:
            saved = lifeos.get_item(conn, item['id'])
        self.assertEqual(saved['metadata']['cue'], 'Breakfast')
        self.assertEqual(saved['metadata']['next_step'], 'Problem 3')
        self.assertEqual(len(saved['metadata']['_schedule_history']), 2)
        lifeos.resolve_adjustment(entry['id'], {'decision': 'keep'})
        self.assertEqual(lifeos.adjustments_payload(lifeos.today_iso())[0]['metadata']['status'], 'revert')

    def test_adjustment_cannot_overwrite_a_later_manual_edit_and_excludes_earlier_attempts(self):
        item = self.practice(cue='Breakfast')
        lifeos.set_task_state({'item_id': item['id'], 'log_date': lifeos.today_iso(), 'state': 'skipped', 'reason': 'time'})
        entry = lifeos.create_adjustment({'item_id': item['id'], 'field': 'cue', 'after': 'Dinner',
                                          'criterion': 'Start 3 sessions', 'review_date': lifeos.today_iso()})
        comparison = lifeos.adjustments_payload(lifeos.today_iso())[0]['current']
        self.assertEqual(comparison['skipped'], 0)
        self.assertEqual(comparison['due'], 0)
        with lifeos.database() as conn:
            current = lifeos.get_item(conn, item['id'])
        lifeos.update_item(item['id'], {'metadata': {**current['metadata'], 'cue': 'Lunch'}})
        with self.assertRaises(lifeos.ValidationError):
            lifeos.resolve_adjustment(entry['id'], {'decision': 'revert'})
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, item['id'])['metadata']['cue'], 'Lunch')
            self.assertEqual(lifeos.get_log(conn, entry['id'])['metadata']['status'], 'testing')
        lifeos.resolve_adjustment(entry['id'], {'decision': 'keep'})

    def test_adjustment_and_its_history_round_trip_and_active_record_stays_managed(self):
        item = self.practice(cue='Breakfast')
        entry = lifeos.create_adjustment({'item_id': item['id'], 'field': 'cue', 'after': 'Dinner',
                                          'criterion': 'Start 3 sessions', 'review_date': lifeos.today_iso()})
        lifeos.replace_from_import(lifeos.export_json_payload())
        restored = lifeos.adjustments_payload(lifeos.today_iso())[0]
        self.assertEqual(restored['id'], entry['id'])
        self.assertEqual(restored['metadata']['before'], 'Breakfast')
        with self.assertRaises(lifeos.ValidationError):
            lifeos.delete_log(entry['id'])
        with self.assertRaises(lifeos.ValidationError):
            lifeos.update_log(entry['id'], {'notes': 'Changed outside review'})
        lifeos.resolve_adjustment(entry['id'], {'decision': 'keep', 'result': 'Useful'})
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, item['id'])['metadata']['cue'], 'Dinner')
        lifeos.delete_log(entry['id'])

    def test_time_adjustment_restores_the_previous_period_as_well_as_the_time(self):
        item = self.practice()
        item = lifeos.update_item(item['id'], {'time_of_day': 'morning'})
        entry = lifeos.create_adjustment({'item_id': item['id'], 'field': 'scheduled_time', 'after': '18:30',
                                          'criterion': 'Start after work', 'review_date': lifeos.today_iso()})
        with lifeos.database() as conn:
            self.assertEqual(lifeos.get_item(conn, item['id'])['time_of_day'], 'evening')
        lifeos.resolve_adjustment(entry['id'], {'decision': 'revert'})
        with lifeos.database() as conn:
            restored = lifeos.get_item(conn, item['id'])
        self.assertIsNone(restored['scheduled_time'])
        self.assertEqual(restored['time_of_day'], 'morning')
