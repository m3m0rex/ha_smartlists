#!/usr/bin/env python3
"""Baut die SmartLists-Karte und alle Sprachdateien.

    src/card/*.js + src/lang/*.json  →  custom_components/smartlists/www/smartlists-card.js   (Karte, mit Englisch)
    src/lang/<sprache>.json          →  …/www/lang/<sprache>.json                             (Texte der Karte)
                                        …/translations/<sprache>.json, …/strings.json         (von Home Assistant angezeigt)
                                        …/texts/<sprache>.json                                (von der Integration ausgegeben)

(Die Angebots-Karte ist ein eigenes Projekt: github.com/m3m0rex/ha_smartdiscounts-card.)

Home Assistant lädt die Karte als EINE Datei. Bearbeitet wird in src/ – die Teile werden in der Reihenfolge ihrer
Dateinamen (00-…, 05-…) aneinandergehängt. Es sind bewusst keine ES-Module und es gibt keine Abhängigkeiten.

Sprachen: je Sprache EINE Datei src/lang/<sprache>.json (de.json ist die Vorlage, Englisch der Ersatz für fehlende
Einträge). Eine neue Sprache ist eine neue Datei, sonst nichts – siehe src/lang/README.md.

    python scripts/build_card.py          # bauen
    python scripts/build_card.py --check  # prüfen, ob alles Gebaute aktuell ist (CI/Tests)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "smartlists"
WWW = COMPONENT / "www"
PARTS = ROOT / "src" / "card"
LANG = ROOT / "src" / "lang"
TARGET = WWW / "smartlists-card.js"
PLACEHOLDER = "/*__TEXTS__*/"
SECTIONS = ("language", "card", "home_assistant", "server")


def flat(value: Any, path: str = "") -> dict[str, str]:
    """{"a": {"b": "x"}} → {"a.b": "x"}"""
    if not isinstance(value, dict):
        return {path: value}
    return {k: v for key, sub in value.items() for k, v in flat(sub, f"{path}.{key}" if path else key).items()}


def holes(text: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", text))


def complete(template: Any, texts: Any, english: Any) -> Any:
    """Aufbau und Reihenfolge wie in der Vorlage; Fehlendes aus dem Englischen, sonst aus der Vorlage. Ein leerer Text
    ist erlaubt (z. B. eine Endung, die es in der Sprache nicht gibt)."""
    if not isinstance(template, dict):
        return texts if isinstance(texts, str) else english if isinstance(english, str) else template
    part = lambda source, key: source.get(key) if isinstance(source, dict) else None  # noqa: E731
    return {key: complete(sub, part(texts, key), part(english, key)) for key, sub in template.items()}


def problems(code: str, template: dict[str, str], texts: dict[str, Any]) -> list[str]:
    """Was an einer Sprachdatei nicht stimmt – so formuliert, dass man es ohne Programmierkenntnisse beheben kann."""
    out = []
    if not re.fullmatch(r"[a-z]{2}", code):
        out.append(f"{code}.json: the file name must be the two-letter language code, e.g. pt.json")
    for key, text in texts.items():
        if key not in template:
            out.append(f"{code}.json: “{key}” does not exist in de.json (typo in the name on the left?)")
        elif not isinstance(text, str):
            out.append(f"{code}.json: “{key}” must be a text in quotation marks")
        elif text and holes(text) != holes(template[key]):
            want = " ".join(sorted("{" + h + "}" for h in holes(template[key]))) or "none"
            out.append(f"{code}.json: “{key}” must contain exactly these placeholders: {want}")
    return out


def languages() -> dict[str, dict[str, Any]]:
    """Alle Sprachen, vollständig: Deutsch und Englisch zuerst, Fehlendes aus dem Englischen."""
    raw: dict[str, dict[str, Any]] = {}
    for path in sorted(LANG.glob("*.json")):
        try:
            raw[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as err:
            raise SystemExit(f"{path.name} is not valid JSON (often a missing comma or quotation mark): {err}") from err
    if "de" not in raw or "en" not in raw:
        raise SystemExit("src/lang: de.json und en.json werden gebraucht")
    template = flat(raw["de"])
    bad = [p for code, texts in raw.items() for p in problems(code, template, flat(texts))]
    if bad:
        raise SystemExit("\n".join(bad[:30]))
    order = ["de", "en", *[code for code in raw if code not in ("de", "en")]]
    out = {code: complete(raw["de"], raw[code], raw["en"]) for code in order}
    for code in order:
        if not raw[code].get("language"):
            out[code]["language"] = code  # sonst stünde in der Auswahl „English“ zweimal
    return out


def card_texts(texts: dict[str, Any]) -> dict[str, str]:
    """Texte für die Karte – dazu die Namen der Kategorien, die sie mit der Integration teilt."""
    return {**texts["card"], **{f"cat_{cid}": name for cid, name in texts["server"]["category"].items()}}


def texts_js(langs: dict[str, dict[str, Any]]) -> str:
    """In der Karte steckt nur Englisch (Ersatz, falls eine Sprache nicht geladen werden kann); jede Sprache liegt als
    eigene Datei in www/lang/ und wird beim Start nachgeladen – so lädt niemand die Sprachen, die er nicht braucht."""
    names = {code: texts["language"] for code, texts in langs.items()}
    return ("const TEXTS = {\n  \"en\": " + json.dumps(card_texts(langs["en"]), ensure_ascii=False) + ",\n};\n"
            + "const SL_LANG_NAMES = " + json.dumps(names, ensure_ascii=False) + ";  // je Sprache www/lang/<code>.json")


def build(langs: dict[str, dict[str, Any]] | None = None) -> str:
    parts = sorted(PARTS.glob("*.js"))
    if not parts:
        raise SystemExit(f"Keine Teile in {PARTS}")
    text = "".join(p.read_text(encoding="utf-8") for p in parts)
    if text.count(PLACEHOLDER) != 1:
        raise SystemExit(f"{PARTS}: genau ein {PLACEHOLDER} erwartet")
    text = text.replace(PLACEHOLDER, texts_js(langs or languages()))
    return text[:-1] if text.endswith("\n\n") else text


def outputs() -> dict[Path, str]:
    """Alles, was gebaut wird: Datei → Inhalt."""
    langs = languages()
    small = lambda data: json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"  # noqa: E731
    large = lambda data: json.dumps(data, ensure_ascii=False, indent=2) + "\n"  # noqa: E731
    out = {TARGET: build(langs), COMPONENT / "strings.json": large(langs["en"]["home_assistant"])}
    for code, texts in langs.items():
        out[WWW / "lang" / f"{code}.json"] = small(card_texts(texts))
        out[COMPONENT / "translations" / f"{code}.json"] = large(texts["home_assistant"])
        out[COMPONENT / "texts" / f"{code}.json"] = large(texts["server"])
    return out


def leftovers(wanted: dict[Path, str]) -> list[Path]:
    """Gebaute Dateien einer Sprache, die es in src/lang/ nicht mehr gibt."""
    folders = (WWW / "lang", COMPONENT / "translations", COMPONENT / "texts")
    return [p for folder in folders for p in sorted(folder.glob("*.json")) if p not in wanted]


def main() -> int:
    wanted = outputs()
    if "--check" in sys.argv:
        stale = [p.name for p, body in wanted.items() if not p.exists() or p.read_text(encoding="utf-8") != body]
        stale += [p.name for p in leftovers(wanted)]
        if stale:
            print(f"{', '.join(sorted(set(stale)))} nicht aktuell – bitte `python scripts/build_card.py` ausführen.")
            return 1
        print("Karte und Sprachdateien sind aktuell.")
        return 0
    for path in leftovers(wanted):
        path.unlink()
    for path, body in wanted.items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(body, encoding="utf-8", newline="\n")
    print(f"{TARGET.relative_to(ROOT)}: {len(wanted[TARGET].splitlines())} Zeilen aus {len(list(PARTS.glob('*.js')))} Teilen, "
          f"{len(list(LANG.glob('*.json')))} Sprachen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
