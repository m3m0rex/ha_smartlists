import asyncio
import time

from smartlists.categories import build_index, load_builtin_packs
from smartlists.learning import Learning

DAY = 86400


class _Hass:
    data = {}


def _learning() -> Learning:
    learning = Learning(_Hass(), build_index([load_builtin_packs()["de"]], "de"))
    asyncio.run(learning.async_load())
    return learning


def _history(learning, name, ago_days):
    now = time.time()
    learning.history[name.lower()] = {"name": name, "count": len(ago_days), "last": int(now - ago_days[-1] * DAY),
                                      "times": [int(now - d * DAY) for d in ago_days]}


def test_category_order_manual_learned_pack():
    learning = _learning()
    assert learning.resolve("Süßkartoffel") == ("obst_gemuese", "pack")  # ß bleibt erhalten
    learning.set_category("Hafermilch", "getraenke")
    assert learning.resolve("Hafermilch") == ("getraenke", "manual")
    assert learning.resolve("Hafermilch Barista") == ("getraenke", "learned")
    assert learning.resolve("xyzzy") == ("sonstiges", "fallback")


def test_rhythm_and_due():
    learning = _learning()
    _history(learning, "Milch", [17, 13, 9, 5])
    _history(learning, "Brot", [16, 9, 2])
    _history(learning, "Senf", [30, 1])
    assert learning.rhythm("Milch")["every_days"] == 4.0
    assert [d["name"] for d in learning.due_items()] == ["Milch"]
    assert learning.due_items(["Milch 2 l @REWE"]) == []
    assert learning.rhythm("Senf") is None


def test_export_import_roundtrip():
    a = _learning()
    a.set_category("Hafermilch", "kuehlung")
    data = a.export()
    assert "users" not in data
    b = _learning()
    b.import_data(data)
    assert b.resolve("Hafermilch") == ("kuehlung", "manual")
    try:
        b.import_data({"nope": 1})
    except ValueError:
        pass
    else:
        raise AssertionError("invalid export accepted")


def test_appearance_and_store_overrides():
    from smartlists import itemtext
    from smartlists.learning import validate_appearance

    look = validate_appearance({
        "kinds": {"person": {"style": "outline", "color": "#AA00FF", "icon": "🙂"}, "bogus": {"style": "x"}, "tag": {"style": "nope"}},
        "values": {"store:REWE": {"color": "#112233", "label": "Rewe City"}, "tag:bio": {"color": "red"}, "tag:vegan": {"text": "#FFFFFF", "color": "#2E7D32"}, "x:y": {"color": "#000000"}},
    })
    assert look == {"kinds": {"person": {"style": "outline", "color": "#aa00ff", "icon": "🙂"}},
                    "values": {"store:rewe": {"color": "#112233", "label": "Rewe City"},
                               "tag:vegan": {"color": "#2e7d32", "text": "#ffffff"}}}
    learning = _learning()
    learning.set_appearance(look)
    assert itemtext.store_display("rewe") == ("Rewe City", "#112233")
    assert itemtext.store_display("lidl") == ("LIDL", "#FF6F00")  # unverändert
    assert any(s["value"] == "Rewe City" and s["color"] == "#112233" for s in learning.config()["known_stores"])
    learning.set_appearance({})
    assert itemtext.store_display("rewe")[0] == "REWE"


def test_store_zones_multiple_and_legacy():
    learning = _learning()
    learning.automation["store_zones"] = {"rewe": "zone.rewe_alt"}  # Format von 2.4.0
    assert learning.store_zones == {"rewe": ["zone.rewe_alt"]}
    learning.set_store_zone("@REWE", "zone.rewe_nord", add=True)
    assert learning.store_zones["rewe"] == ["zone.rewe_alt", "zone.rewe_nord"]
    learning.set_store_zone("rewe", zones=["zone.rewe_nord"])
    assert learning.store_zones["rewe"] == ["zone.rewe_nord"]
    learning.set_automation({"voice_default_list": "todo.x"})  # darf Zonen nicht löschen
    assert learning.store_zones["rewe"] == ["zone.rewe_nord"]
    learning.set_store_zone("rewe", None)
    assert "rewe" not in learning.store_zones


def test_reset_settings_and_data():
    learning = _learning()
    learning.set_category("Hafermilch", "getraenke")
    _history(learning, "Milch", [1, 8])
    learning.automation["setup_done"] = True
    learning.automation["voice"] = True
    learning.reset(settings=True, data=False)
    assert learning.resolve("Hafermilch")[1] == "manual" and "milch" in learning.history
    assert learning.config()["setup_needed"]  # nach dem Zurücksetzen erscheint der Assistent wieder
    assert set(learning.automation) == {"setup_pending"}
    learning.reset(settings=False, data=True)
    assert learning.resolve("Hafermilch")[1] != "manual" and not learning.history
    assert learning.config()["setup_needed"]  # alles leer → Assistent erscheint wieder von selbst


def _bought(learning, text, entity_id, times):
    """So oft abgehakt, an verschiedenen Tagen (am selben Tag zählt es nur einmal)."""
    now = int(time.time())
    for i in range(times):
        learning.record_bought(text, entity_id, when=now - (times - i) * 86400)


def test_frequent_counts_purchases_not_additions():
    """„Häufig gekauft“: nur Hinzufügen reicht nicht – erst zwei Käufe (abgehakt) an verschiedenen Tagen."""
    learning = _learning()
    names = lambda r: {s["name"] for s in r["suggestions"]}  # noqa: E731
    for _ in range(5):
        learning.record("Hefe", "todo.einkauf")
    assert "Hefe" not in names(learning.suggest("", [], 10, {"todo.einkauf"}))  # fünfmal hinzugefügt, nie gekauft
    learning.record_bought("Hefe", "todo.einkauf")
    learning.record_bought("Hefe", "todo.einkauf")  # am selben Tag: zählt einmal
    assert "Hefe" not in names(learning.suggest("", [], 10, {"todo.einkauf"}))
    learning.history["hefe"]["bought"][-1] -= 86400  # der erste Kauf war gestern
    learning.record_bought("Hefe", "todo.einkauf")
    assert "Hefe" in names(learning.suggest("", [], 10, {"todo.einkauf"}))
    assert "Hefe" not in names(learning.suggest("", [], 10, {"todo.tier"}))  # in der anderen Liste nie gekauft
    learning.unrecord_bought("Hefe")  # Fehltipp gleich zurückgenommen
    assert "Hefe" not in names(learning.suggest("", [], 10, {"todo.einkauf"}))


def test_history_per_list_and_scope():
    """Häufig gekauft / Vorschläge je Liste; kombinierte Liste = ihre Quell-Listen; alter Verlauf gilt überall."""
    from smartlists.learning import scoped_count

    learning = _learning()
    learning.history["senf"] = {"name": "Senf", "count": 3, "last": int(time.time())}  # von vor 3.9.4
    for _ in range(3):
        learning.record("Hundefutter", "todo.tier")
    for _ in range(2):
        learning.record("Milch", "todo.einkauf")
    _bought(learning, "Hundefutter", "todo.tier", 3)
    _bought(learning, "Milch", "todo.einkauf", 2)
    learning.record("Senf", "todo.einkauf")
    assert learning.history["senf"]["lists"] == {"*": 3, "todo.einkauf": 1}
    assert scoped_count(learning.history["hundefutter"], {"todo.einkauf"}) == 0
    assert scoped_count(learning.history["hundefutter"], None) == 3
    assert scoped_count(learning.history["senf"], {"todo.tier"}) == 3  # alter Teil gilt überall

    names = lambda r: {s["name"] for s in r["suggestions"]}  # noqa: E731
    einkauf = learning.suggest("", [], 10, {"todo.einkauf"})
    assert "Milch" in names(einkauf) and "Hundefutter" not in names(einkauf)
    assert "Hundefutter" in names(learning.suggest("", [], 10, {"todo.tier"}))
    # kombinierte Liste aus beiden Quellen bzw. „aus allen Listen“
    assert {"Milch", "Hundefutter"} <= names(learning.suggest("", [], 10, {"todo.kombi", "todo.einkauf", "todo.tier"}))
    assert {"Milch", "Hundefutter"} <= names(learning.suggest("", [], 10, None))
    # beim Tippen genauso
    assert "Hundefutter" not in names(learning.suggest("Hun", [], 8, {"todo.einkauf"}))
    assert "Hundefutter" in names(learning.suggest("Hun", [], 8, {"todo.tier"}))


def test_plain_list_remembers_nothing():
    """Einfache Liste (z. B. Baumarkt): nichts gemerkt, nichts vorgeschlagen – Holz taucht nirgends sonst auf."""
    import types

    from smartlists.extras import Extras

    learning = _learning()
    extras = Extras(types.SimpleNamespace(data={}))
    extras.set_list_settings("todo.baumarkt", plain=True)
    learning.hass = types.SimpleNamespace(data={"smartlists": {"extras": extras}})
    learning.record("Holz 2 m", "todo.baumarkt")
    learning.record("Milch", "todo.einkauf")
    assert "holz" not in learning.history and "milch" in learning.history
    assert learning.suggest("Ho", [], 8, None)["suggestions"] == [] or all(
        s["source"] != "history" for s in learning.suggest("Ho", [], 8, None)["suggestions"])
    # in der einfachen Liste selbst: keine Vorschläge (leerer Bereich)
    assert learning.suggest("", [], 8, set())["suggestions"] == []
    assert learning.suggest("Mi", [], 8, set())["suggestions"] == []


def test_share_payload_looks_like_the_card():
    """Geteilte Liste: Name, Menge und Badges wie in der Karte, gruppiert nach Kategorie – aber weiter ohne Notizen."""
    import sys
    import types

    from smartlists import shares

    learning = _learning()
    items = [{"uid": "1", "text": "Meggle Baguette Kräuterbutter @REWE #bio *max", "note": "geheim", "checked": False},
             {"uid": "2", "text": "Milch 2 l", "note": "", "checked": True}]
    lists_mod = types.ModuleType("smartlists.lists")

    async def raw_items(hass, eid):
        return items

    lists_mod.raw_items = raw_items
    old = sys.modules.get("smartlists.lists")
    sys.modules["smartlists.lists"] = lists_mod
    try:
        state = types.SimpleNamespace(attributes={"friendly_name": "Test share"})
        hass = types.SimpleNamespace(data={"smartlists": {"learning": learning, "extras": None}},
                                     states=types.SimpleNamespace(get=lambda e: state), config=types.SimpleNamespace(language="de"))
        link = {"entity_id": "todo.test", "check": "off", "add": False, "expires": None, "soft": {}}
        view = object.__new__(shares.ShareApiView)
        d = asyncio.run(view._payload(hass, None, link, "de"))
    finally:
        if old is not None:
            sys.modules["smartlists.lists"] = old
    first = d["items"][0]
    assert first["name"] == "Meggle Baguette Kräuterbutter"
    assert {t["kind"] for t in first["tags"]} == {"store", "tag", "person"}
    assert d["items"][1]["qty"] == "2" and d["items"][1]["unit"] == "l"
    assert d["categories"] and first["cat"]
    assert "geheim" not in str(d)  # Notizen bleiben privat


def test_bought_means_checked_off():
    """„Am häufigsten gekauft“ zählt Abhaken, nicht Hinzufügen; Fehltipp (gleich wieder offen) zählt nicht."""
    import types

    from smartlists.extras import Extras, stats

    learning = _learning()
    learning.record("Kaviar", "todo.a")  # nur hinzugefügt, nie gekauft
    learning.record("Kaviar", "todo.a")
    learning.record("Milch", "todo.a")
    learning.record_bought("Milch 2 l", "todo.a")
    learning.record_bought("Brot", "todo.a")
    learning.unrecord_bought("Brot")  # gleich wieder geöffnet
    extras = Extras(types.SimpleNamespace(data={}))
    top = {r["name"]: r["count"] for r in stats(learning, extras, 90)["top"]}
    assert top == {"Milch": 1}


def test_bought_backfill_from_item_log():
    learning = _learning()
    now = int(time.time())
    log = {"todo.a": [{"t": now - 20 * DAY, "a": "check", "text": "Butter"}, {"t": now - 5 * DAY, "a": "check", "text": "Butter"},
                      {"t": now - 3 * DAY, "a": "add", "text": "Kaviar"}]}
    assert learning.backfill_bought(log) == 2
    assert len(learning.history["butter"]["bought"]) == 2 and "kaviar" not in learning.history
    assert learning.backfill_bought(log) == 0  # nur einmal


def test_share_names_are_cleaned_and_old_marks_still_work():
    from smartlists.shares import _mark, clean_name

    assert clean_name("  Max\n\t ") == "Max"
    assert clean_name("A" * 80) == "A" * 30
    assert clean_name("<b>Max</b>\x00") == "<b>Max</b>"  # nur Text; die Karte zeigt ihn als Text, nicht als HTML
    assert _mark(1700000000) == (1700000000, "")  # alte Markierung (nur Zeitpunkt)
    assert _mark({"t": 5, "by": "Max"}) == (5, "Max")


def test_widget_text_for_template_widget():
    """Template-Widget: gruppiert nach Kategorie, Badges farbig, Menge dahinter, abgehakte nicht, HTML maskiert."""
    import types

    from smartlists.widget import build_widget

    learning = _learning()
    hass = types.SimpleNamespace(data={"smartlists": {"learning": learning, "extras": None}}, config=types.SimpleNamespace(language="de"))
    html = build_widget(hass, "todo.x", "Wocheneinkauf", [("Milch 2 l @REWE *Anna #bio", False), ("Äpfel 1 kg", False),
                                                          ("Brot", True), ("<script>", False)])
    assert html.startswith("<b><big>Wocheneinkauf</big></b>") and "· 3" in html
    assert "REWE" in html and "👤 Anna" in html and "#bio" in html and "2 l" in html
    assert "Brot" not in html  # abgehakt
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert html.index("Äpfel") < html.index("Milch")  # Obst & Gemüse vor Kühlung


def test_share_payload_includes_offer_but_not_note():
    import sys
    import types

    from smartlists import shares

    learning = _learning()
    note = 'Bitte die große Flasche\n⚙OFFER:{"s":"rewe","p":"4,29","e":"2099-11-14"}'
    items = [{"uid": "1", "text": "Römerwall Mineralwasser", "note": note, "checked": False}]
    lists_mod = types.ModuleType("smartlists.lists")

    async def raw_items(hass, eid):
        return items

    lists_mod.raw_items = raw_items
    old = sys.modules.get("smartlists.lists")
    sys.modules["smartlists.lists"] = lists_mod
    try:
        state = types.SimpleNamespace(attributes={"friendly_name": "Test"})
        hass = types.SimpleNamespace(data={"smartlists": {"learning": learning, "extras": None}},
                                     states=types.SimpleNamespace(get=lambda e: state), config=types.SimpleNamespace(language="de"))
        link = {"entity_id": "todo.test", "check": "off", "add": False, "expires": None, "soft": {}}
        d = asyncio.run(object.__new__(shares.ShareApiView)._payload(hass, None, link, "de"))
    finally:
        if old is not None:
            sys.modules["smartlists.lists"] = old
    offer = d["items"][0]["offer"]
    assert offer["price"] == 4.29 and offer["valid_until"] == "2099-11-14" and offer["store_label"]
    assert "große Flasche" not in str(d)


def test_share_password_and_bulk_resets():
    import types

    from smartlists.extras import Extras
    from smartlists.shares import check_password, make_password

    link = {"pw": make_password("geheim")}
    assert check_password(link, "geheim") and not check_password(link, "falsch") and not check_password(link, None)
    assert check_password({}, None)  # ohne Passwort offen
    assert "geheim" not in str(link)

    learning = _learning()
    learning.record_bought("Milch", "todo.a")
    learning.record_bought("Brot", "todo.a")
    assert learning.reset_stats(["Milch"]) == 1 and "bought" in learning.history["brot"]
    assert learning.reset_stats() == 1 and not any(e.get("bought") for e in learning.history.values())

    ex = Extras(types.SimpleNamespace(data={}))
    ex.expenses = [{"t": 1, "amount": 1.0, "name": "A", "user": "u1"}, {"t": 2, "amount": 2.0, "name": "B", "user": "u2"},
                   {"t": 3, "amount": 3.0, "name": "C", "user": "u1"}]
    first = ex.expense_id(ex.expenses[0])
    assert ex.delete_expenses([first], "u2") == 0  # fremde Buchung: nein
    assert ex.delete_expenses([first]) == 1
    assert ex.delete_expenses(None, "u1") == 1 and [e["name"] for e in ex.expenses] == ["B"]


def test_share_page_csp_hash_and_password_lockout():
    import base64
    import hashlib
    import re

    from smartlists import shares

    script = re.search(r"<script>(.*?)</script>", shares.SHARE_PAGE, re.S).group(1)
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    assert f"'sha256-{digest}'" in shares.PAGE_CSP and "script-src 'unsafe-inline'" not in shares.PAGE_CSP

    link = {"pw": shares.make_password("richtig")}
    hass = object()  # ohne Executor: direkt prüfen
    shares._PW_FAILS.clear()
    for _ in range(shares.PW_MAX_FAILS):
        assert asyncio.run(shares.async_check_password(hass, "h1", link, "falsch")) is False
    assert shares.pw_locked("h1")
    assert not shares.pw_locked("h2")
    assert asyncio.run(shares.async_check_password(hass, "h2", link, "richtig")) is True
    shares._PW_FAILS.clear()


def test_share_access_key_replaces_password():
    from smartlists import shares

    link = {"pw": shares.make_password("geheim")}
    key = shares.access_key("h1", link)
    assert shares.check_access("h1", link, key) and not shares.check_access("h2", link, key)
    assert not shares.check_access("h1", link, "x" * 64) and not shares.check_access("h1", {}, key)
    assert "geheim" not in key


def test_share_pending_approval_store():
    import types

    from smartlists.shares import Shares

    sh = Shares(types.SimpleNamespace(data={}))
    r = sh.create("todo.a", "u1", "off", True, 24, approve=True)
    h = next(iter(sh.links))
    assert sh.links[h]["approve"] is True and r["approve"] is True
    sh.links[h]["pending"] = {"p1": {"text": "Chips", "by": "Max", "t": 1}}
    assert [p["text"] for p in sh.pending_for("todo.a")] == ["Chips"]
    assert sh.take_pending("todo.a", "p1")["by"] == "Max" and sh.pending_for("todo.a") == []
    assert sh.create("todo.a", "u1", "off", False, 24, approve=True)["approve"] is False  # ohne Hinzufügen kein Sinn


def test_reset_frequent_per_list_and_single():
    """„Häufig gekauft“ je Liste zurücksetzen bzw. einzelne Artikel entfernen – andere Listen behalten ihre Zählung."""
    from smartlists.learning import scoped_count

    learning = _learning()
    now = int(time.time())
    learning.history["senf"] = {"name": "Senf", "count": 3, "last": now, "bought": [now - 3 * 86400, now - 2 * 86400, now - 86400]}  # von vor 3.9.4 (gilt überall)
    for _ in range(3):
        learning.record("Milch", "todo.einkauf")
        learning.record("Milch", "todo.tier")
        learning.record("Brot", "todo.einkauf")
    _bought(learning, "Milch", "todo.einkauf", 3)
    learning.history["milch"]["bought"] = []  # je Liste zählt bought_lists; so darf auch die zweite Liste an denselben Tagen kaufen
    _bought(learning, "Milch", "todo.tier", 3)
    _bought(learning, "Brot", "todo.einkauf", 3)
    names = lambda r: {s["name"] for s in r["suggestions"]}  # noqa: E731
    assert {"Milch", "Brot", "Senf"} <= names(learning.suggest("", [], 10, {"todo.einkauf"}))

    assert learning.reset_frequent({"todo.einkauf"}, ["Milch"]) == 1  # einzeln
    assert names(learning.suggest("", [], 10, {"todo.einkauf"})) >= {"Brot", "Senf"}
    assert "Milch" not in names(learning.suggest("", [], 10, {"todo.einkauf"}))
    assert "Milch" in names(learning.suggest("", [], 10, {"todo.tier"}))

    learning.reset_frequent({"todo.einkauf"})  # alles in dieser Liste
    assert names(learning.suggest("", [], 10, {"todo.einkauf"})) == set()
    assert {"Milch", "Senf"} <= names(learning.suggest("", [], 10, {"todo.tier"}))  # andere Liste unberührt
    assert scoped_count(learning.history["senf"], {"todo.tier"}) == 3
    for _ in range(2):  # danach wieder neu lernen
        learning.record("Brot", "todo.einkauf")
    learning.history["brot"]["bought"] = []
    _bought(learning, "Brot", "todo.einkauf", 2)
    assert "Brot" in names(learning.suggest("", [], 10, {"todo.einkauf"}))
    learning.reset_frequent(None, ["Milch"])  # „aus allen Listen“: überall
    assert "Milch" not in names(learning.suggest("", [], 10, None))


def test_stores_only_household():
    """Märkte & Zonen / Badges: nur gewählte, benutzte oder mit Zone verknüpfte Märkte – keine ungenutzten Ketten."""
    learning = _learning()
    learning.automation["favorite_stores"] = ["REWE", "ALDI"]
    learning.record("Milch @dm", "todo.einkauf")
    keys = {s["key"] for s in learning.stores()}
    assert keys == {"rewe", "aldi", "dm"}
    assert next(s for s in learning.stores() if s["key"] == "rewe")["favorite"]
    learning.set_favorite_store("@EDEKA")
    assert "edeka" in {s["key"] for s in learning.stores()}
    learning.set_favorite_store("edeka", remove=True)
    assert "edeka" not in {s["key"] for s in learning.stores()}
    overview = {t["key"] for t in learning.tag_overview() if t["kind"] == "store"}
    assert "store:kaufland" not in overview and {"store:rewe", "store:dm"} <= overview


def test_store_in_text():
    """Markt als Wort im Namen (Spracheingabe ohne @): nur Märkte des Haushalts, nie der ganze Name."""
    learning = _learning()
    assert learning.store_in_text("Milch Rewe") is None  # noch kein Markt des Haushalts
    learning.automation["favorite_stores"] = ["REWE", "dm", "Go-Asia"]
    assert learning.store_in_text("Milch Rewe") == ("REWE", "Milch")
    assert learning.store_in_text("Zahnpasta DM") == ("dm", "Zahnpasta")
    assert learning.store_in_text("Reis Go Asia") == ("Go-Asia", "Reis")
    assert learning.store_in_text("Rewe") is None and learning.store_in_text("Milch Lidl") is None


def test_store_suggestions_household_first():
    """@-Vorschläge: eigene Märkte zuerst, auch ungenutzt; Leerzeichen im Namen werden zu "-"."""
    learning = _learning()
    learning.set_favorite_store("Go Asia")
    assert "Go-Asia" in learning.automation["favorite_stores"]
    learning.set_favorite_store("Lidl")
    tags = learning.suggest("Reis @", [], 6)["suggestions"]
    assert [s["value"] for s in tags[:2]] == ["Go-Asia", "Lidl"] and tags[0]["source"] == "favorite"
    assert [s["value"] for s in learning.suggest("Reis @go", [], 6)["suggestions"]][0] == "Go-Asia"
    assert learning.parse("Reis @Go-Asia").tags[0]["value"] == "Go-Asia"
    learning.automation["favorite_stores"] = ["Asia Markt", "asia-markt"]
    learning.automation["store_zones"] = {"asia markt": ["zone.asia"]}
    learning._fix_store_names()
    assert learning.automation["favorite_stores"] == ["Asia-Markt"] and learning.store_zones == {"asia-markt": ["zone.asia"]}


def test_set_automation_keeps_barcode_settings():
    """Strichcode-Dienste bleiben gespeichert, auch wenn danach z. B. nur die Sprach-Liste geändert wird."""
    learning = _learning()
    learning.set_automation({"barcode_providers": ["obf", "off"], "barcode_lookup": False})
    learning.set_automation({"voice_default_list": "todo.einkauf"})
    assert learning.automation["barcode_providers"] == ["obf", "off"]
    assert learning.automation["barcode_lookup"] is False
    assert learning.automation["voice_default_list"] == "todo.einkauf"


def test_the_end_of_a_compound_word_says_what_it_is():
    """„Cocktail-Strauchtomaten“ sind Tomaten: der vordere Teil mit Bindestrich und ein Stichwort mitten im Wort
    („rauch“ in „Strauch“, „wein“ in „Schwein“) bestimmen die Kategorie nicht."""
    from smartlists.categories import build_index, load_builtin_packs, match_class, normalize

    idx = build_index([load_builtin_packs()["de"]], "de")
    for name in ("Bio-Sherry-Tomaten", "Cocktail-Strauchtomaten", "Roma-Tomaten", "REWE Bio Cherry Romatomaten", "Strauchtomaten"):
        assert idx.guess(normalize(name)) == "obst_gemuese", name
    assert idx.guess(normalize("Schweinefilet")) != "getraenke"
    assert idx.guess(normalize("Rotwein")) == "getraenke" and idx.guess(normalize("Apfelsaft")) == "getraenke"
    assert idx.guess(normalize("Erdbeerjoghurt")) == "kuehlung" and idx.guess(normalize("Passierte Tomaten")) == "grundnahrung"
    assert (match_class("tomaten", "strauchtomaten"), match_class("sherry", "bio-sherry-tomaten"), match_class("tomaten", "tomatensauce"),
            match_class("rauch", "strauchtomaten"), match_class("joghurt", "erdbeerjoghurtdrink"), match_class("bier", "tomaten")) == (2, 1, 1, -1, 0, -1)


def test_a_learned_modifier_does_not_beat_the_product():
    """Wer „Cocktail“ als Getränk eingeordnet hat, bekommt „Cocktail-Strauchtomaten“ trotzdem beim Gemüse –
    „Tomaten“ als Getränk gelernt gilt dagegen weiter (das Gelernte gewinnt bei gleicher Stellung)."""
    learning = _learning()
    learning.set_category("Cocktail", "getraenke")
    assert learning.resolve("Cocktail-Strauchtomaten") == ("obst_gemuese", "pack")
    assert learning.resolve("Cocktail") == ("getraenke", "manual")
    # auch ohne Bindestrich: das letzte Wort sagt, was es ist
    assert learning.resolve("Cocktail Strauchtomaten") == ("obst_gemuese", "pack")
    assert learning.resolve("Cocktail Tomaten")[0] == "obst_gemuese"
    assert learning.resolve("Cocktail alkoholfrei")[0] == "getraenke"
    learning.set_category("Tomaten", "grundnahrung")
    assert learning.resolve("Roma-Tomaten") == ("grundnahrung", "learned")


def test_category_of_the_shop_decides_when_the_name_misleads():
    from smartlists.itemtext import split_offer

    learning = _learning()
    assert learning.category_from_text("Obst & Gemüse") == "obst_gemuese"
    assert learning.category_from_text("Getränke") == "getraenke"
    assert learning.category_from_text("") is None and learning.category_from_text("Aktionen der Woche") is None
    _, offer, _ = split_offer('⚙OFFER:{"s":"REWE","p":1.99,"c":"Obst  &  Gemüse"}')
    assert offer["category_text"] == "Obst & Gemüse"
    assert split_offer('⚙OFFER:{"s":"REWE","p":1.99}')[1]["category_text"] is None
