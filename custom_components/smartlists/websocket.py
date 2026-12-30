"""WebSocket-Befehle für die Lovelace-Karte (und später die App).

Alle Befehle beginnen mit "smartlists/". Lesen darf jeder angemeldete HA-Benutzer, Ändern der
Tag-Regeln und Vergessen gelernter Stichwörter nur Administratoren.

Die Befehle selbst stehen nach Bereich getrennt in ws_*.py; hier werden sie nur angemeldet.
"""

from __future__ import annotations

from functools import wraps
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
from .texts import LANGUAGES, USER_LANGUAGE
from .ws_common import API_VERSION, async_reset  # noqa: F401 – von außen verwendet (config_flow, App)
from .ws_core import (
    ws_config,
    ws_set_features,
    ws_suggest,
    ws_describe,
    ws_set_category,
    ws_learned,
    ws_forget,
    ws_set_tag_rules,
    ws_user_settings,
    ws_set_user_settings,
    ws_info,
)
from .ws_lists import (
    ws_get_list,
    ws_lists,
    ws_add_item,
    ws_update_item,
    ws_remove_items,
    ws_clear_expired_offers,
    ws_set_item_marks,
    ws_offers,
    ws_clear_completed,
    ws_move_item,
    ws_register_device,
    ws_devices,
    ws_remove_device,
)
from .ws_home import (
    ws_shopping,
    ws_due,
    ws_export,
    ws_import,
    ws_automation,
    ws_set_automation,
)
from .ws_own import (
    ws_users,
    ws_create_list,
    ws_share,
    ws_set_owner,
    ws_set_labels,
    ws_delete_list,
    ws_install_sentences,
)
from .ws_data import (
    ws_app_backup_save,
    ws_app_backups,
    ws_app_backup_get,
    ws_app_backup_delete,
    ws_packs,
    ws_pack_upload,
    ws_pack_delete,
    ws_pack_set_active,
    ws_pack_export,
    ws_notes,
    ws_set_notes,
    ws_pack_create,
    ws_pack_terms,
    ws_pack_update,
    ws_stores,
    ws_favorite_store,
    ws_set_store_zone,
    ws_appearance,
    ws_set_appearance,
    ws_app_lists,
    ws_connect_app_list,
)
from .ws_prices import (
    ws_store_order,
    ws_set_price,
    ws_price_history,
    ws_watch,
    ws_watch_set,
    ws_categorize,
    ws_watch_sources,
    ws_offer_prices,
    ws_expenses,
    ws_templates,
    ws_save_template,
    ws_delete_template,
    ws_add_template,
    ws_stats,
)
from .ws_share import (
    ws_share_links,
    ws_share_create,
    ws_share_pending,
    ws_share_public,
    ws_set_share_public,
    ws_share_update,
    ws_share_revoke,
    ws_notify,
    ws_set_notify,
    ws_notify_test,
    ws_barcode,
    ws_subscribe,
)
from .ws_more import (
    ws_expense_entries,
    ws_delete_expense,
    ws_delete_expenses,
    ws_backup_create,
    ws_export_todo,
    ws_problems,
    ws_reset_stats,
    ws_reset_frequent,
    ws_forget_history,
    ws_create_notes,
    ws_finish_shopping,
    ws_set_rights,
    ws_share_links_all,
    ws_set_list_settings,
    ws_setup,
    ws_mealplan,
    ws_set_meals,
    ws_add_meals,
    ws_mealie_status,
    ws_mealie_import,
    ws_item_history,
    ws_reset,
    ws_migrate_candidates,
    ws_migrate,
)


def _in_user_language(handler: Any) -> Any:
    """Meldungen in der Sprache, die der Benutzer in SmartLists gewählt hat (sonst der von Home Assistant)."""

    @wraps(handler)
    def run(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
        learning = hass.data.get(DOMAIN, {}).get("learning")
        chosen = (learning.users.get(getattr(connection.user, "id", None)) or {}).get("ui_language") if learning is not None else None
        token = USER_LANGUAGE.set(chosen if chosen in LANGUAGES else None)
        try:
            handler(hass, connection, msg)
        finally:
            USER_LANGUAGE.reset(token)

    return run


@callback
def async_register(hass: HomeAssistant) -> None:
    for handler in (
        ws_info,
        ws_config,
        ws_suggest,
        ws_describe,
        ws_set_category,
        ws_learned,
        ws_forget,
        ws_set_tag_rules,
        ws_user_settings,
        ws_set_user_settings,
        ws_register_device,
        ws_devices,
        ws_remove_device,
        ws_users,
        ws_create_list,
        ws_share,
        ws_set_owner,
        ws_set_labels,
        ws_delete_list,
        ws_install_sentences,
        ws_shopping,
        ws_due,
        ws_subscribe,
        ws_reset,
        ws_migrate_candidates,
        ws_migrate,
        ws_mealplan,
        ws_set_meals,
        ws_add_meals,
        ws_mealie_status,
        ws_mealie_import,
        ws_item_history,
        ws_setup,
        ws_set_features,
        ws_set_rights,
        ws_share_links_all,
        ws_set_list_settings,
        ws_finish_shopping,
        ws_expense_entries,
        ws_delete_expense,
        ws_delete_expenses,
        ws_backup_create,
        ws_export_todo,
        ws_problems,
        ws_reset_stats,
        ws_reset_frequent,
        ws_forget_history,
        ws_create_notes,
        ws_store_order,
        ws_set_price,
        ws_price_history,
        ws_watch,
        ws_watch_set,
        ws_categorize,
        ws_watch_sources,
        ws_offer_prices,
        ws_expenses,
        ws_templates,
        ws_save_template,
        ws_delete_template,
        ws_add_template,
        ws_stats,
        ws_share_links,
        ws_share_create,
        ws_share_revoke,
        ws_share_update,
        ws_share_pending,
        ws_share_public,
        ws_set_share_public,
        ws_notify,
        ws_set_notify,
        ws_notify_test,
        ws_barcode,
        ws_app_lists,
        ws_connect_app_list,
        ws_appearance,
        ws_set_appearance,
        ws_stores,
        ws_favorite_store,
        ws_set_store_zone,
        ws_notes,
        ws_set_notes,
        ws_pack_create,
        ws_pack_terms,
        ws_pack_update,
        ws_packs,
        ws_pack_upload,
        ws_pack_delete,
        ws_pack_set_active,
        ws_pack_export,
        ws_app_backup_save,
        ws_app_backups,
        ws_app_backup_get,
        ws_app_backup_delete,
        ws_export,
        ws_import,
        ws_automation,
        ws_set_automation,
        ws_get_list,
        ws_lists,
        ws_add_item,
        ws_update_item,
        ws_remove_items,
        ws_clear_completed,
        ws_clear_expired_offers,
        ws_set_item_marks,
        ws_offers,
        ws_move_item,
    ):
        websocket_api.async_register_command(hass, _in_user_language(handler))
