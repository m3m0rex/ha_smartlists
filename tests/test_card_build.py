"""Karte und Sprachdateien werden aus src/ gebaut – das Ausgelieferte muss dazu passen."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LANG = ROOT / "src" / "lang"
SHIPPED = {"de", "en", "fr", "es", "it", "pl", "nl"}


def _builder():
    spec = importlib.util.spec_from_file_location("build_card", ROOT / "scripts" / "build_card.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _raw(code):
    return json.loads((LANG / f"{code}.json").read_text(encoding="utf-8"))


def test_everything_built_is_up_to_date():
    build = _builder()
    wanted = build.outputs()
    for path, body in wanted.items():
        assert path.read_text(encoding="utf-8") == body, f"{path.name} ist nicht aktuell – `python scripts/build_card.py` ausführen"
    assert build.leftovers(wanted) == []


def test_shipped_languages_are_complete():
    build = _builder()
    template = set(build.flat(_raw("de")))
    assert SHIPPED <= {p.stem for p in LANG.glob("*.json")}
    for code in SHIPPED:
        assert set(build.flat(_raw(code))) == template, code


def test_a_new_language_is_one_file(tmp_path, monkeypatch):
    """Eine Datei mit nur einem Teil der Texte genügt: der Rest ist Englisch, sie steht in der Auswahl."""
    build = _builder()
    for code in ("de", "en"):
        (tmp_path / f"{code}.json").write_text((LANG / f"{code}.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "pt.json").write_text(json.dumps({"language": "Português", "card": {"cancel": "Cancelar"}}), encoding="utf-8")
    monkeypatch.setattr(build, "LANG", tmp_path)
    out = {f"{p.parent.name}/{p.name}": body for p, body in build.outputs().items()}
    card = json.loads(out["lang/pt.json"])
    assert card["cancel"] == "Cancelar" and card["save"] == _raw("en")["card"]["save"]
    assert json.loads(out["texts/pt.json"]) == _raw("en")["server"] and "translations/pt.json" in out
    assert '"pt": "Português"' in out["www/smartlists-card.js"]


def test_mistakes_in_a_language_are_explained(tmp_path, monkeypatch):
    build = _builder()
    for code in ("de", "en"):
        (tmp_path / f"{code}.json").write_text((LANG / f"{code}.json").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(build, "LANG", tmp_path)
    for texts, hint in ({"card": {"cancle": "x"}}, "card.cancle"), ({"card": {"offers_expired": "Ofertas"}}, "{n}"):
        (tmp_path / "pt.json").write_text(json.dumps(texts), encoding="utf-8")
        with pytest.raises(SystemExit, match=re.escape(hint)):
            build.languages()


def test_wizard_and_watch_list_titles_are_not_mixed_up():
    """w_title = Einrichtungsassistent, wl_title = Merkliste (waren einmal vertauscht)."""
    de = _raw("de")["card"]
    assert de["w_title"] == "SmartLists einrichten" and de["wl_title"] == "Merkliste"
    assert '"aria-label": t.w_title' in (ROOT / "src" / "card" / "36-card-settings.js").read_text(encoding="utf-8")
