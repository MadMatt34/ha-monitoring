"""Tests for sensor, binary-sensor, button, and switch behavior."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from custom_components.ha_monitoring.binary_sensor import (
    BackupStatusBinarySensor,
    GlobalStatusBinarySensor,
)
from custom_components.ha_monitoring.button import HAMonitoringForceScanButton
from custom_components.ha_monitoring.const import (
    ATTR_FAILURE,
    ATTR_LIST,
    ATTR_LIST_TRUNCATED,
    ATTR_MAINTENANCE,
    ATTR_STARTUP_DELAY,
    ATTR_TOTAL,
    CONF_ENABLE_SCRIPTS,
)
from custom_components.ha_monitoring.sensor import HAMonitoringGenericSensor
from custom_components.ha_monitoring.switch import MaintenanceSwitch


def _coordinator(data=None, *, maintenance=False):
    coordinator = MagicMock()
    coordinator.data = data or {
        "startup_delay": False,
        "monitoring_addons": {"items": [], "total": 0},
        "monitoring_integrations": {"items": [], "total": 0},
        "monitoring_automations": {"items": [], "total": 0},
        "monitoring_scripts": {"items": [], "total": 0},
        "monitoring_updates": {"items": [{"entity_id": "update.core"}], "total": 1},
        "monitoring_repairs": {"items": [], "total": 0},
        "monitoring_unavailable": {"items": [], "total": 0},
        "monitoring_id_naming": {"items": [], "total": 0, "checked": 0, "entity_id_format": ""},
        "monitoring_offline": {"items": [], "total": 0, "timeout": 24},
        "monitoring_battery": {"items": [], "total": 0, "threshold": 20},
        "monitoring_backup": {
            "is_ok": False,
            "date_last_run": None,
            "date_last_success": None,
            "date_next_schedule": None,
            "size": None,
            "failure": "failed",
        },
        "system_stats": {},
    }
    coordinator.maintenance_mode = maintenance
    coordinator.last_update_success = True
    coordinator.async_force_refresh = AsyncMock()
    coordinator.async_set_maintenance_mode = AsyncMock()
    coordinator.async_add_scan_timestamp_listener = MagicMock(return_value=lambda: None)
    coordinator.last_scan_timestamp = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator.last_scan_duration = 1.0
    coordinator.last_traces_scan_timestamp = None
    coordinator.last_traces_scan_duration = None
    coordinator.last_system_info_scan_timestamp = None
    coordinator.last_system_info_scan_duration = None
    coordinator.last_backup_scan_timestamp = None
    coordinator.last_backup_scan_duration = None
    return coordinator


def _entry(options=None):
    return SimpleNamespace(entry_id="entry", options=options or {})


def test_generic_sensor_value_and_attributes():
    coordinator = _coordinator()
    entity = HAMonitoringGenericSensor(
        coordinator,
        _entry(),
        lambda data: data["monitoring_updates"],
        "updates",
        "updates",
        "mdi:update",
        extra_attributes=lambda data: {"custom": data["total"]},
    )
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert attrs[ATTR_LIST] == [{"entity_id": "update.core"}]
    assert attrs[ATTR_LIST_TRUNCATED] is False
    assert attrs[ATTR_TOTAL] == 1
    assert attrs[ATTR_STARTUP_DELAY] is False
    assert attrs[ATTR_MAINTENANCE] is False
    assert attrs["custom"] == 1


def test_generic_sensor_hides_value_and_details_during_startup_or_maintenance():
    coordinator = _coordinator()
    coordinator.data["startup_delay"] = True
    entity = HAMonitoringGenericSensor(
        coordinator,
        _entry(),
        lambda data: data["monitoring_updates"],
        "updates",
        "updates",
        "mdi:update",
    )
    assert entity.native_value == 0
    coordinator.data["startup_delay"] = False
    coordinator.maintenance_mode = True
    assert entity.native_value == 0
    attrs = entity.extra_state_attributes
    assert attrs[ATTR_LIST] == []
    assert attrs[ATTR_TOTAL] == 0
    assert attrs[ATTR_LIST_TRUNCATED] is False


def test_global_status_sensor_respects_startup_maintenance_and_category_toggles():
    coordinator = _coordinator()
    coordinator.data["monitoring_scripts"]["total"] = 1
    entry = _entry({CONF_ENABLE_SCRIPTS: True})
    coordinator.entry = entry
    entity = GlobalStatusBinarySensor(coordinator, entry)
    assert entity.is_on is True

    disabled_entry = _entry({CONF_ENABLE_SCRIPTS: False})
    coordinator.entry = disabled_entry
    disabled = GlobalStatusBinarySensor(coordinator, disabled_entry)
    assert disabled.is_on is False

    coordinator.data["startup_delay"] = True
    starting_entry = _entry()
    coordinator.entry = starting_entry
    starting = GlobalStatusBinarySensor(coordinator, starting_entry)
    assert starting.is_on is False


def test_global_status_attributes_include_system_statistics():
    coordinator = _coordinator()
    coordinator.data["system_stats"] = {
        "ha_version": "2026.12.0",
        "devices_count": 12,
        "entities_count": 34,
        "recorder_keep_days": 10,
    }
    entity = GlobalStatusBinarySensor(coordinator, _entry())
    attrs = entity.extra_state_attributes
    assert attrs["ha_version"] == "2026.12.0"
    assert attrs["devices_count"] == 12
    assert attrs["entities_count"] == 34
    assert attrs["recorder_keep_days"] == 10


def test_backup_status_sensor_handles_startup_and_failure_attributes():
    coordinator = _coordinator()
    entity = BackupStatusBinarySensor(coordinator, _entry())
    assert entity.is_on is False
    assert entity.extra_state_attributes[ATTR_FAILURE] == "failed"

    coordinator.data["startup_delay"] = True
    starting = BackupStatusBinarySensor(coordinator, _entry())
    assert starting.is_on is True


async def test_force_scan_button_invokes_coordinator_and_exposes_scan_metadata():
    coordinator = _coordinator()
    button = HAMonitoringForceScanButton(coordinator, _entry())
    await button.async_press()
    coordinator.async_force_refresh.assert_awaited_once()
    attrs = button.extra_state_attributes
    assert attrs["last_scan_timestamp"] == coordinator.last_scan_timestamp.isoformat()
    assert attrs["last_scan_duration"] == 1.0
    assert attrs["last_traces_scan_timestamp"] is None


def test_force_scan_button_timestamp_listener_writes_state(monkeypatch):
    coordinator = _coordinator()
    button = HAMonitoringForceScanButton(coordinator, _entry())
    write_state = MagicMock()
    monkeypatch.setattr(button, "async_write_ha_state", write_state)
    button._handle_scan_timestamp_update()
    write_state.assert_called_once()


async def test_maintenance_switch_delegates_both_transitions():
    coordinator = _coordinator()
    switch = MaintenanceSwitch(coordinator, _entry())
    assert switch.is_on is False
    await switch.async_turn_on()
    await switch.async_turn_off()
    coordinator.async_set_maintenance_mode.assert_any_await(True)
    coordinator.async_set_maintenance_mode.assert_any_await(False)


def test_coordinator_backed_entity_properties_use_ha_cached_descriptor():
    """Coordinator-backed properties use the descriptor expected by Home Assistant."""
    from propcache.api import cached_property

    from custom_components.ha_monitoring.binary_sensor import (
        BackupStatusBinarySensor,
        GlobalStatusBinarySensor,
    )
    from custom_components.ha_monitoring.button import HAMonitoringForceScanButton
    from custom_components.ha_monitoring.sensor import HAMonitoringGenericSensor
    from custom_components.ha_monitoring.switch import MaintenanceSwitch

    dynamic_properties = (
        (HAMonitoringGenericSensor, "native_value"),
        (HAMonitoringGenericSensor, "extra_state_attributes"),
        (GlobalStatusBinarySensor, "is_on"),
        (GlobalStatusBinarySensor, "extra_state_attributes"),
        (BackupStatusBinarySensor, "is_on"),
        (BackupStatusBinarySensor, "extra_state_attributes"),
        (HAMonitoringForceScanButton, "extra_state_attributes"),
        (MaintenanceSwitch, "is_on"),
    )

    for entity_class, property_name in dynamic_properties:
        assert isinstance(entity_class.__dict__[property_name], cached_property), (
            f"{entity_class.__name__}.{property_name} must use propcache.api.cached_property"
        )


def test_generic_sensor_properties_are_recomputed_after_coordinator_update():
    """A sensor exposes fresh coordinator data without manual cache invalidation."""
    coordinator = _coordinator()
    entity = HAMonitoringGenericSensor(
        coordinator,
        _entry(),
        lambda data: data["monitoring_updates"],
        "updates",
        "updates",
        "mdi:update",
    )

    assert entity.native_value == 1
    assert entity.extra_state_attributes[ATTR_LIST] == [{"entity_id": "update.core"}]

    coordinator.data["monitoring_updates"] = {
        "items": [{"entity_id": "update.new"}],
        "total": 2,
    }
    write_state = MagicMock()
    entity.async_write_ha_state = write_state
    entity._handle_coordinator_update()

    assert entity.native_value == 2
    assert entity.extra_state_attributes[ATTR_LIST] == [{"entity_id": "update.new"}]
    assert entity.extra_state_attributes[ATTR_TOTAL] == 2


def test_dynamic_binary_sensor_and_switch_properties_follow_coordinator_data():
    """Binary sensors and switch reflect updates without manual cache invalidation."""
    coordinator = _coordinator()
    coordinator.data["monitoring_scripts"]["total"] = 1
    entry = _entry({CONF_ENABLE_SCRIPTS: True})
    coordinator.entry = entry

    global_status = GlobalStatusBinarySensor(coordinator, entry)
    assert global_status.is_on is True

    coordinator.data["monitoring_scripts"]["total"] = 0
    global_status.async_write_ha_state = MagicMock()
    global_status._handle_coordinator_update()
    assert global_status.is_on is False

    backup = BackupStatusBinarySensor(coordinator, entry)
    assert backup.is_on is False
    coordinator.data["monitoring_backup"]["is_ok"] = True
    backup.async_write_ha_state = MagicMock()
    backup._handle_coordinator_update()
    assert backup.is_on is True

    maintenance = MaintenanceSwitch(coordinator, entry)
    assert maintenance.is_on is False
    coordinator.maintenance_mode = True
    maintenance.async_write_ha_state = MagicMock()
    maintenance._handle_coordinator_update()
    assert maintenance.is_on is True


def test_button_scan_attributes_follow_updated_timestamps():
    """Button attributes expose new scan metadata after a coordinator scan."""
    coordinator = _coordinator()
    button = HAMonitoringForceScanButton(coordinator, _entry())

    assert button.extra_state_attributes["last_scan_duration"] == 1.0
    coordinator.last_scan_duration = 4.5
    button.async_write_ha_state = MagicMock()
    button._handle_scan_timestamp_update()

    assert button.extra_state_attributes["last_scan_duration"] == 4.5
