"""Standard-Markt der Liste: gilt für Artikel ohne Markt – aber nicht neben dem Markt eines gewählten Angebots."""

import types
from datetime import date, timedelta

from smartlists.categories import build_index, load_builtin_packs
from smartlists.learning import Learning


class _Hass:
    data = {}


def _stores(note):
    from smartlists import lists  # erst hier: sonst sehen andere Tests die Platzhalter von lists.py

    extras = types.SimpleNamespace(list_settings={"todo.a": {"default_store": "Markt-A"}})
    learning = Learning(_Hass(), build_index([load_builtin_packs()["de"]], "de"))
    offer = lists.split_offer(note)[1]
    info = learning.describe("Toast")
    info = lists._derived_store(learning, extras, info, "@", "todo.a", None, offer)
    return [t["value"] for t in info["tags"] if t["kind"] == "store"]


def test_default_store_without_offer():
    assert _stores("") == ["Markt-A"]


def test_chosen_offer_wins():
    until = (date.today() + timedelta(days=2)).isoformat()
    assert _stores('⚙OFFER:{"s":"Markt B","p":0.89,"e":"%s"}' % until) == []


def test_default_store_returns_after_offer_expired():
    until = (date.today() - timedelta(days=2)).isoformat()
    assert _stores('⚙OFFER:{"s":"Markt B","p":0.89,"e":"%s"}' % until) == ["Markt-A"]
