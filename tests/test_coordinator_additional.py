"""Additional coordinator boundary and timer-path coverage."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from custom_components.ha_monitoring import coordinator as module
from custom_components.ha_monitoring.const import (
    CONF_ENABLE_ADDONS,
    CONF_ENABLE_AUTOMATIONS,
    CONF_ENABLE_BACKUP,
    CONF_ENABLE_BATTERY,
    CONF_ENABLE_ID_NAMING,
    CONF_ENABLE_INTEGRATIONS,
    CONF_ENABLE_OFFLINE,
    CONF_ENABLE_REPAIRS,
    CONF_ENABLE_SCRIPTS,
    CONF_ENABLE_UNAVAILABLE,
    CONF_ENABLE_UPDATES,
    CONF_STARTUP_DELAY,
    DEFAULT_LAST_SEEN_SUFFIX,
    LOCALIZED_LAST_SEEN_SUFFIX,
)


def _entry(options=None):
    return SimpleNamespace(
        entry_id="test_entry",
        options=options or {},
        async_create_background_task=MagicMock(),
    )


def _coordinator(hass, monkeypatch, options=None):
    def base_init(self, home_assistant, *args, **kwargs):
        self.hass = home_assistant
        self.last_update_success = True
        self.last_exception = None

    monkeypatch.setattr(module.DataUpdateCoordinator, "__init__", base_init)
    monkeypatch.setattr(module.HAMonitoringCoordinator, "_setup_startup_delay", lambda self: None)
    return module.HAMonitoringCoordinator(hass, _entry(options))


def test_string_list_option_validates_persisted_values():
    assert module._get_string_list_option({}, "items", ["default"]) == ["default"]
    assert module._get_string_list_option({"items": ["one", "two"]}, "items", []) == [
        "one",
        "two",
    ]
    assert module._get_string_list_option({"items": ["one", 2]}, "items", ["fallback"]) == [
        "fallback"
    ]


def test_last_seen_suffixes_include_default_and_localized_values(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    hass.config.language = "fr"
    suffixes = coordinator._get_last_seen_suffixes()
    assert set(DEFAULT_LAST_SEEN_SUFFIX).issubset(suffixes)
    assert LOCALIZED_LAST_SEEN_SUFFIX["fr"].lower() in suffixes


def test_coordinator_scan_timestamp_properties_return_cached_values(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    timestamp = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._last_scan_timestamp = timestamp
    coordinator._last_scan_duration = 1.0
    coordinator._last_trace_check_time = timestamp
    coordinator._last_trace_scan_duration = 2.0
    coordinator._last_system_stats_check_time = timestamp
    coordinator._last_system_info_scan_duration = 3.0
    coordinator._last_backup_scan_timestamp = timestamp
    coordinator._last_backup_scan_duration = 4.0

    assert coordinator.last_scan_timestamp == timestamp
    assert coordinator.last_scan_duration == 1.0
    assert coordinator.last_traces_scan_timestamp == timestamp
    assert coordinator.last_traces_scan_duration == 2.0
    assert coordinator.last_system_info_scan_timestamp == timestamp
    assert coordinator.last_system_info_scan_duration == 3.0
    assert coordinator.last_backup_scan_timestamp == timestamp
    assert coordinator.last_backup_scan_duration == 4.0


def test_setup_startup_delay_schedules_remaining_time(hass, monkeypatch):
    setup_startup_delay = module.HAMonitoringCoordinator._setup_startup_delay
    coordinator = _coordinator(hass, monkeypatch, {CONF_STARTUP_DELAY: 300})
    now = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._ha_start_time = now - timedelta(seconds=60)
    coordinator._schedule_startup_timer = MagicMock()
    monkeypatch.setattr(module.dt_util, "utcnow", lambda: now)

    setup_startup_delay(coordinator)

    assert coordinator.is_ready is False
    coordinator._schedule_startup_timer.assert_called_once_with(240)


def test_setup_startup_delay_marks_ready_when_delay_has_elapsed(hass, monkeypatch):
    setup_startup_delay = module.HAMonitoringCoordinator._setup_startup_delay
    coordinator = _coordinator(hass, monkeypatch, {CONF_STARTUP_DELAY: 60})
    now = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._ha_start_time = now - timedelta(seconds=120)
    coordinator._schedule_startup_timer = MagicMock()
    monkeypatch.setattr(module.dt_util, "utcnow", lambda: now)

    setup_startup_delay(coordinator)

    assert coordinator.is_ready is True
    coordinator._schedule_startup_timer.assert_not_called()


def test_startup_timer_callback_clears_timer_and_finishes_delay(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator._startup_timer_unsub = MagicMock()
    coordinator._finish_startup_delay = MagicMock()

    coordinator._async_startup_timer_complete(datetime(2026, 12, 20, tzinfo=UTC))

    assert coordinator._startup_timer_unsub is None
    coordinator._finish_startup_delay.assert_called_once()


async def test_update_data_collects_scripts_without_automation_traces(hass, monkeypatch):
    options = {
        CONF_ENABLE_BACKUP: False,
        CONF_ENABLE_ID_NAMING: False,
        CONF_ENABLE_ADDONS: False,
        CONF_ENABLE_INTEGRATIONS: False,
        CONF_ENABLE_REPAIRS: False,
        CONF_ENABLE_OFFLINE: False,
        CONF_ENABLE_BATTERY: False,
        CONF_ENABLE_UPDATES: False,
        CONF_ENABLE_UNAVAILABLE: False,
        CONF_ENABLE_AUTOMATIONS: False,
        CONF_ENABLE_SCRIPTS: True,
    }
    coordinator = _coordinator(hass, monkeypatch, options)
    coordinator._is_ready = True
    coordinator._ha_start_time = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._cached_automations = [{"name": "old"}]
    monkeypatch.setattr(module.er, "async_get", lambda _: MagicMock())
    monkeypatch.setattr(
        module,
        "async_get_system_stats",
        AsyncMock(return_value={"devices_count": 1}),
    )
    trace_errors = AsyncMock(return_value=[])
    monkeypatch.setattr(module, "get_trace_errors", trace_errors)

    result = await coordinator._async_update_data()

    assert result["monitoring_automations"]["total"] == 0
    assert result["monitoring_scripts"]["total"] == 0
    assert coordinator._cached_automations == []
    trace_errors.assert_awaited_once()
    assert trace_errors.await_args.args[1] == "script"
