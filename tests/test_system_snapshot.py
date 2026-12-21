"""Tests for state snapshot registry lookups and filtering."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from homeassistant.components.sensor import SensorDeviceClass

from custom_components.ha_monitoring.const import DOMAIN
from custom_components.ha_monitoring.helpers import system


async def test_snapshot_states_resolves_devices_and_battery_values(hass, monkeypatch):
    hass.states.async_set(
        "sensor.door_last_seen",
        "2026-12-20T10:00:00+00:00",
        {"device_class": "timestamp", "friendly_name": "Door last seen"},
    )
    hass.states.async_set(
        "sensor.door_battery",
        "15",
        {"device_class": SensorDeviceClass.BATTERY},
    )
    hass.states.async_set(
        "sensor.invalid_battery",
        "unknown",
        {"device_class": SensorDeviceClass.BATTERY},
    )
    hass.states.async_set("sensor.internal", "1")

    entries = {
        "sensor.door_last_seen": SimpleNamespace(device_id="door", platform="mqtt"),
        "sensor.door_battery": SimpleNamespace(device_id="door", platform="mqtt"),
        "sensor.invalid_battery": SimpleNamespace(device_id=None, platform="test"),
    }
    entity_registry = MagicMock()
    entity_registry.entities.values.return_value = [
        SimpleNamespace(entity_id="sensor.internal", platform=DOMAIN)
    ]
    entity_registry.async_get.side_effect = entries.get
    device_registry = MagicMock()
    device_registry.async_get.return_value = SimpleNamespace(
        name_by_user="Front door",
        name="Door",
    )
    monkeypatch.setattr(system.er, "async_get", lambda _: entity_registry)
    monkeypatch.setattr(system.dr, "async_get", lambda _: device_registry)

    snapshot = system.snapshot_states(hass, ("last_seen",), "unknown")

    by_id = {item["entity_id"]: item for item in snapshot}
    assert by_id["sensor.door_last_seen"]["friendly_name"] == "Door last seen"
    assert by_id["sensor.door_last_seen"]["device_name"] == "Front door"
    assert by_id["sensor.door_last_seen"]["platform"] == "mqtt"
    assert by_id["sensor.door_battery"]["battery_level"] == 15.0
    assert by_id["sensor.invalid_battery"]["battery_level"] is None
    assert by_id["sensor.internal"]["platform"] == DOMAIN
    assert device_registry.async_get.call_count == 2


async def test_snapshot_skips_device_registry_when_device_categories_are_disabled(
    hass, monkeypatch
):
    hass.states.async_set("sensor.test", "1")
    entity_registry = MagicMock()
    entity_registry.entities.values.return_value = []
    monkeypatch.setattr(system.er, "async_get", lambda _: entity_registry)

    def unexpected_registry(_):
        raise AssertionError("Device registry must not be accessed")

    monkeypatch.setattr(system.dr, "async_get", unexpected_registry)
    snapshot = system.snapshot_states(
        hass,
        ("last_seen",),
        "unknown",
        monitor_offline=False,
        monitor_battery=False,
    )
    assert len(snapshot) == 1
    assert snapshot[0]["device_id"] is None
