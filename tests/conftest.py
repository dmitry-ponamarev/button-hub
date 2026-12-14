"""Shared fixtures for the Button Hub tests."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.const import DOMAIN

pytest_plugins = ["pytest_homeassistant_custom_component"]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Make custom_components importable for every test."""
    yield


@pytest.fixture(autouse=True)
def auto_enable_socket(socket_enabled):
    """The hub depends on http and frontend, which start a local HTTP server."""
    yield


@pytest.fixture
def calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Record every call of the ``test.run`` service."""
    recorded: list[ServiceCall] = []

    async def _record(call: ServiceCall) -> None:
        recorded.append(call)

    hass.services.async_register("test", "run", _record)
    return recorded


@pytest.fixture
async def hub(hass: HomeAssistant) -> MockConfigEntry:
    """A set up Button Hub entry."""
    entry = MockConfigEntry(domain=DOMAIN, title="Button Hub")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
