"""Rule model for the Button Hub integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Final

from homeassistant.helpers.script import SCRIPT_MODE_CHOICES, SCRIPT_MODE_SINGLE
from homeassistant.util import ulid as ulid_util

from .const import DEFAULT_MAX_EXCEEDED, EVENT_DOMAIN, MAX_RULE_NAME_LENGTH
from .gestures import Gesture, coerce_press_count, is_valid_gesture, matches_rule

_LOGGER = logging.getLogger(__name__)

MAX_EXCEEDED_SILENT: Final = "SILENT"


class RuleValidationError(ValueError):
    """Raised when stored or imported data cannot be turned into a rule."""


def _clean_max_exceeded(value: Any) -> str:
    """Return a log level accepted by ``Script``, falling back to the default."""
    if isinstance(value, str):
        candidate = value.strip().upper()
        if candidate == MAX_EXCEEDED_SILENT or (
            candidate in logging.getLevelNamesMapping() and candidate != "NOTSET"
        ):
            return candidate
    return DEFAULT_MAX_EXCEEDED


def _clean_step_list(value: Any, field_name: str) -> list[dict[str, Any]]:
    """Return a list of script steps (actions or conditions)."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise RuleValidationError(f"'{field_name}' must be a list of objects")
    return [dict(item) for item in value]


@dataclass(slots=True)
class Rule:
    """One binding: a gesture on a button triggers a list of actions."""

    id: str
    device_id: str | None
    entity_id: str
    gesture: str
    press_count: int | None = None
    actions: list[dict[str, Any]] = field(default_factory=list)
    conditions: list[dict[str, Any]] = field(default_factory=list)
    mode: str = SCRIPT_MODE_SINGLE
    max_exceeded: str = DEFAULT_MAX_EXCEEDED
    enabled: bool = True
    name: str = ""
    entity_unique_id: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> Rule:
        """Build a rule from stored, imported or user supplied data.

        Raises ``RuleValidationError`` for data that cannot be repaired.
        """
        if not isinstance(data, Mapping):
            raise RuleValidationError("a rule must be an object")

        rule_id = data.get("id")
        if not isinstance(rule_id, str) or not rule_id.strip():
            rule_id = ulid_util.ulid()
        else:
            rule_id = rule_id.strip()

        entity_id = data.get("entity_id")
        if not isinstance(entity_id, str) or "." not in entity_id:
            raise RuleValidationError("'entity_id' is required")
        entity_id = entity_id.strip().lower()
        if entity_id.split(".", 1)[0] != EVENT_DOMAIN:
            raise RuleValidationError(f"'{entity_id}' is not an event entity")

        device_id = data.get("device_id")
        if device_id is not None and not isinstance(device_id, str):
            raise RuleValidationError("'device_id' must be a string or null")
        if isinstance(device_id, str):
            device_id = device_id.strip() or None

        gesture = data.get("gesture")
        if not is_valid_gesture(gesture):
            raise RuleValidationError(f"unknown gesture {gesture!r}")

        unique_id = data.get("entity_unique_id")
        if unique_id is not None and not isinstance(unique_id, str):
            raise RuleValidationError("'entity_unique_id' must be a string or null")

        name = data.get("name")
        if name is None:
            name = ""
        elif not isinstance(name, str):
            raise RuleValidationError("'name' must be a string")

        mode = data.get("mode")
        if not isinstance(mode, str) or mode not in SCRIPT_MODE_CHOICES:
            mode = SCRIPT_MODE_SINGLE

        return cls(
            id=rule_id,
            device_id=device_id,
            entity_id=entity_id,
            gesture=gesture,
            press_count=coerce_press_count(data.get("press_count")),
            actions=_clean_step_list(data.get("actions"), "actions"),
            conditions=_clean_step_list(data.get("conditions"), "conditions"),
            mode=mode,
            max_exceeded=_clean_max_exceeded(data.get("max_exceeded")),
            enabled=bool(data.get("enabled", True)),
            name=name.strip()[:MAX_RULE_NAME_LENGTH],
            entity_unique_id=unique_id or None,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return the rule as JSON serializable data."""
        data: dict[str, Any] = {
            "id": self.id,
            "device_id": self.device_id,
            "entity_id": self.entity_id,
            "gesture": self.gesture,
            "press_count": self.press_count,
            "actions": [dict(action) for action in self.actions],
            "conditions": [dict(condition) for condition in self.conditions],
            "mode": self.mode,
            "max_exceeded": self.max_exceeded,
            "enabled": self.enabled,
            "name": self.name,
        }
        if self.entity_unique_id is not None:
            data["entity_unique_id"] = self.entity_unique_id
        return data

    def copy_with(self, **changes: Any) -> Rule:
        """Return a copy of the rule with ``changes`` applied."""
        return replace(self, **changes)

    @property
    def label(self) -> str:
        """Return a readable name for lists and logs."""
        gesture = self.gesture if self.press_count is None else f"{self.gesture}×{self.press_count}"
        return self.name or f"{self.entity_id} · {gesture}"

    @property
    def conflict_key(self) -> tuple[str, str, int | None]:
        """Return the key that must be unique among rules."""
        return (self.entity_id, self.gesture, self.press_count)

    def matches(self, gesture: Gesture) -> bool:
        """Return True when an incoming gesture triggers this rule."""
        return matches_rule(self.gesture, self.press_count, gesture)
