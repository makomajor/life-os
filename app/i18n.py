"""Shared, explicit translations for computed UI messages and HTTP errors."""

from contextvars import ContextVar
import json
from pathlib import Path
import re

CATALOGUE = json.loads((Path(__file__).resolve().parents[1] / "web" / "locales.json").read_text(encoding="utf-8"))
LANGUAGE = ContextVar("lifeos_language", default="ru")


def resolve_language(value: str | None) -> str:
    language = (value or "de").strip().lower().split("-")[0]
    return language if language in {"de", "en", "ru"} else "de"


def tr(key: str, *args) -> str:
    language = LANGUAGE.get()
    template = key if language == "ru" else CATALOGUE.get(key, {}).get(language, key)
    return re.sub(r"\{(\d+)\}", lambda match: str(args[int(match[1])]) if int(match[1]) < len(args) else match[0], template)


ERROR_PATTERNS = [
    (key, re.compile("^" + re.sub(r"\\\{\d+\\\}", "(.+?)", re.escape(key)) + "$"))
    for key in CATALOGUE if re.search(r"\{\d+\}", key)
]


def translate_error(message: str) -> str:
    if message in CATALOGUE:
        return tr(message)
    for key, pattern in ERROR_PATTERNS:
        match = pattern.fullmatch(message)
        if match:
            return tr(key, *match.groups())
    return message
