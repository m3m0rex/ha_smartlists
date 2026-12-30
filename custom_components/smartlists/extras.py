"""Zusatz-Funktionen des Haushalts (.storage/smartlists.extras):

- Reihenfolge der Kategorien je Markt (und optional je Filiale/Zone) für den Einkaufsmodus
- Preise je Artikel (zuletzt bezahlt / von Hand) und Ausgaben (beim Abhaken gebucht)
- Vorlagen („Grillabend“, „Pfannkuchen“ mit Portionen)
- Strichcodes → Produktname (Cache für Open Food Facts)
- Statistik aus dem vorhandenen Verlauf

Alles optional: ohne Einträge verhält sich SmartLists wie bisher.
"""

from __future__ import annotations

import logging
import re
import secrets
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from . import itemtext
from .categories import CATEGORY_IDS, normalize
from . import storage
from .const import DOMAIN, WATCH_ALL
from .texts import error

_LOGGER = logging.getLogger(__name__)
STORAGE_KEY = storage.key("extras")
MAX_EXPENSES = 5000
MAX_TEMPLATES = 60
MAX_BARCODES = 3000
MAX_WATCH_LISTS = 10  # Merklisten je Benutzer
MAX_PRICE_LOG = 12  # Einträge im Preis-Verlauf je Artikel
REPEATS = ("daily", "weekly", "monthly")


def next_due(due: str, repeat: str, today: str) -> str:
    """Nächste Fälligkeit eines wiederkehrenden Eintrags: so oft weiterzählen, bis sie nach [today] liegt – mindestens
    einmal (wer die Brötchen für Freitag schon am Donnerstag abhakt, sieht sie erst am Freitag darauf wieder)."""
    import calendar
    from datetime import date, timedelta

    day, rest = date.fromisoformat(due[:10]), due[10:]
    anchor = day.day
    for _ in range(4000):
        if repeat == "daily":
            day += timedelta(days=1)
        elif repeat == "weekly":
            day += timedelta(days=7)
        else:
            year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
            day = date(year, month, min(anchor, calendar.monthrange(year, month)[1]))
        if day.isoformat() > today:
            break
    return day.isoformat() + rest


DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?$")
# Preis am Ende des Textes: "Milch 2 l 1,19€", "Butter 1.79 €", "Kaffee €6,49"
# Preis als eigenes Wort irgendwo im Text ("Milch 2 l 1,19€ @REWE", "€6,49 Kaffee"), auch "EUR"
_PRICE = re.compile(r"(?<!\S)(?:[-–—]\s+)?(?:€\s?(\d+(?:[.,]\d{1,2})?)|(\d+(?:[.,]\d{1,2})?)\s?(?:€|EUR\b|eur\b))(?!\S)")


_PRICE_CACHE: dict[tuple[str, ...], re.Pattern[str]] = {}


def _price_re(symbols: tuple[str, ...]) -> re.Pattern[str]:
    """Wie _PRICE, aber für die Währung des Haushalts ("CHF 2.50", "2,50 Fr.", "£1.20", "12 kr")."""
    if symbols not in _PRICE_CACHE:
        sym = "|".join(re.escape(s) for s in sorted(symbols, key=len, reverse=True))
        num = r"\d+(?:[.,]\d{1,2})?"
        _PRICE_CACHE[symbols] = re.compile(rf"(?<!\S)(?:[-–—]\s+)?(?:(?:{sym})\s?({num})|({num})\s?(?:{sym}))(?!\S)", re.IGNORECASE)
    return _PRICE_CACHE[symbols]


def split_price(text: str, symbols: tuple[str, ...] | None = None) -> tuple[str, float | None]:
    """Preis-Angabe am Ende des Textes abtrennen (kommt nicht in den Artikelnamen).
    symbols = Schreibweisen der Haushalts-Währung (Standard: €, EUR)."""
    m = None
    for m in (_price_re(tuple(symbols)) if symbols else _PRICE).finditer(text):
        pass  # bei mehreren Angaben zählt die letzte
    if not m:
        return text, None
    value = float((m.group(1) or m.group(2)).replace(",", "."))
    return " ".join((text[: m.start()] + " " + text[m.end():]).split()), value


def clean_watch_targets(raw: Any) -> list[dict[str, str]]:
    """Ziele der Merklisten-Benachrichtigung: Meldung in Home Assistant, notify-Dienste, notify-Entitäten."""
    out: list[dict[str, str]] = []
    for t in raw if isinstance(raw, list) else []:
        if not isinstance(t, dict):
            continue
        tid, kind = str(t.get("id") or ""), t.get("kind")
        if kind == "hass":
            tid = "persistent_notification"
        elif kind not in ("service", "entity") or not re.fullmatch(r"notify\.[a-z0-9_]+", tid):
            continue
        if not any(x["id"] == tid for x in out):
            out.append({"id": tid, "kind": kind})
    return out[:12]


def item_marks(extras: Any, entity_id: str, uid: str, today: str | None = None) -> dict[str, Any]:
    """Felder eines Eintrags für Karte und App: favorite, due, remind, overdue."""
    mark = extras.item_mark(entity_id, uid) if extras else {}
    due = mark.get("due")
    if due and today is None:
        import datetime

        today = datetime.date.today().isoformat()
    return {"favorite": bool(mark.get("fav")), "due": due or None, "remind": bool(mark.get("remind")),
            "repeat": (mark.get("repeat") or None) if due else None,
            "overdue": bool(due) and str(due)[:10] < str(today), "calendar": (mark.get("cal") or {}).get("entity") if due else None}


class Extras:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, STORAGE_KEY)
        # "rewe" bzw. "rewe@zone.rewe_nord" → [Kategorie-IDs in Gang-Reihenfolge]
        self.store_order: dict[str, list[str]] = {}
        # Artikelname (normalisiert) → {"price", "store", "at", "source": "manual"|"paid"}
        self.prices: dict[str, dict[str, Any]] = {}
        # Buchungen: {"t", "name", "amount", "store", "user", "list"}
        self.expenses: list[dict[str, Any]] = []
        # id → {"name", "emoji", "servings", "items": [Text, …]}
        self.templates: dict[str, dict[str, Any]] = {}
        self.barcodes: dict[str, dict[str, Any]] = {}
        # Einkauf: wann wurde ein Artikel abgehakt, wann wurde der letzte Einkauf beendet (je Liste)
        # Darstellung je Liste (für alle Geräte): {"sort": "category"|…, "show_prices": bool}
        self.list_settings: dict[str, dict[str, Any]] = {}
        # Wochenplan: "2026-11-16" → [Vorlagen-IDs]
        self.mealplan: dict[str, list[str]] = {}
        self.checked_at: dict[str, dict[str, int]] = {}
        self.trips: dict[str, int] = {}
        # 4.0: Preis, der für genau EINEN Eintrag getippt wurde (Liste → uid → Preis je Einheit) – unabhängig davon,
        # ob gemerkte Preise automatisch eingetragen werden
        self.item_prices: dict[str, dict[str, float]] = {}
        # 4.0: Stern, Fälligkeit und Erinnerung je Eintrag (Liste → uid → {"fav", "due", "remind", "by", "name", "sent"})
        self.item_marks: dict[str, dict[str, dict[str, Any]]] = {}
        # Preis-Verlauf je Artikel (normalisierter Name → letzte Einträge {"price", "store", "at", "source"})
        self.price_log: dict[str, list[dict[str, Any]]] = {}
        # Merkliste des Haushalts: Produkte, bei denen man auf ein Angebot wartet; {"notify": bool, "service": "notify.…"}
        self.watch: list[str] = []
        self.watch_settings: dict[str, Any] = {}
        self.watch_seen: list[str] = []  # schon gemeldete Angebote
        # Merklisten je Benutzer (ab 4.0.0-beta.13): {benutzer: {"lists": [{"id", "name", "names"}], "default": id,
        # "notify": bool, "targets": [...], "seen": [...]}}. self.watch ist die frühere gemeinsame Merkliste – jeder
        # Benutzer bekommt sie beim ersten Zugriff als Kopie in seine erste Liste.
        self.watch_users: dict[str, dict[str, Any]] = {}
        # Ab 4.0.0-beta.14 liegt jeder Benutzer in seiner eigenen Datei (.storage/smartlists/watch/<Benutzer>).
        # _watch_legacy: Benutzer, deren Datei sich noch nicht schreiben ließ – sie bleiben so lange in extras stehen.
        self._watch_stores: dict[str, Store[dict[str, Any]]] = {}
        self._watch_legacy: set[str] = set()
        # Entitäts-ID → feste Kennung der Liste, zu der das Gemerkte gehört (list_ids.py)
        self.list_ids: dict[str, str] = {}

    def _watch_store(self, user_id: str) -> Store[dict[str, Any]]:
        store = self._watch_stores.get(user_id)
        if store is None:
            store = self._watch_stores[user_id] = Store(self.hass, 1, storage.key(f"{storage.WATCH_DIR}/{storage.watch_name(user_id)}"))
        return store

    def _watch_data(self, user_id: str) -> dict[str, Any]:
        return {"user": user_id, **self.watch_users.get(user_id, {})}

    def _save_watch(self, user_id: str) -> None:
        self._watch_store(user_id).async_delay_save(lambda: self._watch_data(user_id), 2.0)
        if user_id in self._watch_legacy:
            self._store.async_delay_save(self._data, 2.0)
        self._changed()

    async def _async_load_watch(self, legacy: dict[str, dict[str, Any]]) -> None:
        """Merklisten laden: eine Datei je Benutzer. Was noch in extras stand (beta.13), zieht in eigene Dateien um –
        aus extras verschwindet ein Benutzer erst, wenn seine Datei geschrieben ist."""
        self.watch_users = {}
        try:
            names = await self.hass.async_add_executor_job(storage.watch_files, self.hass.config.config_dir)
        except AttributeError:  # Tests ohne Home Assistant
            names = []
        for name in names:
            store: Store[dict[str, Any]] = Store(self.hass, 1, storage.key(f"{storage.WATCH_DIR}/{name}"))
            try:
                content = await store.async_load()
            except Exception:  # noqa: BLE001 – unlesbar: beiseitelegen statt überschreiben, die übrigen laden weiter
                from . import problems

                problems.report(self.hass, "SL-STORE-02", f"{storage.WATCH_DIR}/…")
                await self.hass.async_add_executor_job(storage.set_aside, self.hass.config.config_dir, f"{storage.WATCH_DIR}/{name}", "unreadable")
                continue
            if isinstance(content, dict) and content.get("lists"):
                user_id = str(content.get("user") or name)
                self.watch_users[user_id] = {k: v for k, v in content.items() if k != "user"}
                self._watch_stores[user_id] = store
        for user_id, user in legacy.items():
            if user_id in self.watch_users:
                continue  # die eigene Datei ist neuer
            self.watch_users[user_id] = user
            try:
                await self._watch_store(user_id).async_save(self._watch_data(user_id))
            except Exception:  # noqa: BLE001 – bleibt in extras, nächster Versuch beim nächsten Start
                _LOGGER.warning("Merklisten von %s nicht in eine eigene Datei geschrieben", user_id, exc_info=True)
                self._watch_legacy.add(user_id)
        if legacy:
            self._store.async_delay_save(self._data, 2.0)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.store_order = {k: [c for c in v if c in CATEGORY_IDS] for k, v in (data.get("store_order") or {}).items()}
        self.prices = dict(data.get("prices") or {})
        self.expenses = list(data.get("expenses") or [])[-MAX_EXPENSES:]
        self.templates = dict(data.get("templates") or {})
        self.barcodes = dict(data.get("barcodes") or {})
        self.checked_at = self._by_source(data.get("checked_at"))
        self.trips = dict(data.get("trips") or {})
        self.list_ids = {str(k): str(v) for k, v in (data.get("list_ids") or {}).items()}
        self.list_settings = dict(data.get("list_settings") or {})
        self.item_prices = self._by_source(data.get("item_prices"))
        self.item_marks = {k: {u: dict(m) for u, m in v.items() if isinstance(m, dict)}
                           for k, v in (data.get("item_marks") or {}).items() if isinstance(v, dict)}
        self.watch = [str(x) for x in (data.get("watch") or []) if isinstance(x, str) and x.strip()][:60]
        self.watch_settings = dict(data.get("watch_settings") or {})
        if "targets" not in self.watch_settings:  # bis beta.1 der Karte: ein Dienst als Text
            old = str(self.watch_settings.pop("service", "") or "")
            self.watch_settings["targets"] = [{"id": "persistent_notification", "kind": "hass"},
                                              *([{"id": old, "kind": "service"}] if old.startswith("notify.") else [])]
        self.watch_seen = list(data.get("watch_seen") or [])[-500:]
        await self._async_load_watch({str(u): dict(v) for u, v in (data.get("watch_users") or {}).items() if isinstance(v, dict) and v.get("lists")})
        self.price_log = {k: list(v)[-MAX_PRICE_LOG:] for k, v in (data.get("price_log") or {}).items() if isinstance(v, list)}
        self.mealplan = {k: [x for x in v if isinstance(x, str)] for k, v in (data.get("mealplan") or {}).items() if isinstance(v, list)}

    @classmethod
    def _by_source(cls, raw: Any) -> dict[str, dict[str, Any]]:
        """{Liste: {uid: Wert}} – Einträge kombinierter Listen („quelle::uid“, bis 4.4 dort gemerkt) zur Quell-Liste."""
        out: dict[str, dict[str, Any]] = {}
        for entity_id, values in (raw if isinstance(raw, dict) else {}).items():
            for uid, value in (values if isinstance(values, dict) else {}).items():
                key, inner = cls.mark_key(entity_id, uid)
                if key == entity_id:
                    out.setdefault(key, {})[inner] = value  # an der Liste selbst gemerkt: gilt
                else:
                    out.setdefault(key, {}).setdefault(inner, value)
        return out

    def _data(self) -> dict[str, Any]:
        return {"store_order": self.store_order, "prices": self.prices, "expenses": self.expenses,
                "templates": self.templates, "barcodes": self.barcodes, "checked_at": self.checked_at, "trips": self.trips,
                "list_settings": self.list_settings, "list_ids": self.list_ids, "mealplan": self.mealplan,
                "item_prices": self.item_prices, "price_log": self.price_log, "item_marks": self.item_marks,
                "watch": self.watch, "watch_settings": self.watch_settings, "watch_seen": self.watch_seen,
                **({"watch_users": {u: self.watch_users[u] for u in self._watch_legacy if u in self.watch_users}} if self._watch_legacy else {})}

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 2.0)
        self._changed()

    def _changed(self) -> None:
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        from .const import SIGNAL_DATA_CHANGED

        if hasattr(self.hass, "loop"):
            async_dispatcher_send(self.hass, SIGNAL_DATA_CHANGED)

    # ---- Was je Liste gemerkt ist (list_ids.py) ----
    def _per_list(self) -> tuple[dict[str, Any], ...]:
        return self.list_settings, self.item_marks, self.item_prices, self.checked_at, self.trips

    def remembered_lists(self) -> set[str]:
        return {entity_id for store in self._per_list() for entity_id in store}

    @callback
    def set_list_id(self, entity_id: str, key: str) -> None:
        self.list_ids[entity_id] = key
        self._save()

    @callback
    def forget_list(self, entity_id: str) -> None:
        """Eine andere Liste hat diese Entitäts-ID übernommen: nichts von der alten weitergeben."""
        for store in self._per_list():
            store.pop(entity_id, None)
        self._save()

    @callback
    def rename_list(self, old: str, new: str) -> None:
        """Entitäts-ID geändert: das Gemerkte zieht mit."""
        for store in (*self._per_list(), self.list_ids):
            if old in store:
                store[new] = store.pop(old)
            else:
                store.pop(new, None)
        self._save()

    # ---- Markt-Reihenfolge ------------------------------------------------
    @callback
    def set_store_order(self, store: str, order: list[str] | None, zone: str | None = None) -> dict[str, list[str]]:
        key = store.strip().lstrip("@").lower() + (f"@{zone}" if zone else "")
        if not key or key.startswith("@"):
            raise ValueError(error("store_missing"))
        clean = [c for c in dict.fromkeys(order or []) if c in CATEGORY_IDS]
        if clean:
            # fehlende Kategorien hinten anhängen, damit nichts „verschwindet“
            self.store_order[key] = clean + [c for c in CATEGORY_IDS if c not in clean]
        else:
            self.store_order.pop(key, None)
        self._save()
        return self.store_order

    # ---- Preise & Ausgaben --------------------------------------------------
    def price_for(self, name: str) -> dict[str, Any] | None:
        return self.prices.get(normalize(name))

    @callback
    def set_price(self, name: str, price: float | None, store: str | None = None, source: str = "manual") -> None:
        key = normalize(itemtext.parse(name, []).name or name)
        if not key:
            return
        if price is None:
            self.prices.pop(key, None)
        else:
            self.prices[key] = {"price": round(float(price), 2), "store": store, "at": int(time.time()), "source": source}
            self._log_price(key, self.prices[key])
        self._save()

    def _log_price(self, key: str, entry: dict[str, Any]) -> None:
        """Preis-Verlauf: nur festhalten, wenn sich Preis oder Markt gegenüber dem letzten Eintrag geändert haben."""
        log = self.price_log.setdefault(key, [])
        last = log[-1] if log else None
        if last and last.get("price") == entry["price"] and (last.get("store") or "") == (entry.get("store") or ""):
            last["at"] = entry["at"]
            return
        log.append({"price": entry["price"], "store": entry.get("store"), "at": entry["at"], "source": entry.get("source", "manual")})
        del log[:-MAX_PRICE_LOG]

    # ----- Merkliste
    @callback
    def set_watch(self, names: list[str] | None = None, settings: dict[str, Any] | None = None) -> None:
        if names is not None:
            seen: set[str] = set()
            self.watch = [n for n in (" ".join(str(x).split())[:60] for x in names) if n and not (n.lower() in seen or seen.add(n.lower()))][:60]
        if settings is not None:
            if "notify" in settings:
                self.watch_settings["notify"] = bool(settings["notify"])
            if "targets" in settings:
                self.watch_settings["targets"] = clean_watch_targets(settings["targets"])
        self._save()

    @callback
    def mark_watch_seen(self, keys: list[str]) -> None:
        self.watch_seen = [*self.watch_seen, *keys][-500:]
        self._save()

    # ----- Merklisten je Benutzer: jeder hat seine eigenen (mehrere möglich), niemand sieht die der anderen
    @staticmethod
    def _watch_names(names: Any) -> list[str]:
        seen: set[str] = set()
        return [n for n in (" ".join(str(x).split())[:240] for x in names or []) if n and not (n.lower() in seen or seen.add(n.lower()))][:60]

    @callback
    def watch_user(self, user_id: str, first_name: str = "Merkliste") -> dict[str, Any]:
        """Merklisten eines Benutzers. Beim ersten Zugriff: eine Liste mit dem Inhalt der früheren gemeinsamen
        Merkliste. Deren Benachrichtigung (an/aus und Ziele) erbt nur EIN Benutzer – der erste, der seine Merkliste
        öffnet. Alle anderen starten ohne Benachrichtigung und wählen ihr eigenes Gerät: sonst gingen die Treffer
        aus fremden Merklisten an die Ziele dessen, der die gemeinsame Liste eingerichtet hatte."""
        user = self.watch_users.get(user_id)
        if user is None:
            list_id = secrets.token_hex(4)
            inherit = not self.watch_settings.get("claimed")
            user = self.watch_users[user_id] = {
                "lists": [{"id": list_id, "name": first_name, "names": list(self.watch)}], "default": list_id,
                "notify": bool(self.watch_settings.get("notify")) if inherit else False,
                "targets": list(self.watch_settings.get("targets") or []) if inherit else [], "seen": []}
            if inherit:
                self.watch_settings["claimed"] = user_id
                self._store.async_delay_save(self._data, 2.0)
            self._save_watch(user_id)
        return user

    @callback
    def repair_watch_targets(self, admins: set[str]) -> list[str]:
        """Einmalig für Installationen, in denen (4.0.0-beta.13/14) JEDER Benutzer die Ziele der früheren gemeinsamen
        Merkliste geerbt hat: behalten darf sie einer – ein Admin, sonst der erste –, bei allen anderen mit denselben
        Zielen wird die Benachrichtigung ausgeschaltet. Wer seine Ziele schon selbst geändert hat, bleibt unberührt.
        Liefert, bei wem ausgeschaltet wurde."""
        if self.watch_settings.get("claimed") or not self.watch_users:
            return []
        legacy = sorted(str(t.get("id")) for t in self.watch_settings.get("targets") or [])
        same = [u for u, v in self.watch_users.items() if sorted(str(t.get("id")) for t in v.get("targets") or []) == legacy]
        keeper = next((u for u in same if u in admins), same[0] if same else next(iter(self.watch_users)))
        changed = []
        for user_id in same:
            if user_id != keeper and legacy:
                self.watch_users[user_id]["notify"] = False
                self.watch_users[user_id]["targets"] = []
                self._save_watch(user_id)
                changed.append(user_id)
        self.watch_settings["claimed"] = keeper
        self._store.async_delay_save(self._data, 2.0)
        return changed

    # ----- Geteilte Merklisten (4.3): eine Liste bleibt bei dem, der sie angelegt hat ("share": {"all", "users"}).
    # Andere sehen sie unter der Kennung "<Besitzer>:<Liste>". Je Mitglied merkt sich die Liste, ob es sie behält
    # oder ausgeblendet hat und ob es dafür benachrichtigt werden will ("members": {Benutzer: {"state", "mute"}}).
    # Bis jemand „Behalten“ gewählt hat (state "pending"), bekommt er dafür keine Benachrichtigung.
    @staticmethod
    def watch_shared_id(owner_id: str, list_id: str) -> str:
        return f"{owner_id}:{list_id}"

    @staticmethod
    def _shared_to(lst: dict[str, Any], user_id: str) -> bool:
        share = lst.get("share") or {}
        return bool(share.get("all")) or user_id in (share.get("users") or [])

    @staticmethod
    def watch_member(lst: dict[str, Any], user_id: str) -> dict[str, Any]:
        m = (lst.get("members") or {}).get(user_id) or {}
        return {"state": m.get("state") if m.get("state") in ("kept", "hidden") else "pending", "mute": bool(m.get("mute"))}

    def watch_shared_with(self, user_id: str) -> list[tuple[str, dict[str, Any]]]:
        """Listen anderer, die mit diesem Benutzer geteilt sind: (Besitzer, Liste)."""
        return [(owner, lst) for owner, user in self.watch_users.items() if owner != user_id
                for lst in user.get("lists") or [] if self._shared_to(lst, user_id)]

    def _resolve_watch(self, user_id: str, list_id: str | None) -> tuple[str, dict[str, Any]] | None:
        """Eigene Liste (Kennung) oder eine geteilte ("<Besitzer>:<Liste>") – None, wenn es sie für ihn nicht gibt."""
        if list_id and ":" in list_id:
            owner, _, lid = list_id.partition(":")
            if owner == user_id:
                list_id = lid
            else:
                lst = next((x for x in (self.watch_users.get(owner) or {}).get("lists") or [] if x["id"] == lid), None)
                return (owner, lst) if lst is not None and self._shared_to(lst, user_id) else None
        lst = next((x for x in self.watch_user(user_id)["lists"] if x["id"] == list_id), None) if list_id else None
        return (user_id, lst) if lst is not None else None

    def watch_list(self, user_id: str, list_id: str | None = None, first_name: str = "Merkliste") -> dict[str, Any]:
        """Eine Merkliste des Benutzers: die genannte (auch eine mit ihm geteilte), sonst seine Standard-Liste."""
        user = self.watch_user(user_id, first_name)
        lists = user["lists"]
        found = self._resolve_watch(user_id, list_id)
        if found:
            return found[1]
        # Standard-Liste: eine eigene – oder eine geteilte, die er behalten hat
        default = str(user.get("default") or "")
        shared = self._resolve_watch(user_id, default) if ":" in default else None
        if shared and self.watch_member(shared[1], user_id)["state"] == "kept":
            return shared[1]
        return next((x for x in lists if x["id"] == default), lists[0])

    def watch_terms(self, user_id: str) -> list[str]:
        """Wofür der Benutzer benachrichtigt wird: seine Listen und die geteilten, die er behalten und nicht
        stummgeschaltet hat."""
        own = [n for lst in self.watch_user(user_id).get("lists") or [] for n in lst.get("names") or []]
        shared = [n for _, lst in self.watch_shared_with(user_id)
                  if (m := self.watch_member(lst, user_id))["state"] == "kept" and not m["mute"] for n in lst.get("names") or []]
        return list(dict.fromkeys([*own, *shared]))

    def watch_items(self, user_id: str) -> list[dict[str, str]]:
        """Alle gemerkten Produkte eines Benutzers über seine Listen hinweg, jedes einmal (die erste Liste, in der es steht)."""
        seen: set[str] = set()
        out: list[dict[str, str]] = []
        mine = [(lst["id"], lst) for lst in self.watch_user(user_id)["lists"]]
        shared = [(self.watch_shared_id(o, lst["id"]), lst) for o, lst in self.watch_shared_with(user_id)
                  if self.watch_member(lst, user_id)["state"] == "kept"]
        for lid, lst in [*mine, *shared]:
            for name in lst.get("names") or []:
                if name.lower() not in seen:
                    seen.add(name.lower())
                    out.append({"name": name, "list": lid})
        return out

    def watch_view(self, user_id: str, list_id: str | None = None) -> tuple[str, list[dict[str, str]]]:
        """Was der Benutzer sieht: (Kennung, Produkte). "all" = alle seine Merklisten zusammen – auf Wunsch
        (list_id = "all") oder ohne Angabe einer Liste, wenn er das als seine Ansicht gewählt hat (show_all)."""
        user = self.watch_user(user_id)
        if list_id == WATCH_ALL or (list_id is None and user.get("show_all") and len(user["lists"]) > 1):
            return WATCH_ALL, self.watch_items(user_id)
        found = self._resolve_watch(user_id, list_id)
        if found and found[0] != user_id:
            shown = self.watch_shared_id(found[0], found[1]["id"])
            return shown, [{"name": n, "list": shown} for n in found[1]["names"]]
        current = self.watch_list(user_id, list_id)
        return current["id"], [{"name": n, "list": current["id"]} for n in current["names"]]

    @callback
    def change_all_watch(self, user_id: str, add: list[str], remove: str | None = None) -> None:
        """Änderungen in der Ansicht „alle zusammen“: Neues kommt in die Standard-Liste (was schon in irgendeiner
        Liste steht, nicht noch einmal), Entfernen gilt für jede Liste."""
        have = {x["name"].lower() for x in self.watch_items(user_id)}
        new = [n for n in add if " ".join(str(n).split()).lower() not in have]
        if new:
            self.set_user_watch(user_id, None, [*self.watch_list(user_id)["names"], *new])
        gone = (remove or "").strip().lower()
        ids = [x["list"] for x in self.watch_items(user_id)] if gone else []
        for lid in dict.fromkeys(ids):
            found = self._resolve_watch(user_id, lid)
            if found and any(n.lower() == gone for n in found[1]["names"]):
                self.set_user_watch(user_id, lid, [n for n in found[1]["names"] if n.lower() != gone])

    @callback
    def set_user_watch(self, user_id: str, list_id: str | None = None, names: list[str] | None = None,
                       settings: dict[str, Any] | None = None) -> dict[str, Any]:
        user = self.watch_user(user_id)
        found = self._resolve_watch(user_id, list_id)
        owner, target = found if found else (user_id, self.watch_list(user_id, list_id))
        if names is not None:
            target["names"] = self._watch_names(names)
            if owner != user_id:
                self._save_watch(owner)  # geteilte Liste: sie liegt bei dem, der sie angelegt hat
        if settings:
            if "notify" in settings:
                user["notify"] = bool(settings["notify"])
            if "targets" in settings:
                user["targets"] = clean_watch_targets(settings["targets"])
            if "show_all" in settings:
                user["show_all"] = bool(settings["show_all"])
        self._save_watch(user_id)
        return target

    @callback
    def add_watch_list(self, user_id: str, name: str) -> str:
        user, name = self.watch_user(user_id), " ".join(str(name).split())[:40]
        if not name:
            raise ValueError(error("name_missing"))
        if len(user["lists"]) >= MAX_WATCH_LISTS:
            raise ValueError(error("max_watch_lists", n=MAX_WATCH_LISTS))
        if any(x["name"].lower() == name.lower() for x in user["lists"]):
            raise ValueError(error("watch_exists"))
        list_id = secrets.token_hex(4)
        user["lists"].append({"id": list_id, "name": name, "names": []})
        self._save_watch(user_id)
        return list_id

    @callback
    def change_watch_list(self, user_id: str, list_id: str, *, name: str | None = None, default: bool = False, delete: bool = False,
                          admin: bool = False) -> None:
        """Umbenennen, zur Standard-Liste machen oder löschen. Die letzte Liste bleibt immer. Eine mit mir geteilte
        Liste umbenennen oder löschen darf nur, wer sie angelegt hat – oder ein Admin (dann für den Besitzer)."""
        found = self._resolve_watch(user_id, list_id) if ":" in str(list_id) else None
        if found and found[0] != user_id:
            if default and name is None and not delete:
                # eine geteilte Liste als eigene Standard-Liste: Neues kommt dann dorthin
                user = self.watch_user(user_id)
                user["default"] = list_id
                self._save_watch(user_id)
                return
            if not admin:
                raise ValueError(error("watch_only_creator"))
            user_id, list_id = found[0], found[1]["id"]
        user = self.watch_user(user_id)
        target = next((x for x in user["lists"] if x["id"] == list_id), None)
        if target is None:
            raise ValueError(error("watch_not_found"))
        if delete:
            if len(user["lists"]) == 1:
                raise ValueError(error("watch_last"))
            user["lists"].remove(target)
            if user.get("default") == list_id:
                user["default"] = user["lists"][0]["id"]
        else:
            if name is not None:
                name = " ".join(str(name).split())[:40]
                if not name:
                    raise ValueError(error("name_missing"))
                if any(x is not target and x["name"].lower() == name.lower() for x in user["lists"]):
                    raise ValueError(error("watch_exists"))
                target["name"] = name
            if default:
                user["default"] = list_id
        self._save_watch(user_id)

    @callback
    def share_watch_list(self, user_id: str, list_id: str, *, to_all: bool, users: list[str], admin: bool = False) -> None:
        """Teilen: mit allen im Haushalt oder mit ausgewählten Personen. Nur wer die Liste angelegt hat (oder ein Admin)."""
        found = self._resolve_watch(user_id, list_id)
        if found is None:
            raise ValueError(error("watch_not_found"))
        owner, lst = found
        if owner != user_id and not admin:
            raise ValueError(error("watch_only_creator_share"))
        users = [str(u) for u in dict.fromkeys(users or []) if u and u != owner][:50]
        if to_all or users:
            lst["share"] = {"all": bool(to_all), "users": users}
        else:
            lst.pop("share", None)
        self._save_watch(owner)

    @callback
    def set_watch_membership(self, user_id: str, list_id: str, *, state: str | None = None, mute: bool | None = None) -> None:
        """Eine mit mir geteilte Liste behalten oder ausblenden, und ob sie mich benachrichtigt."""
        found = self._resolve_watch(user_id, list_id)
        if found is None or found[0] == user_id:
            raise ValueError(error("watch_not_shared"))
        owner, lst = found
        member = {**self.watch_member(lst, user_id)}
        if state in ("kept", "hidden"):
            member["state"] = state
        if mute is not None:
            member["mute"] = bool(mute)
        lst.setdefault("members", {})[user_id] = member
        self._save_watch(owner)
        user = self.watch_user(user_id)
        if member["state"] == "hidden" and user.get("default") == list_id:
            user["default"] = user["lists"][0]["id"]  # ausgeblendet: wieder die eigene Liste als Standard
            self._save_watch(user_id)

    @callback
    def mark_user_watch_seen(self, user_id: str, keys: list[str]) -> None:
        user = self.watch_user(user_id)
        user["seen"] = [*(user.get("seen") or []), *keys][-500:]
        self._save_watch(user_id)

    def price_history(self, name: str) -> list[dict[str, Any]]:
        """Neueste zuerst."""
        return list(reversed(self.price_log.get(normalize(itemtext.parse(name, []).name or name), [])))

    @callback
    def set_item_price(self, entity_id: str, uid: str, price: float | None) -> None:
        """Preis je Einheit für genau diesen Eintrag (None = entfernen) – gemerkt bei der Quell-Liste, damit er in der
        kombinierten und in der ursprünglichen Liste steht."""
        entity_id, uid = self.mark_key(entity_id, uid)
        marks = self.item_prices.setdefault(entity_id, {})
        if price is None:
            if marks.pop(uid, None) is None:
                return
        else:
            marks[uid] = round(float(price), 3)
            for k in list(marks)[: max(0, len(marks) - 500)]:
                marks.pop(k)
        self._save()

    def item_price(self, entity_id: str, uid: str) -> float | None:
        entity_id, uid = self.mark_key(entity_id, uid)
        return (self.item_prices.get(entity_id) or {}).get(uid)

    # ---------- Stern, Fälligkeit, Erinnerung ----------
    @staticmethod
    def mark_key(entity_id: str, uid: str) -> tuple[str, str]:
        """In einer kombinierten Liste heißt ein Eintrag „quelle::uid“ – gemerkt wird bei der Quell-Liste, damit
        Stern und Fälligkeit überall gleich sind, wo der Eintrag erscheint."""
        if "::" in uid:
            source, _, inner = uid.partition("::")
            if source.startswith("todo."):
                return source, inner
        return entity_id, uid

    def item_mark(self, entity_id: str, uid: str) -> dict[str, Any]:
        key, inner = self.mark_key(entity_id, uid)
        return (self.item_marks.get(key) or {}).get(inner) or {}

    @callback
    def set_item_mark(self, entity_id: str, uid: str, changes: dict[str, Any]) -> dict[str, Any]:
        """changes: favorite (bool), due ("JJJJ-MM-TT" oder "JJJJ-MM-TTThh:mm", None = entfernen), remind (bool),
        by (Benutzer, der erinnert werden will), name (Text des Eintrags für die Meldung)."""
        key, inner = self.mark_key(entity_id, uid)
        marks = self.item_marks.setdefault(key, {})
        mark = dict(marks.get(inner) or {})
        if "favorite" in changes:
            if changes["favorite"]:
                mark["fav"] = True
            else:
                mark.pop("fav", None)
        if "due" in changes:
            due = changes["due"]
            if due is None or due == "":
                for k in ("due", "remind", "sent", "by", "cal", "repeat"):
                    mark.pop(k, None)
            else:
                if not DUE_RE.match(str(due)):
                    raise ValueError(error("date_invalid"))
                if mark.get("due") != due:
                    mark.pop("sent", None)  # neues Datum: wieder erinnern
                mark["due"] = str(due)
        if "remind" in changes and mark.get("due"):
            if changes["remind"]:
                mark["remind"] = True
                if changes.get("by"):
                    mark["by"] = changes["by"]
            else:
                mark.pop("remind", None)
        if "repeat" in changes:  # wiederkehrend: "daily" | "weekly" | "monthly", sonst aus – nur mit Fälligkeit
            if changes["repeat"] in REPEATS and mark.get("due"):
                mark["repeat"] = changes["repeat"]
            else:
                mark.pop("repeat", None)
        if "closed" in changes:  # abgehakt (für den Sensor „Fällig“ und das Wieder-Öffnen wiederkehrender Einträge)
            if changes["closed"]:
                mark["closed"] = True
            else:
                mark.pop("closed", None)
        if "cal" in changes:  # gemerkter Kalender-Termin ({"entity", "due", "summary"}) – nur mit Fälligkeit
            if changes["cal"] and mark.get("due"):
                mark["cal"] = dict(changes["cal"])
            else:
                mark.pop("cal", None)
        if changes.get("name"):
            mark["name"] = str(changes["name"])[:120]
        if mark.get("fav") or mark.get("due"):
            marks[inner] = mark
            for k in list(marks)[: max(0, len(marks) - 500)]:
                marks.pop(k)
        else:
            marks.pop(inner, None)
            mark = {}
        if not marks:
            self.item_marks.pop(key, None)
        self._save()
        return mark

    @callback
    def set_mark_gone(self, entity_id: str, uid: str, gone: bool) -> None:
        """Eintrag steht nicht (mehr) auf der Liste: zählt nicht als fällig, bleibt aber gemerkt (marks_sync.py)."""
        mark = (self.item_marks.get(entity_id) or {}).get(uid)
        if mark is None:
            return
        if gone:
            mark["gone"] = int(time.time())
        else:
            mark.pop("gone", None)
        self._save()

    @callback
    def clear_item_mark(self, entity_id: str, uid: str) -> None:
        key, inner = self.mark_key(entity_id, uid)
        if (self.item_marks.get(key) or {}).pop(inner, None) is not None:
            if not self.item_marks[key]:
                self.item_marks.pop(key)
            self._save()

    def due_reminders(self, now_local: Any) -> list[tuple[str, str, dict[str, Any]]]:
        """Fällige, noch nicht gemeldete Erinnerungen: (Liste, uid, Angaben). Ein Datum ohne Uhrzeit gilt ab 9 Uhr."""
        stamp = now_local.strftime("%Y-%m-%dT%H:%M")
        found = []
        for entity_id, marks in self.item_marks.items():
            for uid, mark in marks.items():
                due = str(mark.get("due") or "")
                if not due or not mark.get("remind") or mark.get("sent") or mark.get("closed") or mark.get("gone"):
                    continue
                if (due if "T" in due else due + "T09:00") <= stamp:
                    found.append((entity_id, uid, mark))
        return found

    def to_reopen(self, now_local: Any) -> list[tuple[str, str, dict[str, Any]]]:
        """Wiederkehrende, abgehakte Einträge, deren nächster Tag gekommen ist: (Liste, uid, Angaben)."""
        today = now_local.strftime("%Y-%m-%d")
        return [(entity_id, uid, mark) for entity_id, marks in self.item_marks.items() for uid, mark in marks.items()
                if mark.get("repeat") and mark.get("closed") and not mark.get("gone") and str(mark.get("due") or "9999")[:10] <= today]

    def due_now(self, now_local: Any) -> list[dict[str, Any]]:
        """Offene Einträge, die heute fällig oder überfällig sind – für den Sensor „Fällig“."""
        today = now_local.strftime("%Y-%m-%d")
        found = [{"entity_id": entity_id, "uid": uid, "name": mark.get("name") or "", "due": mark["due"], "overdue": str(mark["due"])[:10] < today}
                 for entity_id, marks in self.item_marks.items() for uid, mark in marks.items()
                 if mark.get("due") and not mark.get("closed") and not mark.get("gone") and str(mark["due"])[:10] <= today]
        return sorted(found, key=lambda x: str(x["due"]))

    def mark_by_token(self, token: str) -> tuple[str, str, dict[str, Any]] | None:
        """Eintrag zu einer Schnell-Aktion aus einer Benachrichtigung."""
        for entity_id, marks in self.item_marks.items():
            for uid, mark in marks.items():
                if token and mark.get("tok") == token:
                    return entity_id, uid, mark
        return None

    @callback
    def mark_token(self, entity_id: str, uid: str) -> str:
        """Kurzes Kennzeichen des Eintrags für die Knöpfe in der Benachrichtigung."""
        mark = (self.item_marks.get(entity_id) or {}).get(uid)
        if mark is None:
            return ""
        if not mark.get("tok"):
            mark["tok"] = secrets.token_hex(6)
            self._save()
        return mark["tok"]

    @callback
    def mark_reminded(self, entity_id: str, uid: str) -> None:
        mark = (self.item_marks.get(entity_id) or {}).get(uid)
        if mark is not None:
            mark["sent"] = True
            self._save()

    @callback
    def book(self, name: str, quantity: float | None, store: str | None, user: str | None, entity_id: str,
             price: float | None = None) -> dict[str, Any] | None:
        """Beim Abhaken: Ausgabe buchen (Preis × Menge), Preis als „zuletzt bezahlt“ merken."""
        info = self.price_for(name) if price is None else {"price": price}
        if not info or info.get("price") is None:
            return None
        amount = round(float(info["price"]) * (quantity if quantity and quantity > 0 else 1), 2)
        entry = {"id": secrets.token_hex(5), "t": int(time.time()), "name": name, "amount": amount,
                 "store": (store or "").lower() or None, "user": user, "list": entity_id}
        self.expenses.append(entry)
        self.expenses = self.expenses[-MAX_EXPENSES:]
        if price is not None:
            self.prices[normalize(name)] = {"price": round(float(price), 2), "store": store, "at": entry["t"], "source": "paid"}
            self._log_price(normalize(name), self.prices[normalize(name)])
        self._save()
        return entry

    @callback
    def unbook(self, name: str, entity_id: str, within: int = 6 * 3600) -> None:
        """Wieder geöffnet → letzte passende Buchung (der letzten Stunden) zurücknehmen."""
        now = time.time()
        for i in range(len(self.expenses) - 1, -1, -1):
            e = self.expenses[i]
            if e["name"] == name and e["list"] == entity_id and now - e["t"] < within:
                self.expenses.pop(i)
                self._save()
                return

    # ---- Wochenplan ------------------------------------------------------------
    @callback
    def set_meals(self, day: str, template_ids: list[str]) -> list[str]:
        import datetime as dt

        dt.date.fromisoformat(day)  # ValueError bei falschem Datum
        ids = [t for t in dict.fromkeys(template_ids) if t in self.templates][:6]
        if ids:
            self.mealplan[day] = ids
        else:
            self.mealplan.pop(day, None)
        # alte Tage (älter als 60 Tage) aufräumen
        cutoff = (dt.date.today() - dt.timedelta(days=60)).isoformat()
        for k in [k for k in self.mealplan if k < cutoff]:
            self.mealplan.pop(k)
        self._save()
        return ids

    def meal_names(self, day: str) -> list[str]:
        return [f"{self.templates[t].get('emoji') or ''} {self.templates[t]['name']}".strip()
                for t in self.mealplan.get(day, []) if t in self.templates]

    def plan(self, start: str, days: int) -> list[dict[str, Any]]:
        import datetime as dt

        d0 = dt.date.fromisoformat(start)
        out = []
        for i in range(max(1, min(days, 31))):
            day = (d0 + dt.timedelta(days=i)).isoformat()
            out.append({"date": day, "templates": [{"id": t, "name": self.templates[t]["name"], "emoji": self.templates[t].get("emoji", "")}
                                                   for t in self.mealplan.get(day, []) if t in self.templates]})
        return out

    @callback
    def reset(self, settings: bool = True, data: bool = True) -> None:
        """settings: Gang-Reihenfolgen, Darstellung je Liste. data: Preise (auch Verlauf und Preise einzelner Einträge), Ausgaben, Vorlagen, Wochenplan, Einkäufe.
        Gemerkte Strichcodes bleiben (reiner Zwischenspeicher)."""
        if settings:
            self.store_order.clear()
            self.list_settings.clear()
        if data:
            self.prices.clear()
            self.price_log.clear()
            self.item_prices.clear()
            self.expenses.clear()
            self.templates.clear()
            self.mealplan.clear()
            self.checked_at.clear()
            self.trips.clear()
        self._save()

    @callback
    def set_list_settings(self, entity_id: str, sort: str | None = None, show_prices: bool | None = None,
                          categories: bool | None = None, suggest_scope: str | None = None,
                          plain: bool | None = None, default_store: str | None = None) -> dict[str, Any]:
        """plain=True: „einfache Liste“ – SmartLists merkt sich aus ihr nichts (kein Verlauf, keine Preise, keine
        Kategorien) und schlägt nichts vor; was dort steht, erscheint nirgends sonst (z. B. Baumarkt).
        categories=False: keine automatischen Kategorien in dieser Liste (auch nicht beim Eintippen).
        suggest_scope: "list" (Standard) = Vorschläge/häufig gekauft nur aus dieser Liste, "all" = aus allen Listen."""
        cur = dict(self.list_settings.get(entity_id) or {})
        if sort is not None:
            if sort in ("category", "alpha", "added", "list"):
                cur["sort"] = sort
            else:
                cur.pop("sort", None)
        if show_prices is not None:
            cur["show_prices"] = bool(show_prices)
        if categories is not None:
            if categories:
                cur.pop("categories", None)
            else:
                cur["categories"] = False
        if plain is not None:
            if plain:
                cur["plain"] = True
            else:
                cur.pop("plain", None)
        if suggest_scope is not None:
            if suggest_scope == "all":
                cur["suggest_scope"] = "all"
            else:
                cur.pop("suggest_scope", None)
        if default_store is not None:  # "" = keiner; Artikel ohne Markt gelten beim Lesen als Artikel dieses Markts
            if name := itemtext.store_name(default_store):
                cur["default_store"] = name
            else:
                cur.pop("default_store", None)
        if cur:
            self.list_settings[entity_id] = cur
        else:
            self.list_settings.pop(entity_id, None)
        self._save()
        return cur

    def is_plain(self, entity_id: str | None) -> bool:
        return bool(entity_id) and bool((self.list_settings.get(entity_id) or {}).get("plain"))

    @callback
    def mark_checked(self, entity_id: str, uid: str, checked: bool) -> None:
        entity_id, uid = self.mark_key(entity_id, uid)
        marks = self.checked_at.setdefault(entity_id, {})
        if checked:
            marks[uid] = int(time.time())
            if len(marks) > 500:
                for k, _ in sorted(marks.items(), key=lambda kv: kv[1])[: len(marks) - 500]:
                    marks.pop(k)
        else:
            marks.pop(uid, None)
        self._save()

    def cart_state(self, entity_id: str, uid: str) -> tuple[int | None, bool]:
        """(abgehakt um, gehört zu einem schon beendeten Einkauf). Das Zweite gibt es nur in kombinierten Listen: der
        Einkauf wurde in der Quell-Liste beendet."""
        key, inner = self.mark_key(entity_id, uid)
        at = (self.checked_at.get(key) or {}).get(inner)
        ended = self.trips.get(key) if key != entity_id else None
        return at, bool(ended) and (at is None or at < ended)

    @callback
    def finish_trip(self, entity_id: str, also: list[str] | tuple[str, ...] = ()) -> int:
        """„Einkauf beendet“: Summe „im Wagen“ beginnt wieder bei 0 (Abgehaktes bleibt abgehakt).
        also: weitere Listen mit demselben Einkauf – bei einer kombinierten Liste ihre Quell-Listen."""
        start = int(time.time())
        for key in (entity_id, *also):
            self.trips[key] = start
            self.checked_at.pop(key, None)
        self._save()
        return start

    @staticmethod
    def expense_id(e: dict[str, Any]) -> str:
        return e.get("id") or f"{e['t']}:{e['name']}"  # Buchungen vor 2.9.0 haben keine ID

    def expense_entries(self, user_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """Letzte Buchungen (neueste zuerst); user_id = nur eigene."""
        rows = [e for e in self.expenses if user_id is None or e.get("user") == user_id]
        return [{**e, "id": self.expense_id(e)} for e in reversed(rows[-limit:])]

    @callback
    def delete_expense(self, expense_id: str, user_id: str | None = None) -> bool:
        """Falsche Buchung löschen (Admins: alle, sonst nur eigene)."""
        for i, e in enumerate(self.expenses):
            if self.expense_id(e) == expense_id and (user_id is None or e.get("user") == user_id):
                self.expenses.pop(i)
                self._save()
                return True
        return False

    @callback
    def delete_expenses(self, expense_ids: list[str] | None, user_id: str | None = None) -> int:
        """Mehrere Buchungen löschen; expense_ids None = alle (Admins: alle, sonst nur eigene). Liefert die Anzahl."""
        wanted = None if expense_ids is None else set(expense_ids)
        keep, removed = [], 0
        for e in self.expenses:
            mine = user_id is None or e.get("user") == user_id
            if mine and (wanted is None or self.expense_id(e) in wanted):
                removed += 1
            else:
                keep.append(e)
        if removed:
            self.expenses = keep
            self._save()
        return removed

    def expense_report(self, period: str = "month", count: int = 6) -> dict[str, Any]:
        """Summen je Zeitraum (month|week|year) und Markt, neueste zuletzt."""
        import datetime as dt

        def bucket(ts: int) -> str:
            d = dt.datetime.fromtimestamp(ts)
            if period == "year":
                return f"{d.year}"
            if period == "week":
                y, w, _ = d.isocalendar()
                return f"{y}-W{w:02d}"
            return f"{d.year}-{d.month:02d}"

        buckets: dict[str, dict[str, float]] = {}
        for e in self.expenses:
            b = buckets.setdefault(bucket(e["t"]), {})
            key = e.get("store") or ""
            b[key] = round(b.get(key, 0) + float(e["amount"]), 2)
        keys = sorted(buckets)[-count:]
        rows = [{"period": k, "total": round(sum(buckets[k].values()), 2), "stores": buckets[k]} for k in keys]
        totals = [r["total"] for r in rows]
        return {"period": period, "rows": rows, "average": round(sum(totals) / len(totals), 2) if totals else 0}

    def month_total(self) -> float:
        import datetime as dt

        now = dt.datetime.now()
        start = dt.datetime(now.year, now.month, 1).timestamp()
        return round(sum(float(e["amount"]) for e in self.expenses if e["t"] >= start), 2)

    # ---- Vorlagen ----------------------------------------------------------------
    @callback
    def save_template(self, template_id: str | None, name: str, items: list[str], emoji: str = "", servings: int | None = None) -> str:
        name = name.strip()[:60]
        if not name:
            raise ValueError(error("name_missing"))
        items = [str(i).strip()[:200] for i in items if str(i).strip()][:100]
        if not items:
            raise ValueError(error("template_empty"))
        tid = template_id or secrets.token_hex(4)
        if tid not in self.templates and len(self.templates) >= MAX_TEMPLATES:
            raise ValueError(error("max_templates", n=MAX_TEMPLATES))
        self.templates[tid] = {"name": name, "emoji": (emoji or "")[:4], "servings": int(servings) if servings else None, "items": items}
        self._save()
        return tid

    @callback
    def delete_template(self, template_id: str) -> None:
        self.templates.pop(template_id, None)
        self._save()

    def find_template(self, spoken: str) -> str | None:
        want = normalize(spoken).strip(" .!?")
        for tid, t in self.templates.items():
            if normalize(t["name"]) == want:
                return tid
        return None

    # ---- Strichcodes ----------------------------------------------------------------
    @callback
    def remember_barcode(self, code: str, info: dict[str, Any]) -> None:
        self.barcodes[code] = {**info, "at": int(time.time())}
        if len(self.barcodes) > MAX_BARCODES:
            for k, _ in sorted(self.barcodes.items(), key=lambda kv: kv[1].get("at", 0))[: len(self.barcodes) - MAX_BARCODES]:
                self.barcodes.pop(k, None)
        self._save()

    # ---- Export ------------------------------------------------------------------------
    # Nicht dabei: Merklisten (persönlich) und die Kennungen der Listen (gelten nur in dieser Installation)
    NOT_EXPORTED = ("watch", "watch_settings", "watch_seen", "watch_users", "list_ids")

    def export(self) -> dict[str, Any]:
        return {k: v for k, v in self._data().items() if k not in self.NOT_EXPORTED}

    def _known_list(self, entity_id: str) -> bool:
        states = getattr(self.hass, "states", None)
        return states is None or states.get(entity_id) is not None

    @callback
    def import_data(self, data: dict[str, Any], replace: bool = False) -> dict[str, int]:
        """Gegenstück zu export(): alles, was dort steht. Vorhandenes bleibt, Importiertes ergänzt bzw. überschreibt
        Gleiches (replace: ersetzt es ganz). Was zu einer Liste gehört, nur für Listen, die es hier gibt."""
        if not isinstance(data, dict):
            return {}
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
        section = lambda key: data[key] if isinstance(data.get(key), dict) else {}  # noqa: E731
        texts = lambda v: [x for x in v if isinstance(x, str)] if isinstance(v, list) else []  # noqa: E731
        marks = {"due", "remind", "by", "name", "sent", "fav", "cal", "repeat", "closed", "gone", "tok"}
        incoming: dict[str, dict[str, Any]] = {
            "store_order": {k: [c for c in texts(v) if c in CATEGORY_IDS] for k, v in section("store_order").items()},
            "prices": {k: v for k, v in section("prices").items() if isinstance(v, dict) and number(v.get("price"))},
            "price_log": {k: [e for e in v if isinstance(e, dict) and number(e.get("price"))][-MAX_PRICE_LOG:]
                          for k, v in section("price_log").items() if isinstance(v, list)},
            "templates": {k: {**v, "items": texts(v.get("items"))} for k, v in section("templates").items()
                          if isinstance(v, dict) and isinstance(v.get("name"), str) and texts(v.get("items"))},
            "barcodes": {k: v for k, v in section("barcodes").items() if isinstance(v, dict)},
            "mealplan": {k: texts(v) for k, v in section("mealplan").items() if DUE_RE.match(str(k)) and texts(v)},
            "list_settings": {k: v for k, v in section("list_settings").items() if isinstance(v, dict)},
            "trips": {k: v for k, v in section("trips").items() if number(v)},
            "checked_at": {k: {u: t for u, t in v.items() if number(t)} for k, v in self._by_source(section("checked_at")).items()},
            "item_prices": {k: {u: p for u, p in v.items() if number(p)} for k, v in self._by_source(section("item_prices")).items()},
            "item_marks": {k: {u: {f: x for f, x in m.items() if f in marks} for u, m in v.items()
                               if isinstance(m, dict) and (not m.get("due") or DUE_RE.match(str(m["due"])))}
                           for k, v in section("item_marks").items() if isinstance(v, dict)},
        }
        per_list = ("list_settings", "trips", "checked_at", "item_prices", "item_marks")
        nested = ("checked_at", "item_prices", "item_marks")
        for key in per_list:
            incoming[key] = {k: v for k, v in incoming[key].items() if self._known_list(k)}
        counts: dict[str, int] = {}
        for key, new in incoming.items():
            target: dict[str, Any] = getattr(self, key)
            if replace and key in data:
                target.clear()
            for k, v in new.items():
                target[k] = {**target.get(k, {}), **v} if key in nested else v
            if new:
                counts[key] = len(new)
        expenses = [e for e in data.get("expenses") or [] if isinstance(e, dict) and number(e.get("t")) and number(e.get("amount"))
                    and isinstance(e.get("name"), str) and isinstance(e.get("list"), str)] if isinstance(data.get("expenses"), list) else []
        have = {} if replace and "expenses" in data else {self.expense_id(e): e for e in self.expenses}
        have.update({self.expense_id(e): e for e in expenses})  # dieselbe Buchung nicht doppelt
        self.expenses = sorted(have.values(), key=lambda e: e["t"])[-MAX_EXPENSES:]
        if expenses:
            counts["expenses"] = len(expenses)
        self._save()
        return counts


def ingredient_text(ing: dict[str, Any]) -> str:
    """Zutat aus Mealie als Artikeltext ("Mehl 250 g"); leere/Überschrift-Zeilen → ""."""
    if not isinstance(ing, dict):
        return str(ing or "").strip()
    for key in ("display", "original_text", "note"):
        if ing.get(key) and str(ing[key]).strip():
            return " ".join(str(ing[key]).split())[:120]
    food = ing.get("food") or {}
    name = food.get("name") if isinstance(food, dict) else food
    unit = ing.get("unit") or {}
    unit = unit.get("abbreviation") or unit.get("name") if isinstance(unit, dict) else unit
    qty = ing.get("quantity")
    parts = [str(name or "").strip(), f"{qty:g}" if isinstance(qty, (int, float)) and qty else "", str(unit or "").strip()]
    return " ".join(p for p in parts if p)[:120]


def scale_quantity(text: str, factor: float) -> str:
    """Menge im Vorlagen-Text umrechnen ("Mehl 250 g" × 2 → "Mehl 500 g")."""
    if factor == 1:
        return text
    item = itemtext.parse(text, [], allow_prefix_quantity=True)
    if item.quantity is None:
        return text
    q = item.quantity * factor
    item.quantity = round(q) if item.unit in (None, "", "Stk", "stk") and q >= 1 else round(q, 2)
    return itemtext.encode(item, [])


def stats(learning: Any, extras: Extras, days: int = 90) -> dict[str, Any]:
    """Statistik aus dem Verlauf: häufig gekauft (mit Rhythmus), lange nicht gekauft, Anteile."""
    now = time.time()
    since = now - days * 86400 if days else 0
    top = []
    overdue = []
    cats: dict[str, int] = {}
    # „gekauft“ = abgehakt (seit 3.9.11). Ältere Käufe werden einmal aus dem Artikel-Verlauf nachgetragen.
    log = getattr(getattr(learning, "hass", None), "data", {}).get(DOMAIN, {}).get("itemlog") if hasattr(learning, "hass") else None
    if log is not None and hasattr(learning, "backfill_bought"):
        learning.backfill_bought(log.log)
    for entry in learning.history.values():
        times = [int(t) for t in entry.get("bought", []) if t >= since]
        if not times:
            continue
        r = learning.rhythm(entry["name"])
        row = {"name": entry["name"], "count": len(times), "every_days": r["every_days"] if r else None, "last": max(times)}
        top.append(row)
        cid, _ = learning.resolve(entry["name"])
        cats[cid] = cats.get(cid, 0) + len(times)
        if r and now - r["last"] > 1.5 * r["every_days"] * 86400:
            overdue.append({**row, "since_days": round((now - r["last"]) / 86400)})
    top.sort(key=lambda r: -r["count"])
    overdue.sort(key=lambda r: -(r["since_days"] / (r["every_days"] or 1)))
    total = sum(cats.values()) or 1
    stores: dict[str, int] = {}
    for e in extras.expenses:
        if e["t"] >= since and e.get("store"):
            stores[e["store"]] = stores.get(e["store"], 0) + 1
    if not stores:  # ohne Preise: aus den benutzten Markt-Tags
        for t in learning.tag_history.values():
            if t.get("kind") == "store":
                stores[str(t["value"]).lower()] = int(t.get("count", 0))
    stotal = sum(stores.values()) or 1
    return {
        "days": days,
        "top": top[:15],
        "overdue": overdue[:10],
        "categories": [{"id": c, "label": learning.categories.label(c), "share": round(100 * n / total)}
                       for c, n in sorted(cats.items(), key=lambda kv: -kv[1])],
        "stores": [{"store": s, "label": itemtext.store_display(s)[0], "share": round(100 * n / stotal)}
                   for s, n in sorted(stores.items(), key=lambda kv: -kv[1])[:8]],
    }


async def async_get_extras(hass: HomeAssistant) -> Extras:
    data = hass.data.setdefault(DOMAIN, {})
    if "extras" not in data:
        extras = Extras(hass)
        await extras.async_load()
        data["extras"] = extras
    return data["extras"]
