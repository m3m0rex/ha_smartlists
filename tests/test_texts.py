"""Meldungen der Integration: jede im Code verwendete gibt es, mit genau den Werten, die der Code mitgibt."""

import ast
import re
from pathlib import Path

from smartlists import texts

BASE = Path(__file__).resolve().parent.parent / "custom_components" / "smartlists"


def _calls():
    for path in sorted(BASE.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "error" and node.args:
                yield path.name, node.args[0].value, {k.arg for k in node.keywords}


def test_every_error_exists_with_its_values():
    known, used = texts.section("errors", "de"), set()
    for file, key, values in _calls():
        assert key in known, (file, key)
        assert set(re.findall(r"\{(\w+)\}", known[key])) == values, (file, key)
        used.add(key)
    assert used == set(known), set(known) - used  # nichts Überflüssiges zum Übersetzen


def test_language_of_the_user_wins():
    assert texts.error("name_missing") == "Name fehlt"
    token = texts.USER_LANGUAGE.set("fr")
    try:
        assert texts.error("name_missing") == "Il manque le nom"
    finally:
        texts.USER_LANGUAGE.reset(token)
    assert texts.code("de-AT") == "de" and texts.code("xx") == "en" and texts.code(None) == "en"
