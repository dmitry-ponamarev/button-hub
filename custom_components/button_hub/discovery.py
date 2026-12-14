"""Discovery of the wireless switch event entities known to Home Assistant."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.const import ATTR_FRIENDLY_NAME, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import BUTTON_DEVICE_CLASS, EVENT_DOMAIN
from .gestures import GestureOption, gesture_options
from .models import Rule

STATUS_OK = "ok"
STATUS_REBOUND = "rebound"
STATUS_MISSING = "missing"
STATUS_DISABLED = "disabled"


@dataclass(slots=True)
class SwitchEntityInfo:
    """One event entity that represents a button."""

    entity_id: str
    device_id: str | None
    unique_id: str | None
    platform: str | None
    name: str
    label: str
    device_name: str | None
    device_class: str | None
    available: bool
    event_types: list[str]
    gestures: list[GestureOption]
    rule_count: int = 0
    enabled_rule_count: int = 0
    has_conflict: bool = False
    registered: bool = True
    disabled: bool = False

    @property
    def is_button(self) -> bool:
        """Return True for entities with the button device class."""
        return self.device_class == BUTTON_DEVICE_CLASS

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable data for the panel and diagnostics."""
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "label": self.label,
            "device_id": self.device_id,
            "unique_id": self.unique_id,
            "platform": self.platform,
            "device_class": self.device_class,
            "available": self.available,
            "registered": self.registered,
            "disabled": self.disabled,
            "event_types": list(self.event_types),
            "gestures": [
                {"gesture": option.gesture, "press_count": option.press_count, "event_types": list(option.event_types)}
                for option in self.gestures
            ],
            "rule_count": self.rule_count,
            "enabled_rule_count": self.enabled_rule_count,
            "has_conflict": self.has_conflict,
            "is_button": self.is_button,
        }


@dataclass(slots=True)
class SwitchDeviceInfo:
    """A remote: a device with one event entity per button."""

    device_id: str | None
    name: str
    manufacturer: str | None = None
    model: str | None = None
    entities: list[SwitchEntityInfo] = field(default_factory=list)
    has_yaml_automation: bool = False

    @property
    def rule_count(self) -> int:
        """Return the number of rules bound to the device."""
        return sum(entity.rule_count for entity in self.entities)

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable data for the panel and diagnostics."""
        return {
            "device_id": self.device_id,
            "name": self.name,
            "manufacturer": self.manufacturer,
            "model": self.model,
            "has_yaml_automation": self.has_yaml_automation,
            "rule_count": self.rule_count,
            "entities": [entity.to_dict() for entity in self.entities],
        }


@callback
def async_entity_exists(hass: HomeAssistant, entity_id: str) -> bool:
    """Return True when the entity is known to the registry or has a state."""
    return er.async_get(hass).async_get(entity_id) is not None or hass.states.get(entity_id) is not None


@callback
def async_event_types(hass: HomeAssistant, entity_id: str) -> list[str]:
    """Return the event types an entity can emit (empty when unknown)."""
    state = hass.states.get(entity_id)
    if state is None:
        return []
    event_types = state.attributes.get("event_types")
    if not isinstance(event_types, list):
        return []
    return [item for item in event_types if isinstance(item, str) and item.strip()]


def _button_label(entry: er.RegistryEntry | None, state: State | None, device_name: str | None) -> str:
    """Return the button name without the device name, lower cased.

    The label is what identifies "the same button" on another remote of the
    same model, for example ``button 1``.
    """
    name: str | None = None
    if entry is not None:
        name = entry.name or entry.original_name
    if not name and state is not None:
        friendly = state.attributes.get(ATTR_FRIENDLY_NAME)
        name = friendly if isinstance(friendly, str) else None
    if not name:
        return entity_object_id(state.entity_id if state is not None else (entry.entity_id if entry else "")).replace("_", " ").strip().lower()

    has_entity_name = entry is not None and entry.has_entity_name
    if device_name and not has_entity_name:
        prefix = f"{device_name.lower()} "
        if name.lower().startswith(prefix):
            name = name[len(prefix) :]
    return name.strip().lower()


def entity_object_id(entity_id: str) -> str:
    """Return the object id part of an entity id."""
    return entity_id.split(".", 1)[1] if "." in entity_id else entity_id


@callback
def async_list_entities(
    hass: HomeAssistant,
    rules: Iterable[Rule] = (),
    *,
    buttons_only: bool = False,
) -> list[SwitchEntityInfo]:
    """Return every event entity that can carry a rule.

    With ``buttons_only`` only entities with the button device class are
    returned, plus entities that already have rules.
    """
    registry = er.async_get(hass)
    device_registry = dr.async_get(hass)

    rules_by_entity: dict[str, list[Rule]] = {}
    for rule in rules:
        rules_by_entity.setdefault(rule.entity_id, []).append(rule)

    conflicts = _conflict_entities(rules_by_entity)

    entries: dict[str, er.RegistryEntry | None] = {entry.entity_id: entry for entry in registry.entities.values() if entry.domain == EVENT_DOMAIN}
    for entity_id in hass.states.async_entity_ids(EVENT_DOMAIN):
        entries.setdefault(entity_id, None)

    result: list[SwitchEntityInfo] = []
    for entity_id, entry in entries.items():
        state = hass.states.get(entity_id)
        device_id = entry.device_id if entry is not None else None
        device = device_registry.async_get(device_id) if device_id else None
        device_name = (device.name_by_user or device.name) if device is not None else None
        device_class = None
        if entry is not None:
            device_class = entry.device_class or entry.original_device_class
        if device_class is None and state is not None:
            attribute = state.attributes.get("device_class")
            device_class = attribute if isinstance(attribute, str) else None

        entity_rules = rules_by_entity.get(entity_id, [])
        if buttons_only and device_class != BUTTON_DEVICE_CLASS and not entity_rules:
            continue

        if state is not None and state.attributes.get(ATTR_FRIENDLY_NAME):
            name = str(state.attributes[ATTR_FRIENDLY_NAME])
        elif entry is not None and entry.has_entity_name and device_name:
            name = f"{device_name} {entry.name or entry.original_name or ''}".strip()
        elif entry is not None and (entry.name or entry.original_name):
            name = str(entry.name or entry.original_name)
        else:
            name = entity_object_id(entity_id).replace("_", " ").capitalize()

        event_types = async_event_types(hass, entity_id)
        result.append(
            SwitchEntityInfo(
                entity_id=entity_id,
                device_id=device_id,
                unique_id=entry.unique_id if entry is not None else None,
                platform=entry.platform if entry is not None else None,
                name=name,
                label=_button_label(entry, state, device_name),
                device_name=device_name,
                device_class=device_class,
                # An event entity is "unknown" until its first event: that is not unavailable.
                available=state is not None and state.state != STATE_UNAVAILABLE,
                event_types=event_types,
                gestures=gesture_options(event_types),
                rule_count=len(entity_rules),
                enabled_rule_count=sum(1 for rule in entity_rules if rule.enabled),
                has_conflict=entity_id in conflicts,
                registered=entry is not None,
                disabled=entry is not None and entry.disabled_by is not None,
            )
        )

    result.sort(key=lambda info: (info.device_name or "", info.name, info.entity_id))
    return result


def _conflict_entities(rules_by_entity: dict[str, list[Rule]]) -> set[str]:
    """Return the entities that have several enabled rules for one gesture."""
    conflicts: set[str] = set()
    for entity_id, rules in rules_by_entity.items():
        seen: set[tuple[str, str, int | None]] = set()
        for rule in rules:
            if not rule.enabled:
                continue
            if rule.conflict_key in seen:
                conflicts.add(entity_id)
                break
            seen.add(rule.conflict_key)
    return conflicts


@callback
def async_list_switches(
    hass: HomeAssistant,
    rules: Iterable[Rule] = (),
    *,
    buttons_only: bool = True,
    yaml_device_ids: Iterable[str] = (),
) -> list[SwitchDeviceInfo]:
    """Return the remotes grouped by device."""
    device_registry = dr.async_get(hass)
    yaml_ids = set(yaml_device_ids)
    rules = list(rules)
    entities = async_list_entities(hass, rules, buttons_only=buttons_only)

    by_device: dict[str | None, SwitchDeviceInfo] = {}
    for info in entities:
        device = device_registry.async_get(info.device_id) if info.device_id else None
        if info.device_id is None:
            # Without a device every entity is a remote of its own.
            key: str | None = f"entity:{info.entity_id}"
            name = info.name
        else:
            key = info.device_id
            name = (device.name_by_user or device.name) if device is not None else info.device_name or info.name
        group = by_device.get(key)
        if group is None:
            group = SwitchDeviceInfo(
                device_id=info.device_id,
                name=name,
                manufacturer=device.manufacturer if device is not None else None,
                model=device.model if device is not None else None,
                has_yaml_automation=info.device_id in yaml_ids if info.device_id else False,
            )
            by_device[key] = group
        group.entities.append(info)

    # Rules whose entity disappeared are not part of any remote; see async_orphan_rules.
    return sorted(by_device.values(), key=lambda switch: (switch.name.lower(), switch.device_id or ""))


@callback
def async_orphan_rules(hass: HomeAssistant, rules: Iterable[Rule]) -> list[Rule]:
    """Return the rules whose entity no longer exists."""
    registry = er.async_get(hass)
    orphans: list[Rule] = []
    for rule in rules:
        entry = registry.async_get(rule.entity_id)
        if entry is None or entry.disabled_by is not None:
            orphans.append(rule)
    return orphans


@callback
def async_resolve_entity(hass: HomeAssistant, rule: Rule) -> tuple[str | None, str]:
    """Find the entity a rule is bound to.

    Returns ``(entity_id, status)`` where status is ``ok`` (unchanged),
    ``rebound`` (the entity was renamed or recreated and the rule follows it),
    ``missing`` (nothing matches any more) or ``disabled``.
    """
    registry = er.async_get(hass)
    entry = registry.async_get(rule.entity_id)
    if entry is not None:
        if entry.disabled_by is not None:
            return rule.entity_id, STATUS_DISABLED
        return rule.entity_id, STATUS_OK

    if rule.entity_unique_id:
        for candidate in registry.entities.values():
            if candidate.domain != EVENT_DOMAIN or candidate.unique_id != rule.entity_unique_id:
                continue
            if rule.device_id is not None and candidate.device_id != rule.device_id:
                continue
            return candidate.entity_id, STATUS_REBOUND

    if rule.device_id:
        candidates = [
            candidate
            for candidate in er.async_entries_for_device(registry, rule.device_id, include_disabled_entities=True)
            if candidate.domain == EVENT_DOMAIN
        ]
        if len(candidates) == 1:
            candidate = candidates[0]
            if candidate.disabled_by is not None:
                return candidate.entity_id, STATUS_DISABLED
            return candidate.entity_id, STATUS_REBOUND

    return None, STATUS_MISSING
