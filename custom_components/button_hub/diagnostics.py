"""Diagnostics for the Button Hub integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .discovery import async_list_switches, async_orphan_rules
from .hub import ButtonHubRuntimeData
from .repairs import issue_to_dict


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    """Return diagnostics for the hub.

    Action and condition payloads are not included: they may carry data that
    does not belong in a diagnostics file.
    """
    hub: ButtonHubRuntimeData = entry.runtime_data
    rules = hub.store.rules

    return {
        "entry": {"version": entry.version, "options": dict(entry.options)},
        "settings": hub.settings.to_dict(),
        "rules": [
            {
                "id": rule.id,
                "label": rule.label,
                "entity_id": rule.entity_id,
                "device_id": rule.device_id,
                "gesture": rule.gesture,
                "press_count": rule.press_count,
                "enabled": rule.enabled,
                "mode": rule.mode,
                "max_exceeded": rule.max_exceeded,
                "action_count": len(rule.actions),
                "condition_count": len(rule.conditions),
            }
            for rule in rules
        ],
        "quarantined_rules": hub.store.quarantined,
        "orphans": [rule.entity_id for rule in async_orphan_rules(hass, rules)],
        "conflicts": hub.engine.conflict_groups(),
        "issues": [issue_to_dict(issue) for issue in hub.engine.issues],
        "stats": hub.engine.stats,
        "switches": [
            switch.to_dict()
            for switch in async_list_switches(hass, rules, buttons_only=True, yaml_device_ids=hub.engine.yaml_device_ids)
        ],
        "yaml_triggers": [trigger.to_dict() for trigger in hub.engine.yaml_triggers],
        "recent_events": hub.engine.recent_events[:20],
    }
