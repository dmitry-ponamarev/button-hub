"""Sidebar panel, static files and the WebSocket API (plan 18)."""

from __future__ import annotations

from typing import Any

from homeassistant.components import frontend, websocket_api
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.const import (
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_FILENAME,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
)
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_remote, fire


async def send(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    """Send a WebSocket command and return the answer."""
    await client.send_json(message)
    return await client.receive_json()


async def test_panel_is_registered(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The sidebar panel is registered as a custom element with its bundle."""
    panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
    assert panel.component_name == DOMAIN
    assert panel.sidebar_title == PANEL_TITLE
    assert panel.sidebar_icon == PANEL_ICON
    assert panel.require_admin is True
    assert panel.config["_panel_custom"]["name"] == PANEL_ELEMENT

    extra_js = hass.data[frontend.DATA_EXTRA_MODULE_URL].urls
    assert any(url.startswith(f"/{PANEL_URL_PATH}/{PANEL_FILENAME}?v=") for url in extra_js)


async def test_panel_bundle_is_served(hass: HomeAssistant, hub: MockConfigEntry, hass_client) -> None:
    """The committed bundle is served with 200 as a JavaScript module."""
    client = await hass_client()
    response = await client.get(f"/{PANEL_URL_PATH}/{PANEL_FILENAME}")
    assert response.status == 200
    body = await response.text()
    assert PANEL_ELEMENT in body
    assert "button_hub/rules" in body

    missing = await client.get(f"/{PANEL_URL_PATH}/missing.js")
    assert missing.status == 404


async def test_ws_rules(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """The rules command answers with the rules, the remotes and the settings."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    rule = await add_rule(hass, hub, hall["Button 1"], "double", press_count=2, name="Hall double")
    await add_rule(hass, hub, "event.gone", "single", name="Orphan")

    client = await hass_ws_client(hass)
    response = await send(client, {"id": 1, "type": "button_hub/rules"})

    assert response["success"] is True
    result = response["result"]
    assert {item["id"] for item in result["rules"]} == {rule.id, result["orphans"][0]["id"]}
    assert result["orphans"][0]["entity_id"] == "event.gone"
    assert result["conflicts"] == []
    assert result["settings"] == {"debounce_ms": 300, "resolution_ms": 500, "observer": False}
    assert result["capture_enabled"] is False

    switch = result["switches"][0]
    assert switch["name"] == "Hall"
    assert switch["has_yaml_automation"] is False
    entity = switch["entities"][0]
    assert entity["entity_id"] == hall["Button 1"]
    assert entity["label"] == "button 1"
    assert entity["rule_count"] == 1
    assert [option["gesture"] for option in entity["gestures"]][:5] == ["single", "double", "triple", "long", "release"]

    stored = next(item for item in result["rules"] if item["id"] == rule.id)
    assert stored["label"] == "Hall double"
    assert stored["press_count"] == 2


async def test_ws_capture_subscription(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """The capture command subscribes to the presses seen by the hub."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = hall["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", name="Hall single")
    engine = hub.runtime_data.engine

    client = await hass_ws_client(hass)
    response = await send(client, {"id": 1, "type": "button_hub/capture"})
    assert response["success"] is True
    assert response["result"] == {"enabled": True, "events": []}
    assert engine.capture_enabled is True

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    message = await client.receive_json()
    assert message["id"] == 1
    assert message["type"] == "event"
    event = message["event"]
    assert event["kind"] == "event"
    assert event["entity_id"] == entity_id
    assert event["event_type"] == "single"
    assert event["gesture"] == "single"
    assert event["matched"] == [rule.id]
    assert event["executed"] == [rule.id]
    assert event["ignored"] is False and event["suppressed"] is False

    fire(hass, entity_id, "press_start")
    await hass.async_block_till_done()
    ignored = (await client.receive_json())["event"]
    assert ignored["gesture"] is None
    assert ignored["ignored"] is True

    # Closing the connection ends the subscription and the capture.
    await client.close()
    await hass.async_block_till_done()
    assert engine.capture_enabled is False


async def test_ws_simulate(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """An admin can simulate a gesture through the WebSocket API."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = hall["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "double", name="Hall double")

    client = await hass_ws_client(hass)
    response = await send(
        client, {"id": 1, "type": "button_hub/simulate", "entity_id": entity_id, "event_type": "multi_press", "press_count": 2}
    )

    assert response["success"] is True
    assert response["result"]["gesture"] == "double"
    assert [match["rule_id"] for match in response["result"]["matches"]] == [rule.id]


async def test_ws_commands_require_admin(
    hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client, hass_read_only_access_token: str
) -> None:
    """A normal user cannot read the rules, simulate, write or capture."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, hall["Button 1"], "single")

    client = await hass_ws_client(hass, hass_read_only_access_token)
    for message in (
        {"id": 1, "type": "button_hub/rules"},
        {"id": 2, "type": "button_hub/capture"},
        {"id": 3, "type": "button_hub/simulate", "entity_id": hall["Button 1"], "event_type": "single"},
        {"id": 4, "type": "button_hub/rule/save", "rule": {"entity_id": hall["Button 1"], "gesture": "single"}},
        {"id": 5, "type": "button_hub/rule/delete", "rule_id": rule.id},
        {"id": 6, "type": "button_hub/rule/copy", "rule_ids": [rule.id], "entity_ids": [hall["Button 1"]]},
    ):
        response = await send(client, message)
        assert response["success"] is False, message["type"]
        assert response["error"]["code"] == "unauthorized"

    assert hub.runtime_data.store.get(rule.id) is not None
    assert hub.runtime_data.engine.capture_enabled is False


async def test_ws_save_and_delete_rule(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """Rules can be created, updated and deleted from the panel."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = hall["Button 1"]
    client = await hass_ws_client(hass)

    response = await send(
        client,
        {
            "id": 1,
            "type": "button_hub/rule/save",
            "rule": {
                "entity_id": entity_id,
                "gesture": "double",
                "name": "From the panel",
                "actions": [{"action": "test.run", "target": {"entity_id": "light.hall"}}],
                "mode": "restart",
            },
        },
    )
    assert response["success"] is True
    created = response["result"]["rule"]
    assert created["label"] == "From the panel"
    assert created["device_id"] is not None
    assert created["entity_unique_id"] is not None
    assert created["press_count"] is None
    assert hub.runtime_data.store.get(created["id"]).mode == "restart"

    # Updating keeps the id.
    response = await send(
        client,
        {"id": 2, "type": "button_hub/rule/save", "rule": {**created, "name": "Renamed", "gesture": "long"}},
    )
    assert response["success"] is True
    assert len(hub.runtime_data.store.rules) == 1
    assert hub.runtime_data.store.get(created["id"]).name == "Renamed"
    assert hub.runtime_data.store.get(created["id"]).gesture == "long"

    response = await send(client, {"id": 3, "type": "button_hub/rule/delete", "rule_id": created["id"]})
    assert response["result"] == {"deleted": True}
    assert hub.runtime_data.store.rules == []

    response = await send(client, {"id": 4, "type": "button_hub/rule/delete", "rule_id": created["id"]})
    assert response["result"] == {"deleted": False}


async def test_ws_save_rejects_invalid_rules(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """Unknown entities and unknown gestures are refused."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    client = await hass_ws_client(hass)

    response = await send(
        client, {"id": 1, "type": "button_hub/rule/save", "rule": {"entity_id": "event.missing", "gesture": "single"}}
    )
    assert response["success"] is False
    assert response["error"]["code"] == "invalid_entity"

    response = await send(
        client, {"id": 2, "type": "button_hub/rule/save", "rule": {"entity_id": hall["Button 1"], "gesture": "quadruple"}}
    )
    assert response["success"] is False
    assert response["error"]["code"] == "invalid_rule"
    assert hub.runtime_data.store.rules == []


async def test_ws_copy_rules(hass: HomeAssistant, hub: MockConfigEntry, hass_ws_client) -> None:
    """The panel copies a rule to the same button on another remote."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": ZHA_EVENT_TYPES})
    rule = await add_rule(hass, hub, hall["Button 1"], "single", name="Hall: single")
    client = await hass_ws_client(hass)

    response = await send(
        client,
        {
            "id": 1,
            "type": "button_hub/rule/copy",
            "rule_ids": [rule.id],
            "entity_ids": [kitchen["Button 1"], hall["Button 2"]],
        },
    )

    assert response["success"] is True
    assert [item["entity_id"] for item in response["result"]["created"]] == [kitchen["Button 1"]]
    assert response["result"]["skipped"] == [
        {"rule_id": rule.id, "entity_id": hall["Button 2"], "reason": "label_mismatch"}
    ]
    assert len(hub.runtime_data.store.rules) == 2

    response = await send(
        client, {"id": 2, "type": "button_hub/rule/copy", "rule_ids": ["missing"], "entity_ids": [kitchen["Button 1"]]}
    )
    assert response["success"] is False
    assert response["error"]["code"] == "not_found"


async def test_unload_removes_panel_and_commands(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Unloading the hub removes the panel, the WebSocket commands and the services."""
    assert "button_hub/rules" in hass.data[websocket_api.DOMAIN]
    engine = hub.runtime_data.engine

    assert await hass.config_entries.async_unload(hub.entry_id)
    await hass.async_block_till_done()

    assert PANEL_URL_PATH not in hass.data[frontend.DATA_PANELS]
    assert not any(PANEL_FILENAME in url for url in hass.data[frontend.DATA_EXTRA_MODULE_URL].urls)
    assert "button_hub/rules" not in hass.data[websocket_api.DOMAIN]
    assert not hass.services.has_service(DOMAIN, "reload")
    assert engine.started is False
