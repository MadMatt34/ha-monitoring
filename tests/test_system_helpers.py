"""Focused tests for state snapshot and classification edge cases."""

from datetime import timedelta

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.util import dt as dt_util

from custom_components.ha_monitoring.const import DOMAIN
from custom_components.ha_monitoring.helpers.system import (
    _extract_last_seen_dt,
    _matches_exclusions,
    _optional_str,
    async_get_addons,
    scan_all_states,
)


def _state(entity_id, state="on", **overrides):
    data = {
        "entity_id": entity_id,
        "domain": entity_id.split(".", 1)[0],
        "state": state,
        "friendly_name": entity_id,
        "installed_version": None,
        "latest_version": None,
        "device_id": None,
        "device_name": None,
        "platform": "test",
        "battery_level": None,
    }
    data.update(overrides)
    return data


def _scan(states, **kwargs):
    options = {
        "excluded_updates": [],
        "excluded_unavailable_entities": [],
        "excluded_unavailable_domains": [],
        "excluded_offline": [],
        "excluded_batteries": [],
        "timeout_hours": 24,
        "unknown_version": "unknown",
        "battery_threshold": 20,
        "last_seen_suffixes": ("last_seen",),
    }
    options.update(kwargs)
    return scan_all_states(states, **options)


def test_small_normalization_helpers():
    assert _optional_str("value") == "value"
    assert _optional_str(12) is None
    assert _matches_exclusions("Living Room", {"living*"}) is True
    assert _matches_exclusions("Kitchen", {"living*"}) is False
    assert _extract_last_seen_dt(_state("sensor.x", "invalid")) is None
    assert _extract_last_seen_dt(_state("sensor.x", "2026-12-20T10:00:00+00:00")) is not None


def test_unavailable_unknown_and_glob_exclusions():
    states = [
        _state("sensor.one", STATE_UNAVAILABLE),
        _state("switch.two", STATE_UNKNOWN),
        _state("sensor.hidden", STATE_UNAVAILABLE),
        _state("sensor.other", "ok"),
    ]
    _, unavailable, _, _ = _scan(
        states,
        excluded_unavailable_entities=["sensor.one"],
        excluded_unavailable_globs=["sensor.hid*"],
    )
    assert [item["entity_id"] for item in unavailable] == ["switch.two"]


def test_updates_use_fallback_versions_and_respect_exclusions():
    states = [
        _state("update.one", "on"),
        _state("update.two", "on", installed_version="1", latest_version="2"),
        _state("update.three", "on"),
    ]
    updates, _, _, _ = _scan(states, excluded_updates=["update.three"])
    assert updates == [
        {
            "entity_id": "update.one",
            "name": "update.one",
            "installed_version": "unknown",
            "latest_version": "unknown",
        },
        {
            "entity_id": "update.two",
            "name": "update.two",
            "installed_version": "1",
            "latest_version": "2",
        },
    ]


def test_batteries_are_deduplicated_by_device_using_lowest_level():
    states = [
        _state("sensor.battery_a", battery_level=15.0, device_id="device", device_name="Device"),
        _state("sensor.battery_b", battery_level=5.0, device_id="device", device_name="Device"),
        _state("sensor.battery_c", battery_level=10.0, device_id=None),
        _state("sensor.excluded", battery_level=1.0, device_id="excluded"),
    ]
    _, _, _, batteries = _scan(states, excluded_batteries=["sensor.excluded"])
    assert len(batteries) == 2
    assert next(item for item in batteries if item["device_id"] == "device")["battery"] == 5.0
    assert (
        next(item for item in batteries if item["entity_id"] == "sensor.battery_c")["name"]
        == "sensor.battery_c"
    )


def test_offline_detection_requires_old_valid_timestamp_and_deduplicates_device():
    old = (dt_util.utcnow() - timedelta(hours=48)).isoformat()
    recent = dt_util.utcnow().isoformat()
    states = [
        _state("sensor.device_last_seen", old, device_id="d1", device_name="Device"),
        _state("sensor.second_last_seen", old, device_id="d1", device_name="Device"),
        _state("sensor.recent_last_seen", recent, device_id="d2", device_name="Recent"),
        _state("sensor.invalid_last_seen", "not-a-date", device_id="d3"),
    ]
    _, _, offline, _ = _scan(states)
    assert len(offline) == 1
    assert offline[0]["entity_id"] == "sensor.device_last_seen"


def test_offline_exclusions_accept_device_id_entity_id_and_display_name():
    old = (dt_util.utcnow() - timedelta(hours=48)).isoformat()
    states = [
        _state("sensor.by_id_last_seen", old, device_id="excluded-id"),
        _state("sensor.by_entity_last_seen", old),
        _state("sensor.by_name_last_seen", old, device_name="Excluded name"),
    ]
    _, _, offline, _ = _scan(
        states,
        excluded_offline=["excluded-id", "sensor.by_entity_last_seen", "Excluded name"],
    )
    assert offline == []


def test_monitoring_entities_are_not_counted():
    _, unavailable, offline, batteries = _scan(
        [_state("sensor.internal", STATE_UNAVAILABLE, platform=DOMAIN, battery_level=1.0)]
    )
    assert unavailable == []
    assert offline == []
    assert batteries == []


def test_disabled_monitors_skip_their_categories():
    states = [
        _state("update.one", "on"),
        _state("sensor.unavailable", STATE_UNAVAILABLE),
        _state("sensor.battery", battery_level=1.0),
    ]
    updates, unavailable, _, batteries = _scan(
        states,
        monitor_updates=False,
        monitor_unavailable=False,
        monitor_battery=False,
    )
    assert updates == unavailable == batteries == []


async def test_addons_filter_watchdog_boot_state_and_globs(hass, monkeypatch):
    addons = {
        "watchdog": {"watchdog": True, "boot": "auto", "state": "stopped", "name": "Watchdog"},
        "started": {"watchdog": True, "boot": "auto", "state": "started"},
        "manual": {"watchdog": True, "boot": "manual", "state": "stopped"},
        "no-watchdog": {"watchdog": False, "boot": "auto", "state": "stopped"},
        "none": None,
        "slug-excluded": {"watchdog": True, "boot": "auto", "state": "stopped"},
    }
    monkeypatch.setattr(
        "custom_components.ha_monitoring.helpers.system.get_addons_info",
        lambda _: addons,
    )
    assert await async_get_addons(hass, []) == ["Watchdog", "slug-excluded"]
    assert await async_get_addons(hass, ["slug-excluded", "watch*"]) == []


async def test_addons_unavailable_supervisor_returns_empty(hass, monkeypatch):
    from homeassistant.components.hassio import HassioNotReadyError

    def unavailable(_):
        raise HassioNotReadyError

    monkeypatch.setattr(
        "custom_components.ha_monitoring.helpers.system.get_addons_info",
        unavailable,
    )
    assert await async_get_addons(hass, []) == []
