"""Tests for independently enabled state-monitoring categories."""

from custom_components.ha_monitoring.helpers.system import scan_all_states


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
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(
        _states(), monitor_updates=False
    )
    assert updates == []
    assert len(unavailable) == 1
    assert len(offline) == 1
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(
        _states(), monitor_unavailable=False
    )
    assert len(updates) == 1
    assert unavailable == []
    assert len(offline) == 1
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(
        _states(), monitor_offline=False
    )
    assert len(updates) == 1
    assert len(unavailable) == 1
    assert offline == []
    assert len(batteries) == 1

    updates, unavailable, offline, batteries = _scan(
        _states(), monitor_battery=False
    )
    assert len(updates) == 1
    assert len(unavailable) == 1
    assert len(offline) == 1
    assert batteries == []
