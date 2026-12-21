"""Tests for diagnostics redaction and coordinator status serialization."""

from datetime import UTC, datetime
from types import SimpleNamespace

from custom_components.ha_monitoring import diagnostics


def _coordinator():
    return SimpleNamespace(
        is_ready=True,
        last_update_success=False,
        last_exception=RuntimeError("refresh failed"),
        maintenance_mode=True,
        last_scan_timestamp=datetime(2026, 12, 20, tzinfo=UTC),
        last_scan_duration=1.5,
        last_traces_scan_timestamp=None,
        last_traces_scan_duration=None,
        last_system_info_scan_timestamp=None,
        last_system_info_scan_duration=None,
        last_backup_scan_timestamp=None,
        last_backup_scan_duration=None,
        data={"secret": "hidden", "count": 2},
    )


async def test_diagnostics_redacts_entry_and_coordinator_data(hass, monkeypatch):
    entry = SimpleNamespace(
        runtime_data=_coordinator(),
        entry_id="entry",
        version=1,
        domain="ha_monitoring",
        title="HA Monitoring",
        data={"password": "private", "safe": "visible"},
        options={"token": "private", "scan_interval": 30},
    )
    redacted_calls = []

    def redact_data(data, keys):
        redacted_calls.append((data, keys))
        return {key: value for key, value in data.items() if key not in keys}

    monkeypatch.setattr(diagnostics._REDACTION_API, "async_redact_data", redact_data)
    result = await diagnostics.async_get_config_entry_diagnostics(hass, entry)

    assert result["config_entry"]["data"] == {"safe": "visible"}
    assert result["config_entry"]["options"] == {"scan_interval": 30}
    assert result["coordinator"]["is_ready"] is True
    assert result["coordinator"]["last_update_success"] is False
    assert result["coordinator"]["last_exception"] == "refresh failed"
    assert result["coordinator"]["maintenance_mode"] is True
    assert result["coordinator"]["scan_status"]["last_scan_duration"] == 1.5
    assert result["coordinator"]["scan_status"]["last_scan_timestamp"].startswith("2026-12-20")
    assert result["coordinator"]["data"] == {"count": 2}
    assert len(redacted_calls) == 3


async def test_diagnostics_handles_empty_coordinator_data_and_missing_scan_times(hass):
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(
            is_ready=False,
            last_update_success=True,
            last_exception=None,
            maintenance_mode=False,
            last_scan_timestamp=None,
            last_scan_duration=None,
            last_traces_scan_timestamp=None,
            last_traces_scan_duration=None,
            last_system_info_scan_timestamp=None,
            last_system_info_scan_duration=None,
            last_backup_scan_timestamp=None,
            last_backup_scan_duration=None,
            data=None,
        ),
        entry_id="entry",
        version=1,
        domain="ha_monitoring",
        title="HA Monitoring",
        data={},
        options={},
    )
    result = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
    assert result["coordinator"]["last_exception"] is None
    assert result["coordinator"]["data"] == {}
    assert result["coordinator"]["scan_status"]["last_scan_timestamp"] is None
    assert result["coordinator"]["scan_status"]["last_traces_scan_timestamp"] is None
