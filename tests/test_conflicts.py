"""Scanner of YAML automations that already handle a remote (plan 17)."""

from __future__ import annotations

from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import slugify
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.button_hub.const import DOMAIN
from custom_components.button_hub.repairs import ISSUE_YAML_AUTOMATION
from custom_components.button_hub.scanner import async_scan_yaml_automations
from tests.helpers import Z2M_EVENT_TYPES, ZHA_EVENT_TYPES, add_rule, create_remote

AUTOMATIONS = """
- id: '1700000000001'
  alias: Hall light
  trigger:
    - platform: device
      device_id: {hall}
      domain: zha
      type: remote_button_short_press
      subtype: turn_on
  action:
    - action: light.toggle
      target:
        entity_id: light.hall
- id: '1700000000002'
  alias: Motion
  triggers:
    - trigger: state
      entity_id: binary_sensor.motion
  action: []
"""

DEVICE_AUTOMATIONS = """
- device_id: {hall}
  domain: zha
  type: remote_button_double_press
  subtype: turn_off
  trigger: device
- device_id: {kitchen}
  domain: mqtt
  type: action
  trigger: device
  subtype: single
"""


@pytest.fixture
def config_dir(hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the config directory of Home Assistant to a temporary folder."""
    monkeypatch.setattr(hass.config, "config_dir", str(tmp_path))
    return tmp_path


async def test_scanner_reads_both_files(hass: HomeAssistant, config_dir: Path) -> None:
    """Device triggers are found in automations.yaml and device_automations.yaml."""
    (config_dir / "automations.yaml").write_text(AUTOMATIONS.format(hall="hall-id", kitchen="kitchen-id"))
    (config_dir / "device_automations.yaml").write_text(DEVICE_AUTOMATIONS.format(hall="hall-id", kitchen="kitchen-id"))

    triggers = await async_scan_yaml_automations(hass)

    assert [(item.device_id, item.source, item.alias) for item in triggers] == [
        ("hall-id", "automations.yaml", "Hall light"),
        ("hall-id", "device_automations.yaml", None),
        ("kitchen-id", "device_automations.yaml", None),
    ]
    assert triggers[0].trigger["type"] == "remote_button_short_press"


async def test_scanner_without_files(hass: HomeAssistant, config_dir: Path) -> None:
    """Missing or empty files are not an error."""
    assert await async_scan_yaml_automations(hass) == []
    (config_dir / "automations.yaml").write_text("[]\n")
    (config_dir / "device_automations.yaml").write_text("")
    assert await async_scan_yaml_automations(hass) == []


async def test_scanner_tolerates_broken_yaml(
    hass: HomeAssistant, config_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A file that is not valid YAML is reported and skipped."""
    (config_dir / "automations.yaml").write_text("- id: '1'\n  trigger: [\n")
    (config_dir / "device_automations.yaml").write_text(DEVICE_AUTOMATIONS.format(hall="hall-id", kitchen="kitchen-id"))

    triggers = await async_scan_yaml_automations(hass)

    assert [item.device_id for item in triggers] == ["hall-id", "kitchen-id"]
    assert "Cannot read automations.yaml" in caplog.text


async def test_issue_for_a_remote_with_yaml_automation(
    hass: HomeAssistant, hub: MockConfigEntry, config_dir: Path
) -> None:
    """A remote that is already handled by an automation is reported."""
    hall_id, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    kitchen_id, _ = create_remote(hass, "Kitchen", {"Button 1": Z2M_EVENT_TYPES}, platform="mqtt")
    (config_dir / "automations.yaml").write_text(AUTOMATIONS.format(hall=hall_id, kitchen=kitchen_id))
    (config_dir / "device_automations.yaml").write_text(DEVICE_AUTOMATIONS.format(hall=hall_id, kitchen=kitchen_id))

    # No rules yet: nothing to conflict with.
    await hub.runtime_data.engine.async_reload_rules()
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, f"{ISSUE_YAML_AUTOMATION}_{slugify(hall_id)}") is None

    await add_rule(hass, hub, hall["Button 1"], "single", name="Hall single")

    issue = registry.async_get_issue(DOMAIN, f"{ISSUE_YAML_AUTOMATION}_{slugify(hall_id)}")
    assert issue is not None
    assert issue.translation_placeholders == {
        "device": "Hall",
        "sources": "automations.yaml, device_automations.yaml",
        "count": "2",
    }
    # The kitchen remote has a YAML trigger too, but no rule in the hub.
    assert registry.async_get_issue(DOMAIN, f"{ISSUE_YAML_AUTOMATION}_{slugify(kitchen_id)}") is None
    assert hub.runtime_data.engine.yaml_device_ids == {hall_id, kitchen_id}
    assert len(hub.runtime_data.engine.yaml_triggers) == 3


async def test_issue_disappears_when_the_yaml_automation_is_gone(
    hass: HomeAssistant, hub: MockConfigEntry, config_dir: Path
) -> None:
    """Removing the automation from the YAML clears the issue."""
    hall_id, hall = create_remote(hass, "Hall", {"Button 1": ZHA_EVENT_TYPES})
    automations = config_dir / "automations.yaml"
    automations.write_text(AUTOMATIONS.format(hall=hall_id, kitchen="kitchen-id"))
    await add_rule(hass, hub, hall["Button 1"], "single")
    issue_id = f"{ISSUE_YAML_AUTOMATION}_{slugify(hall_id)}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

    automations.write_text("[]\n")
    await hub.runtime_data.engine.async_reload_rules()

    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
