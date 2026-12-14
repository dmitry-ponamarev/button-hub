"""Copying rules to the same button on other remotes."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.copying import (
    REASON_DUPLICATE,
    REASON_GESTURE_UNSUPPORTED,
    REASON_LABEL_MISMATCH,
    REASON_SAME_ENTITY,
    REASON_SOURCE_MISSING,
    REASON_TARGET_MISSING,
    async_copy_rules,
)
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_remote


async def test_copy_to_the_same_button_on_another_remote(
    hass: HomeAssistant, hub: MockConfigEntry
) -> None:
    """The copy keeps gesture and actions and only replaces the button."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    source = await add_rule(
        hass,
        hub,
        hall["Button 1"],
        "double",
        press_count=2,
        name="Hall: double",
        actions=[{"action": "test.run", "data": {"x": 1}}],
    )

    result = await async_copy_rules(
        hass, hub.runtime_data.store, [source], [kitchen["Button 1"], kitchen["Button 2"], hall["Button 2"]]
    )

    assert len(result.created) == 1
    copy = result.created[0]
    assert copy.id != source.id
    assert copy.entity_id == kitchen["Button 1"]
    assert copy.device_id != source.device_id
    assert copy.entity_unique_id is not None
    assert (copy.gesture, copy.press_count) == ("double", 2)
    assert copy.actions == source.actions
    # The source remote in the name is replaced by the target remote.
    assert copy.name == "Kitchen: double"
    assert hub.runtime_data.store.get(copy.id) == copy

    reasons = {(item["entity_id"], item["reason"]) for item in result.skipped}
    assert reasons == {
        (kitchen["Button 2"], REASON_LABEL_MISMATCH),
        (hall["Button 2"], REASON_LABEL_MISMATCH),
    }


async def test_copy_skips_incompatible_targets(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Targets without the gesture, with an existing rule or missing are skipped."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": ["single"]}, platform="mqtt")
    _, bedroom = create_remote(hass, "Bedroom", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    source = await add_rule(hass, hub, hall["Button 1"], "double")
    await add_rule(hass, hub, bedroom["Button 1"], "double", name="Already there")

    result = await async_copy_rules(
        hass,
        hub.runtime_data.store,
        [source],
        [kitchen["Button 1"], bedroom["Button 1"], hall["Button 1"], "event.missing"],
    )

    assert result.created == []
    reasons = {(item["entity_id"], item["reason"]) for item in result.skipped}
    assert reasons == {
        (kitchen["Button 1"], REASON_GESTURE_UNSUPPORTED),
        (bedroom["Button 1"], REASON_DUPLICATE),
        (hall["Button 1"], REASON_SAME_ENTITY),
        ("event.missing", REASON_TARGET_MISSING),
    }
    assert len(hub.runtime_data.store.rules) == 2


async def test_copy_drops_the_press_count_for_other_sources(
    hass: HomeAssistant, hub: MockConfigEntry
) -> None:
    """A Z2M remote reports no press count, so the copy must not require one."""
    _, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    source = await add_rule(hass, hub, hall["Button 1"], "double", press_count=2)

    result = await async_copy_rules(hass, hub.runtime_data.store, [source], [kitchen["Button 1"]])

    assert len(result.created) == 1
    assert result.created[0].gesture == "double"
    assert result.created[0].press_count is None


async def test_copy_with_a_missing_source(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A rule whose entity disappeared cannot be copied."""
    _, kitchen = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    source = await add_rule(hass, hub, "event.gone", "single", name="Gone")

    result = await async_copy_rules(hass, hub.runtime_data.store, [source], [kitchen["Button 1"]])

    assert result.created == []
    assert result.skipped == [{"rule_id": source.id, "entity_id": "event.gone", "reason": REASON_SOURCE_MISSING}]


async def test_copy_two_rules_to_one_remote(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """Every rule lands on the button with the same label."""
    _, hall = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES, "Button 2": Z2M_EVENT_TYPES}, platform="mqtt")
    _, kitchen = create_remote(
        hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES, "Button 2": Z2M_EVENT_TYPES}, platform="mqtt"
    )
    first = await add_rule(hass, hub, hall["Button 1"], "single", name="One")
    second = await add_rule(hass, hub, hall["Button 2"], "double", name="Two")

    result = await async_copy_rules(
        hass, hub.runtime_data.store, [first, second], [kitchen["Button 1"], kitchen["Button 2"]]
    )

    assert {(rule.entity_id, rule.gesture, rule.name) for rule in result.created} == {
        (kitchen["Button 1"], "single", "Kitchen: One"),
        (kitchen["Button 2"], "double", "Kitchen: Two"),
    }
    # A rule of Button 1 is not copied to Button 2 and the other way round.
    assert {(item["entity_id"], item["reason"]) for item in result.skipped} == {
        (kitchen["Button 2"], REASON_LABEL_MISMATCH),
        (kitchen["Button 1"], REASON_LABEL_MISMATCH),
    }
    assert len(hub.runtime_data.store.rules) == 4
