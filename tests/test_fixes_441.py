"""Korrekturen aus 4.4.1, soweit ohne Home Assistant prüfbar."""

import datetime as dt

from smartlists import list_stats
from smartlists.extras import Extras
from smartlists.reminders import later


class _Hass:
    data = {}


def test_remind_tomorrow_counts_from_today():
    assert later("2026-12-20T18:00", "2026-12-30") == "2026-12-31T18:00"  # lange überfällig
    assert later("2026-12-30", "2026-12-30") == "2026-12-31"
    assert later("2027-01-05", "2026-12-30") == "2027-01-06"  # erst später fällig


def test_reset_clears_price_history_and_item_prices():
    ex = Extras(_Hass())
    ex.set_price("Milch", 1.19)
    ex.set_item_price("todo.a", "1", 1.19)
    ex.reset(settings=False, data=True)
    assert ex.price_history("Milch") == [] and ex.item_price("todo.a", "1") is None


def test_gone_items_are_not_due_but_kept():
    ex = Extras(_Hass())
    ex.set_item_mark("todo.a", "1", {"due": "2026-12-30", "favorite": True})
    now = dt.datetime(2026, 12, 30, 12)
    assert len(ex.due_now(now)) == 1
    ex.set_mark_gone("todo.a", "1", True)
    assert ex.due_now(now) == [] and list_stats.next_due(ex.item_marks["todo.a"]) is None
    ex.set_mark_gone("todo.a", "1", False)
    assert len(ex.due_now(now)) == 1 and ex.item_mark("todo.a", "1")["fav"]


def test_forget_and_rename_list():
    ex = Extras(_Hass())
    ex.set_list_settings("todo.a", plain=True)
    ex.set_item_price("todo.a", "1", 2)
    ex.rename_list("todo.a", "todo.b")
    assert ex.is_plain("todo.b") and not ex.is_plain("todo.a") and ex.item_price("todo.b", "1") == 2
    ex.forget_list("todo.b")
    assert not ex.is_plain("todo.b") and ex.item_price("todo.b", "1") is None


def test_frequent_is_ranked_by_purchases():
    """Oft Gekauftes steht vorn; „fällig“ ist nur eine Markierung und zieht nichts Altes nach oben."""
    import time

    from smartlists.categories import build_index, load_builtin_packs
    from smartlists.learning import Learning

    learning, now, day = Learning(_Hass(), build_index([load_builtin_packs()["de"]], "de")), time.time(), 86400
    for name, ago in (("Senf", (140, 133, 126, 119)), ("Milch", (28, 21, 14, 9, 7, 3, 2)), ("Brot", (20, 13, 6))):
        for d in ago:
            learning.record_bought(name, "todo.a", int(now - d * day))
        learning.history[name.lower()].update(count=len(ago), lists={"todo.a": len(ago)}, times=[int(now - d * day) for d in ago])
    out = learning.suggest("", [], 8, {"todo.a"})["suggestions"]
    assert [s["name"] for s in out] == ["Milch", "Brot", "Senf"]
    assert [s["source"] for s in out if s["name"] == "Senf"] == ["due"]
    assert not learning.just_bought("Milch 2 l")
    learning.record_bought("Milch", "todo.a")
    assert learning.just_bought("Milch 2 l")
