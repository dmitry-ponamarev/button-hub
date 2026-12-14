"""Guard the shipped translations and service descriptions."""

from __future__ import annotations

import json
import pathlib
from typing import Any

import pytest
import yaml
from homeassistant.helpers.script import SCRIPT_MODE_CHOICES

from custom_components.button_hub import repairs
from custom_components.button_hub.config_flow import MENU_MAIN, MENU_RULE
from custom_components.button_hub.const import MAX_EXCEEDED_CHOICES
from custom_components.button_hub.gestures import CANONICAL_GESTURES

BASE = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "button_hub"
LANGUAGES = ["en", "ru"]


def _load(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _keys(value: Any, prefix: str = "") -> dict[str, Any]:
    """Return every leaf of a nested structure with its path."""
    leaves: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            leaves.update(_keys(item, f"{prefix}.{key}" if prefix else key))
    else:
        leaves[prefix] = value
    return leaves


def _placeholders(text: str) -> set[str]:
    """Return the ``{name}`` placeholders of a text."""
    import re

    return set(re.findall(r"{(\w+)}", text))


def test_english_matches_strings_json() -> None:
    """``strings.json`` is the English source of truth shipped to translators."""
    assert _load(BASE / "strings.json") == _load(BASE / "translations" / "en.json")


@pytest.mark.parametrize("lang", LANGUAGES)
def test_no_empty_translations(lang: str) -> None:
    leaves = _keys(_load(BASE / "translations" / f"{lang}.json"))
    empty = [key for key, value in leaves.items() if not isinstance(value, str) or not value.strip()]
    assert not empty, f"{lang}: empty translations {empty}"


def test_russian_has_the_same_keys_and_placeholders() -> None:
    english = _keys(_load(BASE / "translations" / "en.json"))
    russian = _keys(_load(BASE / "translations" / "ru.json"))
    assert set(english) == set(russian), f"missing {set(english) - set(russian)}, extra {set(russian) - set(english)}"
    for key, text in english.items():
        assert _placeholders(text) == _placeholders(russian[key]), key


@pytest.mark.parametrize("lang", LANGUAGES)
def test_flow_steps_are_translated(lang: str) -> None:
    data = _load(BASE / "translations" / f"{lang}.json")
    steps = data["options"]["step"]
    forms = ["rules", "entity", "gesture", "actions", "delete", "copy_to", "copy_device", "copy_device_targets", "copy_result", "switches", "settings"]
    missing = [step for step in forms if not steps.get(step, {}).get("title")]
    assert not missing, f"{lang}: steps without a title {missing}"

    assert set(steps["init"]["menu_options"]) == set(MENU_MAIN)
    assert set(steps["rule"]["menu_options"]) == set(MENU_RULE)

    # Every field of every form has a label.
    fields = {
        "rules": ["rule_id"],
        "entity": ["entity_id"],
        "gesture": ["gesture", "press_count"],
        "actions": ["actions", "conditions", "mode", "max_exceeded", "name", "enabled"],
        "copy_device": ["entity_id"],
        "switches": ["switch"],
        "settings": ["debounce_ms", "resolution_ms", "observer", "default_max_exceeded"],
    }
    for step, names in fields.items():
        labels = steps[step].get("data", {})
        assert all(labels.get(name) for name in names), f"{lang}: {step} {names}"

    for key in ("no_actions", "invalid_rule", "unknown_entity"):
        assert data["options"]["error"].get(key), f"{lang}: error {key}"
    for key in ("no_rules", "rule_not_found", "no_copy_targets", "no_source_rules"):
        assert data["options"]["abort"].get(key), f"{lang}: abort {key}"
    assert data["config"]["abort"]["single_instance_allowed"]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_selector_options_are_translated(lang: str) -> None:
    selector = _load(BASE / "translations" / f"{lang}.json")["selector"]
    assert set(selector["gesture"]["options"]) == set(CANONICAL_GESTURES)
    assert set(selector["script_mode"]["options"]) == set(SCRIPT_MODE_CHOICES)
    assert set(selector["max_exceeded"]["options"]) == set(MAX_EXCEEDED_CHOICES)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_issues_are_translated(lang: str) -> None:
    issues = _load(BASE / "translations" / f"{lang}.json")["issues"]
    keys = {value for name, value in vars(repairs).items() if name.startswith("ISSUE_")}
    assert set(issues) == keys
    for key, text in issues.items():
        assert text.get("title") and text.get("description"), key


@pytest.mark.parametrize("lang", LANGUAGES)
def test_services_match_services_yaml(lang: str) -> None:
    services = yaml.safe_load((BASE / "services.yaml").read_text(encoding="utf-8"))
    translated = _load(BASE / "translations" / f"{lang}.json")["services"]
    assert set(services) == set(translated)
    for name, service in services.items():
        assert translated[name].get("name") and translated[name].get("description"), name
        fields = set(service.get("fields", {}))
        assert set(translated[name].get("fields", {})) == fields, name
        for field in fields:
            assert translated[name]["fields"][field].get("name"), f"{name}.{field}"
