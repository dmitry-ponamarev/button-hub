"""Scan YAML automations for device triggers that already handle a remote.

Automations created in the UI are not scanned: their configuration has no
public API. Only ``automations.yaml`` and ``device_automations.yaml`` are read.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any

import yaml
from homeassistant.core import HomeAssistant

from .const import AUTOMATIONS_YAML, DEVICE_AUTOMATIONS_YAML

_LOGGER = logging.getLogger(__name__)

TRIGGER_DEVICE: str = "device"


@dataclass(frozen=True, slots=True)
class YamlDeviceTrigger:
    """A device trigger found in a YAML file."""

    device_id: str
    source: str
    alias: str | None
    trigger: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable data for diagnostics."""
        return {
            "device_id": self.device_id,
            "source": self.source,
            "alias": self.alias,
            "trigger": dict(self.trigger),
        }


def _is_device_trigger(value: Any) -> bool:
    """Return True for a ``platform: device`` trigger with a device id."""
    if not isinstance(value, dict) or not isinstance(value.get("device_id"), str):
        return False
    return value.get("platform", value.get("trigger")) == TRIGGER_DEVICE


def _extract(data: Any, source: str) -> list[YamlDeviceTrigger]:
    """Return every device trigger in the parsed content of one YAML file."""
    if not isinstance(data, list):
        return []

    found: list[YamlDeviceTrigger] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        alias = item.get("alias") if isinstance(item.get("alias"), str) else None

        if _is_device_trigger(item):
            # device_automations.yaml stores triggers directly
            found.append(YamlDeviceTrigger(item["device_id"], source, alias, item))
            continue

        triggers = item.get("trigger", item.get("triggers"))
        if isinstance(triggers, dict):
            triggers = [triggers]
        if not isinstance(triggers, list):
            continue
        for trigger in triggers:
            if _is_device_trigger(trigger):
                found.append(YamlDeviceTrigger(trigger["device_id"], source, alias, trigger))
    return found


def _scan(paths: tuple[str, ...]) -> list[YamlDeviceTrigger]:
    """Read the YAML files and collect their device triggers (blocking)."""
    found: list[YamlDeviceTrigger] = []
    for path in paths:
        if not os.path.isfile(path):
            continue
        source = os.path.basename(path)
        try:
            with open(path, encoding="utf-8") as handle:
                data = yaml.safe_load(handle)
        except (OSError, yaml.YAMLError) as err:
            _LOGGER.warning("Cannot read %s while looking for device automations: %s", source, err)
            continue
        found.extend(_extract(data, source))
    return found


async def async_scan_yaml_automations(hass: HomeAssistant) -> list[YamlDeviceTrigger]:
    """Return the device triggers found in the YAML automations of the config."""
    paths = (hass.config.path(AUTOMATIONS_YAML), hass.config.path(DEVICE_AUTOMATIONS_YAML))
    return await hass.async_add_executor_job(_scan, paths)
