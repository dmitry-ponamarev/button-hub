"""Services: reload, list, simulate, export, import, capture."""

from __future__ import annotations

import pytest
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.exceptions import Unauthorized
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.const import DOMAIN, STORAGE_VERSION
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_remote, fire


async def test_list_bindings(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The rules are returned as JSON with their labels."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    rule = await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    response = await hass.services.async_call(DOMAIN, "list_bindings", {}, blocking=True, return_response=True)

    assert len(response["rules"]) == 1
    assert response["rules"][0]["id"] == rule.id
    assert response["rules"][0]["label"] == "Hall single"
    assert response["rules"][0]["gesture"] == "single"


async def test_reload_service(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """The reload service rebuilds the engine from the store."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, buttons["Button 1"], "single", reload=False)

    await hass.services.async_call(DOMAIN, "reload", blocking=True)
    fire(hass, buttons["Button 1"], "single")
    await hass.async_block_till_done()

    assert len(calls) == 1


async def test_simulate_reports_without_running(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall], hass_admin_user
) -> None:
    """Simulate says what would run and runs nothing."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "double", press_count=2, name="Hall double")
    await add_rule(hass, hub, entity_id, "single", name="Hall single")

    response = await hass.services.async_call(
        DOMAIN,
        "simulate",
        {"entity_id": entity_id, "event_type": "multi_press", "press_count": 2},
        blocking=True,
        return_response=True,
        context=Context(user_id=hass_admin_user.id),
    )

    assert response["gesture"] == "double"
    assert response["ignored"] is False
    assert [match["rule_id"] for match in response["matches"]] == [rule.id]
    assert response["matches"][0]["name"] == "Hall double"
    assert response["matches"][0]["conditions_passed"] is None
    assert response["matches"][0]["conflict"] is False
    assert calls == []


async def test_simulate_evaluates_conditions(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Simulate reports whether the conditions of a rule pass."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    hass.states.async_set("binary_sensor.guard", "off")
    await add_rule(
        hass,
        hub,
        entity_id,
        "single",
        conditions=[{"condition": "state", "entity_id": "binary_sensor.guard", "state": "on"}],
    )

    response = await hass.services.async_call(
        DOMAIN, "simulate", {"entity_id": entity_id, "event_type": "single"}, blocking=True, return_response=True
    )
    assert response["matches"][0]["conditions_passed"] is False

    hass.states.async_set("binary_sensor.guard", "on")
    response = await hass.services.async_call(
        DOMAIN, "simulate", {"entity_id": entity_id, "event_type": "single"}, blocking=True, return_response=True
    )
    assert response["matches"][0]["conditions_passed"] is True


async def test_simulate_of_an_ignored_event(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """An event type the hub ignores is reported as ignored."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    response = await hass.services.async_call(
        DOMAIN,
        "simulate",
        {"entity_id": buttons["Button 1"], "event_type": "press_start"},
        blocking=True,
        return_response=True,
    )
    assert response["ignored"] is True
    assert response["gesture"] is None
    assert response["matches"] == []


async def test_simulate_is_admin_only(hass: HomeAssistant, hub: MockConfigEntry, hass_read_only_user) -> None:
    """Plan 19: a normal user cannot simulate."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, buttons["Button 1"], "single")

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "simulate",
            {"entity_id": buttons["Button 1"], "event_type": "single"},
            blocking=True,
            return_response=True,
            context=Context(user_id=hass_read_only_user.id),
        )


async def test_export_and_import_round_trip(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Exported rules can be imported again, merged or replacing the existing ones."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    first = await add_rule(hass, hub, hall["Button 1"], "single", name="Hall single")

    exported = await hass.services.async_call(DOMAIN, "export", blocking=True, return_response=True)
    assert exported["version"] == STORAGE_VERSION
    assert exported["rules"] == [first.to_dict()]

    second = {**first.to_dict(), "id": "imported", "entity_id": kitchen["Button 1"], "name": "Kitchen single"}
    response = await hass.services.async_call(
        DOMAIN, "import", {"rules": [second], "mode": "merge"}, blocking=True, return_response=True
    )
    assert response == {"added": 1, "updated": 0, "skipped": 0, "errors": []}
    assert {rule.id for rule in hub.runtime_data.store.rules} == {first.id, "imported"}

    # Merging again updates the rule with the same id.
    renamed = {**second, "name": "Renamed"}
    response = await hass.services.async_call(
        DOMAIN, "import", {"rules": [renamed], "mode": "merge"}, blocking=True, return_response=True
    )
    assert response == {"added": 0, "updated": 1, "skipped": 0, "errors": []}
    assert hub.runtime_data.store.get("imported").name == "Renamed"

    # Replacing drops everything else.
    response = await hass.services.async_call(
        DOMAIN, "import", {"rules": [renamed], "mode": "replace"}, blocking=True, return_response=True
    )
    assert response == {"added": 1, "updated": 0, "skipped": 0, "errors": []}
    assert [rule.id for rule in hub.runtime_data.store.rules] == ["imported"]

    # The engine was rebuilt by the import: the imported rule runs.
    fire(hass, kitchen["Button 1"], "single")
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_import_reports_broken_rules(hass: HomeAssistant, hub: MockConfigEntry, hass_admin_user) -> None:
    """Broken entries are reported and skipped; the valid ones are imported."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    good = {"entity_id": buttons["Button 1"], "gesture": "single", "actions": [{"action": "test.run"}]}

    response = await hass.services.async_call(
        DOMAIN,
        "import",
        {"rules": [good, {"gesture": "single"}, {"entity_id": "light.a", "gesture": "single"}]},
        blocking=True,
        return_response=True,
        context=Context(user_id=hass_admin_user.id),
    )

    assert response["added"] == 1
    assert response["skipped"] == 2
    assert [error["index"] for error in response["errors"]] == [1, 2]
    assert len(hub.runtime_data.store.rules) == 1


async def test_reading_the_rules_is_admin_only(
    hass: HomeAssistant, hub: MockConfigEntry, hass_read_only_user
) -> None:
    """The actions of a rule can carry codes, so only admins may read them."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, buttons["Button 1"], "single")
    context = Context(user_id=hass_read_only_user.id)

    for service in ("list_bindings", "export"):
        with pytest.raises(Unauthorized):
            await hass.services.async_call(DOMAIN, service, {}, blocking=True, return_response=True, context=context)

    # Without a user (for example from an automation) the services work.
    response = await hass.services.async_call(DOMAIN, "export", blocking=True, return_response=True)
    assert len(response["rules"]) == 1


async def test_import_is_admin_only(hass: HomeAssistant, hub: MockConfigEntry, hass_read_only_user) -> None:
    """A normal user cannot replace the rules."""
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "import",
            {"rules": [{"entity_id": "event.a", "gesture": "single"}]},
            blocking=True,
            return_response=True,
            context=Context(user_id=hass_read_only_user.id),
        )


async def test_capture_service(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """The capture service switches the recording on and off."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    engine = hub.runtime_data.engine
    assert engine.capture_enabled is False

    await hass.services.async_call(DOMAIN, "capture", {"enabled": True}, blocking=True)
    assert engine.capture_enabled is True

    await hass.services.async_call(DOMAIN, "capture", {"enabled": False}, blocking=True)
    assert engine.capture_enabled is False
