"""Inventory of the remotes and resolution of the entities a rule is bound to."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.button_hub.discovery import (
    STATUS_DISABLED,
    STATUS_MISSING,
    STATUS_OK,
    STATUS_REBOUND,
    async_entity_exists,
    async_event_types,
    async_list_entities,
    async_list_switches,
    async_orphan_rules,
    async_resolve_entity,
)
from custom_components.button_hub.models import Rule
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_event_entity, create_remote


def rule_for(entity_id: str, device_id: str | None = None, unique_id: str | None = None) -> Rule:
    """Return a minimal rule."""
    return Rule(id="r1", device_id=device_id, entity_id=entity_id, gesture="single", entity_unique_id=unique_id)


def test_inventory_lists_only_buttons(hass: HomeAssistant) -> None:
    """Event entities of other device classes stay out of the inventory."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    create_event_entity(hass, "event.doorbell", ["pressed"], device_class="doorbell")
    create_event_entity(hass, "event.standalone", Z2M_EVENT_TYPES)

    entities = async_list_entities(hass, buttons_only=True)
    # Remotes without a device are listed first.
    assert [info.entity_id for info in entities] == ["event.standalone", *sorted(buttons.values())]

    everything = async_list_entities(hass)
    assert "event.doorbell" in {info.entity_id for info in everything}

    by_id = {info.entity_id: info for info in entities}
    first = by_id[buttons["Button 1"]]
    assert first.device_id == device_id
    assert first.name == "Hall Button 1"
    assert first.label == "button 1"
    assert first.device_class == "button"
    assert first.is_button
    assert first.available
    assert first.registered
    assert first.event_types == ZHA_EVENT_TYPES
    assert [option.gesture for option in first.gestures] == [
        "single",
        "double",
        "triple",
        "long",
        "release",
        "raw:multi_press",
        "raw:multi_press_end",
    ]
    assert first.rule_count == 0
    assert not first.has_conflict


def test_inventory_keeps_entities_that_have_rules(hass: HomeAssistant) -> None:
    """A non-button entity with a rule is still listed, so the rule can be seen."""
    entity_id = create_event_entity(hass, "event.doorbell", ["pressed"], device_class="doorbell")
    rule = rule_for(entity_id)

    entities = async_list_entities(hass, [rule], buttons_only=True)
    assert [info.entity_id for info in entities] == [entity_id]
    assert entities[0].rule_count == 1
    assert not entities[0].is_button


def test_inventory_counts_rules_and_conflicts(hass: HomeAssistant) -> None:
    """Rule counts and the conflict flag are part of the inventory."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    rules = [
        rule_for(entity_id).copy_with(id="a", enabled=True),
        rule_for(entity_id).copy_with(id="b", enabled=True),
        rule_for(entity_id).copy_with(id="c", gesture="double"),
    ]

    info = async_list_entities(hass, rules)[0]
    assert info.rule_count == 3
    assert info.enabled_rule_count == 3
    assert info.has_conflict

    switches = async_list_switches(hass, rules)
    assert len(switches) == 1
    assert switches[0].rule_count == 3
    assert switches[0].entities[0].has_conflict


def test_switches_are_grouped_by_device(hass: HomeAssistant) -> None:
    """Each remote is one group with its buttons."""
    hall_id, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES, "Button 2": ZHA_EVENT_TYPES})
    kitchen_id, kitchen = create_remote(
        hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt", manufacturer="IKEA", model="Rodret"
    )
    create_event_entity(hass, "event.standalone", Z2M_EVENT_TYPES)

    switches = async_list_switches(hass)
    assert [switch.name for switch in switches] == ["event.standalone", "Hall", "Kitchen"]
    by_id = {switch.device_id: switch for switch in switches}
    assert by_id[hall_id].manufacturer == "Acme"
    assert [entity.entity_id for entity in by_id[hall_id].entities] == sorted(hall.values())
    assert by_id[kitchen_id].model == "Rodret"
    assert by_id[kitchen_id].entities[0].event_types == Z2M_EVENT_TYPES
    assert by_id[None].entities[0].entity_id == "event.standalone"
    assert all(not switch.has_yaml_automation for switch in switches)


def test_switches_mark_yaml_automations(hass: HomeAssistant) -> None:
    """A device that YAML automations already trigger is flagged."""
    device_id, _ = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    switches = async_list_switches(hass, yaml_device_ids={device_id})
    assert switches[0].has_yaml_automation


def test_button_label_without_entity_name(hass: HomeAssistant) -> None:
    """Legacy naming ("Remote Button 1") gives the same label as the new naming."""
    _, buttons = create_remote(
        hass, "Kitchen remote", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt", has_entity_name=False
    )
    info = async_list_entities(hass)[0]
    assert info.entity_id == buttons["Button 1"]
    assert info.name == "Kitchen remote Button 1"
    assert info.label == "button 1"


def test_event_types_of_unknown_entity(hass: HomeAssistant) -> None:
    assert async_event_types(hass, "event.missing") == []
    assert async_entity_exists(hass, "event.missing") is False


def test_resolve_entity(hass: HomeAssistant) -> None:
    """A rule follows its entity by unique ID, then by the only button of its device."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    entity_id = buttons["Button 1"]
    registry = er.async_get(hass)

    # Unchanged.
    assert async_resolve_entity(hass, rule_for(entity_id, device_id, "hall-button_1")) == (entity_id, STATUS_OK)

    # The entity was renamed: the unique ID finds it.
    registry.async_update_entity(entity_id, new_entity_id="event.hall_renamed")
    assert async_resolve_entity(hass, rule_for(entity_id, device_id, "hall-button_1")) == (
        "event.hall_renamed",
        STATUS_REBOUND,
    )

    # No unique ID: the only event entity of the device is used.
    assert async_resolve_entity(hass, rule_for("event.gone", device_id)) == ("event.hall_renamed", STATUS_REBOUND)

    # Several buttons on the device and no unique ID: nothing can be guessed.
    _, multi = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES, "Button 2": Z2M_EVENT_TYPES}, platform="mqtt")
    kitchen_id = er.async_get(hass).async_get(multi["Button 1"]).device_id
    assert async_resolve_entity(hass, rule_for("event.gone", kitchen_id)) == (None, STATUS_MISSING)

    # Unknown device.
    assert async_resolve_entity(hass, rule_for("event.gone", "no-such-device")) == (None, STATUS_MISSING)
    assert async_resolve_entity(hass, rule_for("event.gone")) == (None, STATUS_MISSING)

    # The entity exists but is disabled.
    registry.async_update_entity("event.hall_renamed", disabled_by=er.RegistryEntryDisabler.USER)
    assert async_resolve_entity(hass, rule_for("event.hall_renamed", device_id)) == ("event.hall_renamed", STATUS_DISABLED)


def test_orphan_rules(hass: HomeAssistant) -> None:
    """Rules of removed or disabled entities are orphans."""
    device_id, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES, "Button 2": Z2M_EVENT_TYPES}, platform="mqtt")
    rules = [rule_for(buttons["Button 1"], device_id), rule_for(buttons["Button 2"], device_id)]
    assert async_orphan_rules(hass, rules) == []

    er.async_get(hass).async_remove(buttons["Button 2"])
    assert async_orphan_rules(hass, rules) == [rules[1]]

    er.async_get(hass).async_update_entity(buttons["Button 1"], disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    assert async_orphan_rules(hass, rules) == rules


async def test_inventory_after_a_rule_was_added(hass: HomeAssistant, hub) -> None:
    """The inventory reflects the rules stored in the hub."""
    _, buttons = create_remote(hass, "Hall", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    await add_rule(hass, hub, buttons["Button 1"], "single", name="Hall single")

    info = async_list_entities(hass, hub.runtime_data.store.rules)[0]
    assert info.rule_count == 1
    assert info.enabled_rule_count == 1
    payload = info.to_dict()
    assert payload["gestures"][0] == {"gesture": "single", "press_count": None, "event_types": ["single"]}
    assert payload["is_button"] is True
