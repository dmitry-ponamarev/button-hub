"""Config and options flow of the Button Hub integration.

The config flow creates the single hub entry. Everything else is done in the
options flow, which is a menu: rules, adding a rule, copying a remote, the
inventory of switches and the settings.
"""

from __future__ import annotations

import logging
from typing import Any, Final

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.script import SCRIPT_MODE_CHOICES, SCRIPT_MODE_SINGLE
from homeassistant.helpers.selector import (
    ActionSelector,
    BooleanSelector,
    ConditionSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import ulid as ulid_util

from .const import (
    CONF_DEBOUNCE_MS,
    CONF_DEFAULT_MAX_EXCEEDED,
    CONF_OBSERVER,
    CONF_RESOLUTION_MS,
    DEFAULT_MAX_EXCEEDED,
    DOMAIN,
    EVENT_DOMAIN,
    INTEGRATION_NAME,
    MAX_EXCEEDED_CHOICES,
    MAX_PRESS_COUNT,
    MAX_TIMING_MS,
    MIN_TIMING_MS,
)
from .copying import CopyResult, async_copy_rules
from .discovery import (
    SwitchDeviceInfo,
    SwitchEntityInfo,
    async_event_types,
    async_list_entities,
    async_list_switches,
    async_orphan_rules,
)
from .gestures import gesture_options, supports_gesture
from .hub import ButtonHubRuntimeData
from .models import Rule, RuleValidationError

_LOGGER = logging.getLogger(__name__)

ORPHANS_KEY: Final = "__orphans__"

MENU_MAIN: Final = ["rules", "add_rule", "copy_device", "switches", "settings"]
MENU_RULE: Final = ["edit", "toggle", "duplicate", "copy_to", "delete"]


class ButtonHubConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the single hub entry."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for confirmation and create the entry."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
        return self.async_create_entry(title=INTEGRATION_NAME, data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        """Return the options flow of the hub."""
        return ButtonHubOptionsFlow()


class ButtonHubOptionsFlow(OptionsFlow):
    """Manage the rules, the switches and the settings of the hub."""

    def __init__(self) -> None:
        """Initialize the flow."""
        self._draft: dict[str, Any] = {}
        self._rule_id: str | None = None
        self._source_entity_id: str | None = None
        self._copy_result: CopyResult | None = None

    @property
    def _hub(self) -> ButtonHubRuntimeData:
        """Return the runtime data of the hub."""
        return self.config_entry.runtime_data

    @callback
    def _finish(self, options: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Close the flow, keeping the options unless new ones are given."""
        return self.async_create_entry(title="", data=options if options is not None else dict(self.config_entry.options))

    async def _async_rules_changed(self) -> None:
        """Rebuild the engine after the rules were changed."""
        await self._hub.engine.async_reload_rules()

    def _selected_rule(self) -> Rule | None:
        """Return the rule chosen in the rules step."""
        return self._hub.store.get(self._rule_id) if self._rule_id else None

    # --------------------------------------------------------------------- menu

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the main menu."""
        return self.async_show_menu(step_id="init", menu_options=MENU_MAIN)

    # -------------------------------------------------------------------- rules

    async def async_step_rules(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose a rule to edit, toggle, duplicate, copy or delete."""
        rules = sorted(self._hub.store.rules, key=lambda rule: rule.label.lower())
        if not rules:
            if user_input is None:
                return self.async_show_form(step_id="rules", data_schema=vol.Schema({}))
            return self.async_abort(reason="no_rules")

        if user_input is None:
            options = [SelectOptionDict(value=rule.id, label=rule.label) for rule in rules]
            schema = vol.Schema(
                {
                    vol.Required("rule_id"): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
                    )
                }
            )
            return self.async_show_form(step_id="rules", data_schema=schema)

        self._rule_id = user_input["rule_id"]
        if self._selected_rule() is None:
            return self.async_abort(reason="rule_not_found")
        return await self.async_step_rule()

    async def async_step_rule(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show what can be done with the chosen rule.

        Home Assistant requires a step handler for the step id of a menu.
        """
        return self.async_show_menu(step_id="rule", menu_options=MENU_RULE)

    async def async_step_toggle(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Enable or disable the chosen rule."""
        if (rule := self._selected_rule()) is None:
            return self.async_abort(reason="rule_not_found")
        await self._hub.store.async_update(rule.copy_with(enabled=not rule.enabled))
        await self._async_rules_changed()
        return self._finish()

    async def async_step_duplicate(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create a second rule with the same gesture and actions."""
        if (rule := self._selected_rule()) is None:
            return self.async_abort(reason="rule_not_found")
        name = f"{rule.name} #2" if rule.name else ""
        await self._hub.store.async_add(rule.copy_with(id=ulid_util.ulid(), name=name))
        await self._async_rules_changed()
        return self._finish()

    async def async_step_delete(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Delete the chosen rule after a confirmation."""
        if (rule := self._selected_rule()) is None:
            return self.async_abort(reason="rule_not_found")
        if user_input is None:
            return self.async_show_form(
                step_id="delete",
                data_schema=vol.Schema({}),
                description_placeholders={"rule": rule.label},
            )
        await self._hub.store.async_remove(rule.id)
        await self._async_rules_changed()
        return self._finish()

    # ----------------------------------------------------------- add and edit

    async def async_step_add_rule(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Start a new rule."""
        self._rule_id = None
        self._draft = {}
        return await self.async_step_entity()

    async def async_step_edit(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Edit the chosen rule."""
        if (rule := self._selected_rule()) is None:
            return self.async_abort(reason="rule_not_found")
        self._draft = rule.to_dict()
        return await self.async_step_entity()

    def _entity_schema(self) -> vol.Schema:
        """Return the schema of the button selection."""
        return vol.Schema(
            {
                vol.Required("entity_id", default=self._draft.get("entity_id")): EntitySelector(
                    EntitySelectorConfig(domain=EVENT_DOMAIN)
                )
            }
        )

    def _entity_known(self, entity_id: str) -> bool:
        """Return True when the entity is an event entity known to Home Assistant."""
        entry = er.async_get(self.hass).async_get(entity_id)
        if entry is not None:
            return entry.domain == EVENT_DOMAIN
        return entity_id.startswith(f"{EVENT_DOMAIN}.") and self.hass.states.get(entity_id) is not None

    async def async_step_entity(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the button the rule is bound to."""
        if user_input is None:
            return self.async_show_form(step_id="entity", data_schema=self._entity_schema())

        entity_id = user_input["entity_id"]
        if not self._entity_known(entity_id):
            return self.async_show_form(
                step_id="entity",
                data_schema=self._entity_schema(),
                errors={"entity_id": "unknown_entity"},
            )
        self._draft["entity_id"] = entity_id
        return await self.async_step_gesture()

    async def async_step_gesture(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the gesture and, optionally, the press count."""
        entity_id: str = self._draft["entity_id"]
        event_types = async_event_types(self.hass, entity_id)
        options = gesture_options(event_types)

        if user_input is None:
            values = [option.value for option in options]
            current = self._draft.get("gesture")
            schema = vol.Schema(
                {
                    vol.Required("gesture", default=current if current in values else values[0]): SelectSelector(
                        SelectSelectorConfig(
                            options=[SelectOptionDict(value=option.value, label=option.value) for option in options],
                            mode=SelectSelectorMode.DROPDOWN,
                            translation_key="gesture",
                            sort=False,
                        )
                    ),
                    vol.Optional("press_count", description={"suggested_value": self._draft.get("press_count")}): NumberSelector(
                        NumberSelectorConfig(min=1, max=MAX_PRESS_COUNT, step=1, mode=NumberSelectorMode.BOX)
                    ),
                }
            )
            return self.async_show_form(
                step_id="gesture",
                data_schema=schema,
                description_placeholders={
                    "entity_id": entity_id,
                    "event_types": ", ".join(event_types) or "—",
                },
            )

        self._draft["gesture"] = user_input["gesture"]
        self._draft["press_count"] = user_input.get("press_count")
        return await self.async_step_actions()

    def _actions_schema(self, defaults: dict[str, Any]) -> vol.Schema:
        """Return the schema of the action step."""
        return vol.Schema(
            {
                vol.Required("actions", default=defaults.get("actions") or []): ActionSelector(),
                vol.Optional("conditions", default=defaults.get("conditions") or []): ConditionSelector(),
                vol.Required("mode", default=defaults.get("mode") or SCRIPT_MODE_SINGLE): SelectSelector(
                    SelectSelectorConfig(
                        options=list(SCRIPT_MODE_CHOICES),
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="script_mode",
                    )
                ),
                vol.Required(
                    "max_exceeded",
                    default=defaults.get("max_exceeded")
                    or self.config_entry.options.get(CONF_DEFAULT_MAX_EXCEEDED)
                    or DEFAULT_MAX_EXCEEDED,
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=MAX_EXCEEDED_CHOICES,
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="max_exceeded",
                    )
                ),
                vol.Optional("name", default=defaults.get("name") or ""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Required("enabled", default=defaults.get("enabled", True)): BooleanSelector(),
            }
        )

    def _build_rule(self) -> Rule:
        """Build the rule from the draft."""
        entity_id: str = self._draft["entity_id"]
        entry = er.async_get(self.hass).async_get(entity_id)
        data = {
            **self._draft,
            "id": self._rule_id or ulid_util.ulid(),
            "entity_id": entity_id,
            "device_id": entry.device_id if entry is not None else None,
            "entity_unique_id": entry.unique_id if entry is not None else None,
        }
        return Rule.from_dict(data)

    async def async_step_actions(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the actions, the conditions and the mode, then save."""
        if user_input is None:
            return self.async_show_form(
                step_id="actions",
                data_schema=self._actions_schema(self._draft),
                description_placeholders={"entity_id": self._draft["entity_id"], "gesture": self._draft["gesture"]},
            )

        errors: dict[str, str] = {}
        if not user_input.get("actions"):
            errors["actions"] = "no_actions"
        if errors:
            return self.async_show_form(
                step_id="actions",
                data_schema=self._actions_schema({**self._draft, **user_input}),
                errors=errors,
                description_placeholders={"entity_id": self._draft["entity_id"], "gesture": self._draft["gesture"]},
            )

        self._draft.update(user_input)
        try:
            rule = self._build_rule()
        except RuleValidationError as err:
            _LOGGER.warning("Cannot save the rule: %s", err)
            return self.async_show_form(
                step_id="actions",
                data_schema=self._actions_schema(self._draft),
                errors={"base": "invalid_rule"},
                description_placeholders={"entity_id": self._draft["entity_id"], "gesture": self._draft["gesture"]},
            )

        if self._rule_id:
            await self._hub.store.async_update(rule)
        else:
            await self._hub.store.async_add(rule)
        await self._async_rules_changed()
        return self._finish()

    # ------------------------------------------------------------------ copying

    def _copy_targets(self, rules: list[Rule]) -> list[tuple[str, str]]:
        """Return the entities a set of rules can be copied to."""
        entities = {info.entity_id: info for info in async_list_entities(self.hass, buttons_only=False)}
        targets: dict[str, str] = {}
        for rule in rules:
            source = entities.get(rule.entity_id)
            if source is None:
                continue
            for info in entities.values():
                if info.entity_id == source.entity_id or info.device_id == source.device_id:
                    continue
                if info.label != source.label or not supports_gesture(info.event_types, rule.gesture):
                    continue
                targets[info.entity_id] = f"{info.device_name or info.name} — {info.name} ({info.entity_id})"
        return sorted(targets.items(), key=lambda item: item[1].lower())

    async def async_step_copy_to(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Copy the chosen rule to the same button on other remotes."""
        if (rule := self._selected_rule()) is None:
            return self.async_abort(reason="rule_not_found")
        return await self._async_copy([rule], "copy_to", user_input)

    async def _async_copy(
        self, rules: list[Rule], step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Show the target selection and run the copy."""
        targets = self._copy_targets(rules)
        if user_input is None:
            if not targets:
                return self.async_abort(reason="no_copy_targets")
            schema = vol.Schema(
                {
                    vol.Required("entity_id", default=[entity_id for entity_id, _ in targets]): SelectSelector(
                        SelectSelectorConfig(
                            options=[SelectOptionDict(value=entity_id, label=label) for entity_id, label in targets],
                            multiple=True,
                            mode=SelectSelectorMode.LIST,
                        )
                    )
                }
            )
            return self.async_show_form(
                step_id=step_id,
                data_schema=schema,
                description_placeholders={"rules": str(len(rules)), "targets": str(len(targets))},
            )

        self._copy_result = await async_copy_rules(self.hass, self._hub.store, rules, user_input["entity_id"])
        await self._async_rules_changed()
        return await self.async_step_copy_result()

    async def async_step_copy_device(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the remote whose rules are copied."""
        entities = [
            info
            for info in async_list_entities(self.hass, self._hub.store.rules, buttons_only=False)
            if info.rule_count
        ]
        if not entities:
            if user_input is None:
                return self.async_show_form(step_id="copy_device", data_schema=vol.Schema({}))
            return self.async_abort(reason="no_source_rules")

        if user_input is None:
            options = [
                SelectOptionDict(
                    value=info.entity_id,
                    label=f"{info.device_name or info.name} — {info.name} ({info.rule_count})",
                )
                for info in entities
            ]
            schema = vol.Schema(
                {
                    vol.Required("entity_id"): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
                    )
                }
            )
            return self.async_show_form(step_id="copy_device", data_schema=schema)

        self._source_entity_id = user_input["entity_id"]
        return await self.async_step_copy_device_targets()

    async def async_step_copy_device_targets(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Copy every rule of the chosen remote to the same buttons elsewhere."""
        entities = {info.entity_id: info for info in async_list_entities(self.hass, buttons_only=False)}
        source = entities.get(self._source_entity_id or "")
        if source is None:
            return self.async_abort(reason="no_source_rules")

        if source.device_id:
            rules = [rule for rule in self._hub.store.rules if rule.device_id == source.device_id]
        else:
            rules = [rule for rule in self._hub.store.rules if rule.entity_id == source.entity_id]
        if not rules:
            return self.async_abort(reason="no_source_rules")
        return await self._async_copy(rules, "copy_device_targets", user_input)

    async def async_step_copy_result(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show how many rules were copied."""
        result = self._copy_result or CopyResult()
        if user_input is None:
            details = "\n".join(f"{item['entity_id']}: {item['reason']}" for item in result.skipped) or "—"
            return self.async_show_form(
                step_id="copy_result",
                data_schema=vol.Schema({}),
                description_placeholders={
                    "created": str(len(result.created)),
                    "skipped": str(len(result.skipped)),
                    "details": details,
                },
            )
        return self._finish()

    # ---------------------------------------------------------------- inventory

    @staticmethod
    def _switch_key(switch: SwitchDeviceInfo) -> str:
        """Return the select value of a remote."""
        return switch.device_id or f"entity:{switch.entities[0].entity_id}"

    @staticmethod
    def _entity_line(entity: SwitchEntityInfo) -> str:
        """Return one line of the inventory."""
        flags = ""
        if not entity.available:
            flags += " ✗"
        if entity.has_conflict:
            flags += " ⚠"
        gestures = ", ".join(option.gesture for option in entity.gestures) or "—"
        return f"- {entity.entity_id} — {entity.name}: {gestures} · {entity.rule_count}{flags}"

    def _switch_details(self, switch: SwitchDeviceInfo) -> str:
        """Return the inventory of one remote as Markdown."""
        header = f"**{switch.name}**"
        if switch.manufacturer or switch.model:
            header += f" ({' '.join(part for part in (switch.manufacturer, switch.model) if part)})"
        if switch.has_yaml_automation:
            header += " — YAML"
        return "\n".join([header, *(ButtonHubOptionsFlow._entity_line(entity) for entity in switch.entities)])

    async def async_step_switches(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the inventory of the remotes."""
        rules = self._hub.store.rules
        switches = async_list_switches(
            self.hass, rules, buttons_only=True, yaml_device_ids=self._hub.engine.yaml_device_ids
        )
        orphans = async_orphan_rules(self.hass, rules)
        by_key = {self._switch_key(switch): switch for switch in switches}

        selected = user_input.get("switch") if user_input else None
        if selected == ORPHANS_KEY:
            details = "\n".join(f"- {rule.entity_id} — {rule.label}" for rule in orphans)
        elif selected in by_key:
            details = self._switch_details(by_key[selected])
        else:
            details = ""

        options = [
            SelectOptionDict(value=key, label=f"{switch.name} ({len(switch.entities)})")
            for key, switch in by_key.items()
        ]
        if orphans:
            options.append(
                SelectOptionDict(value=ORPHANS_KEY, label="✗ " + ", ".join(sorted({rule.entity_id for rule in orphans})))
            )

        problems = len(orphans) + sum(1 for switch in switches if switch.has_yaml_automation) + sum(
            1 for switch in switches for entity in switch.entities if entity.has_conflict or not entity.available
        )
        schema = (
            vol.Schema(
                {
                    vol.Required("switch", default=selected or options[0]["value"]): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN, sort=False)
                    )
                }
            )
            if options
            else vol.Schema({})
        )
        return self.async_show_form(
            step_id="switches",
            data_schema=schema,
            description_placeholders={
                "switches": str(len(switches)),
                "buttons": str(sum(len(switch.entities) for switch in switches)),
                "rules": str(len(rules)),
                "problems": str(problems),
                "details": details or "—",
            },
        )

    # ----------------------------------------------------------------- settings

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change the settings of the hub."""
        if user_input is None:
            settings = self._hub.settings
            timing = {
                "min": MIN_TIMING_MS,
                "max": MAX_TIMING_MS,
                "step": 1,
                "unit_of_measurement": "ms",
                "mode": NumberSelectorMode.BOX,
            }
            schema = vol.Schema(
                {
                    vol.Required(CONF_DEBOUNCE_MS, default=settings.debounce_ms): NumberSelector(timing),
                    vol.Required(CONF_RESOLUTION_MS, default=settings.resolution_ms): NumberSelector(timing),
                    vol.Required(CONF_OBSERVER, default=settings.observer): BooleanSelector(),
                    vol.Required(
                        CONF_DEFAULT_MAX_EXCEEDED,
                        default=self.config_entry.options.get(CONF_DEFAULT_MAX_EXCEEDED, DEFAULT_MAX_EXCEEDED),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=MAX_EXCEEDED_CHOICES,
                            mode=SelectSelectorMode.DROPDOWN,
                            translation_key="max_exceeded",
                        )
                    ),
                }
            )
            return self.async_show_form(step_id="settings", data_schema=schema)
        return self._finish({**self.config_entry.options, **user_input})
