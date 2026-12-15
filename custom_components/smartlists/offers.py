"""Angebote aus den Angebots-Sensoren lesen und mit der Merkliste abgleichen.

Gleiche Regeln wie die SmartDiscounts-Karte (eigenes Repository ha_smartdiscounts-card) (Felder, Preise, Treffer „ganzes Wort“) – hier in Python,
damit Home Assistant auch ohne geöffnetes Dashboard melden kann, wenn etwas von der Merkliste im Angebot ist.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import date, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

LIST_ATTRS = ("discounts", "offers", "deals", "items", "results", "products")
FIELDS: dict[str, tuple[str, ...]] = {
    "name": ("product", "title", "name", "product_name", "description"),
    "price": ("price", "new_price", "discount_price", "offer_price", "sale_price", "price_euro", "current_price"),
    "until": ("valid_until", "end_date", "valid_to", "until"),
    "store": ("store", "market", "retailer", "advertiser"),
    # optional – for the offers view of the app (category sections, old price, price per unit)
    "old": ("old_price", "regular_price", "original_price", "price_before", "was_price", "uvp"),
    "unit": ("price_per_unit", "base_price", "unit_price", "grundpreis"),
    "category": ("category", "categories", "group"),
    "from": ("valid_from", "start_date", "valid_start", "from", "validFrom", "starts"),
    # Bonus-Aktion (z. B. REWE Bonus): Guthaben in der App des Markts statt eines niedrigeren Preises
    "bonus": ("loyalty_bonus_value", "bonus_value"),
    "bonus_type": ("loyalty_bonus_type", "bonus_type"),
    # Produktbild (nur http/https) – die App lädt es nur, wenn man das dort einschaltet
    "image": ("picture_link", "image_url", "image", "picture", "img", "thumbnail"),
}
# Grundpreis wie in SmartDiscounts: „… (1 l = 1,33 €) …“ irgendwo im Text der Quelle
_UNIT_RE = re.compile(r"1\s*(kg|l|ltr|liter|stk|st|stück|m)\s*=\s*(?:ab\s*)?(?:€\s*)?(\d+(?:[.,]\d+)?)", re.I)


def unit_label(text: Any) -> str | None:
    """Grundpreis aus dem Text der Quelle als „1,33 €/l“ (None = keiner zu erkennen). Gesucht wird im GANZEN Text –
    REWE schreibt ihn ans Ende einer langen Beschreibung („versch. Sorten, …, je 1,25-l-Fl. (1 l = 1,33 €)“)."""
    m = _UNIT_RE.search(str(text or "").replace("\u00a0", " "))
    if not m:
        return None
    unit = m.group(1).lower()
    unit = "l" if unit.startswith("l") else "Stk" if unit.startswith("st") else unit
    value = float(m.group(2).replace(",", "."))
    return f"{value:.2f}".replace(".", ",") + f" €/{unit}"
# Reihenfolge zählt: der erste passende Name gewinnt (nahkauf vor rewe – der REWE-Sensor heißt „rewe_nahkauf_…“) – wie in der Karte
STORES = (("nahkauf", "Nahkauf"), ("rewe", "REWE"), ("edeka", "EDEKA"), ("lidl", "Lidl"), ("aldi_sued", "ALDI Süd"), ("aldi_sud", "ALDI Süd"),
          ("aldi_nord", "ALDI Nord"), ("aldi", "ALDI"), ("norma", "Norma"), ("penny", "Penny"),
          ("kaufland", "Kaufland"), ("netto", "Netto"), ("rossmann", "Rossmann"), ("globus", "Globus"))
WATCH_INTERVAL = timedelta(minutes=30)
MAX_WATCH = 60
_ENDINGS = ("en", "er", "n", "e", "s")


def norm(text: Any) -> str:
    out = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in out if not unicodedata.combining(c)).replace("ß", "ss")


def num(value: Any) -> float | None:
    """„11,49 €“, „1.11 €“, „€ 10.98“ oder Zahl → Betrag."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    m = re.search(r"(\d+)(?:[.,](\d{1,2}))?", str(value or ""))
    return float(f"{m.group(1)}.{m.group(2) or 0}") if m else None


def _stem(word: str) -> str:
    if len(word) >= 5:
        for end in _ENDINGS:
            if word.endswith(end):
                return word[: -len(end)]
    return word


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", norm(text)) if len(w) > 1]


# Merk-Begriffe können mehr als Wörter (wie in der SmartDiscounts-Karte):
#   "5,0 Original"   genau dieser Wortlaut am Stück – sonst träfe „Original“ jedes Angebot mit diesem Wort
#   /-Fleischkäse    Angebote mit diesem Wort ausblenden; /-"Fleischkäse Pizza" für mehrere Wörter
_QUOTES = '"„“”'
_TERM_RE = re.compile(rf'/-\s*(?:[{_QUOTES}]([^{_QUOTES}]*)[{_QUOTES}]|(\S+))|[{_QUOTES}]([^{_QUOTES}]+)[{_QUOTES}]')
_HIDE_RE = re.compile(rf'/-\s*(?:[{_QUOTES}][^{_QUOTES}]*[{_QUOTES}]|\S+)')


def _squash(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", norm(text)).strip()


def parse_term(name: str) -> tuple[list[str], list[str], str]:
    """(ausgeblendet, genauer Wortlaut, übrige Wörter) eines Merk-Begriffs."""
    hide: list[str] = []
    exact: list[str] = []

    def take(m: re.Match[str]) -> str:
        if m.group(3) is not None:
            if _squash(m.group(3)):
                exact.append(_squash(m.group(3)))
        elif _squash(m.group(1) if m.group(1) is not None else m.group(2)):
            hide.append(_squash(m.group(1) if m.group(1) is not None else m.group(2)))
        return " "

    rest = " ".join(_TERM_RE.sub(take, str(name or "")).split())
    return hide, exact, rest


def term_label(name: str) -> str:
    """Der Begriff ohne seine Ausblendungen – so bleibt der Schlüssel „schon gemeldet“ gleich, wenn eine dazukommt."""
    return " ".join(_HIDE_RE.sub(" ", str(name or "")).split())


def matches(name: str, title: str) -> bool:
    """Passt ein Angebot zu einem gemerkten Produkt? Jedes Wort muss als ganzes Wort (oder Ende eines
    zusammengesetzten Wortes: Kaffee → Filterkaffee) vorkommen – Butter passt nicht auf Butterkeks."""
    name = str(name or "")
    if "/-" in name or any(q in name for q in _QUOTES):
        hide, exact, rest = parse_term(name)
        have = f" {_squash(title)} "
        if any(x in have for x in hide) or not all(f" {x} " in have for x in exact):
            return False
        return _plain_match(rest, title) if rest else bool(exact)
    return _plain_match(name, title)


def _plain_match(name: str, title: str) -> bool:
    want, have = [_stem(w) for w in _words(name)], [_stem(w) for w in _words(title)]
    if not want or not have:
        return False
    return all(any(h == w or (len(w) >= 4 and h.endswith(w)) for h in have) for w in want)


def _pick(row: dict[str, Any], field: str) -> Any:
    return next((row[k] for k in FIELDS[field] if row.get(k) not in (None, "")), None)


def _store_label(entity_id: str, attrs: dict[str, Any]) -> str:
    key = norm(f"{entity_id} {attrs.get('friendly_name') or ''}")
    return next((label for k, label in STORES if k in key), str(attrs.get("friendly_name") or entity_id.split(".", 1)[-1]))


def _get(obj: Any, path: str) -> Any:
    """„product.name“ / „images.0.url“ – wie die Feld-Zuordnung (map:) der Karte."""
    for key in str(path).split("."):
        if isinstance(obj, dict):
            obj = obj.get(key)
        elif isinstance(obj, list) and key.isdigit() and int(key) < len(obj):
            obj = obj[int(key)]
        else:
            return None
    return obj


def clean_sources(raw: Any) -> list[dict[str, Any]]:
    """Eigene Quellen aus einer Karte (sources: mit entity/attribute/store/map) – nur was die Prüfung braucht."""
    out: list[dict[str, Any]] = []
    for src in raw if isinstance(raw, list) else []:
        if not isinstance(src, dict) or not re.fullmatch(r"sensor\.[a-z0-9_]+", str(src.get("entity") or "")):
            continue
        clean: dict[str, Any] = {"entity": src["entity"]}
        for key in ("attribute", "store"):
            if isinstance(src.get(key), str) and src[key].strip():
                clean[key] = src[key].strip()[:80]
        fields = {f: str(v)[:80] for f, v in (src.get("map") or {}).items() if f in FIELDS and isinstance(v, str) and v.strip()} if isinstance(src.get("map"), dict) else {}
        if fields:
            clean["map"] = fields
        if len(clean) > 1 and not any(x["entity"] == clean["entity"] for x in out):
            out.append(clean)
    return out[:20]


# ALDI Nord heißt sein Vorschau-Sensor …_offers_next („Offers Next“)
_PREVIEW_RE = re.compile(r"preview|vorschau|(?<![a-z])next(?![a-z])|next_?week|naechste_?woche|nachste_?woche|upcoming|kommende")


def iso_day(value: Any) -> str | None:
    """Datum aus einem Sensor: „2026-12-19“, „19.12.2026“, „19.12.“ oder „19.12“ (ohne Jahr: dieses, außer der Tag
    liegt mehr als ein halbes Jahr zurück – dann nächstes Jahr). Sonst None. Wie isoDay in der Angebots-Karte."""
    text = str(value if value is not None else "").strip()
    if m := re.match(r"(\d{4})-(\d\d)-(\d\d)", text):
        return f"{m[1]}-{m[2]}-{m[3]}"
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.?(\d{4})?", text)
    if not m:
        return None
    day, month, today = int(m[1]), int(m[2]), date.today()
    year = int(m[3]) if m[3] else today.year
    try:
        found = date(year, month, day)
    except ValueError:
        return None
    if not m[3] and (today - found).days > 183:
        try:
            found = date(year + 1, month, day)
        except ValueError:  # 29.02. ohne Jahr, nächstes Jahr ist kein Schaltjahr
            return None
    return found.isoformat()


def _preview_starts(out: list[dict[str, Any]], today: str) -> None:
    """Vorschau ohne Startdatum: ab dem ersten Montag nach dem Ende der laufenden Angebote desselben Markts (das häufigste
    „bis“) – enden sie am Samstag, also ab Montag, nicht ab Sonntag; ohne laufende Angebote ab dem nächsten Montag (heute
    zählt mit)."""
    from collections import Counter
    from datetime import timedelta

    ends: dict[str, Counter] = {}
    for o in out:
        if not o.get("_preview") and not o.get("from") and o.get("until") and re.fullmatch(r"\d{4}-\d\d-\d\d", str(o["until"])):
            ends.setdefault(o["store"], Counter())[o["until"]] += 1
    def on_monday(d: date) -> date:
        return d + timedelta(days=(7 - d.weekday()) % 7)

    monday = on_monday(date.today())
    for o in out:
        if not o.pop("_preview", False):
            continue
        counts = ends.get(o["store"])
        start = on_monday(date.fromisoformat(sorted(counts, key=lambda d: (-counts[d], d))[0]) + timedelta(days=1)) if counts else monday
        if start.isoformat() > today:
            o["from"] = start.isoformat()


def collect(hass: HomeAssistant, custom: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Alle gültigen Angebote: Sensoren mit einer Angebotsliste in einem Attribut (automatisch erkannt) und
    eigene Quellen mit Feld-Zuordnung, wie sie in einer Angebots-Karte eingetragen sind."""
    today, out = date.today().isoformat(), []
    seen: set[tuple[Any, ...]] = set()
    own = {s["entity"]: s for s in (custom or [])}
    states = {s.entity_id: s for s in hass.states.async_all("sensor")}
    for entity_id, state in states.items():
        src = own.get(entity_id, {})
        # Grocery Deals sammelt nur Kopien aus den Markt-Sensoren (je Suchbegriff ein Sensor) – das wären doppelte Angebote
        if not src and entity_id.startswith("sensor.grocery_deals_"):
            continue
        rows = _get(state.attributes, src["attribute"]) if src.get("attribute") else next(
            (state.attributes[a] for a in LIST_ATTRS if isinstance(state.attributes.get(a), list)), None)
        if not isinstance(rows, list) or not rows:
            continue
        label, fmap = src.get("store") or _store_label(entity_id, state.attributes), src.get("map") or {}
        # Vorschau-Sensor (Prospekt der nächsten Woche): seine Angebote gelten erst später – wie in der Angebots-Karte
        preview = bool(src.get("preview")) if "preview" in src else bool(_PREVIEW_RE.search(norm(f"{entity_id} {state.attributes.get('friendly_name') or ''}")))
        # gültig bis: manche Integrationen (ALDI, NORMA) geben es nur einmal für den ganzen Sensor an, oft ohne Jahr
        sensor_until = iso_day(state.attributes.get("valid_until") or state.attributes.get("end_date"))

        def pick(row: dict[str, Any], field: str) -> Any:
            return _get(row, fmap[field]) if field in fmap else _pick(row, field)

        for row in rows:
            if not isinstance(row, dict):
                continue
            name, price = pick(row, "name"), num(pick(row, "price"))
            # ohne Namen oder ohne Preis (0,00 €) ist es kein Angebot: ALDI Nord liefert viele leere Platzhalter
            if not name or not str(name).strip() or price is None or price <= 0:
                continue
            own_until = pick(row, "until")
            until = (iso_day(own_until) or str(own_until or "")[:10] or None) if own_until else sensor_until
            if until and re.fullmatch(r"\d{4}-\d\d-\d\d", until) and until < today:
                continue
            offer = {"name": str(name), "price": price, "until": until, "store": str(pick(row, "store") or label)}
            old, unit, cat = num(pick(row, "old")), pick(row, "unit"), pick(row, "category")
            if isinstance(cat, (list, tuple)):
                cat = cat[0] if cat else None
            if old is not None and old > price:
                offer["old"] = old
            if isinstance(unit, (str, int, float)) and str(unit).strip():
                # nur der Grundpreis („1,33 €/l“) – die Beschreibung der Quelle („versch. Sorten, …“) sagt nichts
                if (label_ := unit_label(unit)) is not None:
                    offer["unit"] = label_
            start = str(pick(row, "from") or "")[:10]
            if re.fullmatch(r"\d{4}-\d\d-\d\d", start) and start > today:
                offer["from"] = start  # gilt erst ab diesem Tag (z. B. das Prospekt der nächsten Woche)
            elif preview and not re.fullmatch(r"\d{4}-\d\d-\d\d", start):
                offer["_preview"] = True  # Startdatum fehlt: wird unten aus dem Ende der laufenden Angebote bestimmt
            if isinstance(cat, str) and cat.strip():
                offer["category"] = cat.strip()[:60]
            image = pick(row, "image")
            if isinstance(image, str) and re.match(r"https?://", image.strip()) and len(image) < 600:
                offer["image"] = image.strip()
            bonus = num(pick(row, "bonus"))
            if bonus is not None and bonus > 0:
                kind = str(pick(row, "bonus_type") or "").lower()
                offer["bonus"] = {"value": round(bonus / 100, 2), "kind": "eur"} if "cent" in kind or kind == "ct" else \
                    {"value": bonus, "kind": "pct"} if ("pro" in kind or "perc" in kind or "%" in kind) else {"value": bonus, "kind": "eur"}
            # the same offer from two sensors (e.g. two integrations for one store, or REWE and REWE Bonus) counts
            # once – a bonus from either goes onto the one that is kept
            key = (norm(offer["store"]), norm(offer["name"]), price, until)
            if key in seen:
                if "bonus" in offer:
                    first = next((o for o in out if (norm(o["store"]), norm(o["name"]), o["price"], o["until"]) == key), None)
                    if first is not None:
                        first.setdefault("bonus", offer["bonus"])
                if "image" in offer:
                    first = next((o for o in out if (norm(o["store"]), norm(o["name"]), o["price"], o["until"]) == key), None)
                    if first is not None:
                        first.setdefault("image", offer["image"])
                continue
            seen.add(key)
            out.append(offer)
    _preview_starts(out, today)
    return out


def deals_for(offers: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    return sorted((o for o in offers if matches(name, o["name"])), key=lambda o: o["price"])


def _key(term: str, offer: dict[str, Any]) -> str:
    return f"{norm(term_label(term))}|{offer['store']}|{offer['name']}|{offer['price']}|{offer['until'] or ''}"


def _watch_lines(fresh: list[tuple[str, dict[str, Any]]]) -> str:
    lines = [f"{term}: {o['name']} – {o['price']:.2f}".replace(".", ",") + f" ({o['store']}"
             + (f", bis {o['until'][8:10]}.{o['until'][5:7]}." if o["until"] else "") + ")" for term, o in fresh[:12]]
    if len(fresh) > 12:
        lines.append(f"+{len(fresh) - 12}")
    return "\n".join(lines)


async def _watch_send(hass: HomeAssistant, targets: list[dict[str, Any]], message: str, tag: str, title: str | None = None) -> None:
    from .notify import async_get_notifier

    title = title or "🏷️ Angebot für deine Merkliste"
    for target in targets:
        try:
            if target.get("kind") == "hass":
                await hass.services.async_call("persistent_notification", "create",
                                               {"title": title, "message": message, "notification_id": tag}, blocking=False)
            else:  # notify-Dienst oder -Entität: derselbe Weg wie die Benachrichtigungen der Listen
                await (await async_get_notifier(hass))._deliver(target, title, message, tag)
        except Exception:  # noqa: BLE001 – ein falsches Ziel darf die anderen nicht aufhalten
            _LOGGER.warning("Merkliste: Benachrichtigung an %s fehlgeschlagen", target.get("id"), exc_info=True)


def fresh_for(offers: list[dict[str, Any]], terms: list[str], seen: list[str]) -> list[tuple[str, dict[str, Any]]]:
    """Angebote zu den gemerkten Produkten, die noch nicht gemeldet wurden."""
    known = set(seen)
    # Angebote aus der Vorschau (gelten erst ab einem späteren Tag) werden erst gemeldet, wenn sie gelten
    return [(term, o) for term in terms for o in deals_for(offers, term) if not o.get("from") and _key(term, o) not in known]


async def _admin_ids(hass: HomeAssistant, user_ids: list[str]) -> set[str]:
    admins: set[str] = set()
    for user_id in user_ids:
        try:
            user = await hass.auth.async_get_user(user_id)
        except Exception:  # noqa: BLE001
            user = None
        if user is not None and user.is_admin:
            admins.add(user_id)
    return admins


async def async_check_watch(hass: HomeAssistant) -> int:
    """Neue Angebote für die Merklisten melden (jedes Angebot je Benutzer nur einmal). Jeder Benutzer bekommt nur
    die Treffer seiner eigenen Listen, an seine eigenen Ziele. Liefert die Zahl der neuen Treffer."""
    extras = hass.data.get(DOMAIN, {}).get("extras")
    if extras is None:
        return 0
    offers: list[dict[str, Any]] | None = None
    total = 0
    admins = await _admin_ids(hass, list(extras.watch_users))
    extras.repair_watch_targets(admins)
    for user_id, user in list(extras.watch_users.items()):
        # eigene Listen und geteilte, die er behalten (und nicht stummgeschaltet) hat
        terms = extras.watch_terms(user_id)
        if not user.get("notify") or not terms:
            continue
        if offers is None:
            offers = collect(hass, extras.watch_settings.get("sources"))
        fresh = fresh_for(offers, terms, user.get("seen") or [])
        if not fresh:
            continue
        extras.mark_user_watch_seen(user_id, [_key(term, o) for term, o in fresh])
        # „In Home Assistant“ sieht der ganze Haushalt – dieses Ziel gilt nur bei Admins
        targets = [t for t in user.get("targets") or [] if t.get("kind") != "hass" or user_id in admins]
        await _watch_send(hass, targets, _watch_lines(fresh), f"smartlists_watch_{user_id[:8]}")
        total += len(fresh)
    if extras.watch_users or not extras.watch or not extras.watch_settings.get("notify"):
        return total
    # noch niemand hat seit dem Update seine Merkliste geöffnet: die frühere gemeinsame Merkliste meldet weiter
    fresh = fresh_for(collect(hass, extras.watch_settings.get("sources")), extras.watch, extras.watch_seen)
    if not fresh:
        return 0
    extras.mark_watch_seen([_key(term, o) for term, o in fresh])
    await _watch_send(hass, extras.watch_settings.get("targets") or [], _watch_lines(fresh), "smartlists_watch")
    return len(fresh)


async def async_notify_watch_shared(hass: HomeAssistant, owner_name: str, list_name: str, user_ids: list[str]) -> None:
    """Neu eingeladen: „Anna hat „Party“ mit dir geteilt“ – an die eigenen Ziele jedes Eingeladenen (wie seine
    Angebots-Benachrichtigungen; wer sie ausgeschaltet hat, bekommt auch das nicht)."""
    extras = hass.data.get(DOMAIN, {}).get("extras")
    if extras is None:
        return
    de = str(hass.config.language).startswith("de")
    title = "👥 Geteilte Merkliste" if de else "👥 Shared watch list"
    text = (f"{owner_name} hat „{list_name}“ mit dir geteilt. Unter Merkliste: Behalten oder Ausblenden." if de
            else f"{owner_name} shared “{list_name}” with you. Under Watch list: keep or hide it.")
    admins = await _admin_ids(hass, user_ids)
    for user_id in user_ids:
        user = extras.watch_users.get(user_id) or {}
        if not user.get("notify"):
            continue
        targets = [t for t in user.get("targets") or [] if t.get("kind") != "hass" or user_id in admins]
        await _watch_send(hass, targets, text, f"smartlists_watch_share_{user_id[:8]}", title)


@callback
def async_setup_watch_timer(hass: HomeAssistant):
    async def _tick(_now: Any) -> None:
        try:  # Preisverlauf: alle Angebote merken, auch wenn niemand eine Karte geöffnet hat
            extras = hass.data.get(DOMAIN, {}).get("extras")
            history = hass.data.get(DOMAIN, {}).get("offer_history")
            if history is not None:
                history.record(collect(hass, extras.watch_settings.get("sources") if extras else None))
        except Exception:  # noqa: BLE001 – darf die Merkliste nicht aufhalten
            _LOGGER.warning("Preisverlauf nicht fortgeschrieben", exc_info=True)
        await async_check_watch(hass)

    return async_track_time_interval(hass, _tick, WATCH_INTERVAL)
