"""Classe de base pour toutes les entités de HA Monitoring."""

from contextlib import suppress
from typing import override

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.update_coordinator import BaseCoordinatorEntity

from .const import DEVICE_MANUFACTURER, DEVICE_NAME, DOMAIN
from .coordinator import HAMonitoringCoordinator


class HAMonitoringBaseEntity(BaseCoordinatorEntity[HAMonitoringCoordinator]):
    """Classe de base pour toutes les entités de HA Monitoring."""

    _attr_has_entity_name = True
    _coordinator_cached_properties: tuple[str, ...] = ()

    def __init__(self, coordinator: HAMonitoringCoordinator) -> None:
        """Initialise l'entité et son état de disponibilité."""
        super().__init__(coordinator)
        self._attr_available = coordinator.last_update_success

    @override
    async def async_update(self) -> None:
        """Request a coordinator refresh when the entity is manually updated."""
        if not self.enabled:
            return

        await self.coordinator.async_request_refresh()

    @override
    async def async_prepare_to_add_to_hass(self) -> None:
        """Configure les informations de l'appareil avant son enregistrement."""
        await super().async_prepare_to_add_to_hass()

        config_url: str | None = None
        with suppress(NoURLAvailableError):
            config_url = get_url(
                self.hass,
                prefer_external=True,
            )

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name=DEVICE_NAME,
            manufacturer=DEVICE_MANUFACTURER,
            model=f"Core {HA_VERSION}",
            configuration_url=config_url,
        )

    @override
    async def async_added_to_hass(self) -> None:
        """Finalise l'ajout de l'entité."""
        await super().async_added_to_hass()

    @callback
    @override
    def _handle_coordinator_update(self) -> None:
        """Synchronise la disponibilité avant de publier les nouvelles données."""
        self._attr_available = self.coordinator.last_update_success
        for property_name in self._coordinator_cached_properties:
            if property_name in self.__dict__:
                delattr(self, property_name)
        super()._handle_coordinator_update()
