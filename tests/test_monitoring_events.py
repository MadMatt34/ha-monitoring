"""Tests for monitoring counter event baselines and direction changes."""

from collections.abc import Callable
from unittest.mock import AsyncMock, MagicMock

from custom_components.ha_monitoring import async_setup_entry
from custom_components.ha_monitoring.const import (
    CONF_ENABLE_SCRIPTS,
    CONF_EVENT_SCRIPTS_DECREASE,
    CONF_EVENT_SCRIPTS_INCREASE,
    EVENT_CHANGE_DECREASED,
    EVENT_CHANGE_INCREASED,
    EVENT_NAME,
)


def _data(total, *, startup=False):
    return {
        "startup_delay": startup,
        "monitoring_addons": {"items": [], "total": 0},
        "monitoring_integrations": {"items": [], "total": 0},
        "monitoring_automations": {"items": [], "total": 0},
        "monitoring_scripts": {"items": [], "total": total},
        "monitoring_updates": {"items": [], "total": 0},
        "monitoring_repairs": {"items": [], "total": 0},
        "monitoring_unavailable": {"items": [], "total": 0},
        "monitoring_offline": {"items": [], "total": 0},
        "monitoring_battery": {"items": [], "total": 0},
    }


async def test_counter_events_use_baselines_and_emit_in_both_directions(hass, monkeypatch):
    class FakeCoordinator:
        def __init__(self, hass, entry):
            self.data = _data(1, startup=True)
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
    entry = MagicMock()
    entry.entry_id = "entry"
    entry.options = {
        CONF_ENABLE_SCRIPTS: True,
        CONF_EVENT_SCRIPTS_INCREASE: True,
        CONF_EVENT_SCRIPTS_DECREASE: True,
    }
    entry.async_on_unload = MagicMock()
    entry.add_update_listener = MagicMock(return_value=lambda: None)

    fired = []
    hass.bus.async_listen(EVENT_NAME, lambda event: fired.append(event.data))
    await async_setup_entry(hass, entry)
    coordinator = entry.runtime_data
    assert coordinator.listener is not None

    coordinator.listener()
    coordinator.data = _data(1)
    coordinator.listener()
    coordinator.maintenance_mode = True
    coordinator.data = _data(10)
    coordinator.listener()
    coordinator.maintenance_mode = False
    coordinator.data = _data(2)
    coordinator.listener()
    coordinator.data = _data(5)
    coordinator.listener()
    coordinator.data = _data(3)
    coordinator.listener()
    await hass.async_block_till_done()

    assert [event["change"] for event in fired] == [
        EVENT_CHANGE_INCREASED,
        EVENT_CHANGE_DECREASED,
    ]
    assert [event["delta"] for event in fired] == [3, -2]
