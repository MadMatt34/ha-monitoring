"""Lifecycle tests for the coordinator's persistent and timed behavior."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from homeassistant.components.backup import CreateBackupState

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
    DOMAIN,
)


def _entry(options=None):
    return SimpleNamespace(
        entry_id="test_entry",
        options=options or {},
        async_create_background_task=MagicMock(
            side_effect=lambda home_assistant, coroutine, name: home_assistant.async_create_task(
                coroutine,
                name=name,
            )
        ),
    )


def _coordinator(hass, monkeypatch, options=None):
    def base_init(self, home_assistant, *args, **kwargs):
        self.hass = home_assistant
        self.last_update_success = True
        self.last_exception = None

    monkeypatch.setattr(module.DataUpdateCoordinator, "__init__", base_init)
    monkeypatch.setattr(module.HAMonitoringCoordinator, "_setup_startup_delay", lambda self: None)
    return module.HAMonitoringCoordinator(hass, _entry(options))


async def test_maintenance_store_load_save_and_remove(hass, monkeypatch):
    store = SimpleNamespace(
        async_load=AsyncMock(return_value={"test_entry": True, "other": False}),
        async_save=AsyncMock(),
    )
    monkeypatch.setattr(module, "Store", lambda *args: store)
    coordinator = _coordinator(hass, monkeypatch)

    await coordinator.async_initialize()
    assert coordinator.maintenance_mode is True

    coordinator.async_refresh = AsyncMock()
    coordinator.async_force_refresh = AsyncMock()
    await coordinator.async_set_maintenance_mode(True)
    store.async_save.assert_not_awaited()

    await coordinator.async_set_maintenance_mode(False)
    store.async_save.assert_awaited_once_with({"test_entry": False, "other": False})
    coordinator.async_force_refresh.assert_awaited_once()

    store.async_load.return_value = {"test_entry": True, "other": False}
    await coordinator.async_remove_persistent_data()
    assert store.async_save.await_args.args[0] == {"other": False}


async def test_maintenance_enable_refreshes_and_missing_store_data_is_safe(hass, monkeypatch):
    store = SimpleNamespace(async_load=AsyncMock(return_value=None), async_save=AsyncMock())
    monkeypatch.setattr(module, "Store", lambda *args: store)
    coordinator = _coordinator(hass, monkeypatch)
    await coordinator.async_initialize()
    assert coordinator.maintenance_mode is False

    coordinator.async_refresh = AsyncMock()
    await coordinator.async_set_maintenance_mode(True)
    coordinator.async_refresh.assert_awaited_once()
    store.async_save.assert_awaited_once_with({"test_entry": True})

    store.async_load.return_value = {}
    await coordinator.async_remove_persistent_data()
    assert store.async_save.await_count == 1


def test_scan_timestamp_listeners_can_be_added_notified_and_removed(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    first = MagicMock()
    second = MagicMock()
    remove_first = coordinator.async_add_scan_timestamp_listener(first)
    coordinator.async_add_scan_timestamp_listener(second)

    coordinator._async_update_scan_timestamp_listeners()
    first.assert_called_once()
    second.assert_called_once()

    remove_first()
    remove_first()
    coordinator._async_update_scan_timestamp_listeners()
    assert first.call_count == 1
    assert second.call_count == 2


async def test_startup_timer_replaces_previous_timer_and_finishes(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    previous_unsubscribe = MagicMock()
    current_unsubscribe = MagicMock()
    coordinator._startup_timer_unsub = previous_unsubscribe
    timer = MagicMock(return_value=current_unsubscribe)
    monkeypatch.setattr(module, "async_call_later", timer)

    coordinator._schedule_startup_timer(30)
    previous_unsubscribe.assert_called_once()
    assert coordinator._startup_timer_unsub is current_unsubscribe
    timer.assert_called_once()

    coordinator.async_refresh = AsyncMock()
    coordinator._is_ready = False
    coordinator._finish_startup_delay()
    await hass.async_block_till_done()
    assert coordinator.is_ready is True
    coordinator.entry.async_create_background_task.assert_called_once()

    coordinator.entry.async_create_background_task.reset_mock()
    coordinator._finish_startup_delay()
    coordinator.entry.async_create_background_task.assert_not_called()


def test_startup_timer_immediate_completion_and_ha_started_event(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator._finish_startup_delay = MagicMock()
    coordinator._schedule_startup_timer(0)
    coordinator._finish_startup_delay.assert_called_once()

    coordinator._finish_startup_delay.reset_mock()
    coordinator._schedule_startup_timer = MagicMock()
    event_time = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._async_home_assistant_started(SimpleNamespace(time_fired=event_time))
    assert coordinator._ha_start_time == event_time
    assert hass.data[DOMAIN]["ha_start_time"] == event_time


async def test_backup_events_only_refresh_after_completed_or_failed(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)

    class FakeBackupEvent:
        def __init__(self, state):
            self.state = state

    monkeypatch.setattr(module, "CreateBackupEvent", FakeBackupEvent)
    coordinator.async_refresh = AsyncMock()
    coordinator._async_backup_event(object())
    coordinator._async_backup_event(FakeBackupEvent(CreateBackupState.IN_PROGRESS))
    coordinator.async_refresh.assert_not_awaited()

    coordinator._async_backup_event(FakeBackupEvent(CreateBackupState.COMPLETED))
    await hass.async_block_till_done()
    assert coordinator._cached_backup_info is None
    assert coordinator._last_backup_event.state is CreateBackupState.COMPLETED
    coordinator.entry.async_create_background_task.assert_called_once()


async def test_translation_caches_are_invalidated_when_language_changes(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    english = {
        f"component.{DOMAIN}.common.no_area": "No area",
        f"component.{DOMAIN}.common.unknown": "Unknown",
        f"component.{DOMAIN}.common.unknown_version": "Unknown version",
    }
    french = {
        f"component.{DOMAIN}.common.no_area": "Pas de zone",
        f"component.{DOMAIN}.common.unknown": "Inconnu",
        f"component.{DOMAIN}.common.unknown_version": "Version inconnue",
    }
    translations = AsyncMock(side_effect=[english, english, french, french])
    monkeypatch.setattr(module, "async_get_translations", translations)
    hass.config.language = "en"

    assert await coordinator._async_get_no_area_translation() == "No area"
    assert await coordinator._async_get_no_area_translation() == "No area"
    assert await coordinator._async_get_common_translations() == ("Unknown", "Unknown version")
    assert await coordinator._async_get_common_translations() == ("Unknown", "Unknown version")
    hass.config.language = "fr"
    assert await coordinator._async_get_no_area_translation() == "Pas de zone"
    assert await coordinator._async_get_common_translations() == ("Inconnu", "Version inconnue")
    assert translations.await_count == 4


async def test_system_info_naming_refresh_cadence(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator._ha_start_time = datetime(2026, 12, 20, tzinfo=UTC)
    stats = AsyncMock(return_value={"devices_count": 1})
    naming = MagicMock(
        return_value=(
            [{"entity_id": "sensor.old", "expected_entity_id": "sensor.new", "area": None}],
            10,
            1,
        )
    )
    monkeypatch.setattr(module, "async_get_system_stats", stats)
    monkeypatch.setattr(module, "get_id_naming_issues", naming)
    now = datetime(2026, 12, 20, tzinfo=UTC)
    registry = MagicMock()

    await coordinator._async_refresh_system_info_and_naming(
        registry,
        scan_interval_sec=3600,
        excluded_entities=[],
        excluded_domains=[],
        excluded_globs=[],
        entity_id_format="area > entity",
        now=now,
    )
    assert coordinator._cached_id_naming_total == 1
    assert coordinator._scan_timestamps_changed is True

    await coordinator._async_refresh_system_info_and_naming(
        registry,
        scan_interval_sec=3600,
        excluded_entities=[],
        excluded_domains=[],
        excluded_globs=[],
        entity_id_format="area > entity",
        now=now + timedelta(seconds=10),
    )
    assert stats.await_count == 1

    await coordinator._async_refresh_system_info_and_naming(
        registry,
        scan_interval_sec=3600,
        excluded_entities=[],
        excluded_domains=[],
        excluded_globs=[],
        entity_id_format="entity",
        now=now + timedelta(seconds=20),
    )
    assert stats.await_count == 2
    assert naming.call_count == 2


async def test_system_info_refresh_when_naming_disabled_clears_naming_cache(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator._ha_start_time = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._cached_id_naming_issues = [{"entity_id": "sensor.old"}]
    coordinator._cached_id_naming_checked = 10
    coordinator._cached_id_naming_total = 1
    monkeypatch.setattr(
        module,
        "async_get_system_stats",
        AsyncMock(return_value={"devices_count": 1}),
    )
    await coordinator._async_refresh_system_info_and_naming(
        MagicMock(),
        scan_interval_sec=3600,
        excluded_entities=[],
        excluded_domains=[],
        excluded_globs=[],
        entity_id_format="",
        now=datetime(2026, 12, 20, tzinfo=UTC),
        naming_enabled=False,
    )
    assert coordinator._cached_id_naming_issues == []
    assert coordinator._cached_id_naming_checked == 0
    assert coordinator._cached_id_naming_total == 0


async def test_update_data_startup_delay_returns_consistent_empty_data(hass, monkeypatch):
    coordinator = _coordinator(
        hass,
        monkeypatch,
        {
            CONF_ENABLE_BACKUP: False,
            CONF_ENABLE_ID_NAMING: False,
        },
    )
    monkeypatch.setattr(module.er, "async_get", lambda _: MagicMock())
    result = await coordinator._async_update_data()
    assert result["startup_delay"] is True
    assert result["monitoring_updates"]["total"] == 0
    assert result["monitoring_backup"]["is_ok"] is True


async def test_update_data_normal_path_collects_independent_enabled_categories(hass, monkeypatch):
    options = {
        CONF_ENABLE_BACKUP: False,
        CONF_ENABLE_ID_NAMING: False,
        CONF_ENABLE_ADDONS: False,
        CONF_ENABLE_INTEGRATIONS: False,
        CONF_ENABLE_REPAIRS: False,
        CONF_ENABLE_OFFLINE: False,
        CONF_ENABLE_BATTERY: False,
        CONF_ENABLE_UPDATES: True,
        CONF_ENABLE_UNAVAILABLE: True,
        CONF_ENABLE_AUTOMATIONS: True,
        CONF_ENABLE_SCRIPTS: False,
    }
    coordinator = _coordinator(hass, monkeypatch, options)
    coordinator._is_ready = True
    coordinator._ha_start_time = datetime(2026, 12, 20, tzinfo=UTC)
    monkeypatch.setattr(module.er, "async_get", lambda _: MagicMock())
    monkeypatch.setattr(
        module,
        "async_get_system_stats",
        AsyncMock(return_value={"devices_count": 3}),
    )
    monkeypatch.setattr(
        coordinator,
        "_async_get_common_translations",
        AsyncMock(return_value=("unknown", "unknown")),
    )
    monkeypatch.setattr(module, "snapshot_states", MagicMock(return_value=[]))
    traces = AsyncMock(return_value=[{"name": "Failure"}])
    monkeypatch.setattr(module, "get_trace_errors", traces)
    monkeypatch.setattr(module, "async_get_addons", AsyncMock())
    monkeypatch.setattr(module, "async_get_failed_integrations", AsyncMock())
    monkeypatch.setattr(module, "async_get_pending_repairs", AsyncMock())

    result = await coordinator._async_update_data()

    assert result["startup_delay"] is False
    assert result["system_stats"] == {"devices_count": 3}
    assert result["monitoring_automations"]["total"] == 1
    assert result["monitoring_scripts"]["total"] == 0
    assert result["monitoring_updates"]["total"] == 0
    assert result["monitoring_unavailable"]["total"] == 0
    assert traces.await_count == 1
    module.async_get_addons.assert_not_awaited()
    module.async_get_failed_integrations.assert_not_awaited()
    module.async_get_pending_repairs.assert_not_awaited()


async def test_force_refresh_clears_due_timestamps_and_cancels_startup(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator.async_refresh = AsyncMock()
    coordinator._unsub_ha_started = MagicMock()
    coordinator._startup_timer_unsub = MagicMock()
    coordinator._last_trace_check_time = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._last_system_stats_check_time = datetime(2026, 12, 20, tzinfo=UTC)
    coordinator._cached_system_stats = {"old": True}

    await coordinator.async_force_refresh()

    assert coordinator._unsub_ha_started is None
    assert coordinator._startup_timer_unsub is None
    assert coordinator._last_trace_check_time is None
    assert coordinator._last_system_stats_check_time is None
    assert coordinator._cached_system_stats is None
    coordinator.async_refresh.assert_awaited_once()


async def test_shutdown_unsubscribes_and_clears_listeners(hass, monkeypatch):
    coordinator = _coordinator(hass, monkeypatch)
    coordinator.async_add_scan_timestamp_listener(MagicMock())
    coordinator._unsub_ha_started = MagicMock()
    coordinator._startup_timer_unsub = MagicMock()
    coordinator._backup_event_unsub = MagicMock()
    monkeypatch.setattr(module.DataUpdateCoordinator, "async_shutdown", AsyncMock())

    await coordinator.async_shutdown()

    assert coordinator._unsub_ha_started is None
    assert coordinator._startup_timer_unsub is None
    assert coordinator._backup_event_unsub is None
    assert coordinator._scan_timestamp_listeners == []
