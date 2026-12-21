"""Config Flow et Options Flow pour l'intégration HA Monitoring."""

from collections.abc import Mapping
import logging
from typing import Any, Protocol, cast

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector
import probatio

from .const import (
    CONF_BATTERY_LOW_THRESHOLD,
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
    CONF_EVENT_ADDONS_DECREASE,
    CONF_EVENT_ADDONS_INCREASE,
    CONF_EVENT_AUTOMATIONS_DECREASE,
    CONF_EVENT_AUTOMATIONS_INCREASE,
    CONF_EVENT_BATTERY_DECREASE,
    CONF_EVENT_BATTERY_INCREASE,
    CONF_EVENT_INTEGRATIONS_DECREASE,
    CONF_EVENT_INTEGRATIONS_INCREASE,
    CONF_EVENT_OFFLINE_DECREASE,
    CONF_EVENT_OFFLINE_INCREASE,
    CONF_EVENT_REPAIRS_DECREASE,
    CONF_EVENT_REPAIRS_INCREASE,
    CONF_EVENT_SCRIPTS_DECREASE,
    CONF_EVENT_SCRIPTS_INCREASE,
    CONF_EVENT_UNAVAILABLE_DECREASE,
    CONF_EVENT_UNAVAILABLE_INCREASE,
    CONF_EVENT_UPDATES_DECREASE,
    CONF_EVENT_UPDATES_INCREASE,
    CONF_EXCLUDED_ADDONS,
    CONF_EXCLUDED_AUTOMATIONS,
    CONF_EXCLUDED_BATTERIES,
    CONF_EXCLUDED_INTEGRATIONS,
    CONF_EXCLUDED_NAMING_DOMAINS,
    CONF_EXCLUDED_NAMING_ENTITIES,
    CONF_EXCLUDED_NAMING_GLOBS,
    CONF_EXCLUDED_OFFLINE,
    CONF_EXCLUDED_REPAIRS,
    CONF_EXCLUDED_SCRIPTS,
    CONF_EXCLUDED_UNAVAILABLE_DOMAINS,
    CONF_EXCLUDED_UNAVAILABLE_ENTITIES,
    CONF_EXCLUDED_UNAVAILABLE_GLOBS,
    CONF_EXCLUDED_UPDATES,
    CONF_OFFLINE_TIMEOUT,
    CONF_SCAN_INTERVAL,
    CONF_STARTUP_DELAY,
    CONF_SYSTEM_INFO_SCAN_INTERVAL,
    CONF_TRACES_SCAN_INTERVAL,
    DEFAULT_BATTERY_LOW_THRESHOLD,
    DEFAULT_EXCLUDED_ID_DOMAINS,
    DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS,
    DEFAULT_OFFLINE_TIMEOUT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STARTUP_DELAY,
    DEFAULT_SYSTEM_INFO_SCAN_INTERVAL,
    DEFAULT_TRACES_SCAN_INTERVAL,
    DOMAIN,
    MONITORING_ENABLE_OPTIONS,
    is_monitoring_enabled,
)

_LOGGER = logging.getLogger("custom_components.ha_monitoring.config_flow")


class _SelectorAPI(Protocol):
    """Precisely typed view of Home Assistant's selector module."""

    @staticmethod
    def BooleanSelector(
        config: selector.BooleanSelectorConfig | None = None,
    ) -> selector.Selector[selector.BooleanSelectorConfig]: ...

    @staticmethod
    def NumberSelector(
        config: selector.NumberSelectorConfig | None = None,
    ) -> selector.Selector[selector.NumberSelectorConfig]: ...

    @staticmethod
    def SelectSelector(
        config: selector.SelectSelectorConfig,
    ) -> selector.Selector[selector.SelectSelectorConfig]: ...

    @staticmethod
    def EntitySelector(
        config: selector.EntitySelectorConfig | None = None,
    ) -> selector.Selector[selector.EntitySelectorConfig]: ...

    @staticmethod
    def DeviceSelector(
        config: selector.DeviceSelectorConfig | None = None,
    ) -> selector.Selector[selector.DeviceSelectorConfig]: ...


_SELECTOR_API = cast(_SelectorAPI, selector)


class _OptionsFlowAPI(Protocol):
    """Typed view of the Home Assistant options-flow update helper."""

    def async_update_and_abort(
        self,
        entry: config_entries.ConfigEntry,
        *,
        options: Mapping[str, Any],
    ) -> ConfigFlowResult: ...


def _flatten_options(
    user_input: dict[str, Any],
) -> dict[str, Any]:
    """Aplatit les données des sections pour les extraire au niveau racine."""
    flat: dict[str, Any] = {}

    for key, value in user_input.items():
        if isinstance(value, dict):
            flat.update(cast(Mapping[str, Any], value))
        else:
            flat[key] = value

    return flat


def get_reconfigure_schema(options: dict[str, Any]) -> probatio.Schema:
    """Construit le formulaire de sélection des catégories de surveillance."""
    return probatio.Schema(
        {
            probatio.Required(
                option, default=options.get(option, True)
            ): _SELECTOR_API.BooleanSelector()
            for option in MONITORING_ENABLE_OPTIONS.values()
        }
    )


def get_schema() -> probatio.Schema:
    """Construit le schéma du formulaire initial."""
    return probatio.Schema(
        {
            probatio.Required("section_timings"): section(
                probatio.Schema(
                    {
                        probatio.Required(
                            CONF_STARTUP_DELAY,
                            default=DEFAULT_STARTUP_DELAY,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=0,
                                max=1800,
                                step=30,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="s",
                            )
                        ),
                        probatio.Required(
                            CONF_SCAN_INTERVAL,
                            default=DEFAULT_SCAN_INTERVAL,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=5,
                                max=3600,
                                step=5,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="s",
                            )
                        ),
                        probatio.Required(
                            CONF_SYSTEM_INFO_SCAN_INTERVAL,
                            default=DEFAULT_SYSTEM_INFO_SCAN_INTERVAL,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1,
                                max=168,
                                step=1,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="h",
                            )
                        ),
                        probatio.Required(
                            CONF_TRACES_SCAN_INTERVAL,
                            default=DEFAULT_TRACES_SCAN_INTERVAL,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1,
                                max=1440,
                                step=1,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="m",
                            )
                        ),
                        probatio.Required(
                            CONF_OFFLINE_TIMEOUT,
                            default=DEFAULT_OFFLINE_TIMEOUT,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1,
                                max=720,
                                step=1,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="h",
                            )
                        ),
                        probatio.Required(
                            CONF_BATTERY_LOW_THRESHOLD,
                            default=DEFAULT_BATTERY_LOW_THRESHOLD,
                        ): _SELECTOR_API.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=1,
                                max=100,
                                step=1,
                                mode=selector.NumberSelectorMode.SLIDER,
                                unit_of_measurement="%",
                            )
                        ),
                    }
                ),
                {"collapsed": True},
            ),
        }
    )


def get_timings_schema(options: dict[str, Any]) -> probatio.Schema:
    """Construit les délais et seuils des catégories actives."""
    delays = {
        probatio.Required(
            CONF_STARTUP_DELAY, default=options.get(CONF_STARTUP_DELAY, DEFAULT_STARTUP_DELAY)
        ): _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=1800,
                step=30,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="s",
            )
        )
    }
    timings = {
        probatio.Required(
            CONF_SCAN_INTERVAL, default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        ): _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=5,
                max=3600,
                step=5,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="s",
            )
        ),
        probatio.Required(
            CONF_SYSTEM_INFO_SCAN_INTERVAL,
            default=options.get(CONF_SYSTEM_INFO_SCAN_INTERVAL, DEFAULT_SYSTEM_INFO_SCAN_INTERVAL),
        ): _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=168,
                step=1,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="h",
            )
        ),
    }
    if is_monitoring_enabled(options, CONF_ENABLE_AUTOMATIONS) or is_monitoring_enabled(
        options, CONF_ENABLE_SCRIPTS
    ):
        timings[
            probatio.Required(
                CONF_TRACES_SCAN_INTERVAL,
                default=options.get(CONF_TRACES_SCAN_INTERVAL, DEFAULT_TRACES_SCAN_INTERVAL),
            )
        ] = _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=1440,
                step=1,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="m",
            )
        )
    schema: dict[probatio.Marker, Any] = {
        probatio.Required("section_delays"): section(probatio.Schema(delays), {"collapsed": True}),
        probatio.Required("section_timings"): section(
            probatio.Schema(timings), {"collapsed": True}
        ),
    }
    thresholds: dict[probatio.Marker, Any] = {}
    if is_monitoring_enabled(options, CONF_ENABLE_OFFLINE):
        thresholds[
            probatio.Required(
                CONF_OFFLINE_TIMEOUT,
                default=options.get(CONF_OFFLINE_TIMEOUT, DEFAULT_OFFLINE_TIMEOUT),
            )
        ] = _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=720,
                step=1,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="h",
            )
        )
    if is_monitoring_enabled(options, CONF_ENABLE_BATTERY):
        thresholds[
            probatio.Required(
                CONF_BATTERY_LOW_THRESHOLD,
                default=options.get(CONF_BATTERY_LOW_THRESHOLD, DEFAULT_BATTERY_LOW_THRESHOLD),
            )
        ] = _SELECTOR_API.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=100,
                step=1,
                mode=selector.NumberSelectorMode.SLIDER,
                unit_of_measurement="%",
            )
        )
    if thresholds:
        schema[probatio.Required("section_thresholds")] = section(
            probatio.Schema(thresholds), {"collapsed": True}
        )
    return probatio.Schema(schema)


def get_exclusions_schema(hass: HomeAssistant, options: dict[str, Any]) -> probatio.Schema:
    """Construit uniquement les exclusions des catégories actives."""
    entity_ids = hass.states.async_entity_ids()
    all_domains = {entity_id.split(".", 1)[0] for entity_id in entity_ids}
    excluded_domains = options.get(
        CONF_EXCLUDED_UNAVAILABLE_DOMAINS, DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS
    )
    excluded_id_domains = options.get(CONF_EXCLUDED_NAMING_DOMAINS, DEFAULT_EXCLUDED_ID_DOMAINS)
    allowed_domains = sorted(all_domains - set(excluded_domains))
    naming_domains = sorted(
        all_domains | set(DEFAULT_EXCLUDED_ID_DOMAINS) | set(excluded_id_domains)
    )
    allowed_id_domains = sorted(all_domains - set(excluded_id_domains))
    schema: dict[probatio.Marker, Any] = {}

    system: dict[probatio.Marker, Any] = {}
    for enabled, option in (
        (CONF_ENABLE_ADDONS, CONF_EXCLUDED_ADDONS),
        (CONF_ENABLE_INTEGRATIONS, CONF_EXCLUDED_INTEGRATIONS),
        (CONF_ENABLE_REPAIRS, CONF_EXCLUDED_REPAIRS),
    ):
        if is_monitoring_enabled(options, enabled):
            system[probatio.Optional(option, default=options.get(option) or [])] = (
                _SELECTOR_API.SelectSelector(
                    selector.SelectSelectorConfig(options=[], custom_value=True, multiple=True)
                )
            )
    if system:
        schema[probatio.Required("section_exclusions_system")] = section(
            probatio.Schema(system), {"collapsed": True}
        )

    if is_monitoring_enabled(options, CONF_ENABLE_UPDATES):
        schema[probatio.Required("section_exclusions_updates")] = section(
            probatio.Schema(
                {
                    probatio.Optional(
                        CONF_EXCLUDED_UPDATES, default=options.get(CONF_EXCLUDED_UPDATES) or []
                    ): _SELECTOR_API.EntitySelector(
                        selector.EntitySelectorConfig(domain="update", multiple=True)
                    )
                }
            ),
            {"collapsed": True},
        )

    traces: dict[probatio.Marker, Any] = {}
    if is_monitoring_enabled(options, CONF_ENABLE_AUTOMATIONS):
        traces[
            probatio.Optional(
                CONF_EXCLUDED_AUTOMATIONS, default=options.get(CONF_EXCLUDED_AUTOMATIONS) or []
            )
        ] = _SELECTOR_API.EntitySelector(
            selector.EntitySelectorConfig(domain="automation", multiple=True)
        )
    if is_monitoring_enabled(options, CONF_ENABLE_SCRIPTS):
        traces[
            probatio.Optional(
                CONF_EXCLUDED_SCRIPTS, default=options.get(CONF_EXCLUDED_SCRIPTS) or []
            )
        ] = _SELECTOR_API.EntitySelector(
            selector.EntitySelectorConfig(domain="script", multiple=True)
        )
    if traces:
        schema[probatio.Required("section_exclusions_scripts")] = section(
            probatio.Schema(traces), {"collapsed": True}
        )

    if is_monitoring_enabled(options, CONF_ENABLE_OFFLINE):
        schema[probatio.Required("section_exclusions_offline")] = section(
            probatio.Schema(
                {
                    probatio.Optional(
                        CONF_EXCLUDED_OFFLINE, default=options.get(CONF_EXCLUDED_OFFLINE) or []
                    ): _SELECTOR_API.DeviceSelector(selector.DeviceSelectorConfig(multiple=True))
                }
            ),
            {"collapsed": True},
        )

    if is_monitoring_enabled(options, CONF_ENABLE_UNAVAILABLE):
        schema[probatio.Required("section_exclusions_unavailable")] = section(
            probatio.Schema(
                {
                    probatio.Optional(
                        CONF_EXCLUDED_UNAVAILABLE_DOMAINS, default=excluded_domains
                    ): _SELECTOR_API.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=sorted(all_domains),
                            custom_value=False,
                            multiple=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    probatio.Optional(
                        CONF_EXCLUDED_UNAVAILABLE_GLOBS,
                        default=options.get(CONF_EXCLUDED_UNAVAILABLE_GLOBS) or [],
                    ): _SELECTOR_API.SelectSelector(
                        selector.SelectSelectorConfig(options=[], custom_value=True, multiple=True)
                    ),
                    probatio.Optional(
                        CONF_EXCLUDED_UNAVAILABLE_ENTITIES,
                        default=options.get(CONF_EXCLUDED_UNAVAILABLE_ENTITIES) or [],
                    ): _SELECTOR_API.EntitySelector(
                        selector.EntitySelectorConfig(
                            multiple=True,
                            filter=selector.EntityWithDeviceFilterSelectorConfig(
                                domain=allowed_domains
                            ),
                        )
                    ),
                }
            ),
            {"collapsed": True},
        )

    if is_monitoring_enabled(options, CONF_ENABLE_ID_NAMING):
        schema[probatio.Required("section_exclusions_naming")] = section(
            probatio.Schema(
                {
                    probatio.Optional(
                        CONF_EXCLUDED_NAMING_DOMAINS, default=excluded_id_domains
                    ): _SELECTOR_API.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=naming_domains,
                            custom_value=False,
                            multiple=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    probatio.Optional(
                        CONF_EXCLUDED_NAMING_GLOBS,
                        default=options.get(CONF_EXCLUDED_NAMING_GLOBS) or [],
                    ): _SELECTOR_API.SelectSelector(
                        selector.SelectSelectorConfig(options=[], custom_value=True, multiple=True)
                    ),
                    probatio.Optional(
                        CONF_EXCLUDED_NAMING_ENTITIES,
                        default=options.get(CONF_EXCLUDED_NAMING_ENTITIES) or [],
                    ): _SELECTOR_API.EntitySelector(
                        selector.EntitySelectorConfig(
                            multiple=True,
                            filter=selector.EntityWithDeviceFilterSelectorConfig(
                                domain=allowed_id_domains
                            ),
                        )
                    ),
                }
            ),
            {"collapsed": True},
        )

    if is_monitoring_enabled(options, CONF_ENABLE_BATTERY):
        schema[probatio.Required("section_exclusions_battery")] = section(
            probatio.Schema(
                {
                    probatio.Optional(
                        CONF_EXCLUDED_BATTERIES, default=options.get(CONF_EXCLUDED_BATTERIES) or []
                    ): _SELECTOR_API.EntitySelector(
                        selector.EntitySelectorConfig(
                            multiple=True,
                            filter=selector.EntityWithDeviceFilterSelectorConfig(
                                domain="sensor", device_class="battery"
                            ),
                        )
                    )
                }
            ),
            {"collapsed": True},
        )
    return probatio.Schema(schema)


def get_events_schema(options: dict[str, Any]) -> probatio.Schema:
    """Construit uniquement les options d'événements des catégories actives."""
    categories = (
        (CONF_ENABLE_ADDONS, CONF_EVENT_ADDONS_INCREASE, CONF_EVENT_ADDONS_DECREASE),
        (
            CONF_ENABLE_INTEGRATIONS,
            CONF_EVENT_INTEGRATIONS_INCREASE,
            CONF_EVENT_INTEGRATIONS_DECREASE,
        ),
        (CONF_ENABLE_AUTOMATIONS, CONF_EVENT_AUTOMATIONS_INCREASE, CONF_EVENT_AUTOMATIONS_DECREASE),
        (CONF_ENABLE_SCRIPTS, CONF_EVENT_SCRIPTS_INCREASE, CONF_EVENT_SCRIPTS_DECREASE),
        (CONF_ENABLE_UPDATES, CONF_EVENT_UPDATES_INCREASE, CONF_EVENT_UPDATES_DECREASE),
        (CONF_ENABLE_REPAIRS, CONF_EVENT_REPAIRS_INCREASE, CONF_EVENT_REPAIRS_DECREASE),
        (CONF_ENABLE_UNAVAILABLE, CONF_EVENT_UNAVAILABLE_INCREASE, CONF_EVENT_UNAVAILABLE_DECREASE),
        (CONF_ENABLE_OFFLINE, CONF_EVENT_OFFLINE_INCREASE, CONF_EVENT_OFFLINE_DECREASE),
        (CONF_ENABLE_BATTERY, CONF_EVENT_BATTERY_INCREASE, CONF_EVENT_BATTERY_DECREASE),
    )
    increase: dict[probatio.Marker, Any] = {}
    decrease: dict[probatio.Marker, Any] = {}
    for enable_option, increase_option, decrease_option in categories:
        if is_monitoring_enabled(options, enable_option):
            increase[
                probatio.Required(increase_option, default=options.get(increase_option, False))
            ] = _SELECTOR_API.BooleanSelector()
            decrease[
                probatio.Required(decrease_option, default=options.get(decrease_option, False))
            ] = _SELECTOR_API.BooleanSelector()
    schema: dict[probatio.Marker, Any] = {}
    if increase:
        schema[probatio.Required("section_events_increase")] = section(
            probatio.Schema(increase), {"collapsed": True}
        )
    if decrease:
        schema[probatio.Required("section_events_decrease")] = section(
            probatio.Schema(decrease), {"collapsed": True}
        )
    return probatio.Schema(schema)


class HAMonitoringConfigFlow(
    config_entries.ConfigFlow,
    domain=DOMAIN,
):
    """Flux d'installation initiale."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Formulaire initial d'ajout de l'intégration."""
        if user_input is not None:
            cleaned_input = _flatten_options(user_input)

            return self.async_create_entry(
                title="HA Monitoring",
                data={},
                options=cleaned_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=get_schema(),
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Configure les catégories depuis le menu Reconfigurer de l'appareil."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            update_and_abort = cast(_OptionsFlowAPI, self).async_update_and_abort
            return update_and_abort(
                entry,
                options={**entry.options, **user_input},
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=get_reconfigure_schema(dict(entry.options)),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Retourne le gestionnaire d'options."""
        return HAMonitoringOptionsFlowHandler()


class HAMonitoringOptionsFlowHandler(config_entries.OptionsFlow):
    """Gère les options avec un menu en trois pages."""

    def __init__(self) -> None:
        """Initialise le gestionnaire d'options."""
        self._options: dict[str, Any] | None = None

    def _get_options(self) -> dict[str, Any]:
        """Retourne une copie mutable des options actuelles."""
        if self._options is None:
            self._options = dict(self.config_entry.options)

        return self._options

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Affiche le menu principal des options."""
        options = self._get_options()
        menu_options = ["timings"]
        if any(
            is_monitoring_enabled(options, option)
            for option in MONITORING_ENABLE_OPTIONS.values()
            if option != CONF_ENABLE_BACKUP
        ):
            menu_options.append("exclusions")
        if any(
            is_monitoring_enabled(options, option)
            for option in (
                CONF_ENABLE_ADDONS,
                CONF_ENABLE_INTEGRATIONS,
                CONF_ENABLE_AUTOMATIONS,
                CONF_ENABLE_SCRIPTS,
                CONF_ENABLE_UPDATES,
                CONF_ENABLE_REPAIRS,
                CONF_ENABLE_UNAVAILABLE,
                CONF_ENABLE_OFFLINE,
                CONF_ENABLE_BATTERY,
            )
        ):
            menu_options.append("events")
        menu_options.append("done")
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_timings(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Configure les délais, fréquences et seuils."""
        options = self._get_options()

        if user_input is not None:
            options.update(_flatten_options(user_input))
            return await self.async_step_init()

        return self.async_show_form(
            step_id="timings",
            data_schema=get_timings_schema(options),
        )

    async def async_step_exclusions(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Configure les exclusions."""
        options = self._get_options()

        if user_input is not None:
            options.update(_flatten_options(user_input))
            return await self.async_step_init()

        return self.async_show_form(
            step_id="exclusions",
            data_schema=get_exclusions_schema(
                self.hass,
                options,
            ),
        )

    async def async_step_events(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Configure les événements de surveillance."""
        options = self._get_options()

        if user_input is not None:
            options.update(_flatten_options(user_input))
            return await self.async_step_init()

        return self.async_show_form(
            step_id="events",
            data_schema=get_events_schema(options),
        )

    async def async_step_done(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Enregistre les options et termine le flow."""
        return self.async_create_entry(
            title="",
            data=self._get_options(),
        )
