"""Artikeltext zerlegen und zusammensetzen – ohne Home-Assistant-Abhängigkeit (testbar).

Home Assistants To-do-Einträge haben nur einen Namen. Menge und Markierungen stehen deshalb im
Namen selbst, damit jede andere Oberfläche (HA-To-do-Ansicht, Sprachassistent, App) sie weiter sieht:

    "Milch 2 l @REWE #bio"  →  Name "Milch", Menge 2, Einheit "l", Tags [Markt REWE, Schlagwort bio]

Mengen-Format wie in der App (HomeAssistantStore.encodeQuantityIntoName): "Name [N× ]Menge [Einheit]".
Beim Eintippen wird zusätzlich "2 kg Äpfel" (Menge vorne) erkannt.

Welches Zeichen welche Art Tag einleitet, ist einstellbar (siehe DEFAULT_TAG_RULES).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any
from .texts import error, message

TAG_KINDS = ("store", "person", "tag")
DEFAULT_TAG_RULES: list[dict[str, str]] = [
    {"prefix": "@", "kind": "store"},  # @REWE   → Markt-Badge
    {"prefix": "*", "kind": "person"},  # *Anna   → für wen
    {"prefix": "#", "kind": "tag"},  # #bio    → Schlagwort
]
# Erlaubte Präfixe: ein einzelnes Satz-/Sonderzeichen, das in Artikelnamen praktisch nie vorkommt.
ALLOWED_PREFIXES = "@*#!+~$&%^="

# Bekannte Märkte: Schreibweise + Farbe wie in der App (storeBadgeColor in MainActivity.kt)
KNOWN_STORES: dict[str, tuple[str, str]] = {
    "rewe": ("REWE", "#CC0000"),
    "lidl": ("LIDL", "#FF6F00"),
    "aldi": ("ALDI", "#005DFD"),
    "edeka": ("EDEKA", "#00A6FF"),
    "norma": ("NORMA", "#FF5607"),
    "kaufland": ("Kaufland", "#E10915"),
    "penny": ("Penny", "#CD1414"),
    "netto": ("Netto", "#FFD500"),
    "dm": ("dm", "#002878"),
    "rossmann": ("Rossmann", "#C3002D"),
}

_NUM = r"[0-9]+(?:[.,][0-9]+)?"
_UNIT = r"[a-zA-Z\u00C0-\u024F%°]+\.?"
_SUFFIX_UNIT = re.compile(rf"^(.+?)\s+(?:([0-9]+)[×xX]\s+)?({_NUM})\s+({_UNIT})$")
# Maßeinheit direkt an der Zahl: "Milch 1l", "Kartoffeln 2,5kg", "Joghurt 4x 150g" (gleiche Regel in www/smartlists-card.js).
# Bewusst nur echte Maßeinheiten – sonst würde "Batterien AA4" oder "Cola 2x" falsch zerlegt.
_SUFFIX_GLUED = re.compile(rf"^(.+?)\s+(?:([0-9]+)[×xX]\s+)?({_NUM})(kg|gr|mg|g|ml|cl|l)$", re.IGNORECASE)
_SUFFIX_ONLY = re.compile(rf"^(.+?)\s+(?:([0-9]+)[×xX]\s+)?({_NUM})$")
# Anzahl als eigenes Wort an beliebiger Stelle: "Milch 2l 2x", "2x Milch", "Cola 2x". In Anführungszeichen ("2x") bleibt es Text.
_COUNT_WORD = re.compile(r"(?:^|(?<=\s))([0-9]{1,3})[×xX](?=\s|$)")
_PREFIX_QTY = re.compile(rf"^({_NUM})\s*(?:({_UNIT})\s+)?(.+)$")
# Wörter, die bei "2 Bananen" fälschlich als Einheit erkannt würden, wenn kein Leerzeichen-Name folgt
_UNIT_WORDS = {
    "stk", "stück", "st", "kg", "g", "gr", "l", "ml", "cl", "pck", "pk", "packung", "packungen", "fl",
    "flasche", "flaschen", "dose", "dosen", "becher", "glas", "gläser", "tube", "bund", "netz", "beutel",
    "tüte", "kiste", "kasten", "rolle", "rollen", "scheiben", "pkg", "x",
    # weitere Sprachen (gleiche Liste in www/smartlists-card.js)
    *"""pcs pc piece pieces pack packs bottle bottles can cans jar jars box boxes bag bags roll rolls tin tins bunch slices dozen pièce pièces paquet paquets bouteille bouteilles boîte boîtes sachet sachets rouleau rouleaux tranches ud uds unidad unidades paquete paquetes botella botellas lata latas bolsa bolsas caja cajas bote botes rollo rollos pz pezzo pezzi confezione confezioni bottiglia bottiglie lattina lattine scatola scatole busta buste vasetto rotolo rotoli szt sztuka sztuki opak opakowanie butelka butelki puszka puszki paczka paczki słoik słoiki rolka rolki""".split(),
}


@dataclass
class ParsedItem:
    name: str
    quantity: float | None = None
    unit: str | None = None
    pack_count: int | None = None
    tags: list[dict[str, str]] = field(default_factory=list)
    # Preis je Stück aus Fremdtext ("… - 0,99 €"), siehe _split_import
    price: float | None = None
    # Text stammt aus einer anderen Quelle (z. B. Angebote-Karte) und wurde dafür umgeformt
    imported: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "quantity": self.quantity,
            "unit": self.unit,
            "pack_count": self.pack_count,
            "tags": self.tags,
            "text_price": self.price,
            "imported": self.imported,
        }


def validate_rules(rules: Any) -> list[dict[str, str]]:
    """Regeln prüfen; wirft ValueError mit verständlicher Meldung."""
    if not isinstance(rules, list):
        raise ValueError(error("rules_not_list"))
    seen: set[str] = set()
    kinds: set[str] = set()
    clean: list[dict[str, str]] = []
    for rule in rules:
        prefix = str(rule.get("prefix", "")).strip()
        kind = str(rule.get("kind", "")).strip()
        if len(prefix) != 1 or prefix not in ALLOWED_PREFIXES:
            raise ValueError(error("prefix_invalid", prefix=prefix, allowed=" ".join(ALLOWED_PREFIXES)))
        if kind not in TAG_KINDS:
            raise ValueError(error("kind_unknown", kind=kind))
        if prefix in seen:
            raise ValueError(error("prefix_twice", prefix=prefix))
        if kind in kinds:
            raise ValueError(error("kind_twice", kind=kind))
        seen.add(prefix)
        kinds.add(kind)
        clean.append({"prefix": prefix, "kind": kind})
    return clean


def _tag_regex(rules: list[dict[str, str]]) -> re.Pattern[str] | None:
    if not rules:
        return None
    chars = "".join(re.escape(r["prefix"]) for r in rules)
    return re.compile(rf"(?:^|\s)([{chars}])([\wÄÖÜäöüß][\wÄÖÜäöüß.\-]*)")


# Vom Haushalt angepasste Märkte: "rewe" → (Anzeigename oder None, Farbe oder None). Setzt learning.py
# (Einstellung „Badges & Farben“); hat Vorrang vor KNOWN_STORES, fehlende Angaben fallen darauf zurück.
STORE_OVERRIDES: dict[str, tuple[str | None, str | None]] = {}


def store_name(value: Any) -> str:
    """Marktname, wie er hinter @ stehen kann: ein Tag endet am Leerzeichen, deshalb "Go Asia" → "Go-Asia"."""
    return "-".join(str(value or "").strip().lstrip("@").split())[:30]


def store_display(value: str) -> tuple[str, str | None]:
    """Markt-Schreibweise + Farbe: eigene Anpassung, sonst bekannt (REWE, Lidl, …), sonst wie geschrieben."""
    key = value.lower()
    known = KNOWN_STORES.get(key)
    label, color = (known[0], known[1]) if known else (value, None)
    custom = STORE_OVERRIDES.get(key)
    if custom:
        label = custom[0] or label
        color = custom[1] or color
    return label, color


def split_tags(text: str, rules: list[dict[str, str]]) -> tuple[str, list[dict[str, str]]]:
    """Tags aus dem Text lösen. Reihenfolge bleibt erhalten, Duplikate fallen weg."""
    regex = _tag_regex(rules)
    if regex is None:
        return text.strip(), []
    kinds = {r["prefix"]: r["kind"] for r in rules}
    tags: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in regex.finditer(text):
        kind = kinds[match.group(1)]
        value = match.group(2).rstrip(".-")
        key = (kind, value.lower())
        if key in seen:
            continue
        seen.add(key)
        tag = {"kind": kind, "value": value, "prefix": match.group(1)}
        if kind == "store":
            tag["label"], color = store_display(value)
            if color:
                tag["color"] = color
        else:
            tag["label"] = value
        tags.append(tag)
    rest = regex.sub(" ", text)
    return " ".join(rest.split()), tags


def _num(raw: str) -> float:
    return float(raw.replace(",", "."))


# Texte anderer Quellen (z. B. die Angebote-Karte `custom:discounts-card`): "2x Butcher's Burger Buns (REWE) - 0,99 €"
#   Menge vorn "2x", Markt in Klammern am Ende (nur bekannte Märkte), Preis hinten nach einem Strich.
_IMPORT_PRICE = re.compile(rf"\s+[-–—]\s+({_NUM})\s?(?:€|EUR|eur)\s*$")
_IMPORT_COUNT = re.compile(r"^\s*([0-9]+)\s?[x×X]\s+(\S.*)$")
_IMPORT_STORE = re.compile(r"\s*\(([^()]{2,30})\)\s*$")


def _split_import(text: str) -> tuple[str, dict[str, Any]]:
    """Fremdtext zerlegen → (Rest, {"price", "store", "count"}); ohne Treffer bleibt der Text unverändert."""
    extra: dict[str, Any] = {}
    rest = text
    if m := _IMPORT_PRICE.search(rest):
        extra["price"] = _num(m.group(1))
        rest = rest[: m.start()]
    if m := _IMPORT_STORE.search(rest):
        key = m.group(1).strip().lower()
        if key in KNOWN_STORES or key in STORE_OVERRIDES:
            extra["store"] = m.group(1).strip()
            rest = rest[: m.start()]
    if m := _IMPORT_COUNT.match(rest):
        extra["count"] = int(m.group(1))
        rest = m.group(2)
    return (rest.strip() if extra else text), extra


def parse(text: str, rules: list[dict[str, str]], *, allow_prefix_quantity: bool = False) -> ParsedItem:
    """Gespeicherten Namen (oder Eingabe mit allow_prefix_quantity=True) zerlegen.
    Texte anderer Quellen ("2x Brötchen (REWE) - 0,99 €") werden dabei erkannt: Menge, Markt-Badge und Preis."""
    text, extra = _split_import(text)
    item = _parse_core(text, rules, allow_prefix_quantity=allow_prefix_quantity)
    if extra:
        item.imported = True
        if "store" in extra and not any(t["kind"] == "store" for t in item.tags):
            label, color = store_display(extra["store"])
            prefix = next((r["prefix"] for r in rules if r["kind"] == "store"), "@")
            item.tags.append({"kind": "store", "value": extra["store"], "prefix": prefix, "label": label, **({"color": color} if color else {})})
        if "count" in extra and item.quantity is None:
            item.quantity = float(extra["count"])
        elif "count" in extra and item.pack_count is None:
            item.pack_count = extra["count"]  # "2x Milch 1l": 2 Stück zu je 1 l
        item.price = extra.get("price")
    return item


def _parse_core(text: str, rules: list[dict[str, str]], *, allow_prefix_quantity: bool = False) -> ParsedItem:
    rest, tags = split_tags(text, rules)
    # "2x" als eigenes Wort ist die Anzahl – egal wo es steht
    if (m := _COUNT_WORD.search(rest)) and (without := " ".join((rest[: m.start()] + " " + rest[m.end():]).split())):
        item = _parse_rest(without, tags, allow_prefix_quantity)
        count = int(m.group(1))
        if item.quantity is None:
            item.quantity = float(count)
        elif item.pack_count is None:
            item.pack_count = count
        else:
            return _parse_rest(rest, tags, allow_prefix_quantity)  # schon eine Anzahl vorhanden: nichts umdeuten
        return item
    return _parse_rest(rest, tags, allow_prefix_quantity)


def _parse_rest(rest: str, tags: list[dict[str, Any]], allow_prefix_quantity: bool) -> ParsedItem:
    if m := _SUFFIX_UNIT.match(rest):
        return ParsedItem(m.group(1).strip(), _num(m.group(3)), m.group(4), int(m.group(2)) if m.group(2) else None, tags)
    if m := _SUFFIX_GLUED.match(rest):
        return ParsedItem(m.group(1).strip(), _num(m.group(3)), m.group(4).lower(), int(m.group(2)) if m.group(2) else None, tags)
    if m := _SUFFIX_ONLY.match(rest):
        return ParsedItem(m.group(1).strip(), _num(m.group(3)), None, int(m.group(2)) if m.group(2) else None, tags)
    if allow_prefix_quantity and (m := _PREFIX_QTY.match(rest)):
        qty, unit, name = _num(m.group(1)), m.group(2), m.group(3).strip()
        if unit and unit.rstrip(".").lower() not in _UNIT_WORDS:
            # "2 Bananen": "Bananen" ist keine Einheit, sondern der Name
            name, unit = f"{unit} {name}".strip(), None
        if name:
            return ParsedItem(name, qty, unit.rstrip(".") if unit else None, None, tags)
    return ParsedItem(rest, None, None, None, tags)


def format_quantity(quantity: float) -> str:
    return str(int(quantity)) if float(quantity).is_integer() else str(quantity).replace(".", ",")


def encode(item: ParsedItem, rules: list[dict[str, str]]) -> str:
    """Zurück in einen HA-Namen: "Milch 2 l @REWE". Tags mit dem aktuell eingestellten Zeichen."""
    parts = [item.name.strip()]
    if item.quantity is not None:
        if item.pack_count and item.pack_count > 1:
            parts.append(f"{item.pack_count}×")
        parts.append(format_quantity(item.quantity))
        if item.unit:
            parts.append(item.unit.strip())
    prefix_for = {r["kind"]: r["prefix"] for r in rules}
    for tag in item.tags:
        prefix = prefix_for.get(tag["kind"]) or tag.get("prefix")
        value = str(tag.get("value", "")).strip().replace(" ", "-")
        if prefix and value:
            parts.append(f"{prefix}{value}")
    return " ".join(p for p in parts if p)


# ----------------------------------------------------------------------
# Angebote aus der App
# ----------------------------------------------------------------------
# Die HA-SmartLists-App hängt beim Hinzufügen aus der Angebote-Übersicht eine Zeile an die Notiz:
#   ⚙OFFER:{"s":"REWE","e":"2026-11-14","v":"2026-11-09","a":1794055898321,"p":0.39}
# s = Markt, p = Preis, o = alter Preis, d = Rabatt, v/e = gültig ab/bis (JJJJ-MM-TT),
# a = hinzugefügt (Epoch-Millis). Siehe HomeAssistantStore.encodeOfferMetaIntoDescription.
OFFER_TAG = "⚙OFFER:"
# auch "⚙️OFFER:" (mit Emoji-Variante), Leerzeichen oder Kleinschreibung erkennen
_OFFER_RE = re.compile(r"[⚙\u2699]\ufe0f?\s*OFFER\s*:", re.IGNORECASE)


def split_offer(note: str | None) -> tuple[str, dict[str, Any] | None, str]:
    """Notiz → (Notiz ohne Angebots-Zeile, Angebot oder None, rohe Angebots-Zeile oder "").
    Ein kaputtes Tag wird trotzdem abgeschnitten (wie in der App), damit nie JSON angezeigt wird."""
    import json
    from datetime import date

    text = note or ""
    m = _OFFER_RE.search(text)
    if m is None:
        return text, None, ""
    clean = text[: m.start()].strip("\n ")
    raw_line = text[m.start():].strip()
    try:
        data = json.loads(text[m.end():].strip())
    except ValueError:
        return clean, None, raw_line
    if not isinstance(data, dict) or not data.get("s"):
        return clean, None, raw_line
    label, color = store_display(str(data["s"]))

    def _num(v: Any) -> float | None:
        try:
            return float(str(v).replace(",", ".").replace("€", "").strip())
        except (TypeError, ValueError):
            return None

    until = str(data.get("e") or "") or None
    expired = False
    if until:
        try:
            expired = date.fromisoformat(until[:10]) < date.today()
        except ValueError:
            pass
    offer = {
        "store": str(data["s"]),
        "store_label": label,
        "color": color,
        "price": _num(data.get("p")),
        "old_price": _num(data.get("o")),
        "discount": str(data["d"]) if data.get("d") else None,
        "valid_from": str(data.get("v") or "") or None,
        "valid_until": until,
        "added_at": int(data["a"]) if str(data.get("a", "")).isdigit() else None,
        "expired": expired,
        # Warengruppe laut Markt („Obst & Gemüse“) – hilft beim Einordnen, wenn der Name allein in die Irre führt
        "category_text": " ".join(str(data["c"]).split())[:60] if data.get("c") else None,
        # Bonus-Aktion (z. B. REWE Bonus): Guthaben in der App des Markts statt niedrigerem Preis – b = Betrag, bk = "pct" für Prozent
        "bonus": ({"value": _num(data.get("b")), "kind": "pct" if data.get("bk") == "pct" else "eur"}
                  if _num(data.get("b")) else None),
    }
    return clean, offer, raw_line


def offer_packs(info: dict[str, Any]) -> float:
    """Wie viele Packungen ein Eintrag meint: „2× Butter“ → 2, „4× 150 g“ → 4, „Kartoffeln 2,5 kg“ → 1."""
    if info.get("unit"):
        return float(info.get("pack_count") or 1)
    return float(info.get("quantity") or 1) * float(info.get("pack_count") or 1)


def join_offer(note: str, raw_line: str) -> str:
    """Notiz + rohe Angebots-Zeile wieder zusammensetzen (Format wie in der App)."""
    note = (note or "").rstrip()
    if not raw_line:
        return note
    return f"{note}\n{raw_line}" if note else raw_line


CURRENCY = "€"  # Währung des Haushalts (learning setzt sie)


def money(value: float) -> str:
    """„1,99 €“ – Dezimalzeichen nach der Sprache von Home Assistant."""
    return f"{value:.2f}".replace(".", message("decimal")) + f" {CURRENCY}"


def offer_summary(offer: dict[str, Any]) -> str:
    """Lesbare Zeile für Oberflächen ohne Badges, z.B. „🏷️ REWE · 0,39 € · bis 14.11.“."""
    parts = [f"🏷️ {offer['store_label']}"]
    if offer.get("price") is not None:
        price = money(offer["price"])
        if offer.get("old_price") is not None:
            price += f" ({message('instead_of')} {money(offer['old_price'])})"
        parts.append(price)
    if offer.get("discount"):
        parts.append(str(offer["discount"]))
    if offer.get("bonus"):
        b = offer["bonus"]
        amount = f"{b['value']:g} %".replace(".", message("decimal")) if b["kind"] == "pct" else money(b["value"])
        parts.append(f"🎁 {amount} Bonus")
    from datetime import date

    start = str(offer.get("valid_from") or "")[:10]
    if start and start > date.today().isoformat():  # aus der Vorschau: gilt noch nicht
        d = start.split("-")
        if len(d) == 3:
            parts.append(f"{message('from')} {d[2]}.{d[1]}.{d[0]}")
    if offer.get("valid_until"):
        d = offer["valid_until"][:10].split("-")
        parts.append((message("expired") if offer.get("expired") else message("until")) + " " + (f"{d[2]}.{d[1]}." if len(d) == 3 else offer["valid_until"]))
    return " · ".join(parts)


# Wörter, die in Listennamen nichts über die Person sagen ("Einkaufsliste Peter" → "Peter")
_LIST_NOISE = {
    "einkaufsliste", "einkaufslisten", "einkauf", "einkaufen", "liste", "listen", "todo", "to-do", "aufgaben",
    "shopping", "list", "grocery", "groceries", "von", "für", "fuer", "of", "for", "die", "der", "das", "meine", "my",
    # Präfixe der Entitäts-IDs von App/Integration (todo.ha_smartlists_list_peter → Peter)
    "ha", "smartlists", "merged",
}


def person_from_list_name(name: str, entity_id: str = "") -> str | None:
    """Person aus dem Namen einer Liste ableiten: "Peter" bzw. todo.peter → "Peter",
    "Einkaufsliste Peter" → "Peter". Es werden nur Füllwörter entfernt, nichts geraten
    (z.B. kein Genitiv-s). Bleibt nichts übrig ("Einkaufsliste"), gibt es keine Person."""
    raw = name or entity_id.split(".", 1)[-1].replace("_", " ")
    words = [w for w in re.split(r"[\s_\-–·:]+", raw.strip()) if w]
    kept = [w for w in words if w.casefold() not in _LIST_NOISE]
    if not kept:
        return None
    person = " ".join(kept)
    return person[:1].upper() + person[1:]


_LIST_ARTICLES = {"die", "der", "das", "den", "meine", "meiner", "unsere", "unserer", "the", "my", "our"}


def normalize_list_name(name: str) -> str:
    """Für Assist: „die Einkaufsliste“ ≈ „Einkaufsliste“ ≈ todo.einkaufsliste."""
    words = re.split(r"[\s_\-.]+", (name or "").replace("todo.", "").lower())
    return " ".join(w for w in words if w and w not in _LIST_ARTICLES)


def open_tag_query(text: str, rules: list[dict[str, str]]) -> tuple[str, str] | None:
    """Tippt der Nutzer gerade einen Tag ("Milch @Re")? → (kind, angefangener Wert)."""
    if not text or text[-1].isspace():
        return None
    last = text.split()[-1] if text.split() else ""
    for rule in rules:
        if last.startswith(rule["prefix"]):
            return rule["kind"], last[1:]
    return None
