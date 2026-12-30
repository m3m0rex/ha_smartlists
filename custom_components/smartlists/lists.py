"""Listen lesen und ändern – für die Karte (und später die App).

Funktioniert mit
  - kombinierten SmartLists-Listen: Originaltext ohne Herkunfts-Anhängsel, Quelle je Artikel,
    fremde Quellen nur abhakbar
  - jeder anderen To-do-Liste in HA (Einkaufsliste, Local To-do, Google Tasks, Bring!, …):
    erlaubt ist, was die Liste selbst unterstützt (supported_features).

Alle Änderungen laufen über die normalen todo-Dienste. Damit gelten dieselben Regeln wie überall
in HA, und der Verlauf/die Protokolle zeigen, wer was geändert hat.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.todo import DOMAIN as TODO_DOMAIN, TodoListEntityFeature
from homeassistant.const import ATTR_FRIENDLY_NAME, ATTR_SUPPORTED_FEATURES
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .const import DOMAIN
from .extras import item_marks
from .itemtext import join_offer, offer_packs, split_offer
from .own import permissions_for, role_for
from .learning import Learning
from .notes import get_notes
from .texts import error


def _extras(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("extras")


def _shares(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("shares")

STATUS_DONE = "completed"
STATUS_OPEN = "needs_action"


class ListError(HomeAssistantError):
    """Verständliche Fehlermeldung für die Karte."""


def _learning(hass: HomeAssistant) -> Learning:
    return hass.data[DOMAIN]["learning"]


def own_entity(hass: HomeAssistant, entity_id: str) -> Any | None:
    """Die Entität einer eigenen SmartLists-Liste (oder None)."""
    return hass.data.get(DOMAIN, {}).get("own", {}).get(entity_id)


def is_notes(hass: HomeAssistant, entity_id: str) -> bool:
    """Notizliste der App (todo.ha_smartlists_note…) – keine Einkaufsliste, siehe notes.py."""
    notes = get_notes(hass)
    return bool(notes and notes.is_notes(entity_id))


def notes_allowed(hass: HomeAssistant, entity_id: str, user: Any | None) -> bool:
    notes = get_notes(hass)
    return notes is None or notes.can_see(entity_id, user)


def own_role(hass: HomeAssistant, entity_id: str, user: Any | None) -> str | None:
    """Rolle des Benutzers bei einer eigenen Liste; bei anderen Listen "owner" (keine Einschränkung).
    Notizlisten anderer Konten: None (kein Zugriff)."""
    if user is not None and not notes_allowed(hass, entity_id, user):
        return None
    entity = access_entity(hass, entity_id)
    if entity is None:
        return "owner"
    return role_for(entity.data, getattr(user, "id", None), bool(getattr(user, "is_admin", False))) if user else "owner"


def access_entity(hass: HomeAssistant, entity_id: str) -> Any | None:
    """Liste mit Besitzer/Freigaben: eigene Listen immer, kombinierte Listen, wenn ein Besitzer gesetzt ist."""
    own = own_entity(hass, entity_id)
    if own is not None:
        return own
    comb = combined_entity(hass, entity_id)
    return comb if comb is not None and (getattr(comb, "data", None) or {}).get("owner") else None


def combined_entity(hass: HomeAssistant, entity_id: str) -> Any | None:
    """Die Entität einer kombinierten SmartLists-Liste (oder None bei anderen Listen)."""
    return hass.data.get(DOMAIN, {}).get("entities", {}).get(entity_id)


def suggest_scope(hass: HomeAssistant, entity_id: str) -> set[str] | None:
    """Aus welchen Listen „häufig gekauft“ und Vorschläge kommen: Standard nur diese Liste (eine kombinierte Liste:
    sie selbst und ihre Quell-Listen); Einstellung der Liste „aus allen Listen“ → None."""
    extras = hass.data[DOMAIN].get("extras")
    settings = (extras.list_settings.get(entity_id) if extras else None) or {}
    if settings.get("plain"):
        return set()  # einfache Liste: keine Vorschläge aus dem Verlauf
    if settings.get("suggest_scope") == "all":
        return None
    scope = {entity_id}
    entity = combined_entity(hass, entity_id)
    if entity is not None:
        scope.update(getattr(entity, "_sources", []) or [])
    return scope


def _state(hass: HomeAssistant, entity_id: str):
    if not entity_id.startswith(f"{TODO_DOMAIN}."):
        raise ListError(error("not_a_todo_list", name=entity_id))
    state = hass.states.get(entity_id)
    if state is None:
        raise ListError(error("list_gone", name=entity_id))
    if state.state == "unavailable":
        raise ListError(error("list_unavailable", name=state.attributes.get(ATTR_FRIENDLY_NAME, entity_id)))
    return state


def _features(hass: HomeAssistant, entity_id: str) -> int:
    return int(_state(hass, entity_id).attributes.get(ATTR_SUPPORTED_FEATURES, 0) or 0)


def list_permissions(hass: HomeAssistant, entity_id: str) -> dict[str, bool]:
    f = _features(hass, entity_id)
    return {
        "add": bool(f & TodoListEntityFeature.CREATE_TODO_ITEM),
        "toggle": bool(f & TodoListEntityFeature.UPDATE_TODO_ITEM),
        "rename": bool(f & TodoListEntityFeature.UPDATE_TODO_ITEM),
        "delete": bool(f & TodoListEntityFeature.DELETE_TODO_ITEM),
        "note": bool(f & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM),
        "reorder": bool(f & TodoListEntityFeature.MOVE_TODO_ITEM),
    }


async def _call(hass: HomeAssistant, service: str, data: dict[str, Any], context: Context | None) -> None:
    try:
        await hass.services.async_call(TODO_DOMAIN, service, data, blocking=True, context=context)
    except ServiceValidationError as err:
        raise ListError(str(err) or error("list_not_allowed")) from err


def _platform(hass: HomeAssistant, entity_id: str) -> str | None:
    """Integration, der eine To-do-Liste gehört (bring, todoist, local_todo …)."""
    try:
        from homeassistant.helpers import entity_registry as er

        entry = er.async_get(hass).async_get(entity_id)
        return str(entry.platform) if entry is not None and entry.platform else None
    except Exception:  # noqa: BLE001 – nur eine Zusatzangabe
        return None


async def raw_items(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    """Einträge einer Liste: uid, text, note, checked (+ source/foreign bei kombinierten)."""
    entity = combined_entity(hass, entity_id)
    if entity is not None:
        return entity.card_items()
    _state(hass, entity_id)
    response = await hass.services.async_call(
        TODO_DOMAIN, "get_items", {"entity_id": entity_id}, blocking=True, return_response=True
    )
    items = ((response or {}).get(entity_id) or {}).get("items", [])
    return [
        {
            "uid": i.get("uid"),
            "text": i.get("summary") or "",
            "note": i.get("description") or "",
            "checked": i.get("status") == STATUS_DONE,
        }
        for i in items
        if i.get("uid")
    ]


def _source_mine(hass: HomeAssistant, entity: Any, source: str, user: Any | None) -> bool:
    """Gehört eine Quell-Liste einer kombinierten Liste „zu mir“? Nicht als fremd markiert und – bei eigenen
    SmartLists-Listen – für diesen Benutzer zum Hinzufügen freigegeben."""
    if source in entity._foreign:
        return False
    if access_entity(hass, source) is None:
        return True
    return bool(permissions_for(own_role(hass, source, user)).get("add"))


async def get_list(hass: HomeAssistant, entity_id: str, user: Any | None = None, language: str | None = None) -> dict[str, Any]:
    """Alles, was die Karte zum Anzeigen braucht. Mit `user` gelten bei eigenen Listen dessen Freigaben."""
    state = _state(hass, entity_id)
    if not notes_allowed(hass, entity_id, user):
        raise ListError(error("notes_other_account"))
    learning = _learning(hass)
    perms = list_permissions(hass, entity_id)
    own = access_entity(hass, entity_id)
    own_info = None
    if own is not None:
        role = own_role(hass, entity_id, user)
        if role is None:
            raise ListError(error("list_not_shared"))
        rp = permissions_for(role)
        perms = {k: perms.get(k, False) and rp[k] for k in perms}
        own_info = {"role": role, "owner": own._owner_name, "owner_id": own.data.get("owner"),
                    "shares": dict(own.data.get("shares") or {}), "can_share": rp["share"]}
    entity = combined_entity(hass, entity_id)
    items = []
    person_prefix = next((r["prefix"] for r in learning.tag_rules if r["kind"] == "person"), None)
    store_prefix = next((r["prefix"] for r in learning.tag_rules if r["kind"] == "store"), None)
    notes = is_notes(hass, entity_id)
    extras = _extras(hass)
    plain = bool(extras and extras.is_plain(entity_id))
    # Haushalt: gemerkte Preise automatisch an wiederkehrende Artikel schreiben (Standard) oder nur im Verlauf führen
    auto_price = (getattr(learning, "appearance", None) or {}).get("auto_price") is not False
    shares = _shares(hass)
    soft = shares.soft_checked(entity_id) if shares else {}
    via_link = shares.added_via_link(entity_id) if shares else {}
    for raw in await raw_items(hass, entity_id):
        if notes:
            # Notizliste der App: Titel + Text, keine Kategorie/Menge/Tags (wie in der App)
            items.append({"uid": raw["uid"], "text": raw["text"], "name": raw["text"], "note": raw.get("note") or "",
                          "checked": raw["checked"], "encrypted": str(raw["text"]).startswith("🔒ENC1:")
                          or str(raw.get("note") or "").startswith("🔒ENC1:"),
                          "tags": [], "category": None, "quantity": None, "unit": None, "offer": None,
                          "permissions": {"toggle": perms["toggle"], "rename": perms["rename"], "delete": perms["delete"]}})
            continue
        info = learning.describe(raw["text"])
        # Angebot aus der App (⚙OFFER-Zeile in der Notiz) zerlegen statt als Text zeigen
        note, offer, _ = split_offer(raw.get("note"))
        # Aus einem Angebot übernommen: der Markt nennt die Warengruppe. Sie gilt, solange der Haushalt den Artikel
        # nicht selbst eingeordnet oder gelernt hat („Cocktailtomaten“ aus „Obst & Gemüse“ sind kein Getränk).
        if offer and offer.get("category_text") and info.get("category_source") in ("pack", "fallback"):
            if from_offer := learning.category_from_text(offer["category_text"]):
                info = {**info, "category": from_offer, "category_source": "offer"}
        # Herkunft als Person (kombinierte Liste, z.B. todo.peter → 👤 Peter) – außer im Artikel
        # steht schon eine Person (*Anna) oder Personen-Tags sind abgeschaltet
        person = raw.get("person")
        if person and person_prefix and not any(t["kind"] == "person" for t in info["tags"]):
            tag = {"kind": "person", "value": person, "prefix": person_prefix, "label": person, "implicit": True}
            if raw.get("person_color"):
                tag["color"] = raw["person_color"]  # je Quell-Liste eine eigene Farbe
            info["tags"] = [*info["tags"], tag]
        if store_prefix and not plain and not any(t["kind"] == "store" for t in info["tags"]):
            # Mit gewähltem Angebot gilt dessen Markt – der Standard-Markt der Liste käme sonst als zweiter dazu
            info = _derived_store(learning, extras, info, store_prefix, entity_id, raw.get("source_entity"), offer)
        foreign = bool(raw.get("foreign"))
        # Preis: Angebot der App > von Hand/zuletzt bezahlt (Integration)
        # total = für die Menge auf der Liste, unit_price = je Einheit (bzw. Stück)
        price = None
        qty = (info.get("quantity") or 1) * (info.get("pack_count") or 1)
        if offer and offer.get("price") is not None:
            # Ein Angebotspreis gilt je Packung: „2× Burger Buns“ für 2,49 € sind 4,98 €. Eine Größe („2,5 kg“) ist
            # keine Anzahl – dort zählt nur „4× 150 g“ (pack_count).
            packs = offer_packs(info)
            price = {"total": round(float(offer["price"]) * packs, 2), "unit_price": round(float(offer["price"]), 2), "source": "offer"}
        elif info.get("text_price") is not None:
            # Preis steht im Text einer anderen Quelle ("… (REWE) - 0,99 €") – gilt je Stück
            price = {"total": round(float(info["text_price"]) * qty, 2), "unit_price": round(float(info["text_price"]), 2), "source": "text"}
        elif extras and not plain and (own_price := extras.item_price(entity_id, raw["uid"])) is not None:
            # für genau diesen Eintrag getippt
            price = {"total": round(float(own_price) * qty, 2), "unit_price": own_price, "source": "manual"}
        elif extras and not plain and auto_price and (p := extras.price_for(info["name"])):
            price = {"total": round(float(p["price"]) * qty, 2), "unit_price": p["price"], "source": p.get("source", "manual"), "at": p.get("at")}
        in_cart = extras.cart_state(entity_id, raw["uid"]) if extras else (None, False)
        items.append(
            {
                **info,
                "price": price,
                "soft_checked": raw["uid"] in soft,
                "soft_by": soft.get(raw["uid"]) or None,
                "link_added": raw["uid"] in via_link,
                "link_by": via_link.get(raw["uid"]) or None,
                "checked_at": in_cart[0],
                # kombinierte Liste: der Einkauf wurde in der Quell-Liste schon beendet – zählt nicht mehr als „im Wagen“
                "trip_done": bool(raw["checked"]) and in_cart[1],
                # 4.0: Stern (Favoriten stehen oben), Fälligkeit und Erinnerung je Eintrag
                **item_marks(extras, entity_id, raw["uid"]),
                "uid": raw["uid"],
                "text": raw["text"],
                # umgeformter Text ("Butcher's Burger Buns 2 @REWE") zum Bearbeiten, wenn der Text aus einer anderen Quelle kam
                "clean_text": learning.encode(learning.parse(raw["text"])) if info.get("imported") else None,
                "note": note,
                "offer": offer,
                "checked": raw["checked"],
                "source": raw.get("source"),
                # Quell-Liste (nur bei kombinierten Listen) – z. B. für „nur meine Listen“ in der Angebots-Karte
                "source_entity": raw.get("source_entity"),
                "foreign": foreign,
                "permissions": {
                    "toggle": perms["toggle"],
                    "rename": perms["rename"] and not foreign,
                    "delete": perms["delete"] and not foreign,
                },
            }
        )
    return {
        "entity_id": entity_id,
        "name": state.attributes.get(ATTR_FRIENDLY_NAME, entity_id),
        "type": "combined" if entity is not None else "own" if own is not None else "notes" if is_notes(hass, entity_id) else "list",
        # „list“ = eine Liste, die nicht SmartLists gehört (Bring!, Todoist, Local To-do …): woher sie kommt
        "platform": _platform(hass, entity_id) if entity is None and own is None else None,
        # fremd = Liste besteht nur aus fremden Quellen
        "foreign": bool(entity is not None and entity.all_foreign),
        "source_lists": entity.source_names if entity is not None else [],
        # je Quell-Liste: fremd? und „meine“ = nicht fremd und der Benutzer darf dort hinzufügen
        "sources": [{**s, "foreign": s["entity_id"] in entity._foreign, "mine": _source_mine(hass, entity, s["entity_id"], user)}
                    for s in entity.source_info] if entity is not None else [],
        "label": entity.label_settings if entity is not None else None,
        "permissions": perms,
        "own": own_info,
        "categories": [] if notes else learning.categories.as_list(language),
        "trip_start": extras.trips.get(entity_id) if extras else None,
        "settings": dict(extras.list_settings.get(entity_id) or {}) if extras else {},
        # aktive Teilen-Links (Personen ohne Konto, „im Internet geteilt“) – die Karte zeigt das im Kopf
        "links": sum(1 for x in shares.for_list(entity_id) if not x["expired"]) if shares else 0,
        "pending": shares.pending_for(entity_id) if shares else [],
        "items": items,
    }


def _derived_store(learning: Learning, extras: Any, info: dict[str, Any], prefix: str, entity_id: str,
                   source: str | None, offer: dict[str, Any] | None = None) -> dict[str, Any]:
    """Markt ohne @ – nur beim Lesen, der Artikel selbst bleibt unverändert (z. B. per Sprache oder aus Google Keep):
    ein Markt des Haushalts als Wort im Namen ("Milch Rewe"), sonst der Standard-Markt der Liste (bei einer
    kombinierten Liste ihr eigener, sonst der der Quell-Liste). derived sagt der Karte, woher der Markt kommt."""
    from .itemtext import store_display

    value, derived = None, None
    if hit := learning.store_in_text(info["name"]):
        value, derived = hit[0], "text"
        cid, origin = learning.resolve(hit[1])
        info = {**info, "name": hit[1], "category": cid, "category_source": origin}
    elif extras and not (offer and not offer.get("expired")):
        settings = extras.list_settings
        value = (settings.get(entity_id) or {}).get("default_store") or ((settings.get(source) or {}).get("default_store") if source else None)
        derived = "default" if value else None
    if not value:
        return info
    label, color = store_display(value)
    tag = {"kind": "store", "value": value, "prefix": prefix, "label": label, "derived": derived, **({"color": color} if color else {})}
    return {**info, "tags": [*info["tags"], tag]}


async def all_lists(hass: HomeAssistant, user: Any | None = None) -> list[dict[str, Any]]:
    """Alle To-do-Listen, die der Benutzer sehen darf (eigene Listen nur mit Freigabe).
    Notizlisten der App nur, wenn der Notizen-Bereich eingeschaltet ist – und nur die eigenen."""
    out = []
    notes = get_notes(hass)
    for state in hass.states.async_all(TODO_DOMAIN):
        if state.state == "unavailable":
            continue
        if notes is not None and not notes.shown(state.entity_id, user):
            continue
        f = int(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0) or 0)
        role = own_role(hass, state.entity_id, user)
        if role is None:
            continue
        own = own_entity(hass, state.entity_id) is not None
        out.append(
            {
                "entity_id": state.entity_id,
                "name": state.attributes.get(ATTR_FRIENDLY_NAME, state.entity_id),
                "type": "combined" if combined_entity(hass, state.entity_id) else "own" if own
                else "notes" if is_notes(hass, state.entity_id) else "list",
                "can_add": bool(f & TodoListEntityFeature.CREATE_TODO_ITEM) and permissions_for(role)["add"],
                "role": role if own else None,
            }
        )
    return sorted(out, key=lambda x: str(x["name"]).casefold())


def _take_price(hass: HomeAssistant, entity_id: str, text: str) -> str:
    return _typed_price(hass, entity_id, text)[0]


def _typed_price(hass: HomeAssistant, entity_id: str, text: str) -> tuple[str, float | None]:
    """Preis im Text ("Milch 2 l 1,19€ @REWE") gehört nicht in den Namen – wird als Preis gemerkt.
    Liefert (Text ohne Preis, Preis je Einheit oder None); der Aufrufer hängt ihn an den Eintrag."""
    if is_notes(hass, entity_id) or (extras := _extras(hass)) is None or extras.is_plain(entity_id):
        return text, None  # einfache Liste: Preis bleibt im Text, wird nicht gemerkt
    from .extras import split_price

    from .learning import currency_symbols

    text, price = split_price(text, currency_symbols(_learning(hass).appearance))
    if price is not None and text:
        item = _learning(hass).parse(text)
        store = next((t["value"] for t in item.tags if t["kind"] == "store"), None)
        # gespeichert wird der Preis je Einheit (2 l für 2,38 € → 1,19 €/l), damit andere Mengen stimmen
        unit = price / ((item.quantity or 1) * (item.pack_count or 1))
        extras.set_price(item.name, unit, store)
        return text, unit
    return text, None


async def add_item(
    hass: HomeAssistant,
    entity_id: str,
    text: str,
    note: str = "",
    checked: bool = False,
    context: Context | None = None,
    from_share: bool = False,
) -> dict[str, Any]:
    """Hinzufügen; liefert die uid des neuen Artikels (für „Rückgängig“).
    HA meldet die uid beim Hinzufügen nicht zurück – sie wird über den Vorher/Nachher-Vergleich ermittelt."""
    text = text.strip()
    typed = None
    if not from_share:
        text, typed = _typed_price(hass, entity_id, text)
    if not text:
        raise ListError(error("item_empty"))
    perms = list_permissions(hass, entity_id)
    if not perms["add"]:
        raise ListError(error("list_cannot_add"))
    before = {i["uid"] for i in await raw_items(hass, entity_id)}
    data: dict[str, Any] = {"entity_id": entity_id, "item": text}
    if note and perms["note"]:
        data["description"] = note
    await _call(hass, "add_item", data, context)
    if combined_entity(hass, entity_id) is None and own_entity(hass, entity_id) is None and not is_notes(hass, entity_id) and not from_share:
        # kombinierte und eigene Listen merken sich den Verlauf selbst beim Hinzufügen (sonst doppelt gezählt)
        _learning(hass).record(text, entity_id)
    new = [i for i in await raw_items(hass, entity_id) if i["uid"] not in before]
    match = next((i for i in reversed(new) if i["text"] == text), new[-1] if new else None)
    uid = match["uid"] if match else None
    if uid and typed is not None and (extras := _extras(hass)) is not None:
        extras.set_item_price(entity_id, uid, typed)  # der getippte Preis gehört zu diesem Eintrag
    if uid and checked:
        await _call(hass, "update_item", {"entity_id": entity_id, "item": uid, "status": STATUS_DONE}, context)
    return {"uid": uid}


async def update_item(
    hass: HomeAssistant,
    entity_id: str,
    uid: str,
    *,
    checked: bool | None = None,
    text: str | None = None,
    note: str | None = None,
    context: Context | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {"entity_id": entity_id, "item": uid}
    if checked is not None:
        data["status"] = STATUS_DONE if checked else STATUS_OPEN
        await _book(hass, entity_id, uid, checked, context)
    if text is not None and text.strip():
        current = next((i for i in await raw_items(hass, entity_id) if i["uid"] == uid), None)
        if current is None:
            raise ListError(error("item_not_found"))
        text, typed = _typed_price(hass, entity_id, text.strip())
        text = text or current["text"]
        if typed is not None and (extras := _extras(hass)) is not None:
            extras.set_item_price(entity_id, uid, typed)
        if text != current["text"]:
            data["rename"] = text
        if note is not None and list_permissions(hass, entity_id)["note"]:
            # Karte/App kennen nur die Notiz ohne ⚙OFFER-Zeile → die Zeile beim Speichern erhalten
            old_clean, _, raw_line = split_offer(current.get("note", ""))
            if note != old_clean:
                data["description"] = join_offer(note, raw_line)
    if len(data) > 2:
        await _call(hass, "update_item", data, context)
    return {"uid": uid}


async def _book(hass: HomeAssistant, entity_id: str, uid: str, checked: bool, context: Context | None) -> None:
    """Abhaken → Ausgabe buchen (wenn ein Preis bekannt ist), wieder öffnen → zurücknehmen; „soft“ löschen."""
    extras = _extras(hass)
    if extras is None or is_notes(hass, entity_id):
        return
    current = next((i for i in await raw_items(hass, entity_id) if i["uid"] == uid), None)
    if current is None or bool(current["checked"]) == checked:
        return
    item = _learning(hass).parse(current["text"])
    _, offer, _ = split_offer(current.get("note"))
    store = next((t["value"] for t in item.tags if t["kind"] == "store"), None) or (offer or {}).get("store")
    extras.mark_checked(entity_id, uid, checked)
    from .calendar_sync import async_follow

    await async_follow(hass, extras, entity_id, uid, checked)
    if checked:
        offer_price = offer.get("price") if offer else None
        qty = (item.quantity or 1) * (item.pack_count or 1)
        # Angebotspreis gilt je Packung → als Preis je Einheit umrechnen (gebucht wird Preis × Menge)
        packs = offer_packs({"quantity": item.quantity, "unit": item.unit, "pack_count": item.pack_count})
        extras.book(item.name, qty, store, context.user_id if context else None, entity_id,
                    price=offer_price * packs / qty if offer_price else item.price)
        if (shares := _shares(hass)) is not None:
            shares.clear_soft(entity_id, uid)
    else:
        extras.unbook(item.name, entity_id)


async def remove_items(hass: HomeAssistant, entity_id: str, uids: list[str], context: Context | None = None) -> dict[str, Any]:
    if uids:
        await _call(hass, "remove_item", {"entity_id": entity_id, "item": list(uids)}, context)
        if (extras := _extras(hass)) is not None:
            for uid in uids:
                extras.set_item_price(entity_id, uid, None)
                if (cal := extras.item_mark(entity_id, uid).get("cal")):
                    from .calendar_sync import async_remove

                    hass.async_create_task(async_remove(hass, cal))  # Termin zum gelöschten Eintrag entfernen
                extras.clear_item_mark(entity_id, uid)
    return {}


async def clear_expired_offers(hass: HomeAssistant, entity_id: str, context: Context | None = None, done_only: bool = False) -> dict[str, Any]:
    """Abgelaufene Angebote von den Artikeln nehmen (Markt, Preis, „gültig bis“) – Artikel und Notiz bleiben.
    done_only: nur bei erledigten Einträgen (offene behalten den Hinweis „abgelaufen“)."""
    entity = combined_entity(hass, entity_id)
    removed = 0
    for item in await raw_items(hass, entity_id):
        clean, offer, raw_line = split_offer(item.get("note"))
        if not raw_line or not offer or not offer.get("expired"):
            continue
        if done_only and not item.get("checked"):
            continue
        if entity is not None:
            removed += bool(await entity.async_clear_offer(item["uid"]))
        else:
            await _call(hass, "update_item", {"entity_id": entity_id, "item": item["uid"], "description": clean}, context)
            removed += 1
    if entity is not None and removed:
        await entity._async_refresh()  # noqa: SLF001 – wie nach jeder Änderung über die kombinierte Liste
    return {"removed": removed}


async def clear_completed(hass: HomeAssistant, entity_id: str, context: Context | None = None) -> dict[str, Any]:
    await _call(hass, "remove_completed_items", {"entity_id": entity_id}, context)
    return {}


async def move_item(
    hass: HomeAssistant,
    entity_id: str,
    uid: str,
    target: str,
    copy: bool = False,
    context: Context | None = None,
) -> dict[str, Any]:
    """In eine andere Liste verschieben bzw. kopieren. Text, Notiz und Häkchen wandern mit."""
    if target == entity_id:
        raise ListError(error("same_target"))
    item = next((i for i in await raw_items(hass, entity_id) if i["uid"] == uid), None)
    if item is None:
        raise ListError(error("item_not_found"))
    if not copy:
        perms = list_permissions(hass, entity_id)
        if not perms["delete"] or item.get("foreign"):
            raise ListError(error("list_copy_only"))
    result = await add_item(hass, target, item["text"], item.get("note", ""), item["checked"], context)
    if not copy:
        await remove_items(hass, entity_id, [uid], context)
    return result
