"""Menü beim langen Drücken (4.2): Aufbau je Benutzer, normal und im Einkaufsmodus – nur gültige Einträge."""

import pytest


def test_menu_layout_is_validated():
    from smartlists.learning import validate_ui

    ok = [["qty", "top"], ["rename", "more"], ["delete", "end"]]
    assert validate_ui({"menu_layout": ok, "shop_menu_layout": ok, "shop_press_result": "menu"})["menu_layout"] == ok
    for bad in ([["qty", "oben"]], [["teleport", "top"]], [["qty", "top"], ["qty", "more"]], "qty", [["qty"]]):
        with pytest.raises(ValueError):
            validate_ui({"menu_layout": bad})
    with pytest.raises(ValueError):
        validate_ui({"shop_press_result": "explode"})
    assert validate_ui({"shop_longpress_delete": True}) == {"shop_longpress_delete": True}  # alte Einstellung bleibt gültig


def test_card_and_integration_know_the_same_menu_entries():
    import re
    from pathlib import Path

    from smartlists.learning import MENU_ITEMS

    head = (Path(__file__).resolve().parent.parent / "src" / "card" / "00-head.js").read_text(encoding="utf-8")
    card = re.search(r"const MENU_ITEMS = \[([^\]]*)\]", head).group(1)
    assert tuple(re.findall(r'"([a-z_]+)"', card)) == MENU_ITEMS
