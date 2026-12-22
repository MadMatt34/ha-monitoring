"""Support pour la plateforme button de HA Monitoring."""

from collections.abc import Mapping
import logging
from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from propcache.api import cached_property

from .const import (
    ICON_REFRESH,
    TRANSLATION_KEY_REFRESH,
    UNIQUE_ID_REFRESH,
)
from .coordinator import (
    HAMonitoringConfigEntry,
    HAMonitoringCoordinator,
)
from .entity import HAMonitoringBaseEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HAMonitoringConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configure la plateforme button à partir d'une ConfigEntry."""
    coordinator = entry.runtime_data

    async_add_entities([HAMonitoringForceScanButton(coordinator, entry)])


class HAMonitoringForceScanButton(
    HAMonitoringBaseEntity,
    ButtonEntity,
):
    """Bouton permettant de forcer le rafraîchissement."""

    _coordinator_cached_properties = ("extra_state_attributes",)

    _attr_translation_key = TRANSLATION_KEY_REFRESH
    _attr_icon = ICON_REFRESH

    def __init__(
        self,
        coordinator: HAMonitoringCoordinator,
        entry: HAMonitoringConfigEntry,
    ) -> None:
        """Initialise le bouton."""
        super().__init__(coordinator)

        self._attr_unique_id = f"{entry.entry_id}_{UNIQUE_ID_REFRESH}"

        # Entity ID volontairement statique.
        self.entity_id = f"button.{UNIQUE_ID_REFRESH}"

    @cached_property
    @override
    def extra_state_attributes(self) -> Mapping[str, str | float | None]:
        """Retourne les informations des derniers scans."""
        return {
            "last_scan_timestamp": (
                self.coordinator.last_scan_timestamp.isoformat()
                if self.coordinator.last_scan_timestamp is not None
                else None
            ),
            "last_scan_duration": self.coordinator.last_scan_duration,
            "last_traces_scan_timestamp": (
                self.coordinator.last_traces_scan_timestamp.isoformat()
                if self.coordinator.last_traces_scan_timestamp is not None
                else None
            ),
            "last_traces_scan_duration": (self.coordinator.last_traces_scan_duration),
            "last_system_info_scan_timestamp": (
                self.coordinator.last_system_info_scan_timestamp.isoformat()
                if self.coordinator.last_system_info_scan_timestamp is not None
                else None
            ),
            "last_system_info_scan_duration": (self.coordinator.last_system_info_scan_duration),
            "last_backup_scan_timestamp": (
                self.coordinator.last_backup_scan_timestamp.isoformat()
                if self.coordinator.last_backup_scan_timestamp is not None
                else None
            ),
            "last_backup_scan_duration": (self.coordinator.last_backup_scan_duration),
        }

    @override
    async def async_press(self) -> None:
        """Force un rafraîchissement complet du Coordinator."""
        _LOGGER.info("[HA Monitoring] Bouton appuyé : rafraîchissement forcé en cours.")

        await self.coordinator.async_force_refresh()

    @override
    async def async_added_to_hass(self) -> None:
        """Enregistre le listener dédié aux métriques de scan."""
        await super().async_added_to_hass()

        self.async_on_remove(
            self.coordinator.async_add_scan_timestamp_listener(self._handle_scan_timestamp_update)
        )

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Gère le changement d'identifiant d'entité sans perdre le cycle de vie."""
        super().async_entity_id_changed(old_entity_id)

    @callback
    def _handle_scan_timestamp_update(self) -> None:
        """Actualise les attributs liés aux scans."""
        if "extra_state_attributes" in self.__dict__:
            del self.extra_state_attributes
        self.async_write_ha_state()
