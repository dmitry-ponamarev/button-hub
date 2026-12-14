"""Execution engine of the Button Hub integration.

One subscription watches the event entities used by the rules. For every new
event the raw event type is normalized, deduplicated, resolved against the
rules and finally executed through a native Home Assistant ``Script``.
"""

from __future__ import annotations

import logging
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

import voluptuous as vol
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Context, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import condition as condition_helper
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.issue_registry import IssueSeverity
from homeassistant.helpers.script import DATA_SCRIPTS, Script
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    ATTR_EVENT_TYPE,
    ATTR_EVENT_TYPES,
    ATTR_PRESS_COUNT,
    CAPTURE_HISTORY_SIZE,
    CONF_DEBOUNCE_MS,
    CONF_OBSERVER,
    CONF_RESOLUTION_MS,
    DEFAULT_DEBOUNCE_MS,
    DEFAULT_OBSERVER,
    DEFAULT_RESOLUTION_MS,
    DOMAIN,
    EVENT_DOMAIN,
    MAX_RULE_RUNS,
    MAX_TIMING_MS,
    MIN_TIMING_MS,
)
from .discovery import (
    STATUS_REBOUND,
    async_entity_exists,
    async_event_types,
    async_list_entities,
    async_resolve_entity,
)
from .gestures import (
    EVENT_TYPE_MULTI_PRESS,
    Gesture,
    click_rank,
    coerce_press_count,
    is_sequential_source,
    normalize_gesture,
)
from .models import Rule
from .repairs import (
    ISSUE_GESTURE_CONFLICT,
    ISSUE_PRESS_COUNT_UNSUPPORTED,
    ISSUE_RULE_BROKEN,
    ISSUE_RULE_INVALID,
    ISSUE_SWITCH_UNAVAILABLE,
    ISSUE_YAML_AUTOMATION,
    HubIssue,
    async_refresh_issues,
)
from .scanner import YamlDeviceTrigger, async_scan_yaml_automations
from .storage import RuleStore

_LOGGER = logging.getLogger(__name__)

MESSAGE_KIND_EVENT: Final = "event"
MESSAGE_KIND_STATE: Final = "state"


def _clean_timing(value: Any, default: int) -> int:
    """Return a timing option in milliseconds within the allowed range."""
    try:
        timing = int(value)
    except (TypeError, ValueError):
        return default
    return min(MAX_TIMING_MS, max(MIN_TIMING_MS, timing))


@dataclass(slots=True)
class HubSettings:
    """Settings of the hub, stored in the options of the config entry."""

    debounce_ms: int = DEFAULT_DEBOUNCE_MS
    resolution_ms: int = DEFAULT_RESOLUTION_MS
    observer: bool = DEFAULT_OBSERVER

    @classmethod
    def from_options(cls, options: Mapping[str, Any] | None) -> HubSettings:
        """Build settings from config entry options."""
        options = options or {}
        return cls(
            debounce_ms=_clean_timing(options.get(CONF_DEBOUNCE_MS), DEFAULT_DEBOUNCE_MS),
            resolution_ms=_clean_timing(options.get(CONF_RESOLUTION_MS), DEFAULT_RESOLUTION_MS),
            observer=bool(options.get(CONF_OBSERVER, DEFAULT_OBSERVER)),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable settings."""
        return {
            CONF_DEBOUNCE_MS: self.debounce_ms,
            CONF_RESOLUTION_MS: self.resolution_ms,
            CONF_OBSERVER: self.observer,
        }


@dataclass(slots=True)
class CapturedEvent:
    """One event entity change as seen by the engine."""

    time: str
    entity_id: str
    event_type: str
    press_count: int | None
    gesture: Gesture | None
    matched: list[str] = field(default_factory=list)
    executed: list[str] = field(default_factory=list)
    suppressed: bool = False
    ignored: bool = False
    observer: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return JSON serializable data for the panel and diagnostics."""
        return {
            "kind": MESSAGE_KIND_EVENT,
            "time": self.time,
            "entity_id": self.entity_id,
            "event_type": self.event_type,
            "press_count": self.press_count,
            "gesture": self.gesture.name if self.gesture is not None else None,
            "matched": list(self.matched),
            "executed": list(self.executed),
            "suppressed": self.suppressed,
            "ignored": self.ignored,
            "observer": self.observer,
        }


@dataclass(slots=True)
class _PendingGesture:
    """A click gesture waiting for the resolution window to expire."""

    rank: int
    cancel: CALLBACK_TYPE
    captured: CapturedEvent
    state: State
    context: Context


class RuleScriptError(ValueError):
    """Raised when the actions or conditions of a rule are not valid script syntax."""


class RuleRunner:
    """Wrapper around a native ``Script`` for one rule."""

    def __init__(self, hass: HomeAssistant, rule: Rule) -> None:
        """Initialize the runner."""
        self.rule = rule
        try:
            # Validating compiles the templates of the stored JSON into Template objects.
            actions = cv.SCRIPT_SCHEMA([dict(action) for action in rule.actions])
            conditions = cv.CONDITIONS_SCHEMA([dict(condition) for condition in rule.conditions]) if rule.conditions else []
        except (vol.Invalid, ValueError, HomeAssistantError) as err:
            raise RuleScriptError(str(err)) from err

        sequence: list[dict[str, Any]] = list(actions)
        if conditions:
            sequence = [{"if": list(conditions), "then": sequence}]
        self.script = Script(
            hass,
            sequence,
            f"rule_{rule.id}",
            DOMAIN,
            max_exceeded=rule.max_exceeded,
            max_runs=MAX_RULE_RUNS,
            script_mode=rule.mode,
            logger=_LOGGER,
            log_exceptions=False,
            running_description=f"{DOMAIN} rule {rule.label}",
        )

    async def async_run(self, variables: dict[str, Any], context: Context) -> None:
        """Run the rule's script."""
        await self.script.async_run(variables, context)


class ButtonHubEngine:
    """Watch the buttons, resolve gestures and run the matching rules."""

    def __init__(self, hass: HomeAssistant, store: RuleStore, settings: HubSettings) -> None:
        """Initialize the engine."""
        self.hass = hass
        self._store = store
        self._settings = settings
        self._runners: dict[str, RuleRunner] = {}
        self._rules_by_entity: dict[str, list[Rule]] = {}
        self._device_ids: set[str] = set()
        self._tracked_entities: list[str] = []
        self._unsub_state: CALLBACK_TYPE | None = None
        self._unsub_registry: list[CALLBACK_TYPE] = []
        self._initial_states: dict[str, str | None] = {}
        self._last_seen: dict[tuple[str, str, int | None], float] = {}
        self._pending: dict[str, _PendingGesture] = {}
        self._recent: deque[CapturedEvent] = deque(maxlen=CAPTURE_HISTORY_SIZE)
        self._capture_listeners: set[Callable[[dict[str, Any]], None]] = set()
        self._capture_service = False
        self._issues: list[HubIssue] = []
        self._invalid: dict[str, str] = {}
        self._yaml_device_ids: set[str] = set()
        self._yaml_triggers: list[YamlDeviceTrigger] = []
        self._stats: dict[str, int] = {
            "events": 0,
            "ignored": 0,
            "deduplicated": 0,
            "suppressed": 0,
            "unmatched": 0,
            "conflicts": 0,
            "executed": 0,
            "errors": 0,
        }
        self._last_error: str | None = None
        self._started = False

    # ------------------------------------------------------------------ setup

    async def async_start(self) -> None:
        """Start watching the buttons."""
        if self._started:
            return
        self._started = True
        self._unsub_registry = [
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._handle_registry_event),
            self.hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, self._handle_registry_event),
        ]
        await self.async_reload_rules()

    async def async_stop(self) -> None:
        """Stop watching the buttons and release every script."""
        self._started = False
        self._cancel_pending()
        if self._unsub_state is not None:
            self._unsub_state()
            self._unsub_state = None
        for unsubscribe in self._unsub_registry:
            unsubscribe()
        self._unsub_registry = []
        await self._async_release_runners()
        self._runners = {}
        self._rules_by_entity = {}
        self._tracked_entities = []
        self._capture_listeners.clear()

    @property
    def settings(self) -> HubSettings:
        """Return the current settings."""
        return self._settings

    @property
    def started(self) -> bool:
        """Return True when the engine is watching the buttons."""
        return self._started

    @callback
    def async_update_settings(self, settings: HubSettings) -> None:
        """Apply new settings. Rules are not reloaded."""
        self._settings = settings

    async def async_reload_rules(self) -> None:
        """Rebuild subscriptions and scripts from the stored rules."""
        self._cancel_pending()
        rules = self._store.rules

        rebound: dict[str, Rule] = {}
        for rule in rules:
            entity_id, status = async_resolve_entity(self.hass, rule)
            if status == STATUS_REBOUND and entity_id is not None and entity_id != rule.entity_id:
                _LOGGER.info("Rule %s follows %s to %s", rule.label, rule.entity_id, entity_id)
                rebound[rule.id] = rule.copy_with(entity_id=entity_id)
        if rebound:
            rules = [rebound.get(rule.id, rule) for rule in rules]
            await self._store.async_replace(rules)

        await self._async_release_runners()
        self._runners = {}
        self._rules_by_entity = {}
        self._device_ids = set()
        self._invalid = {}
        for rule in rules:
            self._rules_by_entity.setdefault(rule.entity_id, []).append(rule)
            if rule.device_id:
                self._device_ids.add(rule.device_id)
            if rule.enabled and rule.actions:
                try:
                    self._runners[rule.id] = RuleRunner(self.hass, rule)
                except RuleScriptError as err:
                    _LOGGER.error("Rule %s cannot run: %s", rule.label, err)
                    self._invalid[rule.id] = str(err)

        self._async_resubscribe()
        await self._async_refresh_issues(rules)

    @callback
    def _async_resubscribe(self) -> None:
        """Subscribe to exactly the entities that can produce an event we need."""
        if self._unsub_state is not None:
            self._unsub_state()
            self._unsub_state = None

        entity_ids = {
            entity_id
            for entity_id, rules in self._rules_by_entity.items()
            if any(rule.id in self._runners for rule in rules) and async_entity_exists(self.hass, entity_id)
        }
        if self.capture_enabled:
            entity_ids.update(info.entity_id for info in async_list_entities(self.hass, buttons_only=True))

        self._tracked_entities = sorted(entity_ids)
        # Remember the current state: an event entity restores its last event
        # when Home Assistant starts, and that must not run any action.
        self._initial_states = {
            entity_id: (state.state if (state := self.hass.states.get(entity_id)) is not None else None)
            for entity_id in self._tracked_entities
        }
        if self._tracked_entities:
            self._unsub_state = async_track_state_change_event(self.hass, self._tracked_entities, self._handle_state_event)

    async def _async_release_runners(self) -> None:
        """Stop the scripts of the previous rules and drop them from the global list."""
        if not self._runners:
            return
        released = set()
        for runner in self._runners.values():
            await runner.script.async_stop()
            released.add(id(runner.script))
        scripts = self.hass.data.get(DATA_SCRIPTS)
        if scripts:
            scripts[:] = [entry for entry in scripts if id(entry["instance"]) not in released]

    @callback
    def _handle_registry_event(self, event: Event) -> None:
        """Rebuild subscriptions when a relevant registry entry changes."""
        if not self._started:
            return
        if event.event_type == er.EVENT_ENTITY_REGISTRY_UPDATED:
            entity_id = event.data.get("entity_id")
            if isinstance(entity_id, str) and entity_id.split(".", 1)[0] != EVENT_DOMAIN:
                return
        else:
            device_id = event.data.get("device_id")
            if isinstance(device_id, str) and device_id not in self._device_ids:
                return
        self.hass.async_create_task(self.async_reload_rules(), "button_hub registry reload")

    # ------------------------------------------------------------- event flow

    @callback
    def _handle_state_event(self, event: Event[EventStateChangedData]) -> None:
        """Handle a state change of a tracked event entity."""
        new_state = event.data["new_state"]
        old_state = event.data["old_state"]
        if new_state is None or new_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        event_type = new_state.attributes.get(ATTR_EVENT_TYPE)
        if not isinstance(event_type, str) or not event_type:
            return
        if old_state is None or old_state.state == new_state.state:
            # The first state of an entity or an attribute-only change: no event.
            return
        entity_id = new_state.entity_id
        initial = self._initial_states.get(entity_id)
        if initial is not None and initial == new_state.state:
            # Restored state of an event entity after a restart.
            return

        self._stats["events"] += 1
        raw_types = new_state.attributes.get(ATTR_EVENT_TYPES)
        event_types = [item for item in raw_types if isinstance(item, str)] if isinstance(raw_types, list) else []
        raw_count = new_state.attributes.get(ATTR_PRESS_COUNT)
        gesture = normalize_gesture(event_type, raw_count, event_types)
        captured = CapturedEvent(
            time=dt_util.utcnow().isoformat(),
            entity_id=entity_id,
            event_type=event_type,
            press_count=coerce_press_count(raw_count),
            gesture=gesture,
        )

        if gesture is None:
            self._stats["ignored"] += 1
            captured.ignored = True
            self._record(captured)
            return

        key = (entity_id, gesture.name, gesture.press_count)
        now = self.hass.loop.time()
        last_seen = self._last_seen.get(key)
        if last_seen is not None and now - last_seen < self._settings.debounce_ms / 1000:
            self._stats["deduplicated"] += 1
            return
        self._last_seen[key] = now

        rank = click_rank(gesture)
        window = self._settings.resolution_ms / 1000
        if rank is not None and window > 0 and event_type.strip().lower() == EVENT_TYPE_MULTI_PRESS:
            # Only ZHA reports every press of a sequence as multi_press, so only
            # those gestures can be followed by a higher one.
            self._async_defer_gesture(captured, new_state, event.context, rank, window)
            return

        self._async_fire_gesture(captured, new_state, event.context)

    @callback
    def _async_defer_gesture(
        self, captured: CapturedEvent, state: State, context: Context, rank: int, window: float
    ) -> None:
        """Wait for the resolution window before running a click gesture."""
        entity_id = captured.entity_id
        pending = self._pending.pop(entity_id, None)
        if pending is not None:
            pending.cancel()
            if pending.rank < rank:
                # A double click arrived while the single click was waiting.
                self._stats["suppressed"] += 1
                pending.captured.suppressed = True
                self._record(pending.captured)
            else:
                self._async_fire_gesture(pending.captured, pending.state, pending.context)

        @callback
        def _fire(_now: datetime) -> None:
            self._async_fire_pending(entity_id, captured)

        cancel = async_call_later(self.hass, window, _fire)
        self._pending[entity_id] = _PendingGesture(rank, cancel, captured, state, context)

    @callback
    def _async_fire_pending(self, entity_id: str, captured: CapturedEvent) -> None:
        """Run a gesture whose resolution window expired."""
        pending = self._pending.get(entity_id)
        if pending is None or pending.captured is not captured:
            return
        del self._pending[entity_id]
        self._async_fire_gesture(pending.captured, pending.state, pending.context)

    @callback
    def _cancel_pending(self) -> None:
        """Drop every gesture that is waiting for its resolution window."""
        for pending in self._pending.values():
            pending.cancel()
        self._pending.clear()

    @callback
    def _async_fire_gesture(self, captured: CapturedEvent, state: State, context: Context) -> None:
        """Run every rule that matches the gesture."""
        gesture = captured.gesture
        if gesture is None:
            return
        rules = self._matching_rules(captured.entity_id, gesture)
        captured.matched = [rule.id for rule in rules]
        if not rules:
            self._stats["unmatched"] += 1
            self._record(captured)
            return

        if len(rules) > 1:
            self._stats["conflicts"] += 1
            _LOGGER.warning(
                "Gesture %s on %s matches %s rules (%s); running all of them",
                gesture,
                captured.entity_id,
                len(rules),
                ", ".join(rule.label for rule in rules),
            )

        if self._settings.observer:
            captured.observer = True
            _LOGGER.info(
                "Observer mode: gesture %s on %s would run %s",
                gesture,
                captured.entity_id,
                ", ".join(rule.label for rule in rules),
            )
            self._record(captured)
            return

        for rule in rules:
            runner = self._runners.get(rule.id)
            if runner is None:
                continue
            captured.executed.append(rule.id)
            self._stats["executed"] += 1
            variables = {
                "trigger": {
                    "platform": DOMAIN,
                    "entity_id": state.entity_id,
                    "event_type": captured.event_type,
                    "press_count": captured.press_count,
                    "gesture": gesture.name,
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "state": state.state,
                },
                "rule": rule.to_dict(),
            }
            self.hass.async_create_task(
                self._async_run_rule(runner, variables, context),
                f"{DOMAIN} rule {rule.id}",
            )
        self._record(captured)

    async def _async_run_rule(self, runner: RuleRunner, variables: dict[str, Any], context: Context) -> None:
        """Run one rule and remember the last error."""
        try:
            await runner.async_run(variables, context)
        except Exception as err:  # noqa: BLE001 - a failing action must not break the hub
            self._stats["errors"] += 1
            self._last_error = f"{runner.rule.label}: {err}"
            _LOGGER.exception("Error running rule %s", runner.rule.label)

    def _matching_rules(self, entity_id: str, gesture: Gesture) -> list[Rule]:
        """Return the enabled rules of an entity that match a gesture."""
        return [
            rule
            for rule in self._rules_by_entity.get(entity_id, ())
            if rule.id in self._runners and rule.matches(gesture)
        ]

    # ---------------------------------------------------------------- capture

    @property
    def capture_enabled(self) -> bool:
        """Return True while presses are being recorded."""
        return self._capture_service or bool(self._capture_listeners)

    @property
    def recent_events(self) -> list[dict[str, Any]]:
        """Return the recorded presses, most recent first."""
        return [captured.to_dict() for captured in self._recent]

    @callback
    def async_set_capture(self, enabled: bool) -> None:
        """Turn the capture mode on or off."""
        if self._capture_service == enabled:
            return
        self._capture_service = enabled
        if self._started:
            self._async_resubscribe()
        self._async_notify_state()

    @callback
    def async_subscribe_capture(self, listener: Callable[[dict[str, Any]], None]) -> CALLBACK_TYPE:
        """Subscribe to captured presses; capture is on while there is a listener."""
        was_enabled = self.capture_enabled
        self._capture_listeners.add(listener)
        if not was_enabled and self._started:
            self._async_resubscribe()

        @callback
        def _unsubscribe() -> None:
            self._capture_listeners.discard(listener)
            if not self.capture_enabled and self._started:
                self._async_resubscribe()

        return _unsubscribe

    @callback
    def _record(self, captured: CapturedEvent) -> None:
        """Store a press and forward it to the capture listeners."""
        if not self.capture_enabled:
            return
        self._recent.appendleft(captured)
        self._async_notify({"kind": MESSAGE_KIND_EVENT, **captured.to_dict()})

    @callback
    def _async_notify_state(self) -> None:
        """Tell the capture listeners that capture was switched on or off."""
        self._async_notify({"kind": MESSAGE_KIND_STATE, "enabled": self.capture_enabled})

    @callback
    def _async_notify(self, message: dict[str, Any]) -> None:
        """Send a message to every capture listener."""
        for listener in list(self._capture_listeners):
            try:
                listener(message)
            except Exception:  # noqa: BLE001 - a broken listener must not break the hub
                _LOGGER.exception("Error in a capture listener")

    # -------------------------------------------------------------- inspection

    @property
    def stats(self) -> dict[str, Any]:
        """Return counters for diagnostics."""
        return {
            **self._stats,
            "tracked_entities": len(self._tracked_entities),
            "rules": sum(len(rules) for rules in self._rules_by_entity.values()),
            "active_rules": len(self._runners),
            "pending_gestures": len(self._pending),
            "capture_enabled": self.capture_enabled,
            "last_error": self._last_error,
        }

    @property
    def issues(self) -> list[HubIssue]:
        """Return the repairs issues found during the last reload."""
        return list(self._issues)

    @property
    def yaml_triggers(self) -> list[YamlDeviceTrigger]:
        """Return the device triggers found in the YAML automations."""
        return list(self._yaml_triggers)

    @property
    def yaml_device_ids(self) -> set[str]:
        """Return the devices that YAML automations already trigger."""
        return set(self._yaml_device_ids)

    def conflict_groups(self) -> list[dict[str, Any]]:
        """Return the gestures that have several enabled rules."""
        groups: dict[tuple[str, str, int | None], list[Rule]] = {}
        for rules in self._rules_by_entity.values():
            for rule in rules:
                if rule.enabled:
                    groups.setdefault(rule.conflict_key, []).append(rule)
        return [
            {
                "entity_id": entity_id,
                "gesture": gesture,
                "press_count": press_count,
                "rule_ids": [rule.id for rule in group],
            }
            for (entity_id, gesture, press_count), group in groups.items()
            if len(group) > 1
        ]

    async def async_simulate(self, entity_id: str, event_type: str, press_count: Any = None) -> dict[str, Any]:
        """Report what a gesture would do, without running anything."""
        event_types = async_event_types(self.hass, entity_id)
        gesture = normalize_gesture(event_type, press_count, event_types)
        result: dict[str, Any] = {
            "entity_id": entity_id,
            "event_type": event_type,
            "press_count": coerce_press_count(press_count),
            "gesture": gesture.name if gesture is not None else None,
            "ignored": gesture is None,
            "matches": [],
        }
        if gesture is None:
            return result

        rules = self._matching_rules(entity_id, gesture)
        for rule in rules:
            passed: bool | None = None
            if rule.conditions:
                try:
                    # Validation expands shorthands and compiles templates.
                    conditions = cv.CONDITIONS_SCHEMA([dict(condition) for condition in rule.conditions])
                    check = await condition_helper.async_from_config(
                        self.hass, {"condition": "and", "conditions": list(conditions)}
                    )
                    passed = bool(check(self.hass, {}))
                except Exception as err:  # noqa: BLE001 - report, never raise
                    _LOGGER.warning("Cannot evaluate the conditions of rule %s: %s", rule.label, err)
            result["matches"].append(
                {
                    "rule_id": rule.id,
                    "name": rule.name,
                    "enabled": rule.enabled,
                    "conditions_passed": passed,
                    "actions": [dict(action) for action in rule.actions],
                    "conflict": len(rules) > 1,
                }
            )
        return result

    # ----------------------------------------------------------------- repairs

    async def _async_refresh_issues(self, rules: Iterable[Rule]) -> None:
        """Recompute the repairs issues for the current rules."""
        registry = er.async_get(self.hass)
        device_registry = dr.async_get(self.hass)
        issues: list[HubIssue] = []
        groups: dict[tuple[str, str, int | None], list[Rule]] = {}

        for rule in rules:
            entry = registry.async_get(rule.entity_id)
            if entry is None or entry.disabled_by is not None:
                issues.append(
                    HubIssue(
                        f"{ISSUE_SWITCH_UNAVAILABLE}_{slugify(rule.id)}",
                        ISSUE_SWITCH_UNAVAILABLE,
                        IssueSeverity.WARNING,
                        {"rule": rule.label, "entity_id": rule.entity_id},
                    )
                )
                continue
            if rule.enabled and rule.press_count is not None:
                event_types = async_event_types(self.hass, rule.entity_id)
                if event_types and not is_sequential_source(event_types):
                    issues.append(
                        HubIssue(
                            f"{ISSUE_PRESS_COUNT_UNSUPPORTED}_{slugify(rule.id)}",
                            ISSUE_PRESS_COUNT_UNSUPPORTED,
                            IssueSeverity.WARNING,
                            {
                                "rule": rule.label,
                                "entity_id": rule.entity_id,
                                "press_count": str(rule.press_count),
                            },
                        )
                    )
            if rule.enabled:
                groups.setdefault(rule.conflict_key, []).append(rule)

        for (entity_id, gesture, press_count), group in groups.items():
            if len(group) < 2:
                continue
            suffix = f"_{press_count}" if press_count is not None else "_any"
            issues.append(
                HubIssue(
                    f"{ISSUE_GESTURE_CONFLICT}_{slugify(entity_id)}_{slugify(gesture)}{suffix}",
                    ISSUE_GESTURE_CONFLICT,
                    IssueSeverity.WARNING,
                    {
                        "entity_id": entity_id,
                        "gesture": gesture if press_count is None else f"{gesture}×{press_count}",
                        "rules": ", ".join(rule.label for rule in group),
                    },
                )
            )

        self._yaml_triggers = await async_scan_yaml_automations(self.hass)
        by_device: dict[str, list[YamlDeviceTrigger]] = {}
        for trigger in self._yaml_triggers:
            by_device.setdefault(trigger.device_id, []).append(trigger)
        self._yaml_device_ids = set(by_device)
        for device_id in sorted({rule.device_id for rule in rules if rule.device_id} & by_device.keys()):
            device = device_registry.async_get(device_id)
            name = (device.name_by_user or device.name) if device is not None else device_id
            triggers = by_device[device_id]
            issues.append(
                HubIssue(
                    f"{ISSUE_YAML_AUTOMATION}_{slugify(device_id)}",
                    ISSUE_YAML_AUTOMATION,
                    IssueSeverity.WARNING,
                    {
                        "device": name or device_id,
                        "sources": ", ".join(sorted({trigger.source for trigger in triggers})),
                        "count": str(len(triggers)),
                    },
                )
            )

        for broken in self._store.quarantined:
            index = broken.get("index")
            issues.append(
                HubIssue(
                    f"{ISSUE_RULE_BROKEN}_{index if index is not None else 'all'}",
                    ISSUE_RULE_BROKEN,
                    IssueSeverity.ERROR,
                    {"index": str(index), "error": str(broken.get("error", ""))},
                )
            )

        for rule in rules:
            if (error := self._invalid.get(rule.id)) is not None:
                issues.append(
                    HubIssue(
                        f"{ISSUE_RULE_INVALID}_{slugify(rule.id)}",
                        ISSUE_RULE_INVALID,
                        IssueSeverity.ERROR,
                        {"rule": rule.label, "entity_id": rule.entity_id, "error": error},
                    )
                )

        self._issues = issues
        async_refresh_issues(self.hass, issues)
