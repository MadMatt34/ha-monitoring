"""Tests for integration failures and the Home Assistant repair registry."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState

from custom_components.ha_monitoring.const import DOMAIN
from custom_components.ha_monitoring.helpers import system


def _failed_entry(
    domain,
    state,
    *,
    title="",
    entry_id="entry",
    reason_key=None,
    placeholders=None,
    reason=None,
):
    return SimpleNamespace(
        domain=domain,
        state=state,
        title=title,
        entry_id=entry_id,
        error_reason_translation_key=reason_key,
        error_reason_translation_placeholders=placeholders,
        reason=reason,
    )


async def test_failed_integrations_translate_reasons_and_filter_entries(hass, monkeypatch):
    entries = [
        _failed_entry(
            "demo",
            ConfigEntryState.SETUP_ERROR,
            title="Demo entry",
            reason_key="device_failed",
            placeholders={"device": "Bridge"},
        ),
        _failed_entry(
            "other",
            ConfigEntryState.MIGRATION_ERROR,
            title="",
            entry_id="other_entry",
            reason="Manual reason",
        ),
        _failed_entry("healthy", ConfigEntryState.LOADED),
    ]
    translations = AsyncMock(
        side_effect=[
            {"component.demo.title": "Demo", "component.other.title": "Other"},
            {"component.demo.config.error.device_failed": "Device {device} failed"},
            {f"component.{DOMAIN}.issues.migration_error.title": "Migration failed"},
        ]
    )
    monkeypatch.setattr(system, "async_get_translations", translations)

    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: entries)
        result = await system.async_get_failed_integrations(hass, ["other"])
    assert len(result) == 1
    assert result[0] == {
        "name": "Demo",
        "entry_name": "Demo entry",
        "domain": "demo",
        "entry_id": "entry",
        "state": ConfigEntryState.SETUP_ERROR.value,
        "reason": "Device Bridge failed",
    }
    assert translations.await_count == 3


async def test_failed_integrations_fallbacks_when_translation_is_missing(hass, monkeypatch):
    entries = [
        _failed_entry(
            "demo",
            ConfigEntryState.SETUP_RETRY,
            reason_key="bad",
            placeholders={},
        ),
        _failed_entry(
            "other",
            ConfigEntryState.FAILED_UNLOAD,
            reason="Unload reason",
        ),
    ]
    monkeypatch.setattr(
        system,
        "async_get_translations",
        AsyncMock(
            side_effect=[
                {},
                {},
                {f"component.{DOMAIN}.issues.setup_retry.title": "Retry issue"},
            ]
        ),
    )
    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: entries)
        result = await system.async_get_failed_integrations(hass, [])
    assert result[0]["reason"] == "Retry issue"
    assert result[0]["name"] == "demo"
    assert result[1]["reason"] == "Unload reason"


async def test_failed_integrations_do_not_translate_when_no_entries(hass, monkeypatch):
    translations = AsyncMock()
    monkeypatch.setattr(system, "async_get_translations", translations)
    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: [])
        assert await system.async_get_failed_integrations(hass, []) == []
    translations.assert_not_awaited()


async def test_pending_repairs_filters_inactive_and_dismissed_issues(hass, monkeypatch):
    now = datetime(2026, 12, 20, tzinfo=UTC)
    issues = [
        SimpleNamespace(
            active=True,
            dismissed_version=None,
            domain="demo",
            issue_id="translated",
            translation_key="repair",
            translation_placeholders={"device": "Bridge"},
            created=now,
        ),
        SimpleNamespace(
            active=True,
            dismissed_version=None,
            domain="demo",
            issue_id="plain",
            translation_key=None,
            translation_placeholders=None,
            created=now,
        ),
        SimpleNamespace(
            active=True,
            dismissed_version="1",
            domain="demo",
            issue_id="dismissed",
            translation_key=None,
            translation_placeholders=None,
            created=now,
        ),
        SimpleNamespace(
            active=False,
            dismissed_version=None,
            domain="demo",
            issue_id="inactive",
            translation_key=None,
            translation_placeholders=None,
            created=now,
        ),
    ]
    monkeypatch.setattr(
        system.ir,
        "async_get",
        lambda _: SimpleNamespace(issues={str(index): issue for index, issue in enumerate(issues)}),
    )
    monkeypatch.setattr(
        system,
        "async_get_translations",
        AsyncMock(
            return_value={
                "component.demo.issues.repair.title": "Repair for {device}",
            }
        ),
    )
    monkeypatch.setattr(system, "format_date_local", lambda _: "2026-12-20")

    result = await system.async_get_pending_repairs(hass, ["demo: plain"])
    assert result == [
        {
            "name": "Repair for Bridge",
            "domain": "demo",
            "date": "2026-12-20",
            "issue_id": "translated",
        }
    ]


async def test_pending_repairs_handles_missing_placeholders_and_empty_registry(hass, monkeypatch):
    issue = SimpleNamespace(
        active=True,
        dismissed_version=None,
        domain="demo",
        issue_id="fallback",
        translation_key="repair",
        translation_placeholders={},
        created=datetime(2026, 12, 20, tzinfo=UTC),
    )
    monkeypatch.setattr(
        system.ir,
        "async_get",
        lambda _: SimpleNamespace(issues={"issue": issue}),
    )
    monkeypatch.setattr(
        system,
        "async_get_translations",
        AsyncMock(return_value={"component.demo.issues.repair.title": "Repair for {missing}"}),
    )
    monkeypatch.setattr(system, "format_date_local", lambda _: None)
    result = await system.async_get_pending_repairs(hass, [])
    assert result[0]["name"] == "fallback"
    assert result[0]["date"] == ""

    monkeypatch.setattr(system.ir, "async_get", lambda _: SimpleNamespace(issues={}))
    assert await system.async_get_pending_repairs(hass, []) == []
