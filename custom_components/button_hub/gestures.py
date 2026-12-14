"""Gesture normalization for the Button Hub integration.

Different integrations name the same physical action differently:

* ZHA reports ``single_press`` / ``multi_press`` (with ``press_count``) /
  ``long_press_start`` / ``press_end`` on one event entity per button;
* Zigbee2MQTT reports ``single`` / ``double`` / ``hold`` / ``release``;
* MQTT and Tuya bridges report whatever the firmware sends.

A rule stores a *normalized* gesture so that one rule means the same thing
regardless of the ecosystem. Unknown event types are kept as ``raw:<event_type>``
instead of being dropped.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Final

GESTURE_SINGLE: Final = "single"
GESTURE_DOUBLE: Final = "double"
GESTURE_TRIPLE: Final = "triple"
GESTURE_LONG: Final = "long"
GESTURE_RELEASE: Final = "release"

CANONICAL_GESTURES: Final[tuple[str, ...]] = (
    GESTURE_SINGLE,
    GESTURE_DOUBLE,
    GESTURE_TRIPLE,
    GESTURE_LONG,
    GESTURE_RELEASE,
)

RAW_PREFIX: Final = "raw:"
RAW_MULTI_PRESS: Final = f"{RAW_PREFIX}multi_press"

EVENT_TYPE_MULTI_PRESS: Final = "multi_press"
EVENT_TYPE_PRESS_START: Final = "press_start"

#: Raw event type (lower case) -> normalized gesture. Everything that is not
#: listed here becomes ``raw:<event_type>``.
EVENT_TYPE_MAP: Final[dict[str, str]] = {
    # ZHA
    "single_press": GESTURE_SINGLE,
    "long_press_start": GESTURE_LONG,
    "long_press_end": GESTURE_RELEASE,
    "press_end": GESTURE_RELEASE,
    # Zigbee2MQTT and the usual MQTT / Tuya names
    "single": GESTURE_SINGLE,
    "single_click": GESTURE_SINGLE,
    "press": GESTURE_SINGLE,
    "click": GESTURE_SINGLE,
    "double": GESTURE_DOUBLE,
    "double_click": GESTURE_DOUBLE,
    "triple": GESTURE_TRIPLE,
    "triple_click": GESTURE_TRIPLE,
    "long": GESTURE_LONG,
    "hold": GESTURE_LONG,
    "long_press": GESTURE_LONG,
    "long_click": GESTURE_LONG,
    "release": GESTURE_RELEASE,
}

#: Rank of click-count gestures. A higher rank supersedes a lower one that is
#: still waiting inside the resolution window (single -> double -> triple).
_CLICK_RANK: Final[dict[str, int]] = {
    GESTURE_SINGLE: 1,
    GESTURE_DOUBLE: 2,
    GESTURE_TRIPLE: 3,
}


@dataclass(frozen=True, slots=True)
class Gesture:
    """A normalized gesture as reported by an event entity."""

    name: str
    press_count: int | None = None

    @property
    def is_raw(self) -> bool:
        """Return True for gestures that were not normalized."""
        return self.name.startswith(RAW_PREFIX)

    def __str__(self) -> str:
        """Return a readable representation used in logs and labels."""
        if self.press_count is None:
            return self.name
        return f"{self.name}x{self.press_count}"


@dataclass(frozen=True, slots=True)
class GestureOption:
    """A gesture a rule can be created for on a specific entity."""

    gesture: str
    press_count: int | None
    event_types: tuple[str, ...]

    @property
    def value(self) -> str:
        """Return the value stored in a rule."""
        return self.gesture


def coerce_press_count(value: Any) -> int | None:
    """Return ``value`` as a positive press count, or None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        count = int(value)
    except (TypeError, ValueError):
        return None
    return count if count >= 1 else None


def normalize_gesture(
    event_type: Any,
    press_count: Any = None,
    event_types: Iterable[str] | None = None,
) -> Gesture | None:
    """Normalize a raw event type.

    ``event_types`` is the list of event types the entity can emit (the
    ``event_types`` state attribute). It is only needed to decide whether
    ``press_start`` is the entity's only event type.

    Returns None when the event must be ignored.
    """
    if not isinstance(event_type, str) or not (raw := event_type.strip()):
        return None
    count = coerce_press_count(press_count)
    key = raw.lower()

    if key == EVENT_TYPE_MULTI_PRESS:
        # ZHA reports every press of a sequence: the count tells them apart.
        if count in _CLICK_RANK.values():
            name = next(name for name, rank in _CLICK_RANK.items() if rank == count)
            return Gesture(name, count)
        return Gesture(RAW_MULTI_PRESS, count)

    if key == EVENT_TYPE_PRESS_START:
        # press_start precedes every other ZHA event and carries no information
        # on its own. Only when the entity has nothing else it means "pressed".
        known = {item.strip().lower() for item in (event_types or ()) if isinstance(item, str) and item.strip()}
        if known and known != {EVENT_TYPE_PRESS_START}:
            return None
        return Gesture(GESTURE_SINGLE, count)

    if (name := EVENT_TYPE_MAP.get(key)) is None:
        return Gesture(f"{RAW_PREFIX}{raw}", count)
    return Gesture(name, count)


def gesture_options(event_types: Iterable[str] | None) -> list[GestureOption]:
    """Return the gestures a rule can be created for.

    The list is derived from the event types of one entity, so a remote that
    cannot report a double click never offers a "double" rule.
    """
    types = [item for item in dict.fromkeys(event_types or ()) if isinstance(item, str) and item.strip()]
    if not types:
        # The entity is unavailable or does not advertise its event types.
        return [GestureOption(name, None, ()) for name in CANONICAL_GESTURES]

    by_name: dict[str, GestureOption] = {}
    for raw in types:
        if raw.strip().lower() == EVENT_TYPE_MULTI_PRESS:
            candidates = [
                GestureOption(GESTURE_SINGLE, 1, (raw,)),
                GestureOption(GESTURE_DOUBLE, 2, (raw,)),
                GestureOption(GESTURE_TRIPLE, 3, (raw,)),
                GestureOption(RAW_MULTI_PRESS, None, (raw,)),
            ]
        else:
            gesture = normalize_gesture(raw, None, types)
            if gesture is None:
                continue
            candidates = [GestureOption(gesture.name, gesture.press_count, (raw,))]

        for option in candidates:
            existing = by_name.get(option.gesture)
            if existing is None:
                by_name[option.gesture] = option
                continue
            merged = tuple(dict.fromkeys((*existing.event_types, *option.event_types)))
            # Prefer the option that carries a press_count hint (multi_press).
            press_count = existing.press_count if existing.press_count is not None else option.press_count
            by_name[option.gesture] = GestureOption(option.gesture, press_count, merged)

    order = {name: index for index, name in enumerate(CANONICAL_GESTURES)}
    return sorted(by_name.values(), key=lambda option: (order.get(option.gesture, len(order)), option.gesture))


def is_valid_gesture(name: Any) -> bool:
    """Return True when ``name`` can be stored in a rule."""
    if not isinstance(name, str) or not name:
        return False
    if name in CANONICAL_GESTURES:
        return True
    return name.startswith(RAW_PREFIX) and len(name) > len(RAW_PREFIX)


def supports_gesture(event_types: Iterable[str] | None, gesture: str) -> bool:
    """Return True when an entity with ``event_types`` can report ``gesture``."""
    if not is_valid_gesture(gesture):
        return False
    return any(option.gesture == gesture for option in gesture_options(event_types))


def click_rank(gesture: Gesture) -> int | None:
    """Return the rank of a click-count gesture, or None for other gestures."""
    if (rank := _CLICK_RANK.get(gesture.name)) is not None:
        return rank
    if gesture.name == RAW_MULTI_PRESS and gesture.press_count is not None:
        return gesture.press_count
    return None


def is_sequential_source(event_types: Iterable[str] | None) -> bool:
    """Return True for sources that report every press of a click sequence.

    ZHA does: a double click produces ``multi_press`` with ``press_count`` 1 and
    then 2, so the single click has to wait for the resolution window. Other
    sources report only the final gesture and need no window.
    """
    return any(isinstance(item, str) and item.strip().lower() == EVENT_TYPE_MULTI_PRESS for item in (event_types or ()))


def matches_rule(rule_gesture: str, rule_press_count: int | None, gesture: Gesture) -> bool:
    """Return True when a rule's gesture matches an incoming gesture.

    A rule without ``press_count`` matches any press count.
    """
    if rule_gesture != gesture.name:
        return False
    return rule_press_count is None or rule_press_count == gesture.press_count
