"""Lifecycle and integration-level tests for independently enabled categories."""

from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from custom_components.ha_monitoring import (
    async_setup_entry,
    binary_sensor as binary_sensor_platform,
    coordinator as coordinator_module,
    sensor as sensor_platform,
)
from custom_components.ha_monitoring.const import (
    CONF_ENABLE_ADDONS,
    CONF_ENABLE_BACKUP,
    CONF_ENABLE_SCRIPTS,
    CONF_EVENT_ADDONS_INCREASE,
    CONF_EVENT_SCRIPTS_INCREASE,
    EVENT_NAME,
    UNIQUE_ID_SCRIPTS,
)
from custom_components.ha_monitoring.entity import HAMonitoringBaseEntity


def _entry(options: dict[str, object] | None = None) -> SimpleNamespace:
    """Build the small ConfigEntry surface used by platform setup tests."""
    return SimpleNamespace(
        entry_id="test_entry",
        options=options or {},
        runtime_data=object(),
    )


async def test_sensor_entities_disappear_and_reappear_with_stable_unique_ids(monkeypatch):
    """Category toggles remove only their sensors and preserve their unique IDs."""
    created: list[SimpleNamespace] = []

    def make_sensor(*, entry, unique_key, **kwargs):
        sensor = SimpleNamespace(unique_id=f"{entry.entry_id}_{unique_key}")
        created.append(sensor)
        return sensor

    monkeypatch.setattr(sensor_platform, "HAMonitoringGenericSensor", make_sensor)

    async def collect(options: dict[str, object]) -> set[str]:
        entities: list[SimpleNamespace] = []
        entry = _entry(options)
        await sensor_platform.async_setup_entry(
            MagicMock(),
            entry,
            lambda new_entities: entities.extend(new_entities),
        )
        return {entity.unique_id for entity in entities}

    enabled_ids = await collect({})
    assert len(enabled_ids) == 10

    disabled_ids = await collect({CONF_ENABLE_SCRIPTS: False})
    assert len(disabled_ids) == 9
    assert f"test_entry_{UNIQUE_ID_SCRIPTS}" not in disabled_ids

    reenabled_ids = await collect({CONF_ENABLE_SCRIPTS: True})
    assert reenabled_ids == enabled_ids
    assert f"test_entry_{UNIQUE_ID_SCRIPTS}" in reenabled_ids


async def test_backup_binary_sensor_is_created_only_when_enabled(monkeypatch):
    """The backup status entity follows the backup category toggle."""
    monkeypatch.setattr(
        binary_sensor_platform,
        "GlobalStatusBinarySensor",
        lambda coordinator, entry: "global",
    )
    monkeypatch.setattr(
        binary_sensor_platform,
        "BackupStatusBinarySensor",
        lambda coordinator, entry: "backup",
    )

    async def collect(options: dict[str, object]) -> list[str]:
        entities: list[str] = []
        await binary_sensor_platform.async_setup_entry(
            MagicMock(),
            _entry(options),
            lambda new_entities: entities.extend(new_entities),
        )
        return entities

    assert await collect({}) == ["global", "backup"]
    assert await collect({CONF_ENABLE_BACKUP: False}) == ["global"]
    assert await collect({CONF_ENABLE_BACKUP: True}) == ["global", "backup"]


def _counter_data(addons: int, scripts: int) -> dict[str, object]:
    """Build the minimum coordinator payload needed by the counter listener."""
    return {
        "startup_delay": False,
        "monitoring_addons": {"items": [], "total": addons},
        "monitoring_integrations": {"items": [], "total": 0},
        "monitoring_automations": {"items": [], "total": 0},
        "monitoring_scripts": {"items": [], "total": scripts},
        "monitoring_updates": {"items": [], "total": 0},
        "monitoring_repairs": {"items": [], "total": 0},
        "monitoring_unavailable": {"items": [], "total": 0},
        "monitoring_offline": {"items": [], "total": 0},
        "monitoring_battery": {"items": [], "total": 0},
    }


async def test_disabled_category_does_not_emit_counter_events(hass, monkeypatch):
    """Only enabled categories can emit counter-change events."""

    class FakeCoordinator:
        def __init__(self, hass, entry):
            self.data = _counter_data(1, 1)
            self.maintenance_mode = False
            self.listener: Callable[[], None] | None = None

        async def async_initialize(self):
            return None

        async def async_config_entry_first_refresh(self):
            return None

        async def async_shutdown(self):
            return None

        def async_add_listener(self, listener):
            self.listener = listener
            return lambda: None

    monkeypatch.setattr(
        "custom_components.ha_monitoring.HAMonitoringCoordinator",
        FakeCoordinator,
    )
    monkeypatch.setattr(
        hass.config_entries,
        "async_forward_entry_setups",
        AsyncMock(),
    )

    options = {
        CONF_ENABLE_ADDONS: False,
        CONF_ENABLE_SCRIPTS: True,
        CONF_EVENT_ADDONS_INCREASE: True,
        CONF_EVENT_SCRIPTS_INCREASE: True,
    }
    entry = _entry(options)
    entry.async_on_unload = lambda callback: None
    entry.add_update_listener = lambda callback: lambda: None

    fired: list[dict[str, object]] = []
    hass.bus.async_listen(EVENT_NAME, lambda event: fired.append(event.data))

    await async_setup_entry(hass, entry)
    coordinator = entry.runtime_data
    assert coordinator.listener is not None

    coordinator.listener()
    coordinator.data = _counter_data(2, 2)
    coordinator.listener()
    await hass.async_block_till_done()

    assert [event["counter"] for event in fired] == ["scripts"]


def _patch_coordinator_base(monkeypatch, hass):
    """Avoid starting coordinator timers while retaining its normal initialization."""

    def fake_base_init(self, home_assistant, *args, **kwargs):
        self.hass = home_assistant

    monkeypatch.setattr(
        coordinator_module.DataUpdateCoordinator,
        "__init__",
        fake_base_init,
    )
    monkeypatch.setattr(
        coordinator_module.HAMonitoringCoordinator,
        "_setup_startup_delay",
        lambda self: None,
    )


async def test_disabled_backup_does_not_subscribe_to_backup_events(hass, monkeypatch):
    """The coordinator never registers a Backup listener when Backup is disabled."""
    _patch_coordinator_base(monkeypatch, hass)
    manager = MagicMock()
    monkeypatch.setattr(coordinator_module, "async_get_manager", MagicMock(return_value=manager))

    coordinator_module.HAMonitoringCoordinator(
        hass,
        _entry({CONF_ENABLE_BACKUP: False}),
    )

    manager.async_subscribe_events.assert_not_called()


async def test_enabled_backup_subscribes_to_backup_events(hass, monkeypatch):
    """The coordinator keeps the Backup event subscription when the category is enabled."""
    _patch_coordinator_base(monkeypatch, hass)
    manager = MagicMock()
    unsubscribe = MagicMock()
    manager.async_subscribe_events.return_value = unsubscribe
    monkeypatch.setattr(coordinator_module, "async_get_manager", MagicMock(return_value=manager))

    coordinator = coordinator_module.HAMonitoringCoordinator(
        hass,
        _entry({CONF_ENABLE_BACKUP: True}),
    )

    manager.async_subscribe_events.assert_called_once()
    assert coordinator._backup_event_unsub is unsubscribe


async def test_maintenance_clears_only_disabled_trace_caches(hass, monkeypatch):
    """Maintenance clears disabled trace details without discarding enabled caches."""
    _patch_coordinator_base(monkeypatch, hass)
    entry = _entry(
        {
            "enable_automations": False,
            "enable_scripts": True,
            "enable_id_naming": False,
            "enable_backup": False,
        }
    )
    coordinator = coordinator_module.HAMonitoringCoordinator(hass, entry)
    coordinator._is_ready = True
    coordinator._ha_start_time = coordinator_module.dt_util.utcnow()
    coordinator._maintenance_mode = True
    coordinator._cached_system_stats = {}
    coordinator._cached_automations = [
        {"name": "Disabled automation", "entity_id": "automation.disabled", "date": "", "error": ""}
    ]
    coordinator._cached_automation_total = 1
    enabled_script = {
        "name": "Enabled script",
        "entity_id": "script.enabled",
        "date": "",
        "error": "",
    }
    coordinator._cached_scripts = [enabled_script]
    coordinator._cached_script_total = 1

    monkeypatch.setattr(
        coordinator_module,
        "async_get_system_stats",
        AsyncMock(return_value={}),
    )
    trace_collector = AsyncMock()
    monkeypatch.setattr(coordinator_module, "get_trace_errors", trace_collector)

    await coordinator._async_update_data()

    assert coordinator._cached_automations == []
    assert coordinator._cached_automation_total == 0
    assert coordinator._cached_scripts == [enabled_script]
    assert coordinator._cached_script_total == 1
    trace_collector.assert_not_awaited()


async def test_disabled_categories_do_not_call_their_collectors(hass, monkeypatch):
    """With every category disabled, no category-specific collector is invoked."""
    _patch_coordinator_base(monkeypatch, hass)
    entry = _entry(
        {
            "enable_addons": False,
            "enable_integrations": False,
            "enable_automations": False,
            "enable_scripts": False,
            "enable_updates": False,
            "enable_repairs": False,
            "enable_unavailable": False,
            "enable_offline": False,
            "enable_id_naming": False,
            "enable_battery": False,
            "enable_backup": False,
        }
    )
    coordinator = coordinator_module.HAMonitoringCoordinator(hass, entry)
    coordinator._is_ready = True
    coordinator._ha_start_time = coordinator_module.dt_util.utcnow()

    monkeypatch.setattr(
        coordinator_module,
        "async_get_system_stats",
        AsyncMock(return_value={}),
    )
    snapshot = MagicMock()
    traces = AsyncMock()
    addons = AsyncMock()
    integrations = AsyncMock()
    repairs = AsyncMock()
    monkeypatch.setattr(coordinator_module, "snapshot_states", snapshot)
    monkeypatch.setattr(coordinator_module, "get_trace_errors", traces)
    monkeypatch.setattr(coordinator_module, "async_get_addons", addons)
    monkeypatch.setattr(coordinator_module, "async_get_failed_integrations", integrations)
    monkeypatch.setattr(coordinator_module, "async_get_pending_repairs", repairs)

    result = await coordinator._async_update_data()

    snapshot.assert_not_called()
    traces.assert_not_awaited()
    addons.assert_not_awaited()
    integrations.assert_not_awaited()
    repairs.assert_not_awaited()
    assert result["monitoring_addons"]["total"] == 0
    assert result["monitoring_integrations"]["total"] == 0
    assert result["monitoring_automations"]["total"] == 0
    assert result["monitoring_scripts"]["total"] == 0
    assert result["monitoring_updates"]["total"] == 0
    assert result["monitoring_repairs"]["total"] == 0
    assert result["monitoring_unavailable"]["total"] == 0
    assert result["monitoring_offline"]["total"] == 0
    assert result["monitoring_battery"]["total"] == 0


def test_base_entity_availability_tracks_coordinator_updates(monkeypatch):
    """Coordinator success changes invalidate the native entity availability cache."""
    coordinator = SimpleNamespace(last_update_success=False)
    entity = HAMonitoringBaseEntity(coordinator)
    monkeypatch.setattr(entity, "async_write_ha_state", lambda: None)

    assert entity.available is False

    coordinator.last_update_success = True
    entity._handle_coordinator_update()

    assert entity.available is True
