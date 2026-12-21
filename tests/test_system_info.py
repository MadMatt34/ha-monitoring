"""Tests for Home Assistant system and Recorder statistics collection."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.components.hassio import HassioNotReadyError
from homeassistant.config_entries import ConfigEntryState

from custom_components.ha_monitoring.const import DOMAIN
from custom_components.ha_monitoring.helpers import system_info


def _recorder_instance():
    return SimpleNamespace(
        keep_days=10,
        auto_purge=True,
        auto_repack=False,
        commit_interval=5,
        db_url="sqlite:///config/home-assistant_v2.db",
    )


async def test_recorder_info_reads_settings_and_database_size(hass, monkeypatch):
    monkeypatch.setattr(system_info, "get_instance", lambda _: _recorder_instance())
    monkeypatch.setattr(system_info, "dburl_to_path", lambda _: "/config/db")
    monkeypatch.setattr(system_info.os.path, "getsize", lambda _: 2 * 1024 * 1024)

    info = await system_info.async_get_recorder_info(hass)

    assert info == {
        "recorder_keep_days": 10,
        "recorder_auto_purge": True,
        "recorder_auto_repack": False,
        "recorder_commit_interval": 5,
        "database_size_mb": 2.0,
    }


async def test_recorder_info_handles_missing_database_file(hass, monkeypatch):
    monkeypatch.setattr(system_info, "get_instance", lambda _: _recorder_instance())
    monkeypatch.setattr(system_info, "dburl_to_path", lambda _: "/missing/db")

    def missing_file(_):
        raise OSError("missing")

    monkeypatch.setattr(system_info.os.path, "getsize", missing_file)
    info = await system_info.async_get_recorder_info(hass)

    assert info["database_size_mb"] is None
    assert info["recorder_keep_days"] == 10


async def test_system_stats_counts_enabled_entities_and_active_integrations(hass, monkeypatch):
    device_registry = SimpleNamespace(
        devices=[
            SimpleNamespace(disabled_by=None),
            SimpleNamespace(disabled_by="user"),
        ]
    )
    entity_registry = SimpleNamespace(
        entities={
            "one": SimpleNamespace(disabled_by=None, domain="sensor"),
            "two": SimpleNamespace(disabled_by="user", domain="sensor"),
            "three": SimpleNamespace(disabled_by=None, domain="automation"),
        }
    )
    entries = [
        SimpleNamespace(
            state=ConfigEntryState.LOADED,
            disabled_by=None,
            domain="demo",
        ),
        SimpleNamespace(
            state=ConfigEntryState.LOADED,
            disabled_by="user",
            domain="disabled",
        ),
    ]
    monkeypatch.setattr(system_info.dr, "async_get", lambda _: device_registry)
    monkeypatch.setattr(system_info.er, "async_get", lambda _: entity_registry)
    monkeypatch.setattr(
        system_info,
        "async_get_custom_components",
        AsyncMock(return_value={"custom_demo": object(), "not_loaded": object()}),
    )
    monkeypatch.setattr(
        system_info,
        "async_get_translations",
        AsyncMock(
            return_value={
                f"component.{DOMAIN}.common.unknown": "Unknown",
                f"component.{DOMAIN}.common.unknown_os_version": "Unknown OS",
            }
        ),
    )
    monkeypatch.setattr(
        system_info,
        "async_get_recorder_info",
        AsyncMock(
            return_value={
                "recorder_keep_days": 10,
                "recorder_auto_purge": True,
                "recorder_auto_repack": True,
                "recorder_commit_interval": 5,
                "database_size_mb": 12.5,
            }
        ),
    )
    hass.states.async_set("automation.first", "on")
    hass.states.async_set("script.first", "on")
    hass.config.components.add("custom_demo")

    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: entries)
        result = await system_info.async_get_system_stats(
            hass,
            datetime(2026, 12, 20, tzinfo=UTC),
        )

    assert result["devices_count"] == 1
    assert result["entities_count"] == 1
    assert result["automations_count"] == 1
    assert result["scripts_count"] == 1
    assert result["integrations_count"] == 1
    assert result["custom_integrations_count"] == 1
    assert result["os_version"] == "Unknown OS"
    assert result["recorder_keep_days"] == 10


async def test_system_stats_handles_supervisor_not_ready(hass, monkeypatch):
    monkeypatch.setattr(system_info, "is_hassio", lambda _: True)

    def not_ready(_):
        raise HassioNotReadyError

    monkeypatch.setattr(system_info, "get_os_info", not_ready)
    monkeypatch.setattr(system_info, "get_host_info", not_ready)
    monkeypatch.setattr(system_info.dr, "async_get", lambda _: SimpleNamespace(devices=[]))
    monkeypatch.setattr(system_info.er, "async_get", lambda _: SimpleNamespace(entities={}))
    monkeypatch.setattr(system_info, "async_get_custom_components", AsyncMock(return_value={}))
    monkeypatch.setattr(
        system_info,
        "async_get_translations",
        AsyncMock(
            return_value={
                f"component.{DOMAIN}.common.unknown": "Unknown",
                f"component.{DOMAIN}.common.unknown_os_version": "Unknown OS",
            }
        ),
    )
    monkeypatch.setattr(
        system_info,
        "async_get_recorder_info",
        AsyncMock(
            return_value={
                "recorder_keep_days": None,
                "recorder_auto_purge": None,
                "recorder_auto_repack": None,
                "recorder_commit_interval": None,
                "database_size_mb": None,
            }
        ),
    )

    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: [])
        result = await system_info.async_get_system_stats(
            hass,
            datetime(2026, 12, 20, tzinfo=UTC),
        )

    assert result["os_version"] == "Unknown OS"
    assert result["os_last_boot"] == "Unknown"


async def test_system_stats_uses_supervisor_os_and_host_information(hass, monkeypatch):
    monkeypatch.setattr(system_info, "is_hassio", lambda _: True)
    monkeypatch.setattr(system_info, "get_os_info", lambda _: {"version": "15.0"})
    monkeypatch.setattr(
        system_info,
        "get_host_info",
        lambda _: {"boot_timestamp": 1_766_000_000_000_000},
    )
    monkeypatch.setattr(system_info.dr, "async_get", lambda _: SimpleNamespace(devices=[]))
    monkeypatch.setattr(system_info.er, "async_get", lambda _: SimpleNamespace(entities={}))
    monkeypatch.setattr(system_info, "async_get_custom_components", AsyncMock(return_value={}))
    monkeypatch.setattr(
        system_info,
        "async_get_translations",
        AsyncMock(
            return_value={
                f"component.{DOMAIN}.common.unknown": "Unknown",
                f"component.{DOMAIN}.common.unknown_os_version": "Unknown OS",
            }
        ),
    )
    recorder_info = {
        "recorder_keep_days": None,
        "recorder_auto_purge": None,
        "recorder_auto_repack": None,
        "recorder_commit_interval": None,
        "database_size_mb": None,
    }
    monkeypatch.setattr(
        system_info,
        "async_get_recorder_info",
        AsyncMock(return_value=recorder_info),
    )

    with monkeypatch.context() as patcher:
        patcher.setattr(hass.config_entries, "async_entries", lambda: [])
        result = await system_info.async_get_system_stats(
            hass,
            datetime(2026, 12, 20, tzinfo=UTC),
        )

    assert result["os_version"] == "15.0"
    assert result["os_last_boot"] != "Unknown"
