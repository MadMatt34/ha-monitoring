"""Tests for button and switch platform registration."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from custom_components.ha_monitoring import button, switch


def _entry():
    return SimpleNamespace(
        entry_id="entry",
        runtime_data=MagicMock(),
        options={},
    )


async def test_button_platform_registers_force_scan_entity(hass):
    entities = []
    await button.async_setup_entry(hass, _entry(), entities.extend)
    assert len(entities) == 1
    assert entities[0].unique_id.endswith("force_scan")


async def test_switch_platform_registers_maintenance_entity(hass):
    entities = []
    await switch.async_setup_entry(hass, _entry(), entities.extend)
    assert len(entities) == 1
    assert entities[0].unique_id.endswith("maintenance")


async def test_button_added_to_hass_registers_timestamp_listener(hass, monkeypatch):
    entry = _entry()
    button_entity = button.HAMonitoringForceScanButton(entry.runtime_data, entry)
    button_entity.hass = hass
    monkeypatch.setattr(
        "custom_components.ha_monitoring.entity.get_url",
        lambda *args, **kwargs: "https://home.example",
    )

    await button_entity.async_added_to_hass()

    entry.runtime_data.async_add_scan_timestamp_listener.assert_called_once()
    callback = entry.runtime_data.async_add_scan_timestamp_listener.call_args.args[0]
    write_state = MagicMock()
    monkeypatch.setattr(button_entity, "async_write_ha_state", write_state)
    callback()
    write_state.assert_called_once()
