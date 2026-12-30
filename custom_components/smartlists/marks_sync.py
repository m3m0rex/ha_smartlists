"""Fälligkeiten mit dem abgleichen, was wirklich auf den Listen steht.

Fälligkeit und Stern merkt sich SmartLists selbst (extras.item_marks). Wird ein Eintrag außerhalb von SmartLists
abgehakt oder gelöscht (To-do-Ansicht von Home Assistant, Sprache, App des Listen-Anbieters), erfährt es davon nichts –
der Eintrag zählte weiter als fällig. Deshalb wird nach jeder Änderung und einmal in der Minute nachgesehen.

Zwei Blicke im Abstand von PAUSE Sekunden, gehandelt wird nur, wenn beide dasselbe zeigen: SmartLists merkt sich ein
Häkchen kurz, bevor es auf der Liste steht. Nicht (mehr) gefundene Einträge werden nur ausgeblendet („gone“), nicht
gelöscht – eine Liste kann nach einer Störung kurz leer sein.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.core import Event, HomeAssistant

from .const import DOMAIN, MODE_LOCAL

_LOGGER = logging.getLogger(__name__)
PAUSE = 3.0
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
            continue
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


async def async_sync(hass: HomeAssistant) -> int:
    """Abgleichen. Liefert, wie viele Einträge nachgezogen wurden."""
    extras = hass.data.get(DOMAIN, {}).get("extras")
    lock: asyncio.Lock = hass.data.setdefault(_LOCK, asyncio.Lock())
    if extras is None or not extras.item_marks:
        return 0
    async with lock:
        first = await _look(hass, extras)
        if not first:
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
            else:
                await async_follow(hass, extras, entity_id, uid, what == "done")
            n += 1
        return n


def async_setup(hass: HomeAssistant):
    waiting = False

    async def _on_call(event: Event) -> None:
        nonlocal waiting
        if event.data.get("domain") == "todo" and event.data.get("service") in SERVICES and not waiting:
            waiting = True  # viele Änderungen kurz hintereinander: ein Abgleich
            try:
                await asyncio.sleep(0.5)  # erst ausführen lassen
            finally:
                waiting = False
            try:
                await async_sync(hass)
            except Exception:  # noqa: BLE001 – der Abgleich läuft jede Minute noch einmal
                _LOGGER.warning("Fälligkeiten nicht abgeglichen", exc_info=True)

    from homeassistant.const import EVENT_CALL_SERVICE

    return hass.bus.async_listen(EVENT_CALL_SERVICE, _on_call)
