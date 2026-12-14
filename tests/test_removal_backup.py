"""Sicherung beim Entfernen der Integration und Wiederherstellen beim Einrichten (removal_backup.py)."""

import json
from datetime import datetime

from smartlists import removal_backup as rb
from smartlists.const import (
    LEGACY_UNIQUE_ID,
    SUBENTRY_COMBINED,
    SUBENTRY_OWN,
    SUBENTRY_OWN_GROUP,
)

SUBS = [
    {"subentry_id": "S1", "subentry_type": SUBENTRY_COMBINED, "title": "Einkauf", "unique_id": None,
     "data": {"sources": ["todo.a", "todo.b"]}},
    {"subentry_id": "S2", "subentry_type": SUBENTRY_COMBINED, "title": "Alt", "unique_id": None,
     "data": {"sources": ["todo.c"], LEGACY_UNIQUE_ID: "entry-1"}},
    {"subentry_id": "S3", "subentry_type": SUBENTRY_OWN_GROUP, "title": "Eigene Listen · Anna", "unique_id": "own:u1",
     "data": {"owner": "u1", "lists": {"L1": {"name": "Anna"}, "L2": {"name": "Geschenke"}}}},
    {"subentry_id": "S4", "subentry_type": SUBENTRY_OWN, "title": "Uralt", "unique_id": None, "data": {}},
]


def test_store_keys_cover_every_list():
    assert rb.store_keys(SUBS) == ["smartlists.S1", "smartlists.entry-1", "smartlists.own.L1", "smartlists.own.L2",
                                   "smartlists.own.S4"]


def test_build_and_summary():
    backup = rb.build("4.0.0", {"x": 1}, SUBS, {"smartlists.own.L1": {"items": [1]}, "smartlists.S1": None},
                      now=datetime(2026, 11, 17, 18, 5, 0))  # noqa: DTZ001
    assert rb.valid(backup)
    assert backup["at"] == "2026-11-17T18:05:00"
    assert backup["stores"] == {"smartlists.own.L1": {"items": [1]}}  # leere Speicher fehlen
    assert rb.summary(backup) == {"own": 3, "combined": 2}
    assert not rb.valid({"kind": "etwas anderes"}) and not rb.valid(None)


def test_restore_keeps_keys_of_combined_lists():
    subs = rb.subentries_for_restore(rb.build("4.0.0", {}, SUBS, {}))
    assert [s["subentry_type"] for s in subs] == [SUBENTRY_COMBINED, SUBENTRY_COMBINED, SUBENTRY_OWN_GROUP]
    # die kombinierte Liste behält ihren Schlüssel: neue Kennung des Unter-Eintrags, alte Speicherdatei und Entität
    assert subs[0]["data"][LEGACY_UNIQUE_ID] == "S1"
    assert subs[1]["data"][LEGACY_UNIQUE_ID] == "entry-1"
    assert subs[2]["data"]["lists"].keys() == {"L1", "L2"} and subs[2]["unique_id"] == "own:u1"
    assert all(set(s) == {"subentry_type", "title", "data", "unique_id"} for s in subs)
    assert SUBS[0]["data"].get(LEGACY_UNIQUE_ID) is None  # das Original bleibt unverändert


def test_files_newest_valid_wins_and_old_ones_are_pruned(tmp_path):
    assert rb.newest(str(tmp_path)) is None
    for day in range(1, 9):
        backup = rb.build("4.0.0", {}, SUBS, {}, now=datetime(2026, 11, day, 12, 0, 0))  # noqa: DTZ001
        path = rb.write_file(str(tmp_path), backup)
    assert path.endswith("smartlists_backup_2026-11-08_120000.json")
    assert len(list((tmp_path / ".storage" / "smartlists" / "backups" / "integration").glob("smartlists_backup_*.json"))) == rb.KEEP
    assert not list(tmp_path.glob("smartlists_backup_*.json"))   # nichts mehr lose im Konfigurations-Ordner
    (tmp_path / "smartlists_backup_2026-12-01_000000.json").write_text("kaputt", encoding="utf-8")
    (tmp_path / "smartlists_backup_2026-11-30_000000.json").write_text(
        json.dumps(rb.build("4.0.0", {}, [], {})), encoding="utf-8")  # ohne Listen: nicht anbieten
    found = rb.newest(str(tmp_path))
    assert found and found[0].endswith("2026-11-08_120000.json") and found[1]["at"] == "2026-11-08T12:00:00"


def test_report_lists_exactly_what_was_saved():
    stores = {
        "smartlists.own.L1": {"items": [{"uid": "1", "summary": "Milch", "status": "needs_action"},
                                        {"uid": "2", "summary": "Brot", "status": "completed"}]},
        "smartlists.own.L2": {"items": []},
        "smartlists.S1": {"overrides": {}},
        "smartlists.learning": {"rights": {"share": True}},
        "smartlists.notes": {"notes": []},
    }
    subs = [dict(s) for s in SUBS]
    subs[2] = {**subs[2], "data": {"owner": "u1", "lists": {"L1": {"title": "Anna", "shares": {"u2": "editor"}},
                                                            "L2": {"title": "Geschenke", "shares": {}}}}}
    backup = rb.build("4.0.0", {"a": 1, "b": 2}, subs, stores, reason="manual", users={"u1": "Anna"},
                      foreign={"todo.a": {"name": "Liste A", "items": [{"summary": "x"}, {"summary": "y"}]}})
    assert backup["reason"] == "manual"
    report = rb.report(backup, "/config/x.json", 2048, True)
    assert report["path"] == "/config/x.json" and report["bytes"] == 2048 and report["verified"] is True
    assert report["own"][0] == {"title": "Anna", "owner": "Anna", "shares": 1, "items": 2, "open": 1}
    assert report["own"][1]["title"] == "Geschenke" and report["own"][1]["items"] == 0
    assert [c["title"] for c in report["combined"]] == ["Einkauf", "Alt"] and report["combined"][0]["sources"] == 2
    assert report["foreign"] == [{"entity_id": "todo.a", "name": "Liste A", "items": 2}]
    assert report["settings"] == 2 and report["items"] == 2
    assert report["more"] == ["learning", "notes"]


def test_written_file_matches_and_verifies(tmp_path):
    backup = rb.build("4.0.0", {}, SUBS, {"smartlists.own.L1": {"items": [{"uid": "1", "summary": "Äpfel"}]}},
                      now=datetime(2026, 11, 17, 18, 5, 0))  # noqa: DTZ001
    path = rb.write_file(str(tmp_path), backup)
    size, ok = rb._verify(path, backup)
    assert ok and size > 100
    (tmp_path / "kaputt.json").write_text("{", encoding="utf-8")
    assert rb._verify(str(tmp_path / "kaputt.json"), backup) == (0, False)


def test_restore_in_another_home_assistant_maps_users():
    """Sicherung aus einem anderen Home Assistant: dessen Benutzer gibt es hier nicht. Gesucht werden nur Benutzer,
    die in der Sicherung vorkommen; nach der Zuordnung gehören Listen, Freigaben und Merklisten den neuen Kennungen."""
    from smartlists import removal_backup as rb

    old_a, old_b, unused = "a" * 32, "b" * 32, "c" * 32
    new_a, new_b = "1" * 32, "2" * 32
    backup = {"kind": rb.KIND, "users": {old_a: "Alex", old_b: "Sam", unused: "Gast"},
              "subentries": [{"subentry_type": "own_lists", "data": {"lists": {"l1": {"title": "Einkauf", "owner": old_a,
                                                                                         "shares": {old_b: "editor"}}}}}],
              "stores": {f"smartlists.watch/{old_b}": {"user": old_b, "lists": []}, "smartlists.notes": {"owners": {"todo.n": old_a}}}}
    missing = rb.referenced_users(backup, {new_a, new_b})
    assert sorted(name for _, name in missing) == ["Alex", "Sam"]  # „Gast“ kommt nirgends vor
    assert rb.referenced_users(backup, {old_a, old_b}) == []  # dasselbe System: nichts zuzuordnen
    out = rb.remap_users(backup, {old_a: new_a, old_b: new_b})
    lst = out["subentries"][0]["data"]["lists"]["l1"]
    assert lst["owner"] == new_a and lst["shares"] == {new_b: "editor"}
    assert out["stores"][f"smartlists.watch/{new_b}"]["user"] == new_b and f"smartlists.watch/{old_b}" not in out["stores"]
    assert out["stores"]["smartlists.notes"]["owners"] == {"todo.n": new_a}
    assert backup["subentries"][0]["data"]["lists"]["l1"]["owner"] == old_a  # das Original bleibt unverändert


def test_two_old_users_on_one_new_user_keep_their_data():
    """Drei Benutzer in einem Home Assistant mit einem: zwei alte auf denselben neuen – Merklisten, Freigaben und
    Einstellungen beider bleiben erhalten (zusammengeführt), nichts wird überschrieben."""
    from smartlists import removal_backup as rb

    old_a, old_b, new = "a" * 32, "b" * 32, "1" * 32
    backup = {"kind": rb.KIND, "users": {old_a: "Alex", old_b: "Sam"},
              "subentries": [{"subentry_type": "own_lists", "data": {"lists": {
                  "l1": {"owner": old_a, "shares": {old_b: "editor"}}, "l2": {"owner": old_b, "shares": {}}}}}],
              "stores": {f"smartlists.watch/{old_a}": {"data": {"names": ["Kaffee"], "notify": True}},
                         f"smartlists.watch/{old_b}": {"data": {"names": ["Butter", "Kaffee"], "notify": False}},
                         "smartlists.learning": {"users": {old_a: {"sort": "alpha"}, old_b: {"sort": "category", "compact": True}},
                                                 "prices": [1.99, 1.99]}}}
    out = rb.remap_users(backup, {old_a: new, old_b: new})
    watch = out["stores"][f"smartlists.watch/{new}"]["data"]
    assert watch["names"] == ["Kaffee", "Butter"] and watch["notify"] is True
    assert len([k for k in out["stores"] if k.startswith("smartlists.watch/")]) == 1
    assert out["stores"]["smartlists.learning"]["users"] == {new: {"sort": "alpha", "compact": True}}
    assert out["stores"]["smartlists.learning"]["prices"] == [1.99, 1.99]  # nur Zusammengeführtes wird entdoppelt
    lists = out["subentries"][0]["data"]["lists"]
    assert lists["l1"]["owner"] == new and lists["l2"]["owner"] == new and lists["l1"]["shares"] == {new: "editor"}
