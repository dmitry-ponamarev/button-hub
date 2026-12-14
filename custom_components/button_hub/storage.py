"""Persistent storage of the rules (.storage/button_hub.bindings)."""

from __future__ import annotations

import logging
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DEFAULT_MAX_EXCEEDED, STORAGE_KEY, STORAGE_MINOR_VERSION, STORAGE_VERSION
from .gestures import normalize_gesture
from .models import Rule, RuleValidationError

_LOGGER = logging.getLogger(__name__)

IMPORT_MERGE: Final = "merge"
IMPORT_REPLACE: Final = "replace"


def _migrate_v1_rule(raw: dict[str, Any]) -> dict[str, Any]:
    """Convert a version 1 rule (raw ``event_type``) to the version 2 shape.

    Version 1 stored the event type as the integration reported it, for example
    ``double`` (Zigbee2MQTT) or ``single_press`` (ZHA), and had no press count,
    conditions, mode or log level.
    """
    migrated = dict(raw)
    event_type = migrated.pop("event_type", None)
    if "gesture" not in migrated and isinstance(event_type, str):
        gesture = normalize_gesture(event_type, migrated.get("press_count"))
        migrated["gesture"] = gesture.name if gesture is not None else f"raw:{event_type}"
        if gesture is not None and gesture.press_count is not None:
            migrated["press_count"] = gesture.press_count
    migrated.setdefault("conditions", [])
    migrated.setdefault("mode", "single")
    migrated.setdefault("max_exceeded", DEFAULT_MAX_EXCEEDED)
    migrated.setdefault("enabled", True)
    migrated.setdefault("name", "")
    return migrated


def migrate_data(old_major_version: int, old_data: Any) -> dict[str, Any]:
    """Migrate stored data to the current major version."""
    if old_major_version == 1:
        if isinstance(old_data, dict):
            rules = old_data.get("rules", [])
        elif isinstance(old_data, list):
            rules = old_data
        else:
            rules = []
        return {"rules": [_migrate_v1_rule(rule) for rule in rules if isinstance(rule, dict)]}
    if isinstance(old_data, dict):
        return dict(old_data)
    return {"rules": []}


class _BindingsStore(Store[dict[str, Any]]):
    """Store with the migration from the version 1 rule shape."""

    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: Any
    ) -> dict[str, Any]:
        """Migrate data written by an older version of the integration."""
        _LOGGER.info(
            "Migrating %s from version %s.%s to %s.%s",
            STORAGE_KEY,
            old_major_version,
            old_minor_version,
            STORAGE_VERSION,
            STORAGE_MINOR_VERSION,
        )
        return migrate_data(old_major_version, old_data)


class RuleStore:
    """Load, validate and save the list of rules."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the store."""
        self.hass = hass
        self._store: Store[dict[str, Any]] = _BindingsStore(
            hass,
            STORAGE_VERSION,
            STORAGE_KEY,
            private=True,
            atomic_writes=True,
            minor_version=STORAGE_MINOR_VERSION,
        )
        self._rules: list[Rule] = []
        self._quarantined: list[dict[str, Any]] = []
        self._loaded = False

    @property
    def rules(self) -> list[Rule]:
        """Return a copy of the valid rules."""
        return list(self._rules)

    @property
    def quarantined(self) -> list[dict[str, Any]]:
        """Return the stored entries that could not be loaded as rules."""
        return [dict(entry) for entry in self._quarantined]

    @property
    def loaded(self) -> bool:
        """Return True when the store has been read from disk."""
        return self._loaded

    async def async_load(self) -> None:
        """Read the rules from disk; broken entries are quarantined."""
        data = await self._store.async_load()
        self._rules = []
        self._quarantined = []
        self._loaded = True

        raw_rules: Any = (data or {}).get("rules", []) if isinstance(data, dict) else []
        if not isinstance(raw_rules, list):
            _LOGGER.error("The stored rules are not a list; starting with no rules")
            self._quarantined.append({"index": None, "error": "rules is not a list", "data": data})
            return

        for index, raw in enumerate(raw_rules):
            try:
                self._rules.append(Rule.from_dict(raw))
            except RuleValidationError as err:
                _LOGGER.warning("Skipping broken rule #%s in storage: %s", index, err)
                self._quarantined.append({"index": index, "error": str(err), "data": raw})

    async def async_save(self) -> None:
        """Write the rules to disk."""
        await self._store.async_save({"rules": [rule.to_dict() for rule in self._rules]})

    def get(self, rule_id: str) -> Rule | None:
        """Return a rule by id."""
        return next((rule for rule in self._rules if rule.id == rule_id), None)

    def find(self, entity_id: str, gesture: str, press_count: int | None) -> list[Rule]:
        """Return the rules with exactly this key."""
        return [rule for rule in self._rules if rule.conflict_key == (entity_id, gesture, press_count)]

    async def async_add(self, rule: Rule) -> None:
        """Add a rule and save."""
        self._rules.append(rule)
        await self.async_save()

    async def async_update(self, rule: Rule) -> None:
        """Replace a rule with the same id and save."""
        for index, existing in enumerate(self._rules):
            if existing.id == rule.id:
                self._rules[index] = rule
                break
        else:
            self._rules.append(rule)
        await self.async_save()

    async def async_remove(self, rule_id: str) -> bool:
        """Remove a rule by id and save. Returns True when a rule was removed."""
        before = len(self._rules)
        self._rules = [rule for rule in self._rules if rule.id != rule_id]
        if len(self._rules) == before:
            return False
        await self.async_save()
        return True

    async def async_replace(self, rules: list[Rule]) -> None:
        """Replace all rules and save."""
        self._rules = list(rules)
        await self.async_save()

    async def async_import(self, rules: list[Rule], mode: str = IMPORT_MERGE) -> tuple[int, int]:
        """Import rules, merging by id or replacing everything.

        Returns the number of added and updated rules.
        """
        if mode == IMPORT_REPLACE:
            await self.async_replace(rules)
            return len(rules), 0

        added = updated = 0
        by_id = {rule.id: index for index, rule in enumerate(self._rules)}
        for rule in rules:
            if (index := by_id.get(rule.id)) is None:
                by_id[rule.id] = len(self._rules)
                self._rules.append(rule)
                added += 1
            else:
                self._rules[index] = rule
                updated += 1
        await self.async_save()
        return added, updated
