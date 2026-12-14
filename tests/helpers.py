"""Helpers that build fake remotes and drive the engine."""

from __future__ import annotations

from typing import Any

from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util import ulid as ulid_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.models import Rule

ZHA_EVENT_TYPES = [
    "press_start",
    "press_end",
    "long_press_start",
    "long_press_end",
    "single_press",
    "multi_press",
    "multi_press_end",
]
Z2M_EVENT_TYPES = ["single", "double", "hold", "release"]
TUYA_EVENT_TYPES = ["single_click", "double_click", "long_press"]


def create_remote(
    hass: HomeAssistant,
    name: str,
    buttons: dict[str, list[str]],
    *,
    platform: str = "zha",
    manufacturer: str = "Acme",
    model: str = "Remote",
    has_entity_name: bool = True,
) -> tuple[str, dict[str, str]]:
    """Create a device with one event entity per button.

    Returns the device id and a mapping of button name to entity id.
    """
    slug = slugify(name)
    entry = MockConfigEntry(domain=platform, title=f"{platform} {name}", unique_id=f"{platform}-{slug}")
    entry.add_to_hass(hass)

    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(platform, slug)},
        name=name,
        manufacturer=manufacturer,
        model=model,
    )
    registry = er.async_get(hass)
    entity_ids: dict[str, str] = {}
    for button, event_types in buttons.items():
        original_name = button if has_entity_name else f"{name} {button}"
        entity = registry.async_get_or_create(
            "event",
            platform,
            f"{slug}-{slugify(button)}",
            suggested_object_id=f"{slug}_{slugify(button)}",
            config_entry=entry,
            device_id=device.id,
            has_entity_name=has_entity_name,
            original_name=original_name,
            original_device_class="button",
        )
        hass.states.async_set(
            entity.entity_id,
            STATE_UNKNOWN,
            {
                "event_types": list(event_types),
                "device_class": "button",
                "friendly_name": f"{name} {button}",
            },
        )
        entity_ids[button] = entity.entity_id
    return device.id, entity_ids


def create_event_entity(
    hass: HomeAssistant,
    entity_id: str,
    event_types: list[str],
    *,
    device_class: str = "button",
    friendly_name: str | None = None,
) -> str:
    """Create an event entity that only exists in the state machine."""
    hass.states.async_set(
        entity_id,
        STATE_UNKNOWN,
        {
            "event_types": list(event_types),
            "device_class": device_class,
            "friendly_name": friendly_name or entity_id,
        },
    )
    return entity_id


def fire(hass: HomeAssistant, entity_id: str, event_type: str, press_count: int | None = None) -> None:
    """Make an event entity report a new event."""
    state = hass.states.get(entity_id)
    attributes: dict[str, Any] = dict(state.attributes) if state is not None else {}
    attributes["event_type"] = event_type
    if press_count is None:
        attributes.pop("press_count", None)
    else:
        attributes["press_count"] = press_count
    hass.states.async_set(entity_id, dt_util.utcnow().isoformat(), attributes)


async def add_rule(
    hass: HomeAssistant,
    hub: MockConfigEntry,
    entity_id: str,
    gesture: str,
    *,
    press_count: int | None = None,
    actions: list[dict[str, Any]] | None = None,
    conditions: list[dict[str, Any]] | None = None,
    mode: str = "single",
    max_exceeded: str = "SILENT",
    enabled: bool = True,
    name: str = "",
    rule_id: str | None = None,
    reload: bool = True,
) -> Rule:
    """Store a rule for an entity and reload the engine."""
    entry = er.async_get(hass).async_get(entity_id)
    rule = Rule(
        id=rule_id or ulid_util.ulid(),
        device_id=entry.device_id if entry is not None else None,
        entity_id=entity_id,
        gesture=gesture,
        press_count=press_count,
        actions=actions if actions is not None else [{"action": "test.run"}],
        conditions=conditions or [],
        mode=mode,
        max_exceeded=max_exceeded,
        enabled=enabled,
        name=name,
        entity_unique_id=entry.unique_id if entry is not None else None,
    )
    await hub.runtime_data.store.async_add(rule)
    if reload:
        await hub.runtime_data.engine.async_reload_rules()
    return rule
