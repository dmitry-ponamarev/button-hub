"""Repairs issues raised by the hub."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.issue_registry import IssueSeverity, async_create_issue, async_delete_issue

from .const import DOMAIN

DATA_ISSUES: Final = f"{DOMAIN}_issues"

ISSUE_SWITCH_UNAVAILABLE: Final = "switch_unavailable"
ISSUE_GESTURE_CONFLICT: Final = "gesture_conflict"
ISSUE_YAML_AUTOMATION: Final = "yaml_automation"
ISSUE_PRESS_COUNT_UNSUPPORTED: Final = "press_count_unsupported"
ISSUE_RULE_BROKEN: Final = "rule_broken"
ISSUE_RULE_INVALID: Final = "rule_invalid"


@dataclass(slots=True)
class HubIssue:
    """One repairs issue the hub wants to be visible."""

    issue_id: str
    translation_key: str
    severity: IssueSeverity
    placeholders: dict[str, str] = field(default_factory=dict)


def async_refresh_issues(hass: HomeAssistant, issues: Iterable[HubIssue]) -> None:
    """Make the registry show exactly ``issues`` and nothing else."""
    wanted = {issue.issue_id: issue for issue in issues}
    known: set[str] = hass.data.get(DATA_ISSUES, set())

    for issue_id in known - wanted.keys():
        async_delete_issue(hass, DOMAIN, issue_id)

    for issue_id, issue in wanted.items():
        async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=issue.severity,
            translation_key=issue.translation_key,
            translation_placeholders=issue.placeholders,
        )

    hass.data[DATA_ISSUES] = set(wanted)


def async_clear_issues(hass: HomeAssistant) -> None:
    """Remove every issue created by the hub."""
    for issue_id in hass.data.pop(DATA_ISSUES, set()):
        async_delete_issue(hass, DOMAIN, issue_id)


def issue_to_dict(issue: HubIssue) -> dict[str, Any]:
    """Return JSON serializable data for diagnostics."""
    return {
        "id": issue.issue_id,
        "type": issue.translation_key,
        "severity": str(issue.severity),
        **issue.placeholders,
    }
