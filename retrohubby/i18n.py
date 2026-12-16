"""Texts for the Python side (update messages), from the same web/i18n.json as the pages."""
from __future__ import annotations

import json
from pathlib import Path

FILE = Path(__file__).parent / 'web' / 'i18n.json'
_texts: dict | None = None
_lang = 'en'


def texts() -> dict:
    global _texts
    if _texts is None:
        try:
            _texts = json.loads(FILE.read_text('utf-8'))
        except (OSError, ValueError):
            _texts = {'en': {}, 'pl': {}}
    return _texts


def set_language(code: str):
    global _lang
    _lang = code if code in ('en', 'pl') else 'en'


def language() -> str:
    return _lang


def t(key: str, **values) -> str:
    table = texts()
    text = table.get(_lang, {}).get(key) or table.get('en', {}).get(key) or key
    try:
        return text.format(**values) if values else text
    except (KeyError, IndexError, ValueError):
        return text
