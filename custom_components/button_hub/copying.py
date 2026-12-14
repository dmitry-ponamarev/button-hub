"""Copy rules to other remotes.

Copying keeps the gesture and the actions and only replaces the button. A rule
is copied to a target entity when that entity is "the same button" on another
remote: it belongs to another device, has the same button label and can report
the gesture.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.util import ulid as ulid_util

from .discovery import async_list_entities
from .gestures import is_sequential_source, supports_gesture
from .models import Rule
from .storage import RuleStore

REASON_SOURCE_MISSING: Final = "source_missing"
REASON_TARGET_MISSING: Final = "target_missing"
REASON_SAME_ENTITY: Final = "same_entity"
REASON_LABEL_MISMATCH: Final = "label_mismatch"
REASON_GESTURE_UNSUPPORTED: Final = "gesture_unsupported"
REASON_DUPLICATE: Final = "duplicate"


@dataclass(slots=True)
class CopyResult:
    """Outcome of a copy operation."""

    created: list[Rule] = field(default_factory=list)
    skipped: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable data."""
        return {
            "created": [rule.to_dict() for rule in self.created],
            "skipped": [dict(item) for item in self.skipped],
        }


def _copy_name(rule: Rule, source_device: str | None, target_device: str | None) -> str:
    """Return the name of a copy, replacing the source remote with the target one."""
    if not rule.name:
        return ""
    if not target_device:
        return rule.name
    if source_device and rule.name.lower().startswith(source_device.lower()):
        return f"{target_device}{rule.name[len(source_device) :]}"
    if rule.name.lower().startswith(target_device.lower()):
        return rule.name
    return f"{target_device}: {rule.name}"


async def async_copy_rules(
    hass: HomeAssistant,
    store: RuleStore,
    source_rules: Iterable[Rule],
    target_entity_ids: Iterable[str],
) -> CopyResult:
    """Copy rules to target entities and save the result."""
    result = CopyResult()
    entities = {info.entity_id: info for info in async_list_entities(hass, store.rules, buttons_only=False)}
    taken = {rule.conflict_key for rule in store.rules}

    for rule in source_rules:
        source = entities.get(rule.entity_id)
        if source is None:
            result.skipped.append({"rule_id": rule.id, "entity_id": rule.entity_id, "reason": REASON_SOURCE_MISSING})
            continue

        for entity_id in target_entity_ids:
            target = entities.get(entity_id)
            if target is None:
                result.skipped.append({"rule_id": rule.id, "entity_id": entity_id, "reason": REASON_TARGET_MISSING})
                continue
            if entity_id == rule.entity_id:
                result.skipped.append({"rule_id": rule.id, "entity_id": entity_id, "reason": REASON_SAME_ENTITY})
                continue
            if target.label != source.label or target.device_id == source.device_id:
                result.skipped.append({"rule_id": rule.id, "entity_id": entity_id, "reason": REASON_LABEL_MISMATCH})
                continue
            if not supports_gesture(target.event_types, rule.gesture):
                result.skipped.append({"rule_id": rule.id, "entity_id": entity_id, "reason": REASON_GESTURE_UNSUPPORTED})
                continue

            # Only sources that count presses can satisfy a press_count.
            press_count = rule.press_count if is_sequential_source(target.event_types) else None
            key = (entity_id, rule.gesture, press_count)
            if key in taken:
                result.skipped.append({"rule_id": rule.id, "entity_id": entity_id, "reason": REASON_DUPLICATE})
                continue

            copy = rule.copy_with(
                id=ulid_util.ulid(),
                device_id=target.device_id,
                entity_id=entity_id,
                entity_unique_id=target.unique_id,
                press_count=press_count,
                name=_copy_name(rule, source.device_name, target.device_name),
            )
            result.created.append(copy)
            taken.add(key)

    if result.created:
        await store.async_replace([*store.rules, *result.created])
    return result
