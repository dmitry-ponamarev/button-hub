"""Services of the Button Hub integration."""

from __future__ import annotations

import logging
from typing import Any, Final

import voluptuous as vol
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, Unauthorized, UnknownUser
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    SERVICE_CAPTURE,
    SERVICE_EXPORT,
    SERVICE_IMPORT,
    SERVICE_LIST_BINDINGS,
    SERVICE_RELOAD,
    SERVICE_SIMULATE,
    STORAGE_VERSION,
)
from .hub import ButtonHubRuntimeData, async_get_hub, rule_payload
from .models import Rule, RuleValidationError
from .storage import IMPORT_MERGE, IMPORT_REPLACE

_LOGGER = logging.getLogger(__name__)

ATTR_ENABLED: Final = "enabled"
ATTR_EVENT_TYPE: Final = "event_type"
ATTR_PRESS_COUNT: Final = "press_count"
ATTR_RULES: Final = "rules"
ATTR_MODE: Final = "mode"

SIMULATE_SCHEMA: Final = vol.Schema(
    {
        vol.Required(ATTR_ENTITY_ID): cv.entity_id,
        vol.Required(ATTR_EVENT_TYPE): cv.string,
        vol.Optional(ATTR_PRESS_COUNT): vol.Coerce(int),
    }
)

IMPORT_SCHEMA: Final = vol.Schema(
    {
        vol.Required(ATTR_RULES): vol.All([dict], vol.Length(min=1)),
        vol.Optional(ATTR_MODE, default=IMPORT_MERGE): vol.In([IMPORT_MERGE, IMPORT_REPLACE]),
    }
)

CAPTURE_SCHEMA: Final = vol.Schema({vol.Required(ATTR_ENABLED): cv.boolean})


def _hub_or_raise(hass: HomeAssistant) -> ButtonHubRuntimeData:
    """Return the loaded hub or fail the service call."""
    if (hub := async_get_hub(hass)) is None:
        raise HomeAssistantError("Button Hub is not loaded")
    return hub


async def _async_require_admin(hass: HomeAssistant, call: ServiceCall) -> None:
    """Reject the call when it comes from a non-admin user."""
    if not call.context.user_id:
        return
    user = await hass.auth.async_get_user(call.context.user_id)
    if user is None:
        raise UnknownUser(context=call.context)
    if not user.is_admin:
        raise Unauthorized(context=call.context)


def async_register_services(hass: HomeAssistant) -> None:
    """Register the services of the integration once."""
    if hass.services.has_service(DOMAIN, SERVICE_RELOAD):
        return

    async def _async_reload(call: ServiceCall) -> None:
        await _hub_or_raise(hass).engine.async_reload_rules()

    async def _async_list_bindings(call: ServiceCall) -> ServiceResponse:
        # The actions of a rule can carry codes and tokens.
        await _async_require_admin(hass, call)
        return {"rules": [rule_payload(rule) for rule in _hub_or_raise(hass).store.rules]}

    async def _async_simulate(call: ServiceCall) -> ServiceResponse:
        await _async_require_admin(hass, call)
        hub = _hub_or_raise(hass)
        return await hub.engine.async_simulate(
            call.data[ATTR_ENTITY_ID], call.data[ATTR_EVENT_TYPE], call.data.get(ATTR_PRESS_COUNT)
        )

    async def _async_export(call: ServiceCall) -> ServiceResponse:
        await _async_require_admin(hass, call)
        return {
            "version": STORAGE_VERSION,
            "rules": [rule.to_dict() for rule in _hub_or_raise(hass).store.rules],
        }

    async def _async_import(call: ServiceCall) -> ServiceResponse:
        await _async_require_admin(hass, call)
        hub = _hub_or_raise(hass)
        rules: list[Rule] = []
        errors: list[dict[str, Any]] = []
        for index, raw in enumerate(call.data[ATTR_RULES]):
            try:
                rules.append(Rule.from_dict(raw))
            except RuleValidationError as err:
                errors.append({"index": index, "error": str(err)})
        added, updated = await hub.store.async_import(rules, call.data[ATTR_MODE])
        await hub.engine.async_reload_rules()
        return {"added": added, "updated": updated, "skipped": len(errors), "errors": errors}

    async def _async_capture(call: ServiceCall) -> None:
        _hub_or_raise(hass).engine.async_set_capture(call.data[ATTR_ENABLED])

    hass.services.async_register(DOMAIN, SERVICE_RELOAD, _async_reload)
    hass.services.async_register(
        DOMAIN, SERVICE_LIST_BINDINGS, _async_list_bindings, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SIMULATE,
        _async_simulate,
        SIMULATE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(DOMAIN, SERVICE_EXPORT, _async_export, supports_response=SupportsResponse.ONLY)
    hass.services.async_register(
        DOMAIN, SERVICE_IMPORT, _async_import, IMPORT_SCHEMA, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(DOMAIN, SERVICE_CAPTURE, _async_capture, CAPTURE_SCHEMA)


def async_unregister_services(hass: HomeAssistant) -> None:
    """Remove the services of the integration."""
    for service in (
        SERVICE_RELOAD,
        SERVICE_LIST_BINDINGS,
        SERVICE_SIMULATE,
        SERVICE_EXPORT,
        SERVICE_IMPORT,
        SERVICE_CAPTURE,
    ):
        hass.services.async_remove(DOMAIN, service)
