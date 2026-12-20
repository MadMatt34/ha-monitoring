"""Constantes pour l'intégration HA Monitoring."""

from collections.abc import Mapping

from homeassistant.config_entries import ConfigEntryState

DOMAIN = "ha_monitoring"
DEVICE_NAME = "Home Assistant"
DEVICE_MANUFACTURER = "Home Assistant Community"

# Paramètres de configuration
CONF_STARTUP_DELAY = "startup_delay"
DEFAULT_STARTUP_DELAY = 120

CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 180

CONF_SYSTEM_INFO_SCAN_INTERVAL = "system_info_scan_interval"
DEFAULT_SYSTEM_INFO_SCAN_INTERVAL = 24

CONF_TRACES_SCAN_INTERVAL = "traces_scan_interval"
DEFAULT_TRACES_SCAN_INTERVAL = 30

CONF_OFFLINE_TIMEOUT = "offline_timeout"
DEFAULT_OFFLINE_TIMEOUT = 24

CONF_BATTERY_LOW_THRESHOLD = "battery_low_threshold"
DEFAULT_BATTERY_LOW_THRESHOLD = 15

# Clés d'exclusions
CONF_EXCLUDED_ADDONS = "excluded_addons"
CONF_EXCLUDED_INTEGRATIONS = "excluded_integrations"
CONF_EXCLUDED_AUTOMATIONS = "excluded_automations"
CONF_EXCLUDED_SCRIPTS = "excluded_scripts"
CONF_EXCLUDED_UPDATES = "excluded_updates"
CONF_EXCLUDED_REPAIRS = "excluded_repairs"
CONF_EXCLUDED_OFFLINE = "excluded_offline"
CONF_EXCLUDED_UNAVAILABLE_ENTITIES = "excluded_unavailable_entities"
CONF_EXCLUDED_UNAVAILABLE_GLOBS = "excluded_unavailable_globs"
CONF_EXCLUDED_UNAVAILABLE_DOMAINS = "excluded_unavailable_domains"
CONF_EXCLUDED_NAMING_ENTITIES = "excluded_naming_entities"
CONF_EXCLUDED_NAMING_GLOBS = "excluded_naming_globs"
CONF_EXCLUDED_NAMING_DOMAINS = "excluded_naming_domains"
CONF_EXCLUDED_BATTERIES = "excluded_batteries"

# Activation indépendante des catégories de surveillance.
# L'absence de clé conserve le comportement des anciennes installations.
CONF_ENABLE_ADDONS = "enable_addons"
CONF_ENABLE_INTEGRATIONS = "enable_integrations"
CONF_ENABLE_AUTOMATIONS = "enable_automations"
CONF_ENABLE_SCRIPTS = "enable_scripts"
CONF_ENABLE_UPDATES = "enable_updates"
CONF_ENABLE_REPAIRS = "enable_repairs"
CONF_ENABLE_UNAVAILABLE = "enable_unavailable"
CONF_ENABLE_OFFLINE = "enable_offline"
CONF_ENABLE_ID_NAMING = "enable_id_naming"
CONF_ENABLE_BATTERY = "enable_battery"
CONF_ENABLE_BACKUP = "enable_backup"

MONITORING_ENABLE_OPTIONS: dict[str, str] = {
    "applications": CONF_ENABLE_ADDONS,
    "integrations": CONF_ENABLE_INTEGRATIONS,
    "automations": CONF_ENABLE_AUTOMATIONS,
    "scripts": CONF_ENABLE_SCRIPTS,
    "updates": CONF_ENABLE_UPDATES,
    "repairs": CONF_ENABLE_REPAIRS,
    "unavailable_entities": CONF_ENABLE_UNAVAILABLE,
    "offline_devices": CONF_ENABLE_OFFLINE,
    "id_naming": CONF_ENABLE_ID_NAMING,
    "low_battery": CONF_ENABLE_BATTERY,
    "backups": CONF_ENABLE_BACKUP,
}


def is_monitoring_enabled(options: Mapping[str, object], option: str) -> bool:
    """Retourne si une catégorie est activée (activée par défaut pour compatibilité)."""
    return options.get(option, True) is True


# Options des événements de surveillance
CONF_EVENT_ADDONS_INCREASE = "event_addons_increase"
CONF_EVENT_INTEGRATIONS_INCREASE = "event_integrations_increase"
CONF_EVENT_AUTOMATIONS_INCREASE = "event_automations_increase"
CONF_EVENT_SCRIPTS_INCREASE = "event_scripts_increase"
CONF_EVENT_UPDATES_INCREASE = "event_updates_increase"
CONF_EVENT_REPAIRS_INCREASE = "event_repairs_increase"
CONF_EVENT_UNAVAILABLE_INCREASE = "event_unavailable_increase"
CONF_EVENT_OFFLINE_INCREASE = "event_offline_increase"
CONF_EVENT_BATTERY_INCREASE = "event_battery_increase"

CONF_EVENT_ADDONS_DECREASE = "event_addons_decrease"
CONF_EVENT_INTEGRATIONS_DECREASE = "event_integrations_decrease"
CONF_EVENT_AUTOMATIONS_DECREASE = "event_automations_decrease"
CONF_EVENT_SCRIPTS_DECREASE = "event_scripts_decrease"
CONF_EVENT_UPDATES_DECREASE = "event_updates_decrease"
CONF_EVENT_REPAIRS_DECREASE = "event_repairs_decrease"
CONF_EVENT_UNAVAILABLE_DECREASE = "event_unavailable_decrease"
CONF_EVENT_OFFLINE_DECREASE = "event_offline_decrease"
CONF_EVENT_BATTERY_DECREASE = "event_battery_decrease"

EVENT_NAME = f"{DOMAIN}_event"
EVENT_TYPE_COUNTER_CHANGED = "counter_changed"
EVENT_CHANGE_INCREASED = "increased"
EVENT_CHANGE_DECREASED = "decreased"

# Domaines indésirables masqués par défaut
DEFAULT_EXCLUDED_ID_DOMAINS = [
    "script",
    "automation",
    "scene",
    "conversation",
    "stt",
    "tts",
    "update",
]

DEFAULT_EXCLUDED_UNAVAILABLE_DOMAINS = [
    "assist_satellite",
    "automation",
    "button",
    "conversation",
    "device_tracker",
    "infrared",
    "media_player",
    "notify",
    "person",
    "remote",
    "script",
    "siren",
    "stt",
    "tts",
    "update",
]

# Icônes MDI
ICON_ADDONS = "mdi:puzzle-remove-outline"
ICON_INTEGRATIONS = "mdi:alert-circle-outline"
ICON_AUTOMATIONS = "mdi:robot-dead"
ICON_SCRIPTS = "mdi:script-text-outline"
ICON_STATUS = "mdi:shield-alert"
ICON_UPDATES = "mdi:package-up"
ICON_REPAIRS = "mdi:screwdriver"
ICON_UNAVAILABLE = "mdi:ghost-outline"
ICON_OFFLINE = "mdi:link-variant-off"
ICON_BACKUP = "mdi:backup-restore"
ICON_REFRESH = "mdi:refresh"
ICON_MAINTENANCE = "mdi:wrench-clock"
ICON_BATTERY = "mdi:battery-alert"
ICON_ID_NAMING = "mdi:tag"

# Identifiants uniques
UNIQUE_ID_ADDONS = "monitoring_applications"
UNIQUE_ID_INTEGRATIONS = "monitoring_integrations"
UNIQUE_ID_AUTOMATIONS = "monitoring_automations"
UNIQUE_ID_SCRIPTS = "monitoring_scripts"
UNIQUE_ID_STATUS = "monitoring_global_status"
UNIQUE_ID_UPDATES = "monitoring_updates"
UNIQUE_ID_REPAIRS = "monitoring_repairs"
UNIQUE_ID_UNAVAILABLE = "monitoring_unavailable_entities"
UNIQUE_ID_OFFLINE = "monitoring_offline_devices"
UNIQUE_ID_BACKUP = "monitoring_backup"
UNIQUE_ID_REFRESH = "monitoring_force_scan"
UNIQUE_ID_MAINTENANCE = "monitoring_maintenance"
UNIQUE_ID_BATTERY = "monitoring_low_battery"
UNIQUE_ID_ID_NAMING = "monitoring_id_naming"

# Clés de traduction
TRANSLATION_KEY_ADDONS = "applications"
TRANSLATION_KEY_INTEGRATIONS = "integrations"
TRANSLATION_KEY_AUTOMATIONS = "automations"
TRANSLATION_KEY_SCRIPTS = "scripts"
TRANSLATION_KEY_STATUS = "global_status"
TRANSLATION_KEY_UPDATES = "updates"
TRANSLATION_KEY_REPAIRS = "repairs"
TRANSLATION_KEY_UNAVAILABLE = "unavailable_entities"
TRANSLATION_KEY_OFFLINE = "offline_devices"
TRANSLATION_KEY_BACKUP = "backup"
TRANSLATION_KEY_REFRESH = "force_scan"
TRANSLATION_KEY_MAINTENANCE = "maintenance"
TRANSLATION_KEY_BATTERY = "low_battery"
TRANSLATION_KEY_ID_NAMING = "id_naming"

# Suffixes utilisés pour la détection Hors-ligne
DEFAULT_LAST_SEEN_SUFFIX = (
    "last_seen",
    "last_updated",
    "_last_seen",
    "_last_updated",
)

LOCALIZED_LAST_SEEN_SUFFIX: dict[str, str] = {
    "fr": "derniere_connexion",
    "en": "last_seen",
    "es": "ultima_conexion",
    "de": "letztes_gesehen",
}

# Limite commune des listes exposées dans les attributs des capteurs
MAX_SENSOR_LIST_ITEMS = 100

# Attributs
ATTR_STARTUP_DELAY = "startup_delay"
ATTR_DATE_LAST_RUN = "date_last_run"
ATTR_DATE_LAST_SUCCESS = "date_last_success"
ATTR_DATE_NEXT_SCHEDULE = "date_next_schedule"
ATTR_SIZE = "size"
ATTR_FAILURE = "failure"
ATTR_TOTAL = "total"
ATTR_LIST = "list"
ATTR_MAINTENANCE = "maintenance"
ATTR_THRESHOLD = "threshold"
ATTR_CHECKED = "checked"
ATTR_ENTITY_ID_FORMAT = "entity_id_format"
ATTR_LIST_TRUNCATED = "list_truncated"

# Persistance
STORAGE_KEY_MAINTENANCE = f"{DOMAIN}.maintenance_mode"
STORAGE_VERSION_MAINTENANCE = 1

# États d'une ConfigEntry en erreur
INTEGRATION_ERROR_STATES = {
    ConfigEntryState.SETUP_ERROR,
    ConfigEntryState.SETUP_RETRY,
    ConfigEntryState.MIGRATION_ERROR,
    ConfigEntryState.FAILED_UNLOAD,
}

# États valides à comptabiliser
INTEGRATION_VALID_STATES = {
    ConfigEntryState.LOADED,
    ConfigEntryState.SETUP_ERROR,
    ConfigEntryState.SETUP_RETRY,
    ConfigEntryState.FAILED_UNLOAD,
    ConfigEntryState.SETUP_IN_PROGRESS,
}

# Domaines d'intégration à exclure du comptage
INTEGRATION_EXCLUDED_DOMAINS = {
    "group",
    "utility_meter",
    "threshold",
    "min_max",
    "template",
    "tod",
    "derivative",
    "integral",
    "compensation",
    "filter",
    "generic_thermostat",
    "generic_hygrostat",
    "timer",
    "counter",
    "input_boolean",
    "input_button",
    "input_datetime",
    "input_number",
    "input_select",
    "input_text",
    "schedule",
    "bayesian",
    "trend",
    "go2rtc",
    "statistics",
    "switch_as_x",
    "hardware",
    "diagnostics",
    "analytics",
    "homeassistant",
    "integration",
}
