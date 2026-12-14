"""Setup, unload, broken storage (plan 16) and diagnostics."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.const import DOMAIN, STORAGE_KEY, STORAGE_MINOR_VERSION, STORAGE_VERSION
from custom_components.button_hub.diagnostics import async_get_config_entry_diagnostics
from custom_components.button_hub.repairs import ISSUE_RULE_BROKEN, ISSUE_RULE_INVALID
from tests.helpers import Z2M_EVENT_TYPES, add_rule, create_remote


def stored(data: object) -> dict:
    """Return the on-disk shape of the store."""
    return {"version": STORAGE_VERSION, "minor_version": STORAGE_MINOR_VERSION, "key": STORAGE_KEY, "data": data}


async def setup_hub(hass: HomeAssistant) -> MockConfigEntry:
    """Create and set up a hub entry."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_with_broken_storage(hass: HomeAssistant, hass_storage: dict) -> None:
    """Plan 16: broken rules in the store do not stop the integration from starting."""
    hass_storage[STORAGE_KEY] = stored(
        {
            "rules": [
                {
                    "id": "ok",
                    "device_id": "d1",
                    "entity_id": "event.hall_button_1",
                    "gesture": "single",
                    "actions": [{"action": "test.run"}],
                },
                {"id": "no_entity", "gesture": "single"},
                {"id": "bad_gesture", "entity_id": "event.kitchen_button_1", "gesture": "quadruple"},
            ]
        }
    )

    entry = await setup_hub(hass)
    hub = entry.runtime_data

    assert [rule.id for rule in hub.store.rules] == ["ok"]
    assert [item["index"] for item in hub.store.quarantined] == [1, 2]
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, f"{ISSUE_RULE_BROKEN}_1") is not None
    assert registry.async_get_issue(DOMAIN, f"{ISSUE_RULE_BROKEN}_2") is not None
    assert hub.engine.started is True

    # Saving the rules drops the broken entries.
    await hub.store.async_save()
    assert len(hass_storage[STORAGE_KEY]["data"]["rules"]) == 1


async def test_rule_with_invalid_actions_is_reported(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A rule whose actions are not valid script syntax does not break the hub."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", actions=[{"unknown_action": True}])

    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_RULE_INVALID}_{rule.id.lower()}")
    assert issue is not None
    assert issue.translation_placeholders["rule"] == rule.label
    assert hub.runtime_data.engine.stats["active_rules"] == 0


async def test_unload_clears_issues_and_stops_the_engine(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Unloading leaves no issues behind."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, "event.gone", "single")
    assert ir.async_get(hass).issues
    engine = hub.runtime_data.engine

    assert await hass.config_entries.async_unload(hub.entry_id)
    await hass.async_block_till_done()

    assert [key for key in ir.async_get(hass).issues if key[0] == DOMAIN] == []
    assert engine.started is False


async def test_reload_keeps_the_rules(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Reloading the entry keeps the rules and starts the engine again."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()

    assert [item.id for item in hub.runtime_data.store.rules] == [rule.id]
    assert hub.runtime_data.engine.started is True
    assert hub.runtime_data.engine.stats["active_rules"] == 1


async def test_removing_the_entry_keeps_the_rules(hass: HomeAssistant, hub: MockConfigEntry, hass_storage: dict) -> None:
    """The rules live in a global store and survive removing the integration."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    await hass.config_entries.async_remove(hub.entry_id)
    await hass.async_block_till_done()

    assert [rule["name"] for rule in hass_storage[STORAGE_KEY]["data"]["rules"]] == ["Hall single"]


async def test_options_update_applies_settings(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Changing the options updates the engine without reloading the entry."""
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 50, "resolution_ms": 250, "observer": True})
    await hass.async_block_till_done()

    settings = hub.runtime_data.engine.settings
    assert (settings.debounce_ms, settings.resolution_ms, settings.observer) == (50, 250, True)
    assert hub.runtime_data.settings is settings

    # Nonsense values fall back to the defaults and stay within the range.
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": "fast", "resolution_ms": 99999})
    await hass.async_block_till_done()
    settings = hub.runtime_data.engine.settings
    assert (settings.debounce_ms, settings.resolution_ms, settings.observer) == (300, 5000, False)


async def test_diagnostics(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Diagnostics describe the hub without leaking action payloads."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(
        hass,
        hub,
        buttons["Button 1"],
        "single",
        name="Hall single",
        actions=[{"action": "test.run", "data": {"token": "secret-value"}}],
    )
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 100})
    await hass.async_block_till_done()

    diagnostics = await async_get_config_entry_diagnostics(hass, hub)

    assert diagnostics["settings"] == {"debounce_ms": 100, "resolution_ms": 500, "observer": False}
    assert diagnostics["rules"] == [
        {
            "id": rule.id,
            "label": "Hall single",
            "entity_id": buttons["Button 1"],
            "device_id": rule.device_id,
            "gesture": "single",
            "press_count": None,
            "enabled": True,
            "mode": "single",
            "max_exceeded": "SILENT",
            "action_count": 1,
            "condition_count": 0,
        }
    ]
    assert diagnostics["stats"]["active_rules"] == 1
    assert diagnostics["switches"][0]["name"] == "Hall"
    assert diagnostics["orphans"] == []
    assert "secret-value" not in str(diagnostics)
