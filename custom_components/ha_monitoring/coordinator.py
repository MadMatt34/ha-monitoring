"""DataUpdateCoordinator centralisé pour HA Monitoring."""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from functools import partial
import logging
import time
from typing import Protocol, cast, override

from homeassistant.components.backup import (
    CreateBackupEvent,
    CreateBackupState,
    async_get_manager,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import (
    CoreState,
    Event,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import (
    async_get_translations,
)
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
)
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_STARTUP_DELAY,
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
    DEFAULT_LAST_SEEN_SUFFIX,
    DEFAULT_OFFLINE_TIMEOUT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STARTUP_DELAY,
    DEFAULT_SYSTEM_INFO_SCAN_INTERVAL,
    DEFAULT_TRACES_SCAN_INTERVAL,
    DOMAIN,
    LOCALIZED_LAST_SEEN_SUFFIX,
    MAX_SENSOR_LIST_ITEMS,
    STORAGE_KEY_MAINTENANCE,
    STORAGE_VERSION_MAINTENANCE,
    is_monitoring_enabled,
)
from .helpers.backup import async_get_backup_info
from .helpers.id_naming import get_entity_id_format, get_id_naming_issues
from .helpers.system import (
    async_get_addons,
    async_get_failed_integrations,
    async_get_pending_repairs,
    scan_all_states,
    snapshot_states,
)
from .helpers.system_info import async_get_system_stats
from .helpers.trace import get_trace_errors
from .types import (
    HAMonitoringData,
    IdNamingData,
    MonitoringBackupData,
    SystemStatsData,
    TraceErrorData,
)

_LOGGER = logging.getLogger(__name__)

_HA_START_TIME_KEY = "ha_start_time"
_BACKUP_CACHE_KEY = "backup_cache"
_BACKUP_SCAN_TIMESTAMP_CACHE_KEY = "backup_scan_timestamp_cache"
_BACKUP_SCAN_DURATION_CACHE_KEY = "backup_scan_duration_cache"


def _limit_trace_error_cache(
    errors: list[TraceErrorData],
) -> tuple[list[TraceErrorData], int]:
    """Keep bounded trace details while preserving the exact error count."""
    return errors[:MAX_SENSOR_LIST_ITEMS], len(errors)


class _DataUpdateCoordinatorSuper(Protocol):
    """Typed view of the generic coordinator base initializer."""

    def __init__(
        self,
        hass: HomeAssistant,
        logger: logging.Logger,
        *,
        name: str,
        config_entry: ConfigEntry,
        update_interval: timedelta,
        always_update: bool,
    ) -> None: ...


def _get_string_list_option(
    options: Mapping[str, object],
    key: str,
    default: Sequence[str] = (),
) -> list[str]:
    """Read and validate a string-list config option."""
    value = options.get(key)
    if not isinstance(value, list):
        return list(default)
    values: list[object] = cast(list[object], value)
    if not all(isinstance(item, str) for item in values):
        return list(default)
    return cast(list[str], values)


class HAMonitoringCoordinator(DataUpdateCoordinator[HAMonitoringData]):
    """Coordinator principal de HA Monitoring."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
    ) -> None:
        """Initialise le coordinator."""
        self.entry = entry

        self._domain_data: dict[str, object] = cast(
            dict[str, object],
            hass.data.setdefault(DOMAIN, {}),
        )

        stored_start_time = self._domain_data.get(_HA_START_TIME_KEY)
        self._ha_start_time: datetime | None = (
            stored_start_time if isinstance(stored_start_time, datetime) else None
        )

        self._is_ready = False
        self._maintenance_mode = False

        self._maintenance_store: Store[dict[str, bool]] = Store(
            hass,
            STORAGE_VERSION_MAINTENANCE,
            STORAGE_KEY_MAINTENANCE,
        )

        # ------------------------------------------------------------------
        # Backup
        # ------------------------------------------------------------------
        self._backup_cache = cast(
            dict[str, MonitoringBackupData],
            self._domain_data.setdefault(_BACKUP_CACHE_KEY, {}),
        )

        backup_enabled = is_monitoring_enabled(entry.options, CONF_ENABLE_BACKUP)
        self._cached_backup_info: MonitoringBackupData | None = (
            self._backup_cache.get(entry.entry_id) if backup_enabled else None
        )
        if not backup_enabled:
            self._backup_cache.pop(entry.entry_id, None)

        self._backup_scan_timestamp_cache = cast(
            dict[str, datetime],
            self._domain_data.setdefault(_BACKUP_SCAN_TIMESTAMP_CACHE_KEY, {}),
        )

        self._last_backup_scan_timestamp: datetime | None = (
            self._backup_scan_timestamp_cache.get(entry.entry_id) if backup_enabled else None
        )
        if not backup_enabled:
            self._backup_scan_timestamp_cache.pop(entry.entry_id, None)

        self._backup_scan_duration_cache = cast(
            dict[str, float],
            self._domain_data.setdefault(_BACKUP_SCAN_DURATION_CACHE_KEY, {}),
        )

        self._last_backup_scan_duration: float | None = (
            self._backup_scan_duration_cache.get(entry.entry_id) if backup_enabled else None
        )
        if not backup_enabled:
            self._backup_scan_duration_cache.pop(entry.entry_id, None)

        self._previous_backup_info: MonitoringBackupData | None = None
        self._last_backup_event: CreateBackupEvent | None = None
        self._last_backup_event_time: datetime | None = None
        self._backup_event_unsub: Callable[[], None] | None = None

        # ------------------------------------------------------------------
        # Démarrage HA
        # ------------------------------------------------------------------
        self._unsub_ha_started: Callable[[], None] | None = None
        self._startup_timer_unsub: Callable[[], None] | None = None

        # ------------------------------------------------------------------
        # Timestamps des derniers scans
        # ------------------------------------------------------------------
        self._last_scan_timestamp: datetime | None = None
        self._last_scan_duration: float | None = None
        self._last_trace_scan_duration: float | None = None
        self._last_system_info_scan_duration: float | None = None
        self._scan_timestamp_listeners: list[Callable[[], None]] = []
        self._scan_timestamps_changed = False

        # ------------------------------------------------------------------
        # Cache traces
        # ------------------------------------------------------------------
        self._last_trace_check_time: datetime | None = None
        self._cached_automations: list[TraceErrorData] = []
        self._cached_automation_total = 0
        self._cached_scripts: list[TraceErrorData] = []
        self._cached_script_total = 0

        # ------------------------------------------------------------------
        # Cache System Info
        # ------------------------------------------------------------------
        self._last_system_stats_check_time: datetime | None = None
        self._cached_system_stats: SystemStatsData | None = None
        self._cached_id_naming_issues: list[IdNamingData] = []
        self._cached_id_naming_checked = 0
        self._cached_id_naming_total = 0
        self._last_scanned_entity_id_format: str | None = None
        self._cached_no_area_translation: str | None = None
        self._cached_no_area_translation_language: str | None = None

        # ------------------------------------------------------------------
        # Cache traductions utilisées par le scan principal
        # ------------------------------------------------------------------
        self._cached_unknown_platform: str | None = None
        self._cached_unknown_version: str | None = None
        self._cached_translation_language: str | None = None

        scan_interval = int(
            entry.options.get(
                CONF_SCAN_INTERVAL,
                DEFAULT_SCAN_INTERVAL,
            )
        )

        coordinator_base = cast(_DataUpdateCoordinatorSuper, super())
        coordinator_base.__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=scan_interval),
            always_update=False,
        )

        self._setup_startup_delay()

        if is_monitoring_enabled(entry.options, CONF_ENABLE_BACKUP):
            try:
                backup_manager = async_get_manager(hass)
            except HomeAssistantError:
                _LOGGER.debug("[HA Monitoring] Le composant Backup n'est pas disponible.")
            else:
                self._backup_event_unsub = backup_manager.async_subscribe_events(
                    self._async_backup_event
                )

    @property
    def is_ready(self) -> bool:
        """Return whether the first coordinator refresh completed."""
        return self._is_ready

    async def async_initialize(self) -> None:
        """Initialise les données persistantes du coordinator."""
        stored_data = await self._maintenance_store.async_load()

        if stored_data is None:
            return

        self._maintenance_mode = stored_data.get(
            self.entry.entry_id,
            False,
        )

    @property
    def maintenance_mode(self) -> bool:
        """Retourne l'état du mode maintenance."""
        return self._maintenance_mode

    async def async_set_maintenance_mode(
        self,
        enabled: bool,
    ) -> None:
        """Active ou désactive le mode maintenance."""
        if self._maintenance_mode == enabled:
            return

        self._maintenance_mode = enabled

        stored_data = (await self._maintenance_store.async_load()) or {}

        stored_data[self.entry.entry_id] = enabled

        await self._maintenance_store.async_save(stored_data)

        if enabled:
            await self.async_refresh()
            return

        await self.async_force_refresh()

    async def async_remove_persistent_data(self) -> None:
        """Supprime les données persistantes du mode maintenance."""
        stored_data = (await self._maintenance_store.async_load()) or {}

        if self.entry.entry_id not in stored_data:
            return

        stored_data.pop(self.entry.entry_id)

        await self._maintenance_store.async_save(stored_data)

    def _setup_startup_delay(self) -> None:
        """Configure le délai post-démarrage de Home Assistant."""
        startup_delay = float(
            self.entry.options.get(
                CONF_STARTUP_DELAY,
                DEFAULT_STARTUP_DELAY,
            )
        )

        if self.hass.state == CoreState.running:
            if self._ha_start_time is None:
                self._ha_start_time = dt_util.utcnow()
                self._domain_data[_HA_START_TIME_KEY] = self._ha_start_time

            elapsed = (dt_util.utcnow() - self._ha_start_time).total_seconds()

            if elapsed >= startup_delay:
                self._is_ready = True
                return

            self._schedule_startup_timer(startup_delay - elapsed)
            return

        self._is_ready = False

        self._unsub_ha_started = self.hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STARTED,
            self._async_home_assistant_started,
        )

    @callback
    def async_add_scan_timestamp_listener(
        self,
        listener: Callable[[], None],
    ) -> Callable[[], None]:
        """Ajoute un listener pour les changements de timestamps."""
        self._scan_timestamp_listeners.append(listener)

        def _remove_listener() -> None:
            if listener in self._scan_timestamp_listeners:
                self._scan_timestamp_listeners.remove(listener)

        return _remove_listener

    @callback
    def _async_update_scan_timestamp_listeners(
        self,
    ) -> None:
        """Notifie les listeners des timestamps."""
        for listener in tuple(self._scan_timestamp_listeners):
            listener()

    @callback
    def _async_home_assistant_started(
        self,
        event: Event,
    ) -> None:
        """Réagit au démarrage officiel de Home Assistant."""
        self._unsub_ha_started = None
        self._ha_start_time = event.time_fired

        self.hass.data[DOMAIN][_HA_START_TIME_KEY] = self._ha_start_time

        startup_delay = float(
            self.entry.options.get(
                CONF_STARTUP_DELAY,
                DEFAULT_STARTUP_DELAY,
            )
        )

        self._schedule_startup_timer(startup_delay)

    @callback
    def _schedule_startup_timer(
        self,
        delay: float,
    ) -> None:
        """Programme la fin du délai de démarrage."""
        if self._startup_timer_unsub is not None:
            self._startup_timer_unsub()
            self._startup_timer_unsub = None

        if delay <= 0:
            self._finish_startup_delay()
            return

        _LOGGER.info(
            "[HA Monitoring] Home Assistant est démarré. Attente de %.1f s avant le premier scan.",
            delay,
        )

        self._startup_timer_unsub = async_call_later(
            self.hass,
            delay,
            self._async_startup_timer_complete,
        )

    @callback
    def _async_startup_timer_complete(
        self,
        _: datetime,
    ) -> None:
        """Termine le délai de démarrage."""
        self._startup_timer_unsub = None
        self._finish_startup_delay()

    @callback
    def _finish_startup_delay(self) -> None:
        """Marque le coordinator comme prêt."""
        if self._is_ready:
            return

        self._is_ready = True

        _LOGGER.info("[HA Monitoring] Fin du délai de démarrage. Lancement du premier scan.")

        self.entry.async_create_background_task(
            self.hass,
            self.async_refresh(),
            "ha_monitoring_startup_refresh",
        )

    @callback
    def _async_backup_event(
        self,
        event: object,
    ) -> None:
        """Réagit aux événements natifs du Backup Manager."""
        if not isinstance(event, CreateBackupEvent):
            return

        if event.state not in (
            CreateBackupState.COMPLETED,
            CreateBackupState.FAILED,
        ):
            return

        self._previous_backup_info = self._cached_backup_info
        self._last_backup_event = event
        self._last_backup_event_time = dt_util.utcnow()
        self._cached_backup_info = None

        _LOGGER.debug(
            "[HA Monitoring] Événement Backup %s reçu. Actualisation de l'état Backup.",
            event.state.value,
        )

        self.entry.async_create_background_task(
            self.hass,
            self.async_refresh(),
            "ha_monitoring_backup_refresh",
        )

    def _get_last_seen_suffixes(
        self,
    ) -> tuple[str, ...]:
        """Retourne les suffixes last_seen applicables."""
        suffixes: set[str] = set(DEFAULT_LAST_SEEN_SUFFIX)

        localized_suffix = LOCALIZED_LAST_SEEN_SUFFIX.get(self.hass.config.language)

        if localized_suffix:
            suffixes.add(localized_suffix.lower())

        return tuple(suffixes)

    async def _async_get_no_area_translation(self) -> str:
        """Return the translated label used when an entity has no area."""
        language = self.hass.config.language

        if (
            self._cached_no_area_translation is None
            or self._cached_no_area_translation_language != language
        ):
            translations = await async_get_translations(
                self.hass,
                language,
                "common",
                integrations={DOMAIN},
            )
            self._cached_no_area_translation = translations[f"component.{DOMAIN}.common.no_area"]
            self._cached_no_area_translation_language = language

        return self._cached_no_area_translation

    async def _async_get_common_translations(
        self,
    ) -> tuple[str, str]:
        """Retourne les textes common traduits utilisés par le scan."""
        language = self.hass.config.language

        if (
            self._cached_unknown_platform is not None
            and self._cached_unknown_version is not None
            and self._cached_translation_language == language
        ):
            return (
                self._cached_unknown_platform,
                self._cached_unknown_version,
            )

        translations = await async_get_translations(
            self.hass,
            language,
            "common",
            integrations={DOMAIN},
        )

        self._cached_unknown_platform = translations[f"component.{DOMAIN}.common.unknown"]

        self._cached_unknown_version = translations[f"component.{DOMAIN}.common.unknown_version"]

        self._cached_translation_language = language

        return (
            self._cached_unknown_platform,
            self._cached_unknown_version,
        )

    @property
    def last_scan_timestamp(self) -> datetime | None:
        """Retourne la date du dernier scan principal."""
        return self._last_scan_timestamp

    @property
    def last_scan_duration(self) -> float | None:
        """Retourne la durée du dernier scan principal."""
        return self._last_scan_duration

    @property
    def last_traces_scan_timestamp(
        self,
    ) -> datetime | None:
        """Retourne la date du dernier scan des traces."""
        return self._last_trace_check_time

    @property
    def last_traces_scan_duration(self) -> float | None:
        """Retourne la durée du dernier scan des traces."""
        return self._last_trace_scan_duration

    @property
    def last_system_info_scan_timestamp(
        self,
    ) -> datetime | None:
        """Retourne la date du dernier scan System Info."""
        return self._last_system_stats_check_time

    @property
    def last_system_info_scan_duration(self) -> float | None:
        """Retourne la durée du dernier scan System Info."""
        return self._last_system_info_scan_duration

    @property
    def last_backup_scan_timestamp(
        self,
    ) -> datetime | None:
        """Retourne la date du dernier scan Backup."""
        return self._last_backup_scan_timestamp

    @property
    def last_backup_scan_duration(self) -> float | None:
        """Retourne la durée du dernier scan Backup."""
        return self._last_backup_scan_duration

    async def async_shutdown(self) -> None:
        """Nettoie les listeners et temporisateurs."""
        if self._unsub_ha_started is not None:
            self._unsub_ha_started()
            self._unsub_ha_started = None

        if self._startup_timer_unsub is not None:
            self._startup_timer_unsub()
            self._startup_timer_unsub = None

        if self._backup_event_unsub is not None:
            self._backup_event_unsub()
            self._backup_event_unsub = None

        self._scan_timestamp_listeners.clear()

        await super().async_shutdown()

    async def async_force_refresh(self) -> None:
        """Force un rafraîchissement immédiat."""
        if self._unsub_ha_started is not None:
            self._unsub_ha_started()
            self._unsub_ha_started = None

        if self._startup_timer_unsub is not None:
            self._startup_timer_unsub()
            self._startup_timer_unsub = None

        self._is_ready = True

        self._last_trace_check_time = None
        self._last_system_stats_check_time = None
        self._cached_system_stats = None

        await self.async_refresh()

    async def _async_refresh_system_info_and_naming(
        self,
        entity_registry: er.EntityRegistry,
        *,
        scan_interval_sec: float,
        excluded_entities: list[str],
        excluded_domains: list[str],
        excluded_globs: list[str],
        entity_id_format: str,
        now: datetime,
        naming_enabled: bool = True,
    ) -> None:
        """Refresh System Info and naming when due or when HA's format changes."""
        if not naming_enabled:
            self._cached_id_naming_issues = []
            self._cached_id_naming_checked = 0
            self._cached_id_naming_total = 0
        naming_format_changed = (
            naming_enabled and self._last_scanned_entity_id_format != entity_id_format
        )
        if (
            not naming_format_changed
            and self._last_system_stats_check_time is not None
            and self._cached_system_stats is not None
            and (now - self._last_system_stats_check_time).total_seconds() < scan_interval_sec
        ):
            return

        assert self._ha_start_time is not None

        scan_system_start = time.monotonic()

        self._cached_system_stats = await async_get_system_stats(
            self.hass,
            self._ha_start_time,
        )

        # Registry APIs must remain on the event loop. Naming shares the
        # System Info cadence and is refreshed by forced scans.
        if naming_enabled:
            (
                self._cached_id_naming_issues,
                self._cached_id_naming_checked,
                self._cached_id_naming_total,
            ) = get_id_naming_issues(
                self.hass,
                entity_registry,
                excluded_entities=excluded_entities,
                excluded_domains=excluded_domains,
                excluded_globs=excluded_globs,
            )
            self._last_scanned_entity_id_format = entity_id_format
        else:
            self._cached_id_naming_issues = []
            self._cached_id_naming_checked = 0
            self._cached_id_naming_total = 0

        # The duration covers the enabled System Info and naming operations.
        self._last_system_info_scan_duration = time.monotonic() - scan_system_start
        self._last_system_stats_check_time = dt_util.utcnow()
        self._scan_timestamps_changed = True

    async def _async_update_data(
        self,
    ) -> HAMonitoringData:
        """Récupère les métriques de HA Monitoring."""
        now = dt_util.utcnow()
        options = self.entry.options
        entity_registry = er.async_get(self.hass)
        entity_id_format = (
            get_entity_id_format(entity_registry)
            if is_monitoring_enabled(options, CONF_ENABLE_ID_NAMING)
            else ""
        )

        self._scan_timestamps_changed = False

        # ------------------------------------------------------------------
        # BACKUP
        # ------------------------------------------------------------------
        if is_monitoring_enabled(options, CONF_ENABLE_BACKUP) and self._cached_backup_info is None:
            _LOGGER.debug("[HA Monitoring] Interrogation des informations Backup.")

            scan_backup_start = time.monotonic()

            self._cached_backup_info = await async_get_backup_info(
                self.hass,
                backup_event=self._last_backup_event,
                backup_event_time=self._last_backup_event_time,
                previous_info=self._previous_backup_info,
            )

            self._last_backup_scan_duration = time.monotonic() - scan_backup_start
            self._backup_scan_duration_cache[self.entry.entry_id] = self._last_backup_scan_duration

            self._last_backup_scan_timestamp = dt_util.utcnow()
            self._backup_scan_timestamp_cache[self.entry.entry_id] = (
                self._last_backup_scan_timestamp
            )

            self._scan_timestamps_changed = True

            self._backup_cache[self.entry.entry_id] = self._cached_backup_info

            self._previous_backup_info = None
            self._last_backup_event = None
            self._last_backup_event_time = None

        current_backup_info = self._cached_backup_info
        if current_backup_info is None:
            current_backup_info = self._empty_results(in_startup_delay=True)["monitoring_backup"]

        # ------------------------------------------------------------------
        # STARTUP DELAY
        # ------------------------------------------------------------------
        if not self._is_ready:
            results = self._empty_results(in_startup_delay=True)

            results["monitoring_backup"] = current_backup_info
            results["monitoring_id_naming"]["entity_id_format"] = entity_id_format

            results["maintenance_mode"] = self._maintenance_mode

            return results

        offline_enabled = is_monitoring_enabled(options, CONF_ENABLE_OFFLINE)
        battery_enabled = is_monitoring_enabled(options, CONF_ENABLE_BATTERY)
        updates_enabled = is_monitoring_enabled(options, CONF_ENABLE_UPDATES)
        unavailable_enabled = is_monitoring_enabled(options, CONF_ENABLE_UNAVAILABLE)
        offline_timeout = (
            float(options.get(CONF_OFFLINE_TIMEOUT, DEFAULT_OFFLINE_TIMEOUT))
            if offline_enabled
            else float(DEFAULT_OFFLINE_TIMEOUT)
        )
        battery_threshold = (
            float(options.get(CONF_BATTERY_LOW_THRESHOLD, DEFAULT_BATTERY_LOW_THRESHOLD))
            if battery_enabled
            else float(DEFAULT_BATTERY_LOW_THRESHOLD)
        )

        # ------------------------------------------------------------------
        # SYSTEM INFO
        # ------------------------------------------------------------------
        # System Info continue à fonctionner en mode maintenance.
        system_info_scan_interval_hours = float(
            options.get(
                CONF_SYSTEM_INFO_SCAN_INTERVAL,
                DEFAULT_SYSTEM_INFO_SCAN_INTERVAL,
            )
        )

        system_info_scan_interval_sec = system_info_scan_interval_hours * 3600

        naming_enabled = is_monitoring_enabled(options, CONF_ENABLE_ID_NAMING)
        typed_options: Mapping[str, object] = options
        excluded_id_entities = (
            _get_string_list_option(typed_options, CONF_EXCLUDED_NAMING_ENTITIES)
            if naming_enabled
            else []
        )
        excluded_id_domains = (
            _get_string_list_option(
                typed_options,
                CONF_EXCLUDED_NAMING_DOMAINS,
                DEFAULT_EXCLUDED_ID_DOMAINS,
            )
            if naming_enabled
            else []
        )
        excluded_id_globs = (
            _get_string_list_option(typed_options, CONF_EXCLUDED_NAMING_GLOBS)
            if naming_enabled
            else []
        )

        await self._async_refresh_system_info_and_naming(
            entity_registry,
            scan_interval_sec=system_info_scan_interval_sec,
            excluded_entities=excluded_id_entities,
            excluded_domains=excluded_id_domains,
            excluded_globs=excluded_id_globs,
            entity_id_format=entity_id_format,
            now=now,
            naming_enabled=naming_enabled,
        )

        no_area_translation = (
            await self._async_get_no_area_translation()
            if (
                naming_enabled
                and not self._maintenance_mode
                and any(issue["area"] is None for issue in self._cached_id_naming_issues)
            )
            else None
        )

        assert self._cached_system_stats is not None

        # ------------------------------------------------------------------
        # MODE MAINTENANCE
        # ------------------------------------------------------------------
        # A maintenance refresh skips trace collection. Do not retain details
        # for categories that have since been disabled.
        if not is_monitoring_enabled(options, CONF_ENABLE_AUTOMATIONS):
            self._cached_automations = []
            self._cached_automation_total = 0
        if not is_monitoring_enabled(options, CONF_ENABLE_SCRIPTS):
            self._cached_scripts = []
            self._cached_script_total = 0

        if self._maintenance_mode:
            return {
                ATTR_STARTUP_DELAY: False,
                "maintenance_mode": True,
                "system_stats": self._cached_system_stats,
                "monitoring_addons": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_integrations": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_automations": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_scripts": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_updates": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_repairs": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_unavailable": {
                    "items": [],
                    "total": 0,
                },
                "monitoring_id_naming": {
                    "items": [],
                    "total": 0,
                    "checked": 0,
                    "entity_id_format": entity_id_format,
                },
                "monitoring_offline": {
                    "items": [],
                    "total": 0,
                    "timeout": offline_timeout,
                },
                "monitoring_battery": {
                    "items": [],
                    "total": 0,
                    "threshold": battery_threshold,
                },
                "monitoring_backup": current_backup_info,
            }

        offline_enabled = is_monitoring_enabled(options, CONF_ENABLE_OFFLINE)
        battery_enabled = is_monitoring_enabled(options, CONF_ENABLE_BATTERY)
        updates_enabled = is_monitoring_enabled(options, CONF_ENABLE_UPDATES)
        unavailable_enabled = is_monitoring_enabled(options, CONF_ENABLE_UNAVAILABLE)
        typed_options: Mapping[str, object] = options
        excluded_unavailable_entities = (
            _get_string_list_option(typed_options, CONF_EXCLUDED_UNAVAILABLE_ENTITIES)
            if unavailable_enabled
            else []
        )
        excluded_unavailable_domains = (
            _get_string_list_option(
                typed_options,
                CONF_EXCLUDED_UNAVAILABLE_DOMAINS,
                DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS,
            )
            if unavailable_enabled
            else []
        )
        excluded_unavailable_globs = (
            _get_string_list_option(typed_options, CONF_EXCLUDED_UNAVAILABLE_GLOBS)
            if unavailable_enabled
            else []
        )
        excluded_batteries = (
            _get_string_list_option(typed_options, CONF_EXCLUDED_BATTERIES)
            if battery_enabled
            else []
        )
        state_scan_enabled = any(
            (updates_enabled, unavailable_enabled, offline_enabled, battery_enabled)
        )
        last_seen_suffixes = self._get_last_seen_suffixes() if offline_enabled else ()
        if updates_enabled or offline_enabled:
            unknown_platform, unknown_version = await self._async_get_common_translations()
        else:
            unknown_platform, unknown_version = "", ""

        # ------------------------------------------------------------------
        # SCAN PRINCIPAL : une capture partagée, analyses strictement indépendantes.
        # ------------------------------------------------------------------
        scan_main_start = time.monotonic()
        if state_scan_enabled:
            state_snapshot = snapshot_states(
                self.hass,
                last_seen_suffixes,
                unknown_platform,
                monitor_offline=offline_enabled,
                monitor_battery=battery_enabled,
            )
            updates, unavailable, offline, low_batteries = await self.hass.async_add_executor_job(
                partial(
                    scan_all_states,
                    state_snapshot,
                    excluded_updates=(
                        options.get(CONF_EXCLUDED_UPDATES, []) if updates_enabled else []
                    ),
                    excluded_unavailable_entities=excluded_unavailable_entities,
                    excluded_unavailable_domains=excluded_unavailable_domains,
                    excluded_offline=(
                        options.get(CONF_EXCLUDED_OFFLINE, []) if offline_enabled else []
                    ),
                    excluded_batteries=excluded_batteries,
                    timeout_hours=offline_timeout,
                    unknown_version=unknown_version,
                    battery_threshold=battery_threshold,
                    last_seen_suffixes=last_seen_suffixes,
                    excluded_unavailable_globs=excluded_unavailable_globs,
                    monitor_updates=updates_enabled,
                    monitor_unavailable=unavailable_enabled,
                    monitor_offline=offline_enabled,
                    monitor_battery=battery_enabled,
                )
            )
        else:
            updates, unavailable, offline, low_batteries = [], [], [], []

        # ------------------------------------------------------------------
        # TRACES : les deux domaines partagent la cadence, pas leur activation.
        # ------------------------------------------------------------------
        automations_enabled = is_monitoring_enabled(options, CONF_ENABLE_AUTOMATIONS)
        scripts_enabled = is_monitoring_enabled(options, CONF_ENABLE_SCRIPTS)
        if automations_enabled or scripts_enabled:
            traces_scan_interval_min = float(
                options.get(CONF_TRACES_SCAN_INTERVAL, DEFAULT_TRACES_SCAN_INTERVAL)
            )
            traces_scan_interval_sec = traces_scan_interval_min * 60
            if (
                self._last_trace_check_time is None
                or (now - self._last_trace_check_time).total_seconds() >= traces_scan_interval_sec
            ):
                scan_traces_start = time.monotonic()
                if automations_enabled:
                    automation_errors = await get_trace_errors(
                        self.hass, "automation", options.get(CONF_EXCLUDED_AUTOMATIONS, [])
                    )
                    self._cached_automations, self._cached_automation_total = (
                        _limit_trace_error_cache(automation_errors)
                    )
                else:
                    self._cached_automations, self._cached_automation_total = [], 0
                if scripts_enabled:
                    script_errors = await get_trace_errors(
                        self.hass, "script", options.get(CONF_EXCLUDED_SCRIPTS, [])
                    )
                    self._cached_scripts, self._cached_script_total = _limit_trace_error_cache(
                        script_errors
                    )
                else:
                    self._cached_scripts, self._cached_script_total = [], 0
                self._last_trace_scan_duration = time.monotonic() - scan_traces_start
                self._last_trace_check_time = dt_util.utcnow()
                self._scan_timestamps_changed = True
        else:
            self._cached_automations, self._cached_automation_total = [], 0
            self._cached_scripts, self._cached_script_total = [], 0

        # ------------------------------------------------------------------
        # COLLECTES COURANTES
        # ------------------------------------------------------------------
        addons = (
            await async_get_addons(self.hass, options.get(CONF_EXCLUDED_ADDONS, []))
            if is_monitoring_enabled(options, CONF_ENABLE_ADDONS)
            else []
        )
        integrations = (
            await async_get_failed_integrations(
                self.hass, options.get(CONF_EXCLUDED_INTEGRATIONS, [])
            )
            if is_monitoring_enabled(options, CONF_ENABLE_INTEGRATIONS)
            else []
        )
        repairs = (
            await async_get_pending_repairs(self.hass, options.get(CONF_EXCLUDED_REPAIRS, []))
            if is_monitoring_enabled(options, CONF_ENABLE_REPAIRS)
            else []
        )

        self._last_scan_duration = time.monotonic() - scan_main_start
        self._last_scan_timestamp = dt_util.utcnow()
        self._scan_timestamps_changed = True

        return {
            ATTR_STARTUP_DELAY: False,
            "maintenance_mode": False,
            "system_stats": self._cached_system_stats,
            "monitoring_addons": {
                "items": addons,
                "total": len(addons),
            },
            "monitoring_integrations": {
                "items": integrations,
                "total": len(integrations),
            },
            "monitoring_automations": {
                "items": self._cached_automations,
                "total": self._cached_automation_total,
            },
            "monitoring_scripts": {
                "items": self._cached_scripts,
                "total": self._cached_script_total,
            },
            "monitoring_updates": {
                "items": updates,
                "total": len(updates),
            },
            "monitoring_repairs": {
                "items": repairs,
                "total": len(repairs),
            },
            "monitoring_unavailable": {
                "items": unavailable,
                "total": len(unavailable),
            },
            "monitoring_id_naming": {
                "items": [
                    {
                        **issue,
                        "area": (no_area_translation if issue["area"] is None else issue["area"]),
                    }
                    for issue in self._cached_id_naming_issues
                ],
                "total": self._cached_id_naming_total,
                "checked": self._cached_id_naming_checked,
                "entity_id_format": entity_id_format,
            },
            "monitoring_offline": {
                "items": offline,
                "total": len(offline),
                "timeout": offline_timeout,
            },
            "monitoring_battery": {
                "items": low_batteries,
                "total": len(low_batteries),
                "threshold": battery_threshold,
            },
            "monitoring_backup": current_backup_info,
        }

    def _empty_results(
        self,
        *,
        in_startup_delay: bool,
    ) -> HAMonitoringData:
        """Génère une structure de données vide cohérente."""
        options = self.entry.options
        timeout = (
            float(options[CONF_OFFLINE_TIMEOUT])
            if is_monitoring_enabled(options, CONF_ENABLE_OFFLINE)
            and CONF_OFFLINE_TIMEOUT in options
            else float(DEFAULT_OFFLINE_TIMEOUT)
        )
        battery_threshold = (
            float(options[CONF_BATTERY_LOW_THRESHOLD])
            if is_monitoring_enabled(options, CONF_ENABLE_BATTERY)
            and CONF_BATTERY_LOW_THRESHOLD in options
            else float(DEFAULT_BATTERY_LOW_THRESHOLD)
        )

        return {
            ATTR_STARTUP_DELAY: in_startup_delay,
            "maintenance_mode": self._maintenance_mode,
            "system_stats": {},
            "monitoring_addons": {
                "items": [],
                "total": 0,
            },
            "monitoring_integrations": {
                "items": [],
                "total": 0,
            },
            "monitoring_automations": {
                "items": [],
                "total": 0,
            },
            "monitoring_scripts": {
                "items": [],
                "total": 0,
            },
            "monitoring_updates": {
                "items": [],
                "total": 0,
            },
            "monitoring_repairs": {
                "items": [],
                "total": 0,
            },
            "monitoring_unavailable": {
                "items": [],
                "total": 0,
            },
            "monitoring_id_naming": {
                "items": [],
                "total": 0,
                "checked": 0,
                "entity_id_format": "",
            },
            "monitoring_offline": {
                "items": [],
                "total": 0,
                "timeout": timeout,
            },
            "monitoring_battery": {
                "items": [],
                "total": 0,
                "threshold": battery_threshold,
            },
            "monitoring_backup": {
                "is_ok": True,
                "date_last_run": None,
                "date_last_success": None,
                "date_next_schedule": None,
                "size": None,
                "failure": None,
                "failed_agents": [],
                "failed_addons": [],
                "failed_folders": [],
                "current_agent_errors": {},
            },
        }

    @callback
    @override
    def _async_refresh_finished(self) -> None:
        """Actualise les listeners après un refresh réussi."""
        if self.last_update_success and self._scan_timestamps_changed:
            self._async_update_scan_timestamp_listeners()

        self._scan_timestamps_changed = False


type HAMonitoringConfigEntry = ConfigEntry[HAMonitoringCoordinator]
