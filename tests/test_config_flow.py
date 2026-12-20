"""Tests du comportement single_config_entry de HA Monitoring."""

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_monitoring.const import (
    CONF_BATTERY_LOW_THRESHOLD,
    CONF_ENABLE_ADDONS,
    CONF_ENABLE_INTEGRATIONS,
    CONF_ENABLE_AUTOMATIONS,
    CONF_ENABLE_SCRIPTS,
    CONF_ENABLE_UPDATES,
    CONF_ENABLE_REPAIRS,
    CONF_ENABLE_UNAVAILABLE,
    CONF_ENABLE_OFFLINE,
    CONF_ENABLE_ID_NAMING,
    CONF_ENABLE_BATTERY,
    CONF_ENABLE_BACKUP,
    MONITORING_ENABLE_OPTIONS,
    is_monitoring_enabled,
    CONF_OFFLINE_TIMEOUT,
    CONF_SCAN_INTERVAL,
    CONF_STARTUP_DELAY,
    CONF_SYSTEM_INFO_SCAN_INTERVAL,
    CONF_TRACES_SCAN_INTERVAL,
    DOMAIN,
)
from custom_components.ha_monitoring.config_flow import (
    get_events_schema,
    get_exclusions_schema,
    get_timings_schema,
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
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1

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


async def test_reconfigure_flow_exposes_all_category_toggles(hass):
    """Le menu Reconfigurer expose les onze catégories et enregistre leurs choix."""
    entry = MockConfigEntry(domain=DOMAIN, data={}, options={})
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert len(result["data_schema"].schema) == 11

    selected = {
        option: option == CONF_ENABLE_SCRIPTS
        for option in MONITORING_ENABLE_OPTIONS.values()
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=selected,
    )

    assert result["type"] is FlowResultType.ABORT
    assert entry.options == selected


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
