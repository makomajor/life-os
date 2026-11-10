"""Audit MVP in a temporary copy, using the interpreter with its test dependencies.

Run: /path/to/MVP/.venv/bin/python -B reproduce.py --source /path/to/MVP
The original sources, .env, databases and Git state are never modified.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import date, datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run_observations(copy: Path) -> dict:
    sys.path.insert(0, str(copy))
    os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
    os.environ['DEBUG'] = 'false'
    from fastapi.testclient import TestClient
    from pydantic import ValidationError
    from sqlalchemy import create_engine, event, func, select
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.core.database import get_db
    from app.main import app
    from app.models.base import Base
    from app.models.day_log import DayLog, DayLogEntry
    from app.models.goal import Goal
    from app.models.nutrition_plan import NutritionPlan
    from app.models.protocol import DailyActionLog
    from app.models.user_profile import UserProfile
    from app.models.weight_log import WeightLog
    from app.domain.enums import ActivityLevel, GoalType, RateUnit, Sex
    from app.repositories.goal_repository import GoalRepository
    from app.repositories.nutrition_plan_repository import NutritionPlanRepository
    from app.repositories.weight_log_repository import WeightLogRepository
    from app.schemas.nutrition_adjustment import NutritionAdjustmentRead
    from app.services.nutrition_adjustment_service import NutritionAdjustmentService

    @contextmanager
    def fixture():
        engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)

        @event.listens_for(engine, 'connect')
        def foreign_keys(connection, _):
            connection.execute('PRAGMA foreign_keys=ON')

        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine, autoflush=False)

        def database():
            with sessions() as session:
                yield session

        app.dependency_overrides[get_db] = database
        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                yield client, sessions
        finally:
            app.dependency_overrides.clear()
            engine.dispose()

    def seed_goal(sessions):
        with sessions() as db:
            db.add(UserProfile(sex=Sex.MALE, age=30, height_cm=180, weight_kg=80,
                               activity_level=ActivityLevel.MODERATE, training_days_per_week=3))
            goal = Goal(goal_type=GoalType.BULK, rate_value=1, rate_unit=RateUnit.KG_PER_MONTH,
                        start_date=date.today(), is_active=True)
            db.add(goal)
            db.flush()
            db.add(NutritionPlan(goal_id=goal.id, maintenance_calories=2000, target_calories=2200,
                                 protein_g=100, fat_g=60, carbs_g=300, is_active=True))
            db.add_all([WeightLog(weight_kg=80, logged_at=datetime(2026, 1, 1)),
                        WeightLog(weight_kg=80.2, logged_at=datetime(2026, 1, 15))])
            db.commit()

    observed = {}
    with fixture() as (client, sessions):
        seed_goal(sessions)
        response = client.post('/goals', json={'goal_type': 'maintain', 'start_date': date.today().isoformat()})
        observed['ordinary_goal'] = {'http': response.status_code, 'nutrition_plan': response.json().get('nutrition_plan')}

    with fixture() as (client, sessions):
        seed_goal(sessions)
        response = client.post('/goals', json={'goal_type': 'none', 'start_date': date.today().isoformat()})
        with sessions() as db:
            goals = db.scalars(select(Goal).order_by(Goal.id)).all()
            observed['failed_goal_transaction'] = {
                'http': response.status_code,
                'goals_after_request': [{'type': g.goal_type.value, 'active': g.is_active} for g in goals],
                'active_plan_count': db.scalar(select(func.count()).select_from(NutritionPlan).where(NutritionPlan.is_active.is_(True))),
            }

    with fixture() as (client, sessions):
        seed_goal(sessions)
        with sessions() as db:
            service = NutritionAdjustmentService(GoalRepository(db), NutritionPlanRepository(db), WeightLogRepository(db))
            try:
                service.get_adjustment_recommendation()
            except Exception as exc:
                observed['adjustment_real_goal'] = {'exception': type(exc).__name__, 'message': str(exc)}
        observed['adjustment_http'] = client.get('/analytics/nutrition-adjustment').status_code

    try:
        NutritionAdjustmentRead.model_validate({
            'goal_type': 'bulk', 'expected_weekly_change_kg': 0.1, 'actual_weekly_change_kg': 0.1,
            'current_calories': 2200, 'recommended_calories': 2200, 'action': 'maintain', 'reason': 'synthetic audit',
        })
    except ValidationError as exc:
        observed['adjustment_response_schema'] = {'missing_fields': [list(e['loc']) for e in exc.errors() if e['type'] == 'missing']}

    with fixture() as (client, sessions):
        food = client.post('/foods', json={'name': 'Audit food', 'calories_per_100g': 500,
                                         'protein_per_100g': 20, 'fat_per_100g': 10, 'carbs_per_100g': 50})
        assert food.status_code == 201, food.status_code
        meal = client.post('/meals', json={'name': 'Audit meal', 'ingredients': [{'food_id': food.json()['id'], 'grams': 100}]})
        assert meal.status_code == 201, meal.status_code
        meal_id = meal.json()['id']
        for _ in range(2):
            response = client.post(f'/day-logs/{date.today().isoformat()}/meals', json={'meal_id': meal_id})
            assert response.status_code == 201, response.status_code
        today = client.get('/dashboard/today').json()
        week = client.get('/dashboard/week').json()
        week_day = next(d for d in week['days'] if d['date'] == date.today().isoformat())
        observed['duplicate_meal_weekly_totals'] = {
            'today_calories': today['actual']['calories'], 'week_day_calories': week_day['calories'],
        }
        with sessions() as db:
            before = db.scalar(select(func.count()).select_from(DayLogEntry))
        deleted = client.delete(f'/meals/{meal_id}')
        with sessions() as db:
            after = db.scalar(select(func.count()).select_from(DayLogEntry))
        observed['recipe_deletion_history'] = {'http': deleted.status_code, 'entries_before': before, 'entries_after': after}

    with fixture() as (client, sessions):
        with sessions() as db:
            before = db.scalar(select(func.count()).select_from(DayLog))
        response = client.get('/dashboard/week')
        with sessions() as db:
            after = db.scalar(select(func.count()).select_from(DayLog))
        observed['read_creates_days'] = {'http': response.status_code, 'rows_before': before, 'rows_after': after}

    with fixture() as (client, sessions):
        protocol = client.post('/protocols', json={'name': 'Audit protocol', 'actions': [{'title': 'Audit action'}]})
        assert protocol.status_code == 201, protocol.status_code
        action_id = protocol.json()['actions'][0]['id']
        response = client.post(f'/protocols/actions/{action_id}/logs/{date.today().isoformat()}',
                               json={'status': 'partial', 'actual_value': 5, 'notes': 'synthetic audit'})
        with sessions() as db:
            log = db.scalars(select(DailyActionLog)).one()
            observed['protocol_result_fields'] = {'http': response.status_code, 'status': log.status.value,
                                                  'actual_value': log.actual_value, 'notes': log.notes,
                                                  'completion_percent': log.completion_percent}
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    assert (source / 'app/main.py').is_file(), 'Expected MVP source'
    sys.dont_write_bytecode = True
    env = os.environ.copy()
    env.update(DATABASE_URL='sqlite:///:memory:', DEBUG='false', PYTHONDONTWRITEBYTECODE='1')

    def hashes():
        return {str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest()
                for group in ('app', 'alembic', 'tests') for p in sorted((source / group).rglob('*.py'))
                if '__pycache__' not in p.parts}

    before = hashes()
    state_before = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True)
    with tempfile.TemporaryDirectory(prefix='lifeos-mvp-audit-') as temporary:
        copy = Path(temporary)
        for group in ('app', 'alembic', 'tests'):
            shutil.copytree(source / group, copy / group, ignore=shutil.ignore_patterns('__pycache__', '.env', '*.db', '*.sqlite3'))
        for name in ('pytest.ini', 'alembic.ini'):
            shutil.copy2(source / name, copy / name)
        path = copy / 'app/models/protocol.py'
        code = path.read_text()
        assert code.count('nullabe=True') == 1, 'Reviewed source changed; re-audit before patching the copy'
        path.write_text(code.replace('nullabe=True', 'nullable=True'))
        env['PYTHONPATH'] = str(copy)
        tests = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                               cwd=copy, env=env, text=True, capture_output=True)
        previous = Path.cwd()
        try:
            os.chdir(copy)
            observations = run_observations(copy)
        finally:
            os.chdir(previous)
        result = {'source_head': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
                  'source_python_sha256': hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
                  'python': sys.version.split()[0],
                  'packages': {name: importlib.metadata.version(name) for name in ('fastapi', 'sqlalchemy', 'pydantic', 'pytest', 'alembic')},
                  'copy_only_fix': 'nullabe=True -> nullable=True in app/models/protocol.py',
                  'existing_tests': {'exit_code': tests.returncode, 'summary': tests.stdout.strip().splitlines()[-1]},
                  'observations': observations, 'original_source_unchanged': before == hashes(),
                  'original_git_status_unchanged': state_before == subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True)}
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        output = args.output.resolve()
        if output == source or source in output.parents:
            raise SystemExit('Audit output must stay outside MVP')
        output.write_text(rendered)
    print(rendered)


if __name__ == '__main__':
    main()
