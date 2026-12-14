"""Runtime data shared by the services, panel, diagnostics and flows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .discovery import async_list_switches, async_orphan_rules
from .engine import ButtonHubEngine, HubSettings
from .models import Rule
from .storage import RuleStore


@dataclass(slots=True)
class ButtonHubRuntimeData:
    """Objects of the single config entry."""

    store: RuleStore
    engine: ButtonHubEngine
    settings: HubSettings


def async_get_hub(hass: HomeAssistant) -> ButtonHubRuntimeData | None:
    """Return the runtime data of the loaded hub, if there is one."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED and isinstance(entry.runtime_data, ButtonHubRuntimeData):
            return entry.runtime_data
    return None


def rule_payload(rule: Rule) -> dict[str, Any]:
    """Return a rule with its computed label."""
    return {**rule.to_dict(), "label": rule.label}


def build_snapshot(hass: HomeAssistant, hub: ButtonHubRuntimeData) -> dict[str, Any]:
    """Return everything the panel needs to draw the matrix."""
    rules = hub.store.rules
    return {
        "rules": [rule_payload(rule) for rule in rules],
        "switches": [
            switch.to_dict()
            for switch in async_list_switches(hass, rules, buttons_only=True, yaml_device_ids=hub.engine.yaml_device_ids)
        ],
        "orphans": [rule_payload(rule) for rule in async_orphan_rules(hass, rules)],
        "conflicts": hub.engine.conflict_groups(),
        "settings": hub.settings.to_dict(),
        "capture_enabled": hub.engine.capture_enabled,
    }
