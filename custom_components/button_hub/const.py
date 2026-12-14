"""Constants for the Button Hub integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "button_hub"
INTEGRATION_NAME: Final = "Центр беспроводных выключателей"

# Global rule storage (.storage/button_hub.bindings). Rules are not kept in the
# config entry options: they must survive re-adding the integration.
STORAGE_KEY: Final = "button_hub.bindings"
STORAGE_VERSION: Final = 2
STORAGE_MINOR_VERSION: Final = 1

# Hub settings, stored in the options of the config entry.
CONF_DEBOUNCE_MS: Final = "debounce_ms"
CONF_RESOLUTION_MS: Final = "resolution_ms"
CONF_OBSERVER: Final = "observer"
CONF_DEFAULT_MAX_EXCEEDED: Final = "default_max_exceeded"

DEFAULT_DEBOUNCE_MS: Final = 300
DEFAULT_RESOLUTION_MS: Final = 500
DEFAULT_OBSERVER: Final = False
DEFAULT_MAX_EXCEEDED: Final = "SILENT"

MIN_TIMING_MS: Final = 0
MAX_TIMING_MS: Final = 5000

# Log levels offered for the "maximum number of runs exceeded" message.
MAX_EXCEEDED_CHOICES: Final[list[str]] = ["SILENT", "DEBUG", "INFO", "WARNING", "ERROR"]

# Rules
MAX_RULE_NAME_LENGTH: Final = 120
MAX_RULE_RUNS: Final = 10
MAX_PRESS_COUNT: Final = 20

# Engine
CAPTURE_HISTORY_SIZE: Final = 100

EVENT_DOMAIN: Final = "event"
BUTTON_DEVICE_CLASS: Final = "button"

# Attributes of an event entity (homeassistant.components.event)
ATTR_EVENT_TYPE: Final = "event_type"
ATTR_EVENT_TYPES: Final = "event_types"
ATTR_PRESS_COUNT: Final = "press_count"

# Sidebar panel
PANEL_URL_PATH: Final = "button_hub"
PANEL_TITLE: Final = "Центр кнопок"
PANEL_ICON: Final = "mdi:gesture-tap-button"
PANEL_ELEMENT: Final = "button-hub-panel"
PANEL_FILENAME: Final = "button_hub-panel.js"

# Services
SERVICE_RELOAD: Final = "reload"
SERVICE_LIST_BINDINGS: Final = "list_bindings"
SERVICE_SIMULATE: Final = "simulate"
SERVICE_EXPORT: Final = "export"
SERVICE_IMPORT: Final = "import"
SERVICE_CAPTURE: Final = "capture"

# YAML files scanned for automations that already handle a remote.
AUTOMATIONS_YAML: Final = "automations.yaml"
DEVICE_AUTOMATIONS_YAML: Final = "device_automations.yaml"
