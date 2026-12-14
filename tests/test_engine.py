"""The execution engine: subscriptions, gestures, scripts, repairs."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.button_hub.const import DOMAIN
from custom_components.button_hub.repairs import (
    ISSUE_GESTURE_CONFLICT,
    ISSUE_PRESS_COUNT_UNSUPPORTED,
    ISSUE_SWITCH_UNAVAILABLE,
)
from tests.helpers import (
    TUYA_EVENT_TYPES,
    Z2M_EVENT_TYPES,
    ZHA_EVENT_TYPES,
    add_rule,
    create_event_entity,
    create_remote,
    fire,
)


def run_action(**data: Any) -> list[dict[str, Any]]:
    """Return an action that records its data through the test service."""
    return [{"action": "test.run", "data": data}]


async def test_single_click_runs_the_action(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 1: a single click calls the bound service with its target and data."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(
        hass, hub,
        entity_id,
        "single",
        actions=[{"action": "test.run", "target": {"entity_id": "light.hall"}, "data": {"brightness": 10}}],
    )

    fire(hass, entity_id, "single_press")
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert (calls[0].domain, calls[0].service) == ("test", "run")
    assert calls[0].data["brightness"] == 10
    assert calls[0].data["entity_id"] in ("light.hall", ["light.hall"])


@pytest.mark.parametrize(
    ("event_type", "press_count", "expected"),
    [
        ("single_press", None, "single"),
        ("multi_press", 1, "single"),
        ("multi_press", 2, "double"),
        ("multi_press", 3, "triple"),
    ],
)
async def test_zha_events_reach_the_matching_rule(
    hass: HomeAssistant,
    hub: MockConfigEntry,
    calls: list[ServiceCall],
    event_type: str,
    press_count: int | None,
    expected: str,
) -> None:
    """Plan 2: single_press is single; multi_press is told apart by press_count."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    for gesture in ("single", "double", "triple"):
        await add_rule(hass, hub, entity_id, gesture, actions=run_action(gesture=gesture), reload=gesture == "triple")

    # Every gesture waits for the resolution window on a ZHA remote.
    fire(hass, entity_id, event_type, press_count)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()

    assert [call.data["gesture"] for call in calls] == [expected]


async def test_press_count_must_match(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 3: a rule for exactly two presses ignores a single press."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "double", press_count=2, actions=run_action(gesture="double"))

    fire(hass, entity_id, "multi_press", 1)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert calls == []

    fire(hass, entity_id, "multi_press", 2)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert [call.data["gesture"] for call in calls] == ["double"]


async def test_zigbee2mqtt_double_uses_the_same_rule(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Plan 4: Z2M "double" and ZHA multi_press(2) trigger the same normalized rule."""
    _, zha = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    _, z2m = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, zha["Button 1"], "double", actions=run_action(source="zha"))
    await add_rule(hass, hub, z2m["Button 1"], "double", actions=run_action(source="z2m"))

    fire(hass, z2m["Button 1"], "double")
    await hass.async_block_till_done()
    # Z2M reports only the final gesture: it runs at once, without a window.
    assert [call.data["source"] for call in calls] == ["z2m"]

    fire(hass, zha["Button 1"], "multi_press", 2)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert [call.data["source"] for call in calls] == ["z2m", "zha"]


async def test_unknown_event_type_is_kept_raw(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall], caplog: pytest.LogCaptureFixture
) -> None:
    """Plan 5: an unknown event type becomes raw:<event_type> and never raises."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": TUYA_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "raw:shake", actions=run_action(gesture="shake"))

    fire(hass, entity_id, "shake")
    await hass.async_block_till_done()

    assert [call.data["gesture"] for call in calls] == ["shake"]
    assert not [record for record in caplog.records if record.levelno >= logging.ERROR]


async def test_press_start_is_ignored(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """press_start carries no information next to the other ZHA event types."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action(gesture="single"))

    fire(hass, entity_id, "press_start")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()

    assert calls == []
    assert hub.runtime_data.engine.stats["ignored"] == 1


async def test_identical_gestures_are_deduplicated(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Plan 6: the same gesture twice within the debounce window runs once."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action())

    fire(hass, entity_id, "single")
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert hub.runtime_data.engine.stats["deduplicated"] == 1


async def test_debounce_can_be_disabled(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """With debounce 0 both presses run."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action())
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 0, "resolution_ms": 500})
    await hass.async_block_till_done()

    fire(hass, entity_id, "single")
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert len(calls) == 2


async def test_double_click_suppresses_single(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Plan 7: single then multi_press(2) inside the window runs only the double."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action(gesture="single"))
    await add_rule(hass, hub, entity_id, "double", actions=run_action(gesture="double"))

    fire(hass, entity_id, "multi_press", 1)
    fire(hass, entity_id, "multi_press", 2)
    await hass.async_block_till_done()
    assert calls == []

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert [call.data["gesture"] for call in calls] == ["double"]
    assert hub.runtime_data.engine.stats["suppressed"] == 1


async def test_triple_click_suppresses_single_and_double(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """The window also resolves double against triple."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    for gesture in ("single", "double", "triple"):
        await add_rule(hass, hub, entity_id, gesture, actions=run_action(gesture=gesture))

    for count in (1, 2, 3):
        fire(hass, entity_id, "multi_press", count)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()

    assert [call.data["gesture"] for call in calls] == ["triple"]
    assert hub.runtime_data.engine.stats["suppressed"] == 2


async def test_single_click_runs_after_the_window(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """A single click that is not followed by anything runs when the window expires."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action(gesture="single"))
    await add_rule(hass, hub, entity_id, "double", actions=run_action(gesture="double"))

    fire(hass, entity_id, "multi_press", 1)
    await hass.async_block_till_done()
    assert calls == []

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert [call.data["gesture"] for call in calls] == ["single"]


async def test_resolution_window_can_be_disabled(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """With resolution 0 a ZHA single press runs immediately."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action(gesture="single"))
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 300, "resolution_ms": 0})
    await hass.async_block_till_done()

    fire(hass, entity_id, "multi_press", 1)
    await hass.async_block_till_done()

    assert [call.data["gesture"] for call in calls] == ["single"]


async def test_long_press_and_release_run_immediately(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """hold and release are different gestures: no window, no debounce between them."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "long", actions=run_action(gesture="long"))
    await add_rule(hass, hub, entity_id, "release", actions=run_action(gesture="release"))

    fire(hass, entity_id, "hold")
    fire(hass, entity_id, "release")
    await hass.async_block_till_done()

    assert [call.data["gesture"] for call in calls] == ["long", "release"]


async def test_disabled_rule_does_nothing(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 8a: enabled: false runs no action."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", enabled=False, actions=run_action())

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert calls == []


async def test_conditions_gate_the_actions(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 8b: a failing condition runs no action, a passing one does."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    hass.states.async_set("binary_sensor.guard", "off")
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 0, "resolution_ms": 500})
    await hass.async_block_till_done()
    await add_rule(
        hass, hub,
        entity_id,
        "single",
        conditions=[{"condition": "state", "entity_id": "binary_sensor.guard", "state": "on"}],
        actions=run_action(),
    )

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert calls == []

    hass.states.async_set("binary_sensor.guard", "on")
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_rule_without_actions_is_never_run(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """A rule with an empty action list is kept but never executed."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=[])

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert calls == []
    assert hub.runtime_data.engine.stats["active_rules"] == 0


async def test_removed_entity_keeps_rule_and_raises_issue(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Plan 9: removing the entity keeps the rule and creates a repairs issue."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", name="Hall single")
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, f"{ISSUE_SWITCH_UNAVAILABLE}_{slugify(rule.id)}") is None

    # Home Assistant drops the state and the registry entry together; the hub
    # rebuilds its subscriptions as soon as the registry event arrives.
    hass.states.async_remove(entity_id)
    er.async_get(hass).async_remove(entity_id)
    await hass.async_block_till_done()

    assert hub.runtime_data.store.get(rule.id) is not None
    issue = registry.async_get_issue(DOMAIN, f"{ISSUE_SWITCH_UNAVAILABLE}_{slugify(rule.id)}")
    assert issue is not None
    assert issue.translation_placeholders == {"rule": "Hall single", "entity_id": entity_id}
    # Nothing is left to subscribe to; the rule itself is kept.
    assert hub.runtime_data.engine.stats["tracked_entities"] == 0


async def test_disabled_entity_raises_issue(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A disabled entity is reported, the rule is kept."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single")

    er.async_get(hass).async_update_entity(entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    await hass.async_block_till_done()

    assert hub.runtime_data.store.get(rule.id) is not None
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_SWITCH_UNAVAILABLE}_{slugify(rule.id)}") is not None


async def test_issue_disappears_when_the_entity_is_back(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Rebinding the rule to a recreated entity clears the issue."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single")
    registry = er.async_get(hass)
    issue_id = f"{ISSUE_SWITCH_UNAVAILABLE}_{slugify(rule.id)}"

    registry.async_remove(entity_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

    # The integration creates the entity again with the same unique ID.
    entry = registry.async_get_or_create(
        "event",
        "zha",
        "hall-button-1",
        suggested_object_id="hall_button_1_new",
        device_id=device_id,
        original_device_class="button",
    )
    hass.states.async_set(entry.entity_id, "unknown", {"event_types": ZHA_EVENT_TYPES, "device_class": "button"})
    await hass.async_block_till_done()

    assert hub.runtime_data.store.get(rule.id).entity_id == entry.entity_id
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_device_rename_keeps_binding(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 10: renaming the device does not break the rule."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", actions=run_action())

    dr.async_get(hass).async_update_device(device_id, name="Corridor")
    await hass.async_block_till_done()
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert hub.runtime_data.store.get(rule.id).entity_id == entity_id
    assert hub.runtime_data.store.get(rule.id).device_id == device_id


async def test_entity_rename_rebinds_the_rule(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """When the entity id changes, the rule follows the unique ID."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", actions=run_action())

    new_entity_id = "event.hall_button_renamed"
    er.async_get(hass).async_update_entity(entity_id, new_entity_id=new_entity_id)
    hass.states.async_remove(entity_id)
    hass.states.async_set(new_entity_id, "unknown", {"event_types": Z2M_EVENT_TYPES, "device_class": "button"})
    await hass.async_block_till_done()

    assert hub.runtime_data.store.get(rule.id).entity_id == new_entity_id
    fire(hass, new_entity_id, "single")
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_rule_rebinds_to_the_only_button_of_the_device(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Without a stored unique ID a rule follows the only event entity of its device."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action())
    store = hub.runtime_data.store
    rule = store.rules[0]
    await store.async_update(rule.copy_with(entity_id="event.gone", entity_unique_id=None))

    await hub.runtime_data.engine.async_reload_rules()

    assert store.get(rule.id).entity_id == entity_id
    assert store.get(rule.id).device_id == device_id


async def test_restart_mode_cancels_the_previous_run(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """Plan 11: with mode restart a new press cancels the running actions."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    started: list[ServiceCall] = []
    finished: list[ServiceCall] = []
    first_started = asyncio.Event()
    second_finished = asyncio.Event()

    async def _block(call: ServiceCall) -> None:
        started.append(call)
        if len(started) == 1:
            first_started.set()
            await asyncio.Event().wait()  # only the first run hangs
        finished.append(call)
        second_finished.set()

    hass.services.async_register("test", "block", _block)
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 0, "resolution_ms": 500})
    await hass.async_block_till_done()
    await add_rule(hass, hub, entity_id, "single", mode="restart", actions=[{"action": "test.block"}])

    fire(hass, entity_id, "single")
    await asyncio.wait_for(first_started.wait(), 1)
    assert len(started) == 1

    fire(hass, entity_id, "single")
    await asyncio.wait_for(second_finished.wait(), 1)

    # The second run replaced the first one: only the second reached the end.
    assert len(started) == 2
    assert [call.context.id for call in finished] == [started[1].context.id]

    await hub.runtime_data.engine.async_stop()
    await hass.async_block_till_done()


async def test_single_mode_ignores_a_press_while_running(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """With mode single the second press is dropped while the first run is busy."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    started: list[ServiceCall] = []
    first_started = asyncio.Event()

    async def _block(call: ServiceCall) -> None:
        started.append(call)
        first_started.set()
        await asyncio.Event().wait()

    hass.services.async_register("test", "block", _block)
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 0, "resolution_ms": 500})
    await hass.async_block_till_done()
    await add_rule(hass, hub, entity_id, "single", mode="single", actions=[{"action": "test.block"}])

    fire(hass, entity_id, "single")
    await asyncio.wait_for(first_started.wait(), 1)
    fire(hass, entity_id, "single")
    await asyncio.sleep(0)

    assert len(started) == 1

    await hub.runtime_data.engine.async_stop()
    await hass.async_block_till_done()


async def test_rules_reload_without_restart(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Plan 12: a rule added to the store runs after a reload, without restarting HA."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action(), reload=False)

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert calls == []

    await hass.services.async_call(DOMAIN, "reload", blocking=True)
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert len(calls) == 1

    # Removing the rule from the store stops it after the next reload.
    for rule in hub.runtime_data.store.rules:
        await hub.runtime_data.store.async_remove(rule.id)
    await hub.runtime_data.engine.async_reload_rules()
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_registry_changes_do_not_lose_a_gesture(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """An unrelated registry change must not swallow a pending click."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    other_device_id, _ = create_remote(hass, "Kitchen", {"Button 1": ZHA_EVENT_TYPES})
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", actions=run_action())
    await add_rule(hass, hub, entity_id, "double", actions=run_action())

    fire(hass, entity_id, "multi_press", 1)
    dr.async_get(hass).async_update_device(other_device_id, name="Something else")
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()

    assert len(calls) == 1


async def test_restored_state_after_restart_runs_nothing(
    hass: HomeAssistant, hass_storage: dict, calls: list[ServiceCall]
) -> None:
    """Plan 13: the state an event entity restores after a restart is not an event."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    restored = "2025-01-01T10:00:00.000000+00:00"
    attributes = {"event_types": Z2M_EVENT_TYPES, "device_class": "button", "event_type": "single"}

    # The entity restored its last event before the hub subscribed.
    hass.states.async_set(entity_id, restored, attributes)
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await add_rule(hass, entry, entity_id, "single", actions=run_action())

    # The entity writes the restored state again.
    hass.states.async_set(entity_id, restored, attributes)
    await hass.async_block_till_done()
    assert calls == []

    # A real press still works.
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_state_restored_after_subscription_runs_nothing(
    hass: HomeAssistant, hass_storage: dict, calls: list[ServiceCall]
) -> None:
    """The same holds when the entity restores its state after the hub subscribed."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    hass.states.async_remove(entity_id)

    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await add_rule(hass, entry, entity_id, "single", actions=run_action())

    hass.states.async_set(
        entity_id,
        "2025-01-01T10:00:00.000000+00:00",
        {"event_types": Z2M_EVENT_TYPES, "device_class": "button", "event_type": "single"},
    )
    await hass.async_block_till_done()
    assert calls == []


async def test_two_rules_on_one_gesture_run_both(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall], caplog: pytest.LogCaptureFixture
) -> None:
    """Plan 14: conflicting rules both run and a warning is logged."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    first = await add_rule(hass, hub, entity_id, "single", name="First", actions=run_action(rule="first"))
    second = await add_rule(hass, hub, entity_id, "single", name="Second", actions=run_action(rule="second"))

    with caplog.at_level(logging.WARNING):
        fire(hass, entity_id, "single")
        await hass.async_block_till_done()

    assert sorted(call.data["rule"] for call in calls) == ["first", "second"]
    assert "matches 2 rules" in caplog.text

    issue_id = f"{ISSUE_GESTURE_CONFLICT}_{slugify(entity_id)}_single_any"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders["rules"] == "First, Second"
    assert hub.runtime_data.engine.conflict_groups() == [
        {"entity_id": entity_id, "gesture": "single", "press_count": None, "rule_ids": [first.id, second.id]}
    ]


async def test_press_count_issue_for_sources_without_a_count(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]
) -> None:
    """A rule that needs a press count cannot work on a source that reports none."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "double", press_count=2, actions=run_action())

    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_PRESS_COUNT_UNSUPPORTED}_{slugify(rule.id)}")
    assert issue is not None
    assert issue.translation_placeholders["press_count"] == "2"

    fire(hass, entity_id, "double")
    await hass.async_block_till_done()
    assert calls == []


async def test_observer_mode_logs_but_does_not_run(
    hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall], caplog: pytest.LogCaptureFixture
) -> None:
    """Observer mode reports what would run and runs nothing."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", name="Hall single", actions=run_action())
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 300, "resolution_ms": 500, "observer": True})
    await hass.async_block_till_done()
    assert hub.runtime_data.engine.settings.observer is True

    with caplog.at_level(logging.INFO):
        fire(hass, entity_id, "single")
        await hass.async_block_till_done()

    assert calls == []
    assert "Observer mode: gesture single on" in caplog.text


async def test_capture_records_presses(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """The capture mode records what the hub sees, including unmatched presses."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    _, other = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    rule = await add_rule(hass, hub, entity_id, "single", actions=run_action())
    engine = hub.runtime_data.engine
    hass.config_entries.async_update_entry(hub, options={"debounce_ms": 0, "resolution_ms": 500})
    await hass.async_block_till_done()

    # Not recording by default.
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert engine.recent_events == []

    await hass.services.async_call(DOMAIN, "capture", {"enabled": True}, blocking=True)
    fire(hass, entity_id, "single")
    fire(hass, other["Button 1"], "double")
    await hass.async_block_till_done()

    assert engine.capture_enabled is True
    recent = engine.recent_events
    assert len(recent) == 2
    assert recent[0]["entity_id"] == other["Button 1"]
    assert recent[0]["gesture"] == "double"
    assert recent[0]["matched"] == []
    assert recent[1]["matched"] == [rule.id]
    assert recent[1]["executed"] == [rule.id]

    await hass.services.async_call(DOMAIN, "capture", {"enabled": False}, blocking=True)
    fire(hass, entity_id, "single")
    await hass.async_block_till_done()
    assert len(engine.recent_events) == 2


async def test_script_variables(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """Actions can use the trigger and rule variables."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(
        hass, hub,
        entity_id,
        "double",
        name="Hall double",
        actions=[{"action": "test.run", "data": {"message": "{{ trigger.gesture }}/{{ trigger.event_type }}/{{ rule.name }}"}}],
    )

    fire(hass, entity_id, "double")
    await hass.async_block_till_done()

    assert calls[0].data["message"] == "double/double/Hall double"


async def test_failing_action_is_reported(
    hass: HomeAssistant, hub: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    """A broken action is logged and counted; the hub keeps working."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    await add_rule(hass, hub, entity_id, "single", name="Broken", actions=[{"action": "test.missing"}])

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    engine = hub.runtime_data.engine
    assert engine.stats["errors"] == 1
    assert engine.stats["last_error"].startswith("Broken:")
    assert "Error running rule Broken" in caplog.text


async def test_state_only_event_entity(hass: HomeAssistant, hub: MockConfigEntry, calls: list[ServiceCall]) -> None:
    """An event entity without a registry entry can still carry a rule."""
    entity_id = create_event_entity(hass, "event.standalone", Z2M_EVENT_TYPES)
    await add_rule(hass, hub, entity_id, "single", actions=run_action())

    fire(hass, entity_id, "single")
    await hass.async_block_till_done()

    assert len(calls) == 1
