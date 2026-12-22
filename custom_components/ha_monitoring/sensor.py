"""Capteurs HA Monitoring alimentés par le Coordinator central."""

from collections.abc import Callable, Sequence
from typing import override

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from propcache.api import cached_property

from .const import (
    ATTR_CHECKED,
    ATTR_ENTITY_ID_FORMAT,
    ATTR_LIST,
    ATTR_LIST_TRUNCATED,
    ATTR_MAINTENANCE,
    ATTR_STARTUP_DELAY,
    ATTR_THRESHOLD,
    ATTR_TOTAL,
    CONF_ENABLE_ADDONS,
    CONF_ENABLE_AUTOMATIONS,
    CONF_ENABLE_BATTERY,
    CONF_ENABLE_ID_NAMING,
    CONF_ENABLE_INTEGRATIONS,
    CONF_ENABLE_OFFLINE,
    CONF_ENABLE_REPAIRS,
    CONF_ENABLE_SCRIPTS,
    CONF_ENABLE_UNAVAILABLE,
    CONF_ENABLE_UPDATES,
    ICON_ADDONS,
    ICON_AUTOMATIONS,
    ICON_BATTERY,
    ICON_ID_NAMING,
    ICON_INTEGRATIONS,
    ICON_OFFLINE,
    ICON_REPAIRS,
    ICON_SCRIPTS,
    ICON_UNAVAILABLE,
    ICON_UPDATES,
    MAX_SENSOR_LIST_ITEMS,
    TRANSLATION_KEY_ADDONS,
    TRANSLATION_KEY_AUTOMATIONS,
    TRANSLATION_KEY_BATTERY,
    TRANSLATION_KEY_ID_NAMING,
    TRANSLATION_KEY_INTEGRATIONS,
    TRANSLATION_KEY_OFFLINE,
    TRANSLATION_KEY_REPAIRS,
    TRANSLATION_KEY_SCRIPTS,
    TRANSLATION_KEY_UNAVAILABLE,
    TRANSLATION_KEY_UPDATES,
    UNIQUE_ID_ADDONS,
    UNIQUE_ID_AUTOMATIONS,
    UNIQUE_ID_BATTERY,
    UNIQUE_ID_ID_NAMING,
    UNIQUE_ID_INTEGRATIONS,
    UNIQUE_ID_OFFLINE,
    UNIQUE_ID_REPAIRS,
    UNIQUE_ID_SCRIPTS,
    UNIQUE_ID_UNAVAILABLE,
    UNIQUE_ID_UPDATES,
    is_monitoring_enabled,
)
from .coordinator import (
    HAMonitoringConfigEntry,
    HAMonitoringCoordinator,
)
from .entity import HAMonitoringBaseEntity
from .types import (
    HAMonitoringData,
    MonitoringAddonData,
    MonitoringBatteryData,
    MonitoringIdNamingData,
    MonitoringIntegrationData,
    MonitoringOfflineData,
    MonitoringRepairData,
    MonitoringTraceData,
    MonitoringUnavailableData,
    MonitoringUpdateData,
)


def _get_list_attributes[T](
    items: Sequence[T],
    total: int,
    *,
    maintenance: bool,
) -> tuple[list[T], bool]:
    """Return the bounded list and whether any items were omitted."""
    visible_items = [] if maintenance else list(items[:MAX_SENSOR_LIST_ITEMS])
    return visible_items, not maintenance and total > len(visible_items)


type SensorData = (
    MonitoringAddonData
    | MonitoringIntegrationData
    | MonitoringTraceData
    | MonitoringUpdateData
    | MonitoringRepairData
    | MonitoringUnavailableData
    | MonitoringIdNamingData
    | MonitoringOfflineData
    | MonitoringBatteryData
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HAMonitoringConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Ajoute l'ensemble des capteurs de surveillance."""
    coordinator = entry.runtime_data

    sensors: list[SensorEntity] = [
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_addons"],
            unique_key=UNIQUE_ID_ADDONS,
            translation_key=TRANSLATION_KEY_ADDONS,
            icon=ICON_ADDONS,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_integrations"],
            unique_key=UNIQUE_ID_INTEGRATIONS,
            translation_key=TRANSLATION_KEY_INTEGRATIONS,
            icon=ICON_INTEGRATIONS,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_automations"],
            unique_key=UNIQUE_ID_AUTOMATIONS,
            translation_key=TRANSLATION_KEY_AUTOMATIONS,
            icon=ICON_AUTOMATIONS,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_scripts"],
            unique_key=UNIQUE_ID_SCRIPTS,
            translation_key=TRANSLATION_KEY_SCRIPTS,
            icon=ICON_SCRIPTS,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_updates"],
            unique_key=UNIQUE_ID_UPDATES,
            translation_key=TRANSLATION_KEY_UPDATES,
            icon=ICON_UPDATES,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_repairs"],
            unique_key=UNIQUE_ID_REPAIRS,
            translation_key=TRANSLATION_KEY_REPAIRS,
            icon=ICON_REPAIRS,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_unavailable"],
            unique_key=UNIQUE_ID_UNAVAILABLE,
            translation_key=TRANSLATION_KEY_UNAVAILABLE,
            icon=ICON_UNAVAILABLE,
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_id_naming"],
            unique_key=UNIQUE_ID_ID_NAMING,
            translation_key=TRANSLATION_KEY_ID_NAMING,
            icon=ICON_ID_NAMING,
            extra_attributes=lambda data: {
                ATTR_CHECKED: data["checked"],
                ATTR_ENTITY_ID_FORMAT: data["entity_id_format"],
            },
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_offline"],
            unique_key=UNIQUE_ID_OFFLINE,
            translation_key=TRANSLATION_KEY_OFFLINE,
            icon=ICON_OFFLINE,
            extra_attributes=lambda data: {
                "seuil_timeout": data["timeout"],
            },
        ),
        HAMonitoringGenericSensor(
            coordinator=coordinator,
            entry=entry,
            data_getter=lambda data: data["monitoring_battery"],
            unique_key=UNIQUE_ID_BATTERY,
            translation_key=TRANSLATION_KEY_BATTERY,
            icon=ICON_BATTERY,
            extra_attributes=lambda data: {
                ATTR_THRESHOLD: data["threshold"],
            },
        ),
    ]

    enabled_options = {
        f"{entry.entry_id}_{UNIQUE_ID_ADDONS}": CONF_ENABLE_ADDONS,
        f"{entry.entry_id}_{UNIQUE_ID_INTEGRATIONS}": CONF_ENABLE_INTEGRATIONS,
        f"{entry.entry_id}_{UNIQUE_ID_AUTOMATIONS}": CONF_ENABLE_AUTOMATIONS,
        f"{entry.entry_id}_{UNIQUE_ID_SCRIPTS}": CONF_ENABLE_SCRIPTS,
        f"{entry.entry_id}_{UNIQUE_ID_UPDATES}": CONF_ENABLE_UPDATES,
        f"{entry.entry_id}_{UNIQUE_ID_REPAIRS}": CONF_ENABLE_REPAIRS,
        f"{entry.entry_id}_{UNIQUE_ID_UNAVAILABLE}": CONF_ENABLE_UNAVAILABLE,
        f"{entry.entry_id}_{UNIQUE_ID_ID_NAMING}": CONF_ENABLE_ID_NAMING,
        f"{entry.entry_id}_{UNIQUE_ID_OFFLINE}": CONF_ENABLE_OFFLINE,
        f"{entry.entry_id}_{UNIQUE_ID_BATTERY}": CONF_ENABLE_BATTERY,
    }
    sensors = [
        sensor
        for sensor in sensors
        if sensor.unique_id is not None
        and is_monitoring_enabled(entry.options, enabled_options[sensor.unique_id])
    ]

    async_add_entities(sensors)


class HAMonitoringGenericSensor[T: SensorData](
    HAMonitoringBaseEntity,
    SensorEntity,
):
    """Capteur générique lié au DataUpdateCoordinator."""

    _coordinator_cached_properties = (
        "native_value",
        "extra_state_attributes",
    )

    def __init__(
        self,
        coordinator: HAMonitoringCoordinator,
        entry: HAMonitoringConfigEntry,
        data_getter: Callable[[HAMonitoringData], T],
        unique_key: str,
        translation_key: str,
        icon: str,
        extra_attributes: Callable[
            [T],
            dict[str, object],
        ]
        | None = None,
    ) -> None:
        """Initialise le capteur générique."""
        super().__init__(coordinator)

        self._data_getter = data_getter
        self._extra_attributes_getter = extra_attributes

        self._attr_translation_key = translation_key
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{unique_key}"

        self.entity_id = f"sensor.{unique_key}"

    @property
    def _sensor_data(self) -> T:
        """Retourne le bloc de données typé."""
        return self._data_getter(self.coordinator.data)

    @cached_property
    @override
    def native_value(self) -> int:
        """Retourne le nombre total d'éléments détectés."""
        if self.coordinator.data["startup_delay"] or self.coordinator.maintenance_mode:
            return 0

        return self._sensor_data["total"]

    @cached_property
    @override
    def extra_state_attributes(
        self,
    ) -> dict[str, object]:
        """Retourne les détails et métadonnées."""
        data = self._sensor_data
        maintenance = self.coordinator.maintenance_mode

        items, list_truncated = _get_list_attributes(
            data["items"],
            data["total"],
            maintenance=maintenance,
        )
        attributes: dict[str, object] = {
            ATTR_LIST: items,
            ATTR_LIST_TRUNCATED: list_truncated,
            ATTR_TOTAL: (0 if maintenance else data["total"]),
            ATTR_STARTUP_DELAY: (self.coordinator.data["startup_delay"]),
            ATTR_MAINTENANCE: maintenance,
        }

        if self._extra_attributes_getter is not None:
            attributes.update(self._extra_attributes_getter(data))

        return attributes
