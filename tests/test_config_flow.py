"""Config flow and the options flow menu."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.button_hub.const import DOMAIN, INTEGRATION_NAME
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_remote, fire


async def open_menu(hass: HomeAssistant, hub: MockConfigEntry) -> str:
    """Open the options flow and return its id."""
    result = await hass.config_entries.options.async_init(hub.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "init"
    assert result["menu_options"] == ["rules", "add_rule", "copy_device", "switches", "settings"]
    return result["flow_id"]


async def choose(hass: HomeAssistant, hub: MockConfigEntry, flow_id: str, option: str) -> dict[str, Any]:
    """Pick an entry of the current menu."""
    return await hass.config_entries.options.async_configure(flow_id, {"next_step_id": option})


def actions_input(**changes: Any) -> dict[str, Any]:
    """Return valid input for the actions step."""
    data = {
        "actions": [{"action": "test.run", "data": {"x": 1}}],
        "conditions": [],
        "mode": "single",
        "max_exceeded": "SILENT",
        "name": "",
        "enabled": True,
    }
    data.update(changes)
    return data


async def test_user_flow_creates_the_single_hub(hass: HomeAssistant) -> None:
    """The config flow creates one entry; a second attempt is refused."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == INTEGRATION_NAME
    assert result["data"] == {}

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_add_rule(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """A rule added through the menu is stored, bound to the device and runs."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]

    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "add_rule")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "entity"

    result = await hass.config_entries.options.async_configure(flow_id, {"entity_id": entity_id})
    assert result["step_id"] == "gesture"
    assert result["description_placeholders"]["event_types"].startswith("press_start")

    result = await hass.config_entries.options.async_configure(flow_id, {"gesture": "double", "press_count": 2})
    assert result["step_id"] == "actions"

    result = await hass.config_entries.options.async_configure(
        flow_id,
        actions_input(mode="restart", max_exceeded="WARNING", name="Hall double"),
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY

    rules = hub.runtime_data.store.rules
    assert len(rules) == 1
    rule = rules[0]
    assert rule.entity_id == entity_id
    assert rule.device_id is not None
    assert rule.entity_unique_id is not None
    assert (rule.gesture, rule.press_count) == ("double", 2)
    assert rule.mode == "restart"
    assert rule.max_exceeded == "WARNING"
    assert rule.name == "Hall double"
    assert rule.enabled is True

    # The engine was rebuilt: the new rule runs.
    fire(hass, entity_id, "multi_press", 2)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert [call.data["x"] for call in calls] == [1]


async def test_add_rule_without_press_count(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The press count is optional."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "add_rule")
    await hass.config_entries.options.async_configure(flow_id, {"entity_id": buttons["Button 1"]})
    await hass.config_entries.options.async_configure(flow_id, {"gesture": "single"})
    result = await hass.config_entries.options.async_configure(flow_id, actions_input())
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert hub.runtime_data.store.rules[0].press_count is None


async def test_add_rule_rejects_an_unknown_entity(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Only existing event entities can carry a rule."""
    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "add_rule")
    result = await hass.config_entries.options.async_configure(flow_id, {"entity_id": "event.missing"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "entity"
    assert result["errors"] == {"entity_id": "unknown_entity"}
    assert hub.runtime_data.store.rules == []


async def test_add_rule_needs_an_action(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A rule without actions is refused."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "add_rule")
    await hass.config_entries.options.async_configure(flow_id, {"entity_id": buttons["Button 1"]})
    await hass.config_entries.options.async_configure(flow_id, {"gesture": "single"})
    result = await hass.config_entries.options.async_configure(flow_id, actions_input(actions=[]))
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "actions"
    assert result["errors"] == {"actions": "no_actions"}
    assert hub.runtime_data.store.rules == []


async def test_rules_menu_without_rules(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """With no rules the list explains itself and then aborts."""
    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "rules")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "rules"
    result = await hass.config_entries.options.async_configure(flow_id, {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_rules"


async def test_toggle_rule(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The rule menu switches a rule off."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "rules")
    assert result["step_id"] == "rules"
    result = await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "rule"
    assert result["menu_options"] == ["edit", "toggle", "duplicate", "copy_to", "delete"]

    result = await choose(hass, hub, flow_id, "toggle")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert hub.runtime_data.store.get(rule.id).enabled is False


async def test_duplicate_rule(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Duplicating creates a second rule on the same button."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "rules")
    await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    result = await choose(hass, hub, flow_id, "duplicate")
    assert result["type"] is FlowResultType.CREATE_ENTRY

    rules = hub.runtime_data.store.rules
    assert len(rules) == 2
    copy = next(item for item in rules if item.id != rule.id)
    assert copy.entity_id == rule.entity_id
    assert copy.gesture == rule.gesture
    assert copy.actions == rule.actions
    assert copy.name == "Hall single #2"


async def test_delete_rule(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Deleting asks for a confirmation and then removes the rule."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "rules")
    await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    result = await choose(hass, hub, flow_id, "delete")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "delete"
    assert result["description_placeholders"] == {"rule": "Hall single"}
    assert hub.runtime_data.store.get(rule.id) is not None

    result = await hass.config_entries.options.async_configure(flow_id, {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert hub.runtime_data.store.rules == []


async def test_edit_rule(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Editing keeps the id and applies the new gesture, actions and name."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", name="Old name", actions=[{"action": "test.run"}])

    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "rules")
    await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    result = await choose(hass, hub, flow_id, "edit")
    assert result["step_id"] == "entity"

    result = await hass.config_entries.options.async_configure(flow_id, {"entity_id": entity_id})
    assert result["step_id"] == "gesture"
    result = await hass.config_entries.options.async_configure(flow_id, {"gesture": "long"})
    assert result["step_id"] == "actions"
    result = await hass.config_entries.options.async_configure(
        flow_id, actions_input(name="New name", actions=[{"action": "test.run", "data": {"y": 2}}], enabled=False)
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY

    rules = hub.runtime_data.store.rules
    assert len(rules) == 1
    updated = rules[0]
    assert updated.id == rule.id
    assert updated.gesture == "long"
    assert updated.name == "New name"
    assert updated.actions == [{"action": "test.run", "data": {"y": 2}}]
    assert updated.enabled is False


async def test_copy_rule_to_other_remotes(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The rule is copied to the same button on another remote."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": ZHA_EVENT_TYPES})
    rule = await add_rule(hass, hub, hall["Button 1"], "double", name="Hall: double")

    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "rules")
    await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    result = await choose(hass, hub, flow_id, "copy_to")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "copy_to"
    assert result["description_placeholders"] == {"rules": "1", "targets": "1"}

    result = await hass.config_entries.options.async_configure(flow_id, {"entity_id": [kitchen["Button 1"]]})
    assert result["step_id"] == "copy_result"
    assert result["description_placeholders"]["created"] == "1"
    assert result["description_placeholders"]["skipped"] == "0"
    result = await hass.config_entries.options.async_configure(flow_id, {})
    assert result["type"] is FlowResultType.CREATE_ENTRY

    copy = next(item for item in hub.runtime_data.store.rules if item.id != rule.id)
    assert copy.entity_id == kitchen["Button 1"]
    assert copy.name == "Kitchen: double"


async def test_copy_without_targets(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A single remote has nowhere to copy to."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    rule = await add_rule(hass, hub, hall["Button 1"], "single")

    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "rules")
    await hass.config_entries.options.async_configure(flow_id, {"rule_id": rule.id})
    result = await choose(hass, hub, flow_id, "copy_to")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_copy_targets"


async def test_copy_a_whole_remote(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """All rules of one remote are copied to the same buttons on another."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    await add_rule(hass, hub, hall["Button 1"], "single", name="One")
    await add_rule(hass, hub, hall["Button 2"], "double", name="Two")

    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "copy_device")
    assert result["step_id"] == "copy_device"
    result = await hass.config_entries.options.async_configure(flow_id, {"entity_id": hall["Button 1"]})
    assert result["step_id"] == "copy_device_targets"
    assert result["description_placeholders"] == {"rules": "2", "targets": "2"}

    result = await hass.config_entries.options.async_configure(
        flow_id, {"entity_id": [kitchen["Button 1"], kitchen["Button 2"]]}
    )
    assert result["step_id"] == "copy_result"
    assert result["description_placeholders"]["created"] == "2"
    await hass.config_entries.options.async_configure(flow_id, {})

    created = {(item.entity_id, item.gesture, item.name) for item in hub.runtime_data.store.rules}
    assert created == {
        (hall["Button 1"], "single", "One"),
        (hall["Button 2"], "double", "Two"),
        (kitchen["Button 1"], "single", "Kitchen: One"),
        (kitchen["Button 2"], "double", "Kitchen: Two"),
    }


async def test_copy_a_remote_without_rules(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Nothing to copy from yet."""
    create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "copy_device")
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(flow_id, {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_source_rules"


async def test_switches_inventory(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The inventory shows the remotes with their gestures and rule counts."""
    device_id, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    await add_rule(hass, hub, hall["Button 1"], "single", name="Hall single")
    await add_rule(hass, hub, "event.gone", "single", name="Orphan")

    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "switches")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "switches"
    placeholders = result["description_placeholders"]
    assert placeholders["switches"] == "1"
    assert placeholders["buttons"] == "1"
    assert placeholders["rules"] == "2"
    assert placeholders["problems"] == "1"

    result = await hass.config_entries.options.async_configure(flow_id, {"switch": device_id})
    details = result["description_placeholders"]["details"]
    assert details.startswith("**Hall** (Acme Remote)")
    assert f"- {hall['Button 1']} — Hall Button 1: single, double, triple, long, release" in details
    assert details.endswith("· 1")

    result = await hass.config_entries.options.async_configure(flow_id, {"switch": "__orphans__"})
    assert result["description_placeholders"]["details"] == "- event.gone — Orphan"

    hass.config_entries.options.async_abort(flow_id)


async def test_switches_inventory_without_remotes(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """An empty inventory is still a valid page."""
    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "switches")
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"]["switches"] == "0"
    hass.config_entries.options.async_abort(flow_id)


async def test_settings_are_applied(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Saving the settings updates the options and the engine."""
    flow_id = await open_menu(hass, hub)
    result = await choose(hass, hub, flow_id, "settings")
    assert result["step_id"] == "settings"

    result = await hass.config_entries.options.async_configure(
        flow_id,
        {"debounce_ms": 100, "resolution_ms": 0, "observer": True, "default_max_exceeded": "WARNING"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert dict(hub.options) == {
        "debounce_ms": 100,
        "resolution_ms": 0,
        "observer": True,
        "default_max_exceeded": "WARNING",
    }
    settings = hub.runtime_data.engine.settings
    assert (settings.debounce_ms, settings.resolution_ms, settings.observer) == (100, 0, True)

    # The new default log level is offered for the next rule.
    flow_id = await open_menu(hass, hub)
    await choose(hass, hub, flow_id, "add_rule")
    entity_id = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")[1]["Button 1"]
    await hass.config_entries.options.async_configure(flow_id, {"entity_id": entity_id})
    await hass.config_entries.options.async_configure(flow_id, {"gesture": "single"})
    result = await hass.config_entries.options.async_configure(flow_id, actions_input(max_exceeded="SILENT"))
    assert result["type"] is FlowResultType.CREATE_ENTRY
