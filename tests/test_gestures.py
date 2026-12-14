"""Gesture normalization, options and resolution helpers."""

from __future__ import annotations

import pytest

from custom_components.button_hub.gestures import (
    CANONICAL_GESTURES,
    Gesture,
    click_rank,
    coerce_press_count,
    gesture_options,
    is_sequential_source,
    is_valid_gesture,
    matches_rule,
    normalize_gesture,
    supports_gesture,
)
from tests.helpers import TUYA_EVENT_TYPES, Z2M_EVENT_TYPES, ZHA_EVENT_TYPES


@pytest.mark.parametrize(
    ("event_type", "press_count", "expected"),
    [
        # ZHA
        ("single_press", None, ("single", None)),
        ("multi_press", 1, ("single", 1)),
        ("multi_press", 2, ("double", 2)),
        ("multi_press", 3, ("triple", 3)),
        ("multi_press", 4, ("raw:multi_press", 4)),
        ("multi_press", None, ("raw:multi_press", None)),
        ("long_press_start", None, ("long", None)),
        ("press_end", None, ("release", None)),
        ("long_press_end", None, ("release", None)),
        # Zigbee2MQTT
        ("single", None, ("single", None)),
        ("double", None, ("double", None)),
        ("triple", None, ("triple", None)),
        ("hold", None, ("long", None)),
        ("release", None, ("release", None)),
        # Tuya and generic MQTT
        ("single_click", None, ("single", None)),
        ("double_click", None, ("double", None)),
        ("long_press", None, ("long", None)),
        ("shake", None, ("raw:shake", None)),
        ("rotate_left", None, ("raw:rotate_left", None)),
        # Case and spaces do not matter for known names; raw names are kept as sent
        ("Double", None, ("double", None)),
        (" Shake ", None, ("raw:Shake", None)),
        # press_count of a non multi_press event is kept
        ("double", "2", ("double", 2)),
    ],
)
def test_normalize_known_event_types(event_type: str, press_count: object, expected: tuple[str, int | None]) -> None:
    gesture = normalize_gesture(event_type, press_count)
    assert gesture is not None
    assert (gesture.name, gesture.press_count) == expected


def test_press_start_is_ignored_next_to_other_event_types() -> None:
    assert normalize_gesture("press_start", None, ZHA_EVENT_TYPES) is None
    assert normalize_gesture("press_start", None, ["press_start", "press_end"]) is None


def test_press_start_alone_means_single() -> None:
    assert normalize_gesture("press_start", None, ["press_start"]) == Gesture("single", None)
    # Nothing is known about the entity: treat it as a single press.
    assert normalize_gesture("press_start", None, []) == Gesture("single", None)


def test_invalid_event_types_are_ignored() -> None:
    assert normalize_gesture(None) is None
    assert normalize_gesture("") is None
    assert normalize_gesture("   ") is None
    assert normalize_gesture(42) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, None), (1, 1), (3, 3), ("2", 2), (2.9, 2), (0, None), (-1, None), ("x", None), (True, None)],
)
def test_coerce_press_count(value: object, expected: int | None) -> None:
    assert coerce_press_count(value) == expected


def test_gesture_options_for_zha() -> None:
    options = gesture_options(ZHA_EVENT_TYPES)
    assert [option.gesture for option in options] == [
        "single",
        "double",
        "triple",
        "long",
        "release",
        "raw:multi_press",
        "raw:multi_press_end",
    ]
    by_name = {option.gesture: option for option in options}
    assert by_name["double"].press_count == 2
    assert by_name["double"].event_types == ("multi_press",)
    assert by_name["release"].event_types == ("press_end", "long_press_end")


def test_gesture_options_for_zigbee2mqtt() -> None:
    assert [option.gesture for option in gesture_options(Z2M_EVENT_TYPES)] == ["single", "double", "long", "release"]


def test_gesture_options_for_tuya() -> None:
    assert [option.gesture for option in gesture_options(TUYA_EVENT_TYPES)] == ["single", "double", "long"]


def test_gesture_options_keep_unknown_event_types_raw() -> None:
    options = gesture_options(["single", "shake", "rotate_left", "rotate_right"])
    assert [option.gesture for option in options] == ["single", "raw:rotate_left", "raw:rotate_right", "raw:shake"]


def test_gesture_options_for_unknown_entity() -> None:
    assert [option.gesture for option in gesture_options(None)] == list(CANONICAL_GESTURES)
    assert [option.gesture for option in gesture_options([])] == list(CANONICAL_GESTURES)


def test_gesture_options_for_press_start_only() -> None:
    assert [option.gesture for option in gesture_options(["press_start"])] == ["single"]


def test_is_valid_gesture() -> None:
    assert is_valid_gesture("single")
    assert is_valid_gesture("raw:shake")
    assert not is_valid_gesture("raw:")
    assert not is_valid_gesture("quadruple")
    assert not is_valid_gesture(None)
    assert not is_valid_gesture("")


def test_supports_gesture() -> None:
    assert supports_gesture(Z2M_EVENT_TYPES, "double")
    assert not supports_gesture(Z2M_EVENT_TYPES, "triple")
    assert supports_gesture(ZHA_EVENT_TYPES, "triple")
    assert not supports_gesture(ZHA_EVENT_TYPES, "raw:shake")
    assert not supports_gesture(Z2M_EVENT_TYPES, "raw:multi_press")


def test_click_rank() -> None:
    assert click_rank(Gesture("single", 1)) == 1
    assert click_rank(Gesture("double", 2)) == 2
    assert click_rank(Gesture("triple", 3)) == 3
    assert click_rank(Gesture("raw:multi_press", 4)) == 4
    assert click_rank(Gesture("raw:multi_press", None)) is None
    assert click_rank(Gesture("long")) is None
    assert click_rank(Gesture("release")) is None


def test_is_sequential_source() -> None:
    assert is_sequential_source(ZHA_EVENT_TYPES)
    assert not is_sequential_source(Z2M_EVENT_TYPES)
    assert not is_sequential_source(None)


def test_matches_rule() -> None:
    assert matches_rule("single", None, Gesture("single", 1))
    assert matches_rule("single", 1, Gesture("single", 1))
    assert not matches_rule("single", 2, Gesture("single", 1))
    assert not matches_rule("single", 1, Gesture("single", None))
    assert matches_rule("raw:shake", None, Gesture("raw:shake"))
    assert not matches_rule("double", None, Gesture("triple", 3))
