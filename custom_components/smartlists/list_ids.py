"""Einstellungen gehören zur Liste, nicht zu ihrem Namen.

Gemerkt wird alles je Liste unter ihrer Entitäts-ID (`todo.einkauf`). Die entsteht aus dem Namen: Wer eine Liste löscht
und eine neue gleichen Namens anlegt, bekommt dieselbe ID – und erbte bisher Einstellungen, Preise und „Häufig gekauft“
der alten. Deshalb steht hier zu jeder Entitäts-ID die feste Kennung der Liste (Plattform + unique_id):

- andere Kennung unter derselben ID → neue Liste: alles Gemerkte der alten fällt weg
- Entitäts-ID in Home Assistant geändert, Kennung gleich → das Gemerkte zieht mit

Beim Löschen selbst passiert nichts: Kommt dieselbe Liste wieder (Integration neu eingerichtet), ist alles noch da.
Listen ohne unique_id kennt das Register von Home Assistant nicht – für sie bleibt es bei der Entitäts-ID.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
GONE = "-"  # beim Start ohne Liste vorgefunden: gehört zu einer früher gelöschten


def ident(entry: Any) -> str:
    return f"{entry.platform}:{entry.unique_id}"


@callback
def bind(hass: HomeAssistant, entity_id: str, key: str) -> bool:
    """Kennung der Liste unter dieser Entitäts-ID festhalten. True: es ist eine andere Liste als bisher."""
    extras = hass.data[DOMAIN]["extras"]
    known = extras.list_ids.get(entity_id)
    if known == key:
        return False
    if known is not None:
        extras.forget_list(entity_id)
        learning, log = hass.data[DOMAIN].get("learning"), hass.data[DOMAIN].get("itemlog")
        if learning is not None:
            learning.reset_frequent({entity_id})
        if log is not None:
            log.forget(entity_id)
        _LOGGER.info("SmartLists: %s ist eine neue Liste – Einstellungen der früheren gleichen Namens verworfen", entity_id)
    extras.set_list_id(entity_id, key)
    return known is not None


@callback
def async_bind_all(hass: HomeAssistant) -> None:
    """Beim Start: alle Listen eintragen. Gemerktes ohne Liste gehört zu einer gelöschten."""
    extras = hass.data[DOMAIN]["extras"]
    registry = er.async_get(hass)
    lists = {e.entity_id: ident(e) for e in registry.entities.values() if e.domain == "todo"}
    for entity_id, key in lists.items():
        bind(hass, entity_id, key)
    for entity_id in extras.remembered_lists():
        if entity_id not in lists and entity_id not in extras.list_ids and hass.states.get(entity_id) is None:
            extras.set_list_id(entity_id, GONE)


@callback
def async_setup(hass: HomeAssistant) -> None:
    @callback
    def _changed(event: Event) -> None:
        entity_id = str(event.data.get("entity_id") or "")
        if not entity_id.startswith("todo.") or event.data.get("action") not in ("create", "update"):
            return
        entry = er.async_get(hass).async_get(entity_id)
        if entry is None:
            return
        old = event.data.get("old_entity_id")
        if old and old != entity_id:
            hass.data[DOMAIN]["extras"].rename_list(str(old), entity_id)
        bind(hass, entity_id, ident(entry))

    hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _changed)
