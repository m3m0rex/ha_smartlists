"""Fälligkeiten mit dem abgleichen, was wirklich auf den Listen steht.

Fälligkeit und Stern merkt sich SmartLists selbst (extras.item_marks). Wird ein Eintrag außerhalb von SmartLists
abgehakt oder gelöscht (To-do-Ansicht von Home Assistant, Sprache, App des Listen-Anbieters), erfährt es davon nichts –
der Eintrag zählte weiter als fällig. Deshalb wird nach jeder Änderung und einmal in der Minute nachgesehen.

Der Kalender-Termin eines gelöschten Eintrags wird mit entfernt: sofort, wenn das Löschen über Home Assistant lief,
sonst erst nach GONE_FOR Sekunden (siehe „gone“). Taucht der Eintrag wieder auf, wird der Termin wieder eingetragen.

Zwei Blicke im Abstand von PAUSE Sekunden, gehandelt wird nur, wenn beide dasselbe zeigen: SmartLists merkt sich ein
Häkchen kurz, bevor es auf der Liste steht. Nicht (mehr) gefundene Einträge werden nur ausgeblendet („gone“), nicht
gelöscht – eine Liste kann nach einer Störung kurz leer sein.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, MODE_LOCAL

_LOGGER = logging.getLogger(__name__)
PAUSE = 3.0
GONE_FOR = 600  # so lange (Sekunden) muss ein Eintrag fehlen, bis sein Kalender-Termin verschwindet
SERVICES = ("update_item", "remove_item", "remove_completed_items")
_LOCK = f"{DOMAIN}_marks_sync"


def _local_state(hass: HomeAssistant, entity_id: str, uid: str) -> bool | None:
    """Kombinierte Listen „nur hier abhaken“: dort steht das Häkchen, nicht in der Quell-Liste."""
    found = None
    for entity in hass.data[DOMAIN].get("entities", {}).values():
        if getattr(entity, "_mode", None) == MODE_LOCAL:
            status = entity._overrides.get(f"{entity_id}::{uid}")
            if status == "completed":
                return True
            if status is not None:
                found = False
    return found


async def _look(hass: HomeAssistant, extras: Any) -> dict[tuple[str, str], str]:
    """Abweichungen: (Liste, uid) → "done" | "open" | "gone" | "back"."""
    from . import lists

    out: dict[tuple[str, str], str] = {}
    for entity_id, marks in list(extras.item_marks.items()):
        if not any(m.get("due") for m in marks.values()):
            continue
        try:
            items = {i["uid"]: bool(i["checked"]) for i in await lists.raw_items(hass, entity_id)}
        except Exception:  # noqa: BLE001 – Liste gerade nicht erreichbar: später wieder
            if hass.states.get(entity_id) is not None or er.async_get(hass).async_get(entity_id) is not None:
                continue
            items = {}  # die ganze Liste ist gelöscht
        for uid, mark in list(marks.items()):
            if not mark.get("due"):
                continue
            if uid not in items:
                if not mark.get("gone"):
                    out[(entity_id, uid)] = "gone"
                continue
            local = _local_state(hass, entity_id, uid)
            done = items[uid] if local is None else local
            if mark.get("gone"):
                out[(entity_id, uid)] = "back"
            elif done != bool(mark.get("closed")):
                out[(entity_id, uid)] = "done" if done else "open"
    return out


async def _drop_events(hass: HomeAssistant, extras: Any, deleted_from: set[str]) -> None:
    """Kalender-Termine gelöschter Einträge entfernen (klappt es nicht, versucht calendar_sync es weiter)."""
    from .calendar_sync import async_remove

    now = time.time()
    for entity_id, marks in list(extras.item_marks.items()):
        for uid, mark in list(marks.items()):
            cal = mark.get("cal") or {}
            if not mark.get("gone") or not cal.get("entity") or cal.get("off"):
                continue
            if entity_id in deleted_from or now - float(mark["gone"]) > GONE_FOR:
                done = await async_remove(hass, cal)
                extras.set_item_mark(entity_id, uid, {"cal": {**cal, "off": True, **({} if done else {"pending": True, "tries": 0})}})


async def async_sync(hass: HomeAssistant, deleted_from: set[str] | None = None) -> int:
    """Abgleichen. Liefert, wie viele Einträge nachgezogen wurden. deleted_from: Listen, aus denen gerade jemand etwas
    gelöscht hat."""
    extras = hass.data.get(DOMAIN, {}).get("extras")
    lock: asyncio.Lock = hass.data.setdefault(_LOCK, asyncio.Lock())
    if extras is None or not extras.item_marks:
        return 0
    async with lock:
        first = await _look(hass, extras)
        if not first:
            await _drop_events(hass, extras, set())
            return 0
        await asyncio.sleep(PAUSE)
        second = await _look(hass, extras)
        from .calendar_sync import async_follow

        n = 0
        for key, what in first.items():
            if second.get(key) != what:
                continue
            entity_id, uid = key
            if what in ("gone", "back"):
                extras.set_mark_gone(entity_id, uid, what == "gone")
                if what == "back" and (extras.item_mark(entity_id, uid).get("cal") or {}).get("off") and not extras.item_mark(entity_id, uid).get("closed"):
                    await async_follow(hass, extras, entity_id, uid, False)  # Termin wieder eintragen
            else:
                await async_follow(hass, extras, entity_id, uid, what == "done")
            n += 1
        await _drop_events(hass, extras, deleted_from or set())
        return n


def async_setup(hass: HomeAssistant):
    waiting = False
    deleted: set[str] = set()

    async def _on_call(event: Event) -> None:
        nonlocal waiting
        if event.data.get("domain") != "todo" or event.data.get("service") not in SERVICES:
            return
        if event.data["service"] != "update_item":
            targets = (event.data.get("service_data") or {}).get("entity_id") or []
            deleted.update([targets] if isinstance(targets, str) else targets)
        if not waiting:
            waiting = True  # viele Änderungen kurz hintereinander: ein Abgleich
            try:
                await asyncio.sleep(0.5)  # erst ausführen lassen
            finally:
                waiting = False
            try:
                lists_now = set(deleted)
                deleted.clear()
                await async_sync(hass, lists_now)
            except Exception:  # noqa: BLE001 – der Abgleich läuft jede Minute noch einmal
                _LOGGER.warning("Fälligkeiten nicht abgeglichen", exc_info=True)

    from homeassistant.const import EVENT_CALL_SERVICE

    return hass.bus.async_listen(EVENT_CALL_SERVICE, _on_call)
