"""Texte, die Home Assistant selbst ausgibt: Fehlermeldungen, Benachrichtigungen, Antworten von Assist, die Seite für
geteilte Links, Kategorien … je Sprache eine Datei in texts/<sprache>.json.

Diese Dateien nicht von Hand ändern: scripts/build_card.py erzeugt sie aus src/lang/<sprache>.json (dort stehen ALLE
Texte einer Sprache, auch die der Karte und die von Home Assistant angezeigten). Fehlendes ist dort schon durch Englisch
ersetzt.

Sprache einer Meldung: die in SmartLists gewählte Sprache des Benutzers, der gerade etwas tut (websocket.py setzt sie),
sonst die von Home Assistant.
"""

from __future__ import annotations

import json
from contextvars import ContextVar
from pathlib import Path
from typing import Any

FALLBACK = "en"
# beim Import gelesen – Home Assistant lädt Integrationen außerhalb der Ereignisschleife
_ALL: dict[str, dict[str, Any]] = {p.stem: json.loads(p.read_text(encoding="utf-8"))
                                   for p in sorted((Path(__file__).parent / "texts").glob("*.json"))}
LANGUAGES: tuple[str, ...] = tuple(_ALL)
_default = FALLBACK
USER_LANGUAGE: ContextVar[str | None] = ContextVar("smartlists_language", default=None)


def code(language: str | None) -> str:
    """„de-AT“ → „de“; unbekannte Sprachen → Englisch."""
    short = str(language or FALLBACK).replace("_", "-").split("-")[0].lower()
    return short if short in _ALL else FALLBACK


def set_default(language: str | None) -> None:
    global _default
    _default = code(language)


def section(name: str, language: str | None = None) -> dict[str, str]:
    """Alle Texte eines Abschnitts („notify“, „share“ …) in einer Sprache."""
    return _ALL[code(language)][name]


def every(name: str) -> dict[str, dict[str, str]]:
    """Ein Abschnitt in allen Sprachen (für die Seite geteilter Links, die sich die Sprache selbst aussucht)."""
    return {lang: texts[name] for lang, texts in _ALL.items()}


def message(key: str) -> str:
    """Sonstiger kurzer Text in der Sprache von Home Assistant."""
    return section("messages", _default)[key]


def error(key: str, /, **values: Any) -> str:
    """Fehlermeldung in der Sprache dessen, der sie zu sehen bekommt."""
    return section("errors", USER_LANGUAGE.get() or _default)[key].format(**values)
