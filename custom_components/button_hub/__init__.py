"""The Button Hub integration.

One config entry is the hub. The rules live in a global store and are executed
by the engine; the options flow and the sidebar panel edit them.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .engine import ButtonHubEngine, HubSettings
from .hub import ButtonHubRuntimeData
from .panel import async_register_panel, async_unregister_panel
from .repairs import async_clear_issues
from .services import async_register_services, async_unregister_services
from .storage import RuleStore

_LOGGER = logging.getLogger(__name__)

type ButtonHubConfigEntry = ConfigEntry[ButtonHubRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: ButtonHubConfigEntry) -> bool:
    """Set up the hub."""
    store = RuleStore(hass)
    await store.async_load()

    settings = HubSettings.from_options(entry.options)
    engine = ButtonHubEngine(hass, store, settings)
    entry.runtime_data = ButtonHubRuntimeData(store=store, engine=engine, settings=settings)

    await engine.async_start()
    async_register_services(hass)
    try:
        await async_register_panel(hass)
    except Exception:  # noqa: BLE001 - the hub must work even without the panel
        _LOGGER.exception("Cannot register the sidebar panel; Button Hub keeps working without it")

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    _LOGGER.debug("Button Hub set up with %s rules", len(store.rules))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ButtonHubConfigEntry) -> bool:
    """Unload the hub."""
    hub: ButtonHubRuntimeData = entry.runtime_data
    await hub.engine.async_stop()
    async_unregister_services(hass)
    async_unregister_panel(hass)
    async_clear_issues(hass)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ButtonHubConfigEntry) -> None:
    """Apply changed options without reloading the whole integration."""
    hub: ButtonHubRuntimeData = entry.runtime_data
    hub.settings = HubSettings.from_options(entry.options)
    hub.engine.async_update_settings(hub.settings)
    await hub.engine.async_reload_rules()


async def async_remove_entry(hass: HomeAssistant, entry: ButtonHubConfigEntry) -> None:
    """Keep the rules when the entry is removed: they live in a global store."""
    _LOGGER.info(
        "Button Hub was removed; %s keeps the rules in .storage/%s.bindings",
        DOMAIN,
        DOMAIN,
    )
