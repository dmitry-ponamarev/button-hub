"""Sidebar panel and WebSocket API of the Button Hub integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Final

import voluptuous as vol
from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN, EVENT_DOMAIN, PANEL_ELEMENT, PANEL_FILENAME, PANEL_ICON, PANEL_TITLE, PANEL_URL_PATH
from .copying import async_copy_rules
from .hub import async_get_hub, build_snapshot, rule_payload
from .models import Rule, RuleValidationError

_LOGGER = logging.getLogger(__name__)

DATA_PANEL: Final = f"{DOMAIN}_panel"
PANEL_DIR: Final = Path(__file__).parent / "panel"

ERR_NOT_LOADED: Final = "not_loaded"
ERR_INVALID_ENTITY: Final = "invalid_entity"
ERR_INVALID_RULE: Final = "invalid_rule"
ERR_NOT_FOUND: Final = "not_found"


def _panel_js_url(version: str) -> str:
    """Return the URL of the panel bundle."""
    return f"/{PANEL_URL_PATH}/{PANEL_FILENAME}?v={version}"


async def async_register_panel(hass: HomeAssistant) -> None:
    """Register the sidebar panel, its static files and the WebSocket commands."""
    if hass.data.get(DATA_PANEL):
        return

    integration = await async_get_integration(hass, DOMAIN)
    version = str(integration.version or "0")

    await hass.http.async_register_static_paths([StaticPathConfig(f"/{PANEL_URL_PATH}", str(PANEL_DIR), True)])
    frontend.async_register_built_in_panel(
        hass,
        DOMAIN,
        PANEL_TITLE,
        PANEL_ICON,
        PANEL_URL_PATH,
        {"_panel_custom": {"name": PANEL_ELEMENT, "embed_iframe": False, "trust_external": False}},
        # Rules can carry codes and tokens in the data of their actions.
        require_admin=True,
    )
    frontend.add_extra_js_url(hass, _panel_js_url(version))

    for command in (ws_list_rules, ws_capture, ws_simulate, ws_save_rule, ws_delete_rule, ws_copy_rules):
        websocket_api.async_register_command(hass, command)

    hass.data[DATA_PANEL] = version


@callback
def async_unregister_panel(hass: HomeAssistant) -> None:
    """Remove the sidebar panel and the WebSocket commands."""
    if (version := hass.data.pop(DATA_PANEL, None)) is None:
        return
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    frontend.remove_extra_js_url(hass, _panel_js_url(version))
    # Home Assistant 2025.1 has no async_unregister_command: drop the handlers.
    handlers: dict[str, Any] | None = hass.data.get(websocket_api.DOMAIN)
    if handlers:
        for command in (ws_list_rules, ws_capture, ws_simulate, ws_save_rule, ws_delete_rule, ws_copy_rules):
            handlers.pop(command._ws_command, None)


@websocket_api.websocket_command({"type": "button_hub/rules"})
@websocket_api.require_admin
@callback
def ws_list_rules(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Return the rules, the remotes and the current settings."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return
    connection.send_result(msg["id"], build_snapshot(hass, hub))


@websocket_api.websocket_command({"type": "button_hub/capture"})
@websocket_api.require_admin
@callback
def ws_capture(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Subscribe to the presses seen by the hub."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return

    @callback
    def forward(message: dict[str, Any]) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], message))

    connection.subscriptions[msg["id"]] = hub.engine.async_subscribe_capture(forward)
    connection.send_result(
        msg["id"],
        {"enabled": hub.engine.capture_enabled, "events": hub.engine.recent_events},
    )


@websocket_api.websocket_command(
    {
        "type": "button_hub/simulate",
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("event_type"): cv.string,
        vol.Optional("press_count"): vol.Coerce(int),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_simulate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Report what a gesture would do without running it."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return
    result = await hub.engine.async_simulate(msg["entity_id"], msg["event_type"], msg.get("press_count"))
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({"type": "button_hub/rule/save", vol.Required("rule"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save_rule(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Create or update a rule."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return

    raw = dict(msg["rule"])
    entity_id = raw.get("entity_id")
    entry = er.async_get(hass).async_get(entity_id) if isinstance(entity_id, str) else None
    if entry is None or entry.domain != EVENT_DOMAIN:
        connection.send_error(msg["id"], ERR_INVALID_ENTITY, f"{entity_id} is not a known event entity")
        return
    raw["device_id"] = entry.device_id
    raw["entity_unique_id"] = entry.unique_id

    try:
        rule = Rule.from_dict(raw)
    except RuleValidationError as err:
        connection.send_error(msg["id"], ERR_INVALID_RULE, str(err))
        return

    if hub.store.get(rule.id) is None:
        await hub.store.async_add(rule)
    else:
        await hub.store.async_update(rule)
    await hub.engine.async_reload_rules()
    connection.send_result(msg["id"], {"rule": rule_payload(rule)})


@websocket_api.websocket_command({"type": "button_hub/rule/delete", vol.Required("rule_id"): cv.string})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_delete_rule(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete a rule."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return
    deleted = await hub.store.async_remove(msg["rule_id"])
    if deleted:
        await hub.engine.async_reload_rules()
    connection.send_result(msg["id"], {"deleted": deleted})


@websocket_api.websocket_command(
    {
        "type": "button_hub/rule/copy",
        vol.Required("rule_ids"): vol.All([cv.string], vol.Length(min=1)),
        vol.Required("entity_ids"): vol.All([cv.entity_id], vol.Length(min=1)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_copy_rules(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Copy rules to the same buttons on other remotes."""
    if (hub := async_get_hub(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "Button Hub is not loaded")
        return

    source_rules = [rule for rule in (hub.store.get(rule_id) for rule_id in msg["rule_ids"]) if rule is not None]
    if not source_rules:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "None of the rules exists")
        return

    result = await async_copy_rules(hass, hub.store, source_rules, msg["entity_ids"])
    if result.created:
        await hub.engine.async_reload_rules()
    connection.send_result(msg["id"], result.to_dict())
