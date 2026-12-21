"""Tests for backup metadata formatting and event-state handling."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.components.backup import CreateBackupState
from homeassistant.exceptions import HomeAssistantError

from custom_components.ha_monitoring.helpers import backup as backup_helper


def _backup(*, date=None, size=2048):
    return SimpleNamespace(
        date=date or datetime(2026, 12, 20, tzinfo=UTC),
        agents={"agent": SimpleNamespace(size=size)} if size is not None else {},
        failed_agent_ids=["agent"],
        failed_addons=[SimpleNamespace(name="", slug="addon")],
        failed_folders=[SimpleNamespace(value="share")],
    )


def _manager(backups=None, errors=None, schedule=None):
    return SimpleNamespace(
        async_get_backups=AsyncMock(return_value=(backups or {}, errors or {})),
        config=SimpleNamespace(
            data=SimpleNamespace(schedule=SimpleNamespace(next_automatic_backup=schedule))
        ),
    )


def test_format_datetime_handles_all_supported_inputs():
    assert backup_helper._format_dt(None) is None
    assert backup_helper._format_dt("not-a-date") is None
    assert backup_helper._format_dt("2026-12-20T10:00:00+00:00") is not None
    assert backup_helper._format_dt(datetime(2026, 12, 20, tzinfo=UTC)).endswith("+00:00")


def test_format_size_bytes_boundaries():
    assert backup_helper._format_size_bytes(None) is None
    assert backup_helper._format_size_bytes(0) is None
    assert backup_helper._format_size_bytes(-1) is None
    assert backup_helper._format_size_bytes(512) == "512 B"
    assert backup_helper._format_size_bytes(1024) == "1 KB"
    assert backup_helper._format_size_bytes(1024 * 1024) == "1.0 MB"
    assert backup_helper._format_size_bytes(1024**3) == "1.00 GB"


def test_backup_size_requires_agents():
    assert backup_helper._get_backup_size_bytes(SimpleNamespace(agents={})) is None
    agents = {
        "a": SimpleNamespace(size=10),
        "b": SimpleNamespace(size=20),
    }
    assert backup_helper._get_backup_size_bytes(SimpleNamespace(agents=agents)) == 20


def test_empty_backup_info_has_complete_defaults():
    assert backup_helper._empty_backup_info() == {
        "is_ok": True,
        "date_last_run": None,
        "date_last_success": None,
        "date_next_schedule": None,
        "size": None,
        "failure": None,
        "failed_agents": [],
        "failed_addons": [],
        "failed_folders": [],
        "current_agent_errors": {},
    }


def test_apply_backup_details_and_agent_errors():
    info = backup_helper._empty_backup_info()
    backup = _backup(size=2048)
    backup_helper._apply_backup_details(info, backup)
    backup_helper._apply_current_agent_errors(info, {"agent": RuntimeError("offline")})
    assert info["size"] == "2 KB"
    assert info["failed_agents"] == ["agent"]
    assert info["failed_addons"] == ["addon"]
    assert info["failed_folders"] == ["share"]
    assert info["current_agent_errors"] == {"agent": "offline"}


async def test_backup_manager_error_returns_empty_info(hass, monkeypatch):
    manager = SimpleNamespace(async_get_backups=AsyncMock(side_effect=HomeAssistantError))
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: manager)
    assert await backup_helper.async_get_backup_info(hass) == backup_helper._empty_backup_info()


async def test_without_event_uses_latest_backup_and_schedule(hass, monkeypatch):
    latest = _backup(date=datetime(2026, 12, 20, tzinfo=UTC))
    manager = _manager(
        {
            "old": _backup(date=datetime(2026, 12, 19, tzinfo=UTC)),
            "latest": latest,
        },
        {"agent": RuntimeError("busy")},
    )
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: manager)
    info = await backup_helper.async_get_backup_info(hass)
    assert info["date_last_run"] == backup_helper._format_dt(latest.date)
    assert info["date_last_success"] == backup_helper._format_dt(latest.date)
    assert info["current_agent_errors"] == {"agent": "busy"}


async def test_without_event_preserves_previous_state_but_refreshes_agent_errors(hass, monkeypatch):
    previous = backup_helper._empty_backup_info()
    previous["is_ok"] = False
    previous["failure"] = "previous failure"
    manager = _manager(errors={"agent": RuntimeError("current")})
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: manager)
    info = await backup_helper.async_get_backup_info(hass, previous_info=previous)
    assert info["is_ok"] is False
    assert info["failure"] == "previous failure"
    assert info["current_agent_errors"] == {"agent": "current"}


async def test_completed_event_uses_latest_backup(hass, monkeypatch):
    latest = _backup(size=4096)
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: _manager({"latest": latest}))
    event = SimpleNamespace(state=CreateBackupState.COMPLETED)
    info = await backup_helper.async_get_backup_info(hass, backup_event=event)
    assert info["is_ok"] is True
    assert info["failure"] is None
    assert info["size"] == "4 KB"
    assert info["failed_agents"] == ["agent"]


async def test_completed_event_without_backup_uses_event_time_and_previous_size(hass, monkeypatch):
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: _manager())
    previous = backup_helper._empty_backup_info()
    previous["size"] = "3 MB"
    event_time = datetime(2026, 12, 20, tzinfo=UTC)
    info = await backup_helper.async_get_backup_info(
        hass,
        backup_event=SimpleNamespace(state=CreateBackupState.COMPLETED),
        backup_event_time=event_time,
        previous_info=previous,
    )
    assert info["date_last_run"] == backup_helper._format_dt(event_time)
    assert info["date_last_success"] == backup_helper._format_dt(event_time)
    assert info["size"] == "3 MB"


async def test_failed_event_preserves_previous_success_metadata(hass, monkeypatch):
    manager = _manager()
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: manager)
    translations = {"component.ha_monitoring.exceptions.disk_full.message": "Disk full"}
    monkeypatch.setattr(
        backup_helper,
        "async_get_translations",
        AsyncMock(return_value=translations),
    )
    previous = backup_helper._empty_backup_info()
    previous.update(date_last_success="old-success", size="5 MB", failed_agents=["old-agent"])
    event_time = datetime(2026, 12, 20, tzinfo=UTC)
    info = await backup_helper.async_get_backup_info(
        hass,
        backup_event=SimpleNamespace(state=CreateBackupState.FAILED, reason="disk_full"),
        backup_event_time=event_time,
        previous_info=previous,
    )
    assert info["is_ok"] is False
    assert info["failure"] == "Disk full"
    assert info["date_last_run"] == backup_helper._format_dt(event_time)
    assert info["date_last_success"] == "old-success"
    assert info["size"] == "5 MB"
    assert info["failed_agents"] == ["old-agent"]


async def test_failed_event_uses_latest_backup_as_previous_success(hass, monkeypatch):
    latest = _backup()
    monkeypatch.setattr(backup_helper, "async_get_manager", lambda _: _manager({"latest": latest}))
    monkeypatch.setattr(backup_helper, "async_get_translations", AsyncMock(return_value={}))
    info = await backup_helper.async_get_backup_info(
        hass,
        backup_event=SimpleNamespace(state=CreateBackupState.FAILED, reason=None),
    )
    assert info["is_ok"] is False
    assert info["failure"] == "backup_failed"
    assert info["date_last_success"] == backup_helper._format_dt(latest.date)
    assert info["size"] == "2 KB"


async def test_in_progress_event_preserves_previous_state(hass, monkeypatch):
    monkeypatch.setattr(
        backup_helper,
        "async_get_manager",
        lambda _: _manager(errors={"a": ValueError("x")}),
    )
    previous = backup_helper._empty_backup_info()
    previous["failure"] = "still-known"
    info = await backup_helper.async_get_backup_info(
        hass,
        backup_event=SimpleNamespace(state=CreateBackupState.IN_PROGRESS),
        previous_info=previous,
    )
    assert info["failure"] == "still-known"
    assert info["current_agent_errors"] == {"a": "x"}


async def test_failure_translation_falls_back_to_reason(hass, monkeypatch):
    monkeypatch.setattr(backup_helper, "async_get_translations", AsyncMock(return_value={}))
    assert await backup_helper._translate_failure_reason(hass, "unknown_code") == "unknown_code"
