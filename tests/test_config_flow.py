"""Tests du comportement single_config_entry de HA Monitoring."""

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.ha_monitoring.config_flow import (
    get_events_schema,
    get_exclusions_schema,
    get_reconfigure_schema,
    get_timings_schema,
)
from custom_components.ha_monitoring.const import (
    CONF_BATTERY_LOW_THRESHOLD,
    CONF_ENABLE_ADDONS,
    CONF_ENABLE_SCRIPTS,
    CONF_ENABLE_UNAVAILABLE,
    CONF_OFFLINE_TIMEOUT,
    CONF_SCAN_INTERVAL,
    CONF_STARTUP_DELAY,
    CONF_SYSTEM_INFO_SCAN_INTERVAL,
    CONF_TRACES_SCAN_INTERVAL,
    DOMAIN,
    MONITORING_ENABLE_OPTIONS,
    is_monitoring_enabled,
)


async def test_single_config_entry_is_enforced_by_home_assistant(hass):
    """Une seule entrée de configuration peut être créée."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "section_timings": {
                CONF_STARTUP_DELAY: 0,
                CONF_SCAN_INTERVAL: 30,
                CONF_SYSTEM_INFO_SCAN_INTERVAL: 1,
                CONF_TRACES_SCAN_INTERVAL: 5,
                CONF_OFFLINE_TIMEOUT: 24,
                CONF_BATTERY_LOW_THRESHOLD: 20,
            },
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    entry = entries[0]
    original_options = dict(entry.options)

    reconfigure_result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )
    assert reconfigure_result["type"] is FlowResultType.FORM
    assert reconfigure_result["step_id"] == "reconfigure"
    selected = {
        option: option == CONF_ENABLE_SCRIPTS
        for option in MONITORING_ENABLE_OPTIONS.values()
    }
    reconfigure_result = await hass.config_entries.flow.async_configure(
        reconfigure_result["flow_id"],
        user_input=selected,
    )
    assert reconfigure_result["type"] is FlowResultType.ABORT
    assert entry.options == {**original_options, **selected}

    second_result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )

    assert second_result["type"] is FlowResultType.ABORT
    assert second_result["reason"] == "single_instance_allowed"



def _schema_names(schema):
    """Retourne les noms des sections d'un schéma Voluptuous."""
    return {marker.schema for marker in schema.schema}


def _all_categories_disabled():
    """Options désactivant toutes les catégories."""
    return {option: False for option in MONITORING_ENABLE_OPTIONS.values()}


def test_missing_category_options_preserve_legacy_enabled_behavior():
    """Une configuration créée avant les interrupteurs conserve toutes ses catégories."""
    assert all(is_monitoring_enabled({}, option) for option in MONITORING_ENABLE_OPTIONS.values())
    assert not is_monitoring_enabled({CONF_ENABLE_ADDONS: False}, CONF_ENABLE_ADDONS)


def test_reconfigure_schema_exposes_all_category_toggles():
    """Le schéma de reconfiguration expose les onze catégories activées par défaut."""
    schema = get_reconfigure_schema({})

    assert {marker.schema for marker in schema.schema} == set(
        MONITORING_ENABLE_OPTIONS.values()
    )
    assert len(schema.schema) == 11



def test_timings_schema_hides_inactive_category_thresholds():
    """Les seuils et la cadence des traces disparaissent si leurs catégories sont coupées."""
    schema = get_timings_schema(_all_categories_disabled())

    assert _schema_names(schema) == {"section_delays", "section_timings"}


def test_events_schema_only_contains_enabled_categories():
    """Les événements ne sont proposés que pour les catégories activées."""
    options = _all_categories_disabled()
    options[CONF_ENABLE_SCRIPTS] = True

    schema = get_events_schema(options)

    assert _schema_names(schema) == {
        "section_events_increase",
        "section_events_decrease",
    }


async def test_exclusions_schema_only_contains_enabled_categories(hass):
    """Les exclusions des catégories inactives sont absentes du formulaire."""
    options = _all_categories_disabled()
    options[CONF_ENABLE_SCRIPTS] = True
    options[CONF_ENABLE_UNAVAILABLE] = True

    schema = get_exclusions_schema(hass, options)

    assert _schema_names(schema) == {
        "section_exclusions_scripts",
        "section_exclusions_unavailable",
    }
