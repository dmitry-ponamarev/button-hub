"""Rule model and persistent storage."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant

from custom_components.button_hub.const import STORAGE_KEY, STORAGE_MINOR_VERSION, STORAGE_VERSION
from custom_components.button_hub.models import Rule, RuleValidationError
from custom_components.button_hub.storage import IMPORT_MERGE, IMPORT_REPLACE, RuleStore, migrate_data


def stored(data: object, version: int = STORAGE_VERSION, minor_version: int = STORAGE_MINOR_VERSION) -> dict:
    """Return the on-disk shape of the store."""
    return {"version": version, "minor_version": minor_version, "key": STORAGE_KEY, "data": data}


def rule_data(**changes: object) -> dict:
    """Return valid rule data."""
    data = {
        "id": "01J0000000000000000000000",
        "device_id": "device-1",
        "entity_id": "event.hall_button_1",
        "gesture": "double",
        "actions": [{"action": "test.run"}],
    }
    data.update(changes)
    return data


# ----------------------------------------------------------------------- model


def test_rule_from_dict_fills_defaults() -> None:
    rule = Rule.from_dict(rule_data())
    assert rule.press_count is None
    assert rule.conditions == []
    assert rule.mode == "single"
    assert rule.max_exceeded == "SILENT"
    assert rule.enabled is True
    assert rule.name == ""
    assert rule.entity_unique_id is None
    assert rule.label == "event.hall_button_1 · double"
    assert rule.conflict_key == ("event.hall_button_1", "double", None)


def test_rule_from_dict_normalizes_values() -> None:
    rule = Rule.from_dict(
        rule_data(
            entity_id="EVENT.Hall_Button_1",
            press_count="2",
            mode="restart",
            max_exceeded="warning",
            enabled=0,
            name="  Hall double  ",
            entity_unique_id="uid-1",
        )
    )
    assert rule.entity_id == "event.hall_button_1"
    assert rule.press_count == 2
    assert rule.mode == "restart"
    assert rule.max_exceeded == "WARNING"
    assert rule.enabled is False
    assert rule.name == "Hall double"
    assert rule.label == "Hall double"


def test_rule_from_dict_repairs_soft_errors() -> None:
    rule = Rule.from_dict(rule_data(mode="turbo", max_exceeded="LOUD", press_count=0, id="  "))
    assert rule.mode == "single"
    assert rule.max_exceeded == "SILENT"
    assert rule.press_count is None
    assert rule.id  # a new identifier was generated


def test_rule_from_dict_without_actions() -> None:
    data = rule_data()
    del data["actions"]
    assert Rule.from_dict(data).actions == []


@pytest.mark.parametrize(
    "data",
    [
        "garbage",
        None,
        {"gesture": "single"},
        {"entity_id": "event.a"},
        {"entity_id": "light.a", "gesture": "single"},
        {"entity_id": "event.a", "gesture": "quadruple"},
        {"entity_id": "event.a", "gesture": "raw:"},
        {"entity_id": "event.a", "gesture": "single", "actions": {"action": "test.run"}},
        {"entity_id": "event.a", "gesture": "single", "actions": ["test.run"]},
        {"entity_id": "event.a", "gesture": "single", "conditions": "state"},
        {"entity_id": "event.a", "gesture": "single", "device_id": 5},
        {"entity_id": "event.a", "gesture": "single", "name": 5},
        {"entity_id": "event.a", "gesture": "single", "entity_unique_id": 5},
    ],
)
def test_rule_from_dict_rejects_broken_data(data: object) -> None:
    with pytest.raises(RuleValidationError):
        Rule.from_dict(data)


def test_rule_round_trip() -> None:
    rule = Rule.from_dict(rule_data(press_count=2, conditions=[{"condition": "state"}], entity_unique_id="uid"))
    assert Rule.from_dict(rule.to_dict()) == rule
    assert "entity_unique_id" not in Rule.from_dict(rule_data()).to_dict()


def test_rule_copy_with() -> None:
    rule = Rule.from_dict(rule_data())
    copy = rule.copy_with(id="other", enabled=False)
    assert copy.id == "other"
    assert copy.enabled is False
    assert rule.enabled is True


# --------------------------------------------------------------------- storage


async def test_load_empty_store(hass: HomeAssistant) -> None:
    store = RuleStore(hass)
    await store.async_load()
    assert store.loaded
    assert store.rules == []
    assert store.quarantined == []


async def test_save_and_load_round_trip(hass: HomeAssistant, hass_storage: dict) -> None:
    store = RuleStore(hass)
    await store.async_load()
    rule = Rule.from_dict(rule_data(press_count=2, name="Hall"))
    await store.async_add(rule)

    saved = hass_storage[STORAGE_KEY]
    assert saved["version"] == STORAGE_VERSION
    assert saved["minor_version"] == STORAGE_MINOR_VERSION
    assert saved["data"]["rules"][0]["gesture"] == "double"
    assert saved["data"]["rules"][0]["press_count"] == 2

    reloaded = RuleStore(hass)
    await reloaded.async_load()
    assert reloaded.rules == [rule]
    assert reloaded.get(rule.id) == rule
    assert reloaded.find("event.hall_button_1", "double", 2) == [rule]


async def test_update_and_remove(hass: HomeAssistant, hass_storage: dict) -> None:
    store = RuleStore(hass)
    await store.async_load()
    rule = Rule.from_dict(rule_data())
    await store.async_add(rule)

    await store.async_update(rule.copy_with(name="Renamed"))
    assert store.get(rule.id).name == "Renamed"

    # Updating an unknown id adds the rule.
    other = Rule.from_dict(rule_data(id="other", entity_id="event.hall_button_2"))
    await store.async_update(other)
    assert len(store.rules) == 2

    assert await store.async_remove(rule.id) is True
    assert await store.async_remove(rule.id) is False
    assert [item.id for item in store.rules] == ["other"]
    assert len(hass_storage[STORAGE_KEY]["data"]["rules"]) == 1


async def test_migrates_version_1(hass: HomeAssistant, hass_storage: dict) -> None:
    hass_storage[STORAGE_KEY] = stored(
        {
            "rules": [
                {
                    "id": "r1",
                    "device_id": "d1",
                    "entity_id": "event.a",
                    "event_type": "double",
                    "actions": [{"action": "test.run"}],
                    "name": "Double",
                },
                {"id": "r2", "device_id": "d2", "entity_id": "event.b", "event_type": "multi_press", "press_count": 2},
                {"id": "r3", "device_id": "d3", "entity_id": "event.c", "event_type": "hold", "enabled": False},
                {"id": "r4", "device_id": "d4", "entity_id": "event.d", "event_type": "shake"},
            ]
        },
        version=1,
    )

    store = RuleStore(hass)
    await store.async_load()
    rules = {rule.id: rule for rule in store.rules}

    assert rules["r1"].gesture == "double"
    assert rules["r1"].press_count is None
    assert rules["r1"].mode == "single"
    assert rules["r1"].conditions == []
    assert rules["r1"].name == "Double"
    assert (rules["r2"].gesture, rules["r2"].press_count) == ("double", 2)
    assert rules["r3"].gesture == "long"
    assert rules["r3"].enabled is False
    assert rules["r4"].gesture == "raw:shake"
    assert store.quarantined == []
    # The migrated data was written back with the current version.
    assert hass_storage[STORAGE_KEY]["version"] == STORAGE_VERSION


def test_migrate_data_accepts_a_bare_list() -> None:
    assert migrate_data(1, [{"entity_id": "event.a", "event_type": "single"}]) == {
        "rules": [{"entity_id": "event.a", "gesture": "single", "conditions": [], "mode": "single", "max_exceeded": "SILENT", "enabled": True, "name": ""}]
    }
    assert migrate_data(1, "garbage") == {"rules": []}


async def test_broken_rules_are_quarantined(hass: HomeAssistant, hass_storage: dict) -> None:
    no_actions = rule_data(id="no_actions", entity_id="event.b")
    del no_actions["actions"]
    hass_storage[STORAGE_KEY] = stored(
        {
            "rules": [
                rule_data(id="ok"),
                no_actions,
                {"id": "no_entity", "gesture": "single"},
                {"id": "bad_gesture", "entity_id": "event.c", "gesture": "quadruple"},
                {"id": "not_event", "entity_id": "light.a", "gesture": "single"},
                "garbage",
            ]
        }
    )

    store = RuleStore(hass)
    await store.async_load()

    assert [rule.id for rule in store.rules] == ["ok", "no_actions"]
    assert store.get("no_actions").actions == []
    assert [entry["index"] for entry in store.quarantined] == [2, 3, 4, 5]
    assert "entity_id" in store.quarantined[0]["error"]


async def test_rules_that_are_not_a_list(hass: HomeAssistant, hass_storage: dict) -> None:
    hass_storage[STORAGE_KEY] = stored({"rules": {"id": "x"}})
    store = RuleStore(hass)
    await store.async_load()
    assert store.rules == []
    assert len(store.quarantined) == 1


async def test_import_merge_and_replace(hass: HomeAssistant) -> None:
    store = RuleStore(hass)
    await store.async_load()
    first = Rule.from_dict(rule_data(id="a", name="Old"))
    await store.async_add(first)

    added, updated = await store.async_import(
        [Rule.from_dict(rule_data(id="a", name="New")), Rule.from_dict(rule_data(id="b", entity_id="event.b"))],
        IMPORT_MERGE,
    )
    assert (added, updated) == (1, 1)
    assert store.get("a").name == "New"

    added, updated = await store.async_import([Rule.from_dict(rule_data(id="c", entity_id="event.c"))], IMPORT_REPLACE)
    assert (added, updated) == (1, 0)
    assert [rule.id for rule in store.rules] == ["c"]
