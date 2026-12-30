"""Korrekturen aus 4.5.0, soweit ohne Home Assistant prüfbar."""

import json
import types

from smartlists import itemtext
from smartlists.extras import Extras


def _extras(*lists):
    return Extras(types.SimpleNamespace(data={}, states=types.SimpleNamespace(get=lambda e: object() if e in lists else None)))


def _filled():
    ex = _extras("todo.a")
    ex.set_price("Milch", 1.19, "rewe")
    ex.set_item_price("todo.a", "1", 2.5)
    ex.set_item_mark("todo.a", "1", {"due": "2027-01-02", "favorite": True, "name": "Milch"})
    ex.set_list_settings("todo.a", plain=False, sort="alpha")
    ex.set_store_order("Rewe", ["getraenke"])
    ex.save_template(None, "Pizza", ["Mehl 500 g", "Hefe"])
    tid = next(iter(ex.templates))
    ex.mealplan["2027-01-03"] = [tid]
    ex.book("Milch", 2, "rewe", "u1", "todo.a", price=1.19)
    ex.mark_checked("todo.a", "1", True)
    ex.trips["todo.a"] = 5
    ex.remember_barcode("4001234567890", {"name": "Milch"})
    ex.list_settings["todo.weg"] = {"plain": True}
    return ex


def test_import_is_the_counterpart_of_export():
    source = _filled()
    data = json.loads(json.dumps(source.export()))
    target = _extras("todo.a")
    target.import_data(data)
    again = target.export()
    assert "todo.weg" not in again["list_settings"]  # die Liste gibt es hier nicht
    data["list_settings"].pop("todo.weg")
    assert json.loads(json.dumps(again)) == data
    target.import_data(data)
    assert len(target.expenses) == 1  # noch einmal eingelesen: nichts doppelt
    assert not {"watch", "watch_settings", "list_ids"} & set(data)


def test_import_ignores_rubbish():
    ex = _extras("todo.a")
    ex.import_data({"prices": {"a": 3}, "expenses": [{"t": "x"}, 5], "templates": {"t": {"name": "x"}}, "mealplan": [], "trips": {"todo.a": "x"},
                    "item_marks": {"todo.a": {"1": {"due": "morgen"}}}, "checked_at": {"todo.a": 7}, "store_order": {"r": ["nix"]}})
    assert not ex.prices and not ex.expenses and not ex.templates and not ex.trips and not any(ex.item_marks.values())


def test_combined_list_shares_price_and_cart_with_its_source():
    ex = _extras("todo.a", "todo.k")
    ex.set_item_price("todo.k", "todo.a::1", 1.5)
    assert ex.item_price("todo.a", "1") == 1.5 and ex.item_price("todo.k", "todo.a::1") == 1.5
    ex.mark_checked("todo.k", "todo.a::1", True)
    assert ex.cart_state("todo.k", "todo.a::1") == (ex.checked_at["todo.a"]["1"], False)
    ex.finish_trip("todo.a")
    assert ex.cart_state("todo.k", "todo.a::1")[1] is True  # in der Quell-Liste beendet
    assert Extras._by_source({"todo.k": {"todo.a::1": 2}, "todo.a": {"1": 3}}) == {"todo.a": {"1": 3}}  # alte Dateien


def test_offer_line_in_currency_and_language():
    from smartlists import texts

    offer = {"store_label": "Markt", "price": 1.5, "old_price": 2.0, "valid_until": "2099-01-02", "expired": False}
    assert itemtext.offer_summary(offer) == "🏷️ Markt · 1,50 € (statt 2,00 €) · bis 02.01."
    texts.set_default("en")
    itemtext.CURRENCY = "£"
    try:
        assert itemtext.offer_summary(offer) == "🏷️ Markt · 1.50 £ (instead of 2.00 £) · until 02.01."
    finally:
        texts.set_default("de")
        itemtext.CURRENCY = "€"
