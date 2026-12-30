"""Konstanten für SmartLists."""

from __future__ import annotations

DOMAIN = "smartlists"

# Unter-Eintrag-Typ für kombinierte Listen
SUBENTRY_COMBINED = "combined_list"
# Unter-Eintrag-Typ für eigene Listen (mit Besitzer und Freigaben, siehe own.py)
SUBENTRY_OWN = "own_list"  # bis 3.6: je Liste ein Unter-Eintrag (wird umgezogen)
SUBENTRY_OWN_GROUP = "own_lists"  # ab 3.7 je Besitzer, ab 4.0.0-beta.13 EIN Unter-Eintrag mit allen eigenen Listen (own_groups.py)
SUBENTRY_COMBINED_GROUP = "combined_lists"  # ab 4.0.0-beta.17 EIN Unter-Eintrag mit allen kombinierten Listen (combined_group.py)
SUBENTRY_NOTES = "notes"  # die Gruppe „Notizen“ auf der Seite der Integration (notes_group.py)
# Aus der Migration: unique_id der Entität vor 1.2 (damit entity_id gleich bleibt)
LEGACY_UNIQUE_ID = "legacy_unique_id"

CONF_SOURCES = "sources"
CONF_DEFAULT_ADD = "default_add_entity"
CONF_MODE = "mode"
CONF_SOURCE_LABEL = "source_label"
CONF_SORT = "sort"
CONF_FOREIGN = "foreign_entities"
# Herkunft als Person werten: Artikel aus todo.peter bekommen das Badge 👤 Peter (wie *Peter)
CONF_SOURCE_AS_PERSON = "source_as_person"
# Was das Herkunfts-Badge zeigt: "list" (Listenname), "owner" (Besitzer der Quell-Liste), "owner_list" („Besitzer Liste“)
CONF_LABEL_SHOW = "label_show"
LABEL_SHOW_VALUES = ("list", "owner", "owner_list")
# Nur diese Quell-Listen bekommen ein Herkunfts-Badge (leer = alle)
CONF_LABEL_SOURCES = "label_sources"
# Eigene Farbe je Quell-Liste für das Herkunfts-Badge: {entity_id: "#rrggbb"} (ohne Eintrag: automatische Farbe)
CONF_LABEL_COLORS = "label_colors"
# Kombinierte Liste, die aus der App übernommen wurde: Gerät + Listen-Id der App (Entität hängt am Gerät der App)
CONF_APP_DEVICE = "app_device"
CONF_APP_LIST = "app_list"

# Abhaken wirkt sich aus auf …
MODE_BIDIRECTIONAL = "bidirectional"  # … die Ursprungsliste (Standard)
MODE_LOCAL = "local"  # … nur diese kombinierte Liste

# Herkunft im Artikelnamen anzeigen
LABEL_NONE = "none"
LABEL_SUFFIX = "suffix"
LABEL_PREFIX = "prefix"

# Sortierung
SORT_SOURCE = "source"  # Reihenfolge der Quell-Listen, innerhalb wie in der Quelle
SORT_ALPHABETICAL = "alphabetical"
SORT_STATUS = "status"  # offene zuerst, dann alphabetisch
SORT_CATEGORY = "category"  # nach Einkaufs-Kategorie (Obst & Gemüse, Kühlung, …)

UID_SEPARATOR = "::"
STORAGE_VERSION = 1

# Gemerkte Kategorien / Tag-Regeln haben sich geändert → Listen neu sortieren
SIGNAL_LEARNING_CHANGED = f"{DOMAIN}_learning_changed"
# Haushaltsdaten geändert (Preise, Vorlagen, Reihenfolgen, Links, Notizen …) → offene Karten laden neu
SIGNAL_DATA_CHANGED = f"{DOMAIN}_data_changed"

# statt einer Listen-Kennung: alle Merklisten des Benutzers zusammen
WATCH_ALL = "all"
SUBENTRY_APPS = "apps"  # die Gruppe „SmartLists Go“ mit den verbundenen Apps auf der Seite der Integration (apps_group.py)


def find_device(registry, identifier: tuple[str, str]):
    """Gerät von SmartLists zu seiner Kennung. Ab Home Assistant 2026.12 heißt die Suche async_get_devices,
    async_get_device entfällt mit 2027.8."""
    if hasattr(registry, "async_get_devices"):
        return next(iter(registry.async_get_devices(identifiers={identifier})), None)
    return registry.async_get_device(identifiers={identifier})


def via_device(registry, identifier: tuple[str, str]) -> dict:
    """„Verbunden über“ für DeviceInfo: ab Home Assistant 2026.12 mit der ID des Geräts, davor mit seiner Kennung
    (via_device entfällt mit 2027.8). Gibt es das Gerät noch nicht, bleibt eine vorhandene Verbindung, wie sie ist."""
    if not hasattr(registry, "async_get_devices"):
        return {"via_device": identifier}
    device = find_device(registry, identifier)
    return {"via_device_id": device.id} if device is not None else {}
