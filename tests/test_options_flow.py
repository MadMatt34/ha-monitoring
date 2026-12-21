"""Tests for the options-flow menu and category-dependent schemas."""

from homeassistant.data_entry_flow import FlowResultType

from custom_components.ha_monitoring.config_flow import (
    _flatten_options,
    get_events_schema,
    get_exclusions_schema,
    get_schema,
    get_timings_schema,
)
from custom_components.ha_monitoring.const import (
    CONF_ENABLE_AUTOMATIONS,
    CONF_ENABLE_BATTERY,
    CONF_ENABLE_OFFLINE,
    CONF_ENABLE_SCRIPTS,
    DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS,
    DOMAIN,
    MONITORING_ENABLE_OPTIONS,
)


def _all_disabled():
    return {option: False for option in MONITORING_ENABLE_OPTIONS.values()}


def _section_names(schema):
    return {marker.schema for marker in schema.schema}


def test_flatten_options_flattens_only_mapping_sections():
    assert _flatten_options(
        {
            "section_one": {"first": 1, "second": 2},
            "plain": True,
            "section_two": {"third": 3},
        }
    ) == {"first": 1, "second": 2, "plain": True, "third": 3}


def test_initial_schema_contains_timing_section():
    assert _section_names(get_schema()) == {"section_timings"}


def test_timings_schema_includes_all_enabled_thresholds_and_trace_interval():
    options = {
        CONF_ENABLE_AUTOMATIONS: True,
        CONF_ENABLE_SCRIPTS: True,
        CONF_ENABLE_OFFLINE: True,
        CONF_ENABLE_BATTERY: True,
    }
    assert _section_names(get_timings_schema(options)) == {
        "section_delays",
        "section_timings",
        "section_thresholds",
    }


async def test_exclusions_schema_contains_every_enabled_category(hass):
    for entity_id in (
        "sensor.test",
        "update.core",
        "automation.test",
        "script.test",
        *(f"{domain}.default" for domain in DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS),
    ):
        hass.states.async_set(entity_id, "on")
    assert _section_names(get_exclusions_schema(hass, {})) == {
        "section_exclusions_system",
        "section_exclusions_updates",
        "section_exclusions_scripts",
        "section_exclusions_offline",
        "section_exclusions_unavailable",
        "section_exclusions_naming",
        "section_exclusions_battery",
    }


async def test_options_flow_visits_each_page_and_persists_flattened_values(hass):
    from homeassistant.config_entries import SOURCE_USER

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "section_timings": {
                "startup_delay": 0,
                "scan_interval": 30,
                "system_info_scan_interval": 1,
                "traces_scan_interval": 5,
                "offline_timeout": 24,
                "battery_low_threshold": 20,
            }
        },
    )
    entry = hass.config_entries.async_entries(DOMAIN)[0]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert set(result["menu_options"]) == {"timings", "exclusions", "events", "done"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"next_step_id": "timings"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "timings"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "section_delays": {"startup_delay": 0},
            "section_timings": {
                "scan_interval": 60,
                "system_info_scan_interval": 1,
                "traces_scan_interval": 5,
            },
            "section_thresholds": {
                "offline_timeout": 24,
                "battery_low_threshold": 20,
            },
        },
    )
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"next_step_id": "exclusions"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "exclusions"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "section_exclusions_system": {},
            "section_exclusions_updates": {},
            "section_exclusions_scripts": {},
            "section_exclusions_offline": {},
            "section_exclusions_unavailable": {
                "excluded_unavailable_domains": [],
                "excluded_unavailable_globs": ["test*"],
            },
            "section_exclusions_naming": {},
            "section_exclusions_battery": {},
        },
    )
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"next_step_id": "events"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "events"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "section_events_increase": {"event_addons_increase": True},
            "section_events_decrease": {},
        },
    )
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"next_step_id": "done"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["scan_interval"] == 60
    assert result["data"]["excluded_unavailable_globs"] == ["test*"]
    assert result["data"]["excluded_unavailable_domains"] == []
    assert result["data"]["event_addons_increase"] is True


async def test_options_flow_hides_unavailable_pages_when_all_categories_disabled(hass):
    from homeassistant.config_entries import SOURCE_USER

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "section_timings": {
                "startup_delay": 0,
                "scan_interval": 30,
                "system_info_scan_interval": 1,
                "traces_scan_interval": 5,
                "offline_timeout": 24,
                "battery_low_threshold": 20,
            }
        },
    )
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options=_all_disabled())

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert set(result["menu_options"]) == {"timings", "done"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"next_step_id": "timings"},
    )
    assert result["type"] is FlowResultType.FORM
    assert _section_names(result["data_schema"]) == {"section_delays", "section_timings"}


def test_events_schema_returns_empty_when_no_categories_are_enabled():
    assert _section_names(get_events_schema(_all_disabled())) == set()
