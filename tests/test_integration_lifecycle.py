"""Tests for integration lifecycle hooks and small utility modules."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from custom_components.ha_monitoring import (
    _remove_entry_from_cache,
    async_setup_entry,
    async_reload_entry,
    async_remove_entry,
    async_setup,
    async_unload_entry,
    backup as backup_hooks,
)
from custom_components.ha_monitoring.const import DOMAIN
from custom_components.ha_monitoring.helpers.utils import format_date_local


def test_format_date_local_handles_none_empty_invalid_and_naive_values():
    assert format_date_local(None) is None
    assert format_date_local("") is None
    assert format_date_local("not-a-date") == "not-a-date"
    assert format_date_local(datetime(2026, 12, 20)).endswith("+00:00")
    assert format_date_local("2026-12-20T10:00:00+00:00") is not None


async def test_backup_core_hooks_are_safe_noops(hass):
    await backup_hooks.async_pre_backup(hass)
    await backup_hooks.async_post_backup(hass)


def test_remove_entry_from_cache_handles_invalid_empty_and_shared_caches():
    data = {"cache": {"entry": "value", "other": "kept"}}
    _remove_entry_from_cache(data, "cache", "entry")
    assert data == {"cache": {"other": "kept"}}

    _remove_entry_from_cache(data, "cache", "other")
    assert data == {}

    data = {"invalid": []}
    _remove_entry_from_cache(data, "invalid", "entry")
    assert data == {"invalid": []}


async def test_remove_entry_cleans_only_its_data_and_persistent_maintenance_state(
    hass, monkeypatch
):
    hass.data[DOMAIN] = {
        "backup_cache": {"entry": {"is_ok": True}, "other": {"is_ok": False}},
        "backup_scan_timestamp_cache": {"entry": datetime(2026, 12, 20, tzinfo=UTC)},
        "backup_scan_duration_cache": {"entry": 1.0},
    }
    store = SimpleNamespace(
        async_load=AsyncMock(return_value={"entry": True, "other": False}),
        async_save=AsyncMock(),
    )
    monkeypatch.setattr("custom_components.ha_monitoring.Store", lambda *args: store)

    await async_remove_entry(hass, SimpleNamespace(entry_id="entry"))

    assert hass.data[DOMAIN] == {"backup_cache": {"other": {"is_ok": False}}}
    store.async_save.assert_awaited_once_with({"other": False})


async def test_remove_entry_handles_missing_domain_and_missing_persistent_data(hass, monkeypatch):
    store = SimpleNamespace(async_load=AsyncMock(return_value=None), async_save=AsyncMock())
    monkeypatch.setattr("custom_components.ha_monitoring.Store", lambda *args: store)
    await async_remove_entry(hass, SimpleNamespace(entry_id="missing"))
    store.async_save.assert_not_awaited()


async def test_unload_and_reload_delegate_to_home_assistant(hass, monkeypatch):
    unload = AsyncMock(return_value=True)
    reload_entry = AsyncMock()
    monkeypatch.setattr(hass.config_entries, "async_unload_platforms", unload)
    monkeypatch.setattr(hass.config_entries, "async_reload", reload_entry)
    entry = SimpleNamespace(entry_id="entry")

    assert await async_unload_entry(hass, entry) is True
    unload.assert_awaited_once()
    await async_reload_entry(hass, entry)
    reload_entry.assert_awaited_once_with("entry")


async def test_yaml_setup_is_successful(hass):
    assert await async_setup(hass, {}) is True



async def test_repeated_setup_unload_cycles_release_listeners_and_coordinators(
    hass,
    monkeypatch,
):
    """Repeated reloads leave no coordinator or ConfigEntry callbacks registered."""
    coordinators = []
    forwarded = AsyncMock()
    unloaded = AsyncMock(return_value=True)
    monkeypatch.setattr(hass.config_entries, "async_forward_entry_setups", forwarded)
    monkeypatch.setattr(hass.config_entries, "async_unload_platforms", unloaded)

    class TrackedCoordinator:
        def __init__(self, home_assistant, entry):
            self.data = {
                "startup_delay": False,
                "monitoring_addons": {"items": [], "total": 0},
                "monitoring_integrations": {"items": [], "total": 0},
                "monitoring_automations": {"items": [], "total": 0},
                "monitoring_scripts": {"items": [], "total": 0},
                "monitoring_updates": {"items": [], "total": 0},
                "monitoring_repairs": {"items": [], "total": 0},
                "monitoring_unavailable": {"items": [], "total": 0},
                "monitoring_offline": {"items": [], "total": 0},
                "monitoring_battery": {"items": [], "total": 0},
            }
            self.maintenance_mode = False
            self.listeners = set()
            self.shutdown = False
            coordinators.append(self)

        async def async_initialize(self):
            return None

        async def async_config_entry_first_refresh(self):
            return None

        async def async_shutdown(self):
            self.shutdown = True
            self.listeners.clear()

        def async_add_listener(self, listener):
            self.listeners.add(listener)

            def unsubscribe():
                self.listeners.discard(listener)

            return unsubscribe

    monkeypatch.setattr(
        "custom_components.ha_monitoring.HAMonitoringCoordinator",
        TrackedCoordinator,
    )

    entry = SimpleNamespace(entry_id="repeated-entry", options={})
    unload_callbacks = []
    update_listener_unsubscribes = []

    def register_unload(callback):
        unload_callbacks.append(callback)

    def register_update_listener(callback):
        unsubscribe = MagicMock()
        update_listener_unsubscribes.append(unsubscribe)
        return unsubscribe

    entry.async_on_unload = register_unload
    entry.add_update_listener = register_update_listener

    for cycle in range(3):
        unload_callbacks.clear()
        await async_setup_entry(hass, entry)
        coordinator = entry.runtime_data

        assert coordinator is coordinators[-1]
        assert len(coordinator.listeners) == 1
        assert coordinator.shutdown is False

        assert await async_unload_entry(hass, entry) is True
        for cleanup in reversed(unload_callbacks):
            result = cleanup()
            if hasattr(result, "__await__"):
                await result

        assert coordinator.shutdown is True
        assert coordinator.listeners == set()
        assert update_listener_unsubscribes[cycle].called
        assert len(coordinators) == cycle + 1

    assert forwarded.await_count == 3
    assert unloaded.await_count == 3
    assert all(coordinator.shutdown for coordinator in coordinators)
    assert all(not coordinator.listeners for coordinator in coordinators)
