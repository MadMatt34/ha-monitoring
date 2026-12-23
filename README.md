# HA Monitoring - Home Assistant Integration

![HA Monitoring for Home Assistant](docs/logo_en.png)

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-blue.svg)](https://www.home-assistant.io/)
[![Marketplace](https://img.shields.io/badge/Marketplace-Default-blue)](https://github.com/hacs/default)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
\
![Installs](https://img.shields.io/badge/dynamic/json?label=Installations&color=41BDF5&cacheSeconds=15600&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.ha_monitoring.total)
[![Latest Release](https://img.shields.io/github/v/release/MadMatt34/ha-monitoring?color=green)](https://github.com/MadMatt34/ha-monitoring/releases)
[![HACS Check](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hacs.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hacs.yml)
[![Hassfest Check](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hassfest.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hassfest.yml)
[![Tests](https://github.com/MadMatt34/ha-monitoring/actions/workflows/tests.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/tests.yml)

[❗ README en FRANÇAIS 🇫🇷 ❗](README.fr.md)

**HA Monitoring** is a custom integration for Home Assistant designed to monitor system health and components in real time. It centralizes system information and tracks issues across applications, integrations, automations, scripts, unavailable entities, offline devices, low batteries, pending updates, active repairs, and backup statuses.

> [!IMPORTANT]
> This integration is not intended to automatically fix errors, but rather to centralize information that is often hidden or hard to find. You can then build custom automations based on these metrics.

---

## ⚡ Main Features

- 🖥️ **System Information:** Reports versions and boot timestamps for HAOS and HA, total counts of various elements, database size, and recorder settings.
- 🛡️ **Global Monitoring:**
  - 🔄 **Updates & Repairs:** Tracking of updates and pending repair issues.
  - 💾 **Backups:** Verification of the latest backup status and associated tracking attributes.
  - 🧩 **Applications & Integrations:** Detection of stopped, failed or errored components.
  - 🔋 **Battery-powered devices:** Report devices whose battery level falls below a configurable threshold.
  - ⚠️ **Automation & Script Traces:** Detection of execution errors.
  - 📡 **Entities & Devices:** Tracking of `unavailable` entities and `offline` devices.
  - 🏷️ **ID naming:** Detects entities whose current IDs differ from the IDs expected by Home Assistant's configured naming format.
- 🎛️ **Independent Monitoring Controls:** Enable or disable each monitoring category individually from the device's **Reconfigure** action, without affecting the other categories.
- 🏠 **Centralized Device ("Home Assistant"):** All entities (sensors, buttons, binary sensors) are grouped under a single device card displaying the current HA Core version along with a direct link to your instance.
- 📣 **Monitoring events:** Triggers Home Assistant events whenever one of the monitoring counters increases or decreases, according to the configured options.
- ⏳ **Startup Grace Period:** Prevents false alarms during Home Assistant's boot sequence.
- 🔄 **Manual Force Scan:** Trigger an immediate full refresh on demand.
- 🔧 **Maintenance Mode:** Temporarily pauses the monitoring scans while maintenance is being performed on HA.
- ⚙️ **Fine-grained Customization via UI:** Adjust scan frequencies and granularly exclude specific items from being monitored.

<!-- ha-marketplace:exclude-start -->
---

## 🧩 Installation

> 📋 **Requirement:** Home Assistant **2026.11.0 or newer** is required.

### - Option 1: Marketplace Installation (📌 Recommended)

1. Search and open **HA Monitoring** integration in **Marketplace** in Home Assistant.\
    [![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=MadMatt34&repository=ha-monitoring)
2. Click **Install**, then follow Integration Setup steps.

### - Option 2: Manual Installation

1. Download the latest *Release* from this repository.
2. Copy the `ha_monitoring` folder into your `/config/custom_components/` directory.
3. Restart Home Assistant to detect the new integration.
4. Go to **Settings** → **Devices & Services**.\
   [![Open your Home Assistant instance and show your integrations.](https://my.home-assistant.io/badges/integrations.svg)](https://my.home-assistant.io/redirect/integrations/)
5. Click **Add Integration** *(bottom right)*.
6. Search for **HA Monitoring** and select it, then follow Integration Setup steps.

<!-- ha-marketplace:exclude-end -->
---

## 🚀 Integration Setup

Configuration is **100% UI-based** within Home Assistant.

1. Enter your initial settings (or leave default values) and submit.

---

## 🔧 Reconfiguration

1. Go to **Settings → Devices & Services → HA Monitoring**.\
    [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Click ⋮ the three dots menu of the device. Then, select **Reconfigure**.
3. **Enable or disable the monitoring categories** you want.
4. Save. The integration will reload automatically.

> [!NOTE]
> Each category can be controlled independently. Disabling a category stops its monitoring and removes its associated entities. Re-enabling it restores the entities with their original entity IDs.\
> All categories are enabled by default, preserving the behavior of existing installations.

---

## ⚙️ Modifying Settings

You can adjust monitoring settings, events, and exclusion lists at any time:

1. Go to **Settings** → **Devices & Services** → **HA Monitoring**.\
   [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Click the **CONFIGURE** button *(gear icon)*.
3. Adjust the desired parameters:
    - **Timings and thresholds**: Startup grace period, scan intervals, offline timeout, and low battery threshold.
    - **Exclusions**: Select applications, integrations, repairs, updates, automations, scripts, devices, entities, and ID naming entries to ignore.
    - **Monitoring events**: Independently enable events when monitoring counters increase or decrease.

> [!IMPORTANT]
> Click **Save & Finish** to apply changes in the Options flow. Category activation changes are saved separately through the device's **Reconfigure** action.

> [!NOTE]
> Only settings relevant to enabled monitoring categories are displayed. Settings belonging to disabled categories are preserved and become available again when the category is re-enabled.

---

## 📦 Provided Events and Entities

All entities are attached to the **Home Assistant** device.

> [!NOTE]
> Monitoring entities are created only for enabled categories. Disabling a category removes its associated entities; re-enabling it recreates them with the same entity IDs. The Global Status binary sensor remains available independently of category selection.

### - 📡 Event: `ha_monitoring_event`

Fired instantaneously as soon as counter increase or decrease, regarding scan frequencies options.

**Event payload in** `trigger.event.data`:

- `type`: value is always `counter_changed`.
- `counter`: affected monitoring counter\
(can be: `applications`, `integrations`, `automations`, `scripts`, `updates`, `repairs`, `unavailable_entities`, `offline_devices`, or `low_battery`).
- `change`: value is `increased` or `decreased`.
- `previous`: previous counter value.
- `current`: current counter value.
- `delta`: value difference from `previous` to `current`.
- `entity_id`: monitoring entity associated with the affected counter.

### - 📊 Sensors (`sensor.*`)

| Entity | Name | Description & Attributes |
| :--- | :--- | :--- |
| `sensor.monitoring_applications` | Monitoring Stopped Applications | Count and list of applications stopped. |
| `sensor.monitoring_automations` | Monitoring Failed Automations | Count and list of automations that threw an error. |
| `sensor.monitoring_integrations` | Monitoring Failed Integrations | Count and list of failed integrations. |
| `sensor.monitoring_low_battery` | Monitoring Low Battery | Count and list of devices with a battery level below configured threshold. |
| `sensor.monitoring_offline_devices` | Monitoring Offline Devices | Count and list of devices inactive since configured threshold. |
| `sensor.monitoring_repairs` | Monitoring Pending Repairs | Count and list of active repair issues. |
| `sensor.monitoring_scripts` | Monitoring Failed Scripts | Count and list of scripts that threw an error. |
| `sensor.monitoring_unavailable_entities` | Monitoring Unavailable Entities | Count and list of currently unavailable entities. |
| `sensor.monitoring_id_naming` | Monitoring ID Naming | Count and list of enabled entities whose current IDs differ from Home Assistant's expected IDs; includes the `checked` and `entity_id_format` attributes. |
| `sensor.monitoring_updates` | Monitoring Pending Updates | Count and list of pending updates. |

> [!NOTE]
> Every monitoring sensor that exposes a `list` attribute is limited to the first **100** items. The `total` attribute always retains the full number of detected items, and `list_truncated` is `true` when additional items are omitted (`false` otherwise).

> [!TIP]
> Use **Settings** → **Tools** → **States** to explore all attributes.\
> [![Open your Home Assistant instance and show your state tools.](https://my.home-assistant.io/badges/tools_states.svg)](https://my.home-assistant.io/redirect/tools_states/)

### - 🔘 Binary Sensors (`binary_sensor.*`)

| Entity | Device Class | Name | Description |
| :--- | :--- | :--- | :--- |
| `binary_sensor.monitoring_global_status` | `problem` | Monitoring Global Status | Turns `on` if at least one critical issue (application, integration, automation, or script) is detected. System info are provided in attributes. |
| `binary_sensor.monitoring_backup` | - | Monitoring Backup Status | Turns `off` if the last backup failed. Provides backup dates, size, and failure reasons as attributes. |

### - ▶️ Buttons (`button.*`)

| Entity | Name | Description |
| :--- | :--- | :--- |
| `button.monitoring_force_scan` | Monitoring Force Scan | Manually triggers an immediate full scan (except backup). The timestamps and durations in seconds of the last scans are exposed in attributes. |

### - 🎚️ Switchs (`switch.*`)

| Entity | Name | Description |
| :--- | :--- | :--- |
| `switch.monitoring_maintenance` | Monitoring Maintenance Mode | Enables or disables maintenance mode. |

While maintenance mode is enabled, the affected monitoring sensors are reset to `0` and expose the attribute `maintenance: true`.

---

## 💡 Additional Details

### - ⏳ Startup Grace Period Details

The first scan following a Home Assistant boot will wait until the configured grace period expires (default 2 min). This prevents false alerts before all integrations and sensors have finished loading.

> [!TIP]
> Use the attribute `startup_delay = False` as a condition in your scripts/automations or dashboard visibility.

---

### - 🕒 Data Refresh Intervals Details

- **System Info attributes and entity ID naming check:** Updated according to the System Info scan interval defined in options (24 hours by default).
- **System Info scan duration:** The duration reported for the last System Info scan includes both the system information collection and the entity ID naming check, which run as part of the same scan, depending on which features are enabled.
- **Backup Sensor:** Updated immediately following the completion of a backup execution event.
- **All Other Sensors:** Updated according to the main scan interval defined in options (3 min by default).

> [!NOTE]
> All sensors and attributes are refreshed upon integration startup, when clicking the `Force Refresh` button, or when changing integration settings.

---

### - 🔎 Specific Sensor & Attribute Notes

- **Entity ID Naming Sensor:** Checks active registry entries using Home Assistant's native ID regeneration mechanism and the current entity ID format. Disabled entities are ignored. No IDs are modified. `checked` indicates the number of entities checked. Entities without a registry entry cannot be evaluated. Each item in `list` also includes `area`, containing the assigned area's name or `null` when the entity has no area. The `entity_id_format` attribute displays the effective order of the format elements defined in Home Assistant settings, or the default order if no custom format is configured.
- **Backup Sensor:** Only the official `Backup` integration is taken into account; its current implementation does not provide explicit failure messages. The backup failure state is lost after a restart; the integration tracks Home Assistant backup events when a backup completes successfully or fails. It does not maintain a permanent history of backup executions. The information reflects the backup events received by the integration.
- **Offline Devices Sensor:** The scan relies on a device entity of type `sensor`, with the `timestamp` device class, an `last_seen` or localized suffix, and whose state is an ISO-formatted date *(which is handled by Z-Wave or Zigbee2MQTT, for example)*.
- **Applications Sensor:** The scan reports applications configured with both `Start on boot` and `Watchdog` enabled that are not currently started.
- **Global Status System Info Attributes:**
  - Integrations count: Counts UI-configured integrations   (YAML-configured ones cannot be tracked).
  - Devices count: Disabled devices are excluded.
  - Entities count: Disabled entities, script entities, and automation entities are excluded.
  - Database Size: Only the standard installation using SQLite is supported.
- **Low Battery Sensor:** The scan relies on entities of type `sensor` with the `battery` device class.\
When a device exposes multiple battery sensors, the device is reported once using its lowest battery level.

---

### - 🚫 Details on Free-text Exclusions

- **Applications Exclusions:** By friendly name or part of it, by technical name or part of it.
- **Intégrations Exclusions:** By friendly name or part of it, by technical name or part of it, by domain, by ID or part of it.
- **Repairs Exclusions:** By friendly name or part of it, by domain, by ID or part of it.
- **Entities and Entities ID Exclusions:** By friendly name or part of it, by ID or part of it.

> [!NOTE]
> ***Partial matching (globs):***
>
> - Case-insensitive.
> - \* → any sequence of characters.
> - ? → a single character.
> - A string without wildcards is searched as an exact match.

---

### - 📣 Clarifications about monitoring events

HA Monitoring can generate the `ha_monitoring_event` event whenever a monitoring counter increases or decreases.

Each direction (`increase` / `decrease`) can be enabled or disabled independently in the integration options for each counter.

> **Note**
> No event is generated during the first scan after startup or after reloading the integration; this initial scan is only used to establish the reference value.

---

### - 🔧 Maintenance Mode Details

- **the main monitoring scan is *paused***;
- **automation and script trace scans are *paused***.

While maintenance mode is enabled, the affected monitoring sensors are reset to `0` and expose the attribute `maintenance: true`.

> [!NOTE]
> **Backup monitoring and System Information collection continue to run normally**.

When maintenance mode is disabled, HA Monitoring immediately triggers a new refresh so that the monitoring sensors return to their current state without waiting for the next scheduled scan.\
The maintenance mode state is persistent and is restored after both an integration reload and a Home Assistant restart.

---

## 🤖 Automations & Dashboard Examples

### - Example 1: Notification on System Issue

```yaml
alias: "Alert: System Issue Detected"
description: "Sends a mobile notification if a component enters an error state"
trigger:
  - platform: state
    entity_id: binary_sensor.monitoring_global_status
    to: "on"
condition: []
action:
  - action: notify.notify
    data:
      title: "⚠️ HA Monitoring - System Alert"
      message: >
        Issue detected on your system:
        - Errored Applications: {{ states('sensor.monitoring_applications') }}
        - Errored Integrations: {{ states('sensor.monitoring_integrations') }}
        - Errored Automations: {{ states('sensor.monitoring_automations') }}
        - Unavailable Entities: {{ states('sensor.monitoring_unavailable_entities') }}
mode: single
```

### - Example 2: Notification on Backup Failure

```yaml
alias: "Alert: Backup Failure"
description: "Alerts if the latest backup failed"
trigger:
  - platform: state
    entity_id: binary_sensor.monitoring_backup
    to: "off"
action:
  - action: notify.notify
    data:
      title: "🚨 Home Assistant Backup Failure"
      message: "The latest backup failed or no backup was found."
```

### - Example 3: Dashboard Markdown Card

Display a detailed and dynamic system report directly on your dashboard:

```yaml
type: markdown
title: 🛡️ System Status
content: >
  {% if is_state('binary_sensor.monitoring_global_status', 'off') %}
    ✅ **System Stable** — No major issues detected.
  {% else %}
    ⚠️ **Anomalies Detected!**
  {% endif %}

  ---

  {% if states('sensor.monitoring_applications') | int > 0 %}
  **Errored Applications:**
  {% for item in state_attr('sensor.monitoring_applications', 'list') %}
    - {{ item }}
  {% endfor %}
  {% endif %}

  {% if states('sensor.monitoring_integrations') | int > 0 %}
  **Errored Integrations:**
  {% for item in state_attr('sensor.monitoring_integrations', 'list') %}
    - {{ item }}
  {% endfor %}
  {% endif %}

  {% if states('sensor.monitoring_unavailable_entities') | int > 0 %}
  **Unavailable Entities ({{ states('sensor.monitoring_unavailable_entities') }}):**
  {% for item in state_attr('sensor.monitoring_unavailable_entities', 'list')[:5] %}
    - {{ item }}
  {% endfor %}
  {% if state_attr('sensor.monitoring_unavailable_entities', 'list') | count > 5 %}
    *...and {{ state_attr('sensor.monitoring_unavailable_entities', 'list') | count - 5 }} more.*
  {% endif %}
  {% endif %}

  ---
  💾 **Last Backup:** {{ state_attr('binary_sensor.monitoring_backup', 'date_last_run') }} ({{ state_attr('binary_sensor.monitoring_backup', 'size') }})
```

### - Exemple 4: Notification on counter increased

```yaml
alias: "Alert: new unavailable item"
description: "Notify when a new item becomes unavailable"
trigger:
  - platform: event
    event_type: ha_monitoring_event
    event_data:
      counter: unavailable_entities
      change: increased
action:
  - action: notify.notify
    data:
      title: "⚠️ HA Monitoring"
      message: >
        The number of unavailable entities has changed from
        {{ trigger.event.data.previous }}
        to
        {{ trigger.event.data.current }}.
mode: single
```

---

## 🏆 Integration quality

CI systematically checks strict typing, code quality and the full set of technical and functional tests on every change. The declared minimum Home Assistant version (2026.11.0) and the latest stable version are tested.

---

## 🚧 Limitations and known issues

- The integration uses some undocumented mechanisms.
- Home Assistant installations with _very_ large configurations (many entities, automations, scripts, etc.) may require more memory during monitoring scans. Resource usage depends partly on the volume of data processed.

---

## 🛠️ Troubleshooting

- Check your logs: **Settings → System → Logs**\
[![Open your Home Assistant instance and show your Home Assistant logs.](https://my.home-assistant.io/badges/logs.svg)](https://my.home-assistant.io/redirect/logs/)

**[Open issue on GitHub](https://github.com/MadMatt34/ha-monitoring/issues/new)**:\
💡 To suggest features or improvements, please provide as much detail as possible.\
🐛 To report a problem, include the Home Assistant and integration versions, relevant logs and reproduction steps. Never publish a password or access token.

> [!NOTE]
> **Diagnostics & Privacy**:\
> Safe diagnostic export is supported when opening an issue on GitHub. Access tokens, credentials, and personal data are automatically anonymized.

---

## 🗑️ Removing the integration

To remove the integration from Home Assistant

1. Go to **Settings → Devices & Services → HA Monitoring**.\
   [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Click ⋮ the three dots menu of the device. Then, select **Delete**.

---

## 🌐 Supported Languages

🇬🇧 English • 🇫🇷 Français

---

## ❤️ Support this project

Find this integration useful? Give it a ⭐ on GitHub.

---

## ⚖️ License

This project is distributed under the **MIT license**; see the [LICENSE](LICENSE) file for details.

---

## ⚠️ Disclaimer

*This is an unofficial integration and is not affiliated with, endorsed by, or supported by Home Assistant.*
