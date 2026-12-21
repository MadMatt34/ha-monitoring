"""Tests for the shared coordinator entity lifecycle."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from homeassistant.helpers.network import NoURLAvailableError

from custom_components.ha_monitoring.entity import HAMonitoringBaseEntity


def _coordinator():
    coordinator = MagicMock()
    coordinator.last_update_success = True
    coordinator.entry = SimpleNamespace(entry_id="entry")
    coordinator.async_request_refresh = AsyncMock()
    coordinator.async_add_listener = MagicMock(return_value=lambda: None)
    return coordinator


async def test_manual_update_requests_refresh_only_when_enabled(monkeypatch):
    coordinator = _coordinator()
    entity = HAMonitoringBaseEntity(coordinator)
    await entity.async_update()
    coordinator.async_request_refresh.assert_awaited_once()

    coordinator.async_request_refresh.reset_mock()
    monkeypatch.setattr(type(entity), "enabled", property(lambda _: False))
    await entity.async_update()
    coordinator.async_request_refresh.assert_not_awaited()


async def test_prepare_to_add_sets_device_info_before_registry_registration(hass, monkeypatch):
    coordinator = _coordinator()
    entity = HAMonitoringBaseEntity(coordinator)
    entity.hass = hass
    monkeypatch.setattr(
        "custom_components.ha_monitoring.entity.get_url",
        lambda *args, **kwargs: "https://home.example",
    )

    await entity.async_prepare_to_add_to_hass()

    # Home Assistant reads device_info immediately after this hook, before
    # async_added_to_hass() is called.
    assert entity.device_info.configuration_url == "https://home.example"
    assert entity.device_info.identifiers == {("ha_monitoring", "entry")}

    await entity.async_added_to_hass()
    coordinator.async_add_listener.assert_called_once()


async def test_prepare_to_add_suppresses_missing_url(hass, monkeypatch):
    coordinator = _coordinator()
    entity = HAMonitoringBaseEntity(coordinator)
    entity.hass = hass

    def no_url(*args, **kwargs):
        raise NoURLAvailableError

    monkeypatch.setattr("custom_components.ha_monitoring.entity.get_url", no_url)
    await entity.async_prepare_to_add_to_hass()
    assert entity.device_info.configuration_url is None
