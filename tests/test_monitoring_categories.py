"""Tests for independently enabled state-monitoring categories."""

from typing import cast

from custom_components.ha_monitoring import _get_monitoring_counter_totals
from custom_components.ha_monitoring.const import CONF_ENABLE_SCRIPTS, MONITORING_ENABLE_OPTIONS
from custom_components.ha_monitoring.helpers.system import scan_all_states
from custom_components.ha_monitoring.types import HAMonitoringData


def _scan(states, **flags):
    """Run a state scan with no exclusions."""
    return scan_all_states(
        states,
        excluded_updates=[],
        excluded_unavailable_entities=[],
        excluded_unavailable_domains=[],
        excluded_offline=[],
        excluded_batteries=[],
        timeout_hours=24,
        unknown_version="unknown",
        battery_threshold=20,
        last_seen_suffixes=("last_seen",),
        **flags,
    )


def _states():
    """Return one matching state for each independently scanned category."""
    return [
        {
            "entity_id": "update.core",
            "domain": "update",
            "state": "on",
            "friendly_name": "Core update",
            "installed_version": "1.0",
            "latest_version": "2.0",
            "device_id": None,
            "device_name": None,
            "platform": "test",
            "battery_level": None,
        },
        {
            "entity_id": "sensor.unavailable",
            "domain": "sensor",
            "state": "unavailable",
            "friendly_name": "Unavailable sensor",
            "installed_version": None,
            "latest_version": None,
            "device_id": None,
            "device_name": None,
            "platform": "test",
            "battery_level": None,
        },
        {
            "entity_id": "sensor.battery",
            "domain": "sensor",
            "state": "15",
            "friendly_name": "Battery",
            "installed_version": None,
            "latest_version": None,
            "device_id": "device-battery",
            "device_name": "Battery device",
            "platform": "test",
            "battery_level": 15.0,
        },
        {
            "entity_id": "sensor.device_last_seen",
            "domain": "sensor",
            "state": "2020-01-01T00:00:00+00:00",
            "friendly_name": "Device last seen",
            "installed_version": None,
            "latest_version": None,
            "device_id": "device-offline",
            "device_name": "Offline device",
            "platform": "test",
            "battery_level": None,
        },
    ]


def test_state_categories_are_independent():
    """Disabling one analysis does not suppress the other shared-snapshot results."""
    updates, unavailable, offline, batteries = _scan(_states())

    assert len(updates) == 1
    assert len(unavailable) == 1
    assert len(offline) == 1
    assert offline[0]["entity_id"] == "sensor.device_last_seen"
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(_states(), monitor_updates=False)
    assert updates == []
    assert len(unavailable) == 1
    assert len(offline) == 1
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(_states(), monitor_unavailable=False)
    assert len(updates) == 1
    assert unavailable == []
    assert len(offline) == 1
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(_states(), monitor_offline=False)
    assert len(updates) == 1
    assert len(unavailable) == 1
    assert offline == []
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(_states(), monitor_battery=False)
    assert len(updates) == 1
    assert len(unavailable) == 1
    assert len(offline) == 1
    assert batteries == []


def test_disabled_categories_are_excluded_from_counter_totals():
    """Les compteurs désactivés ne contribuent pas aux totaux surveillés."""
    data = cast(
        HAMonitoringData,
        {
            "monitoring_addons": {"items": [], "total": 1},
            "monitoring_integrations": {"items": [], "total": 2},
            "monitoring_automations": {"items": [], "total": 3},
            "monitoring_scripts": {"items": [], "total": 4},
            "monitoring_updates": {"items": [], "total": 5},
            "monitoring_repairs": {"items": [], "total": 6},
            "monitoring_unavailable": {"items": [], "total": 7},
            "monitoring_offline": {"items": [], "total": 8, "timeout": 24.0},
            "monitoring_battery": {"items": [], "total": 9, "threshold": 20.0},
        },
    )
    options = {option: False for option in MONITORING_ENABLE_OPTIONS.values()}

    assert not any(_get_monitoring_counter_totals(data, options).values())

    options[CONF_ENABLE_SCRIPTS] = True
    assert _get_monitoring_counter_totals(data, options) == {
        "applications": 0,
        "integrations": 0,
        "automations": 0,
        "scripts": 4,
        "updates": 0,
        "repairs": 0,
        "unavailable_entities": 0,
        "offline_devices": 0,
        "low_battery": 0,
    }
