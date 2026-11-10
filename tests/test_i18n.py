from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from html.parser import HTMLParser
import json
import re
import tempfile
import unittest

from app import lifeos
from app.i18n import CATALOGUE, LANGUAGE, resolve_language, tr, translate_error


@contextmanager
def language(value):
    token = LANGUAGE.set(value)
    try:
        yield
    finally:
        LANGUAGE.reset(token)


class TranslationTest(unittest.TestCase):
    def test_every_explicit_ui_key_is_translated(self):
        root = Path(__file__).resolve().parents[1]
        keys = set()
        class Keys(HTMLParser):
            def handle_starttag(self, tag, attrs):
                for name, value in attrs:
                    if name == "data-i18n" or name.startswith("data-i18n-"):
                        keys.add(value)
        Keys().feed((root / "web/index.html").read_text(encoding="utf-8"))
        source = (root / "web/app.js").read_text(encoding="utf-8")
        for raw in re.findall(r'\bt\(("(?:\\.|[^"\\])*")', source):
            keys.add(json.loads(raw))
        self.assertEqual(keys - CATALOGUE.keys(), set())

    def test_catalogue_has_complete_placeholders(self):
        for key, entry in CATALOGUE.items():
            for lang in ("de", "en"):
                self.assertTrue(entry[lang].strip(), key)
                self.assertEqual(sorted(re.findall(r"\{\d+\}", key)), sorted(re.findall(r"\{\d+\}", entry[lang])), key)

    def test_default_language_and_validation_messages(self):
        self.assertEqual(resolve_language(None), "de")
        self.assertEqual(resolve_language("en-GB"), "en")
        self.assertEqual(resolve_language("unknown"), "de")
        with language("de"):
            self.assertEqual(translate_error("Заметка не может быть пустой"), "Die Notiz darf nicht leer sein.")
            self.assertEqual(translate_error("Значение должно быть не меньше 1"), "Der Wert muss mindestens 1 betragen.")
        with language("en"):
            self.assertEqual(translate_error("Поле обязательно"), "This field is required.")

    def test_language_context_is_isolated_and_user_values_are_not_translated(self):
        original = "Главный фокус {0} & <текст>"
        def render(lang):
            with language(lang):
                return tr("Главный фокус: {0}", original)
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(render, ("de", "en", "ru")))
        self.assertEqual(results, [f"Fokus: {original}", f"Main focus: {original}", f"Главный фокус: {original}"])

    def test_computed_guidance_uses_language_without_changing_data(self):
        original_db, original_backups = lifeos.DB_PATH, lifeos.BACKUP_DIR
        try:
            with tempfile.TemporaryDirectory() as folder:
                lifeos.DB_PATH = Path(folder) / "test.sqlite3"
                lifeos.BACKUP_DIR = Path(folder) / "backups"
                lifeos.init_db()
                name = "Убрать на кухне"
                lifeos.create_item({"type": "routine", "name": name, "frequency": "daily", "scheduled_time": "18:30"})
                with language("de"):
                    german = lifeos.dashboard_payload()
                with language("en"):
                    english = lifeos.dashboard_payload()
                self.assertEqual(german["guidance"]["title"], f"Als Nächstes um 18:30: {name}")
                self.assertEqual(english["guidance"]["title"], f"Next at 18:30: {name}")
                self.assertEqual(german["items"][0]["name"], name)
                self.assertEqual(english["items"][0]["name"], name)
        finally:
            lifeos.DB_PATH, lifeos.BACKUP_DIR = original_db, original_backups
