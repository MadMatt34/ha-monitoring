# HA Monitoring - Intégration pour Home Assistant

![HA Monitoring for Home Assistant](docs/logo_fr.png)

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-blue.svg)](https://www.home-assistant.io/)
[![Marketplace](https://img.shields.io/badge/Marketplace-Default-blue)](https://github.com/hacs/default)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
\
![Installs](https://img.shields.io/badge/dynamic/json?label=Installations&color=41BDF5&cacheSeconds=15600&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.ha_monitoring.total)
[![Latest Release](https://img.shields.io/github/v/release/MadMatt34/ha-monitoring?color=green)](https://github.com/MadMatt34/ha-monitoring/releases)
[![HACS Check](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hacs.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hacs.yml)
[![Hassfest Check](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hassfest.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/hassfest.yml)
[![Tests](https://github.com/MadMatt34/ha-monitoring/actions/workflows/tests.yml/badge.svg)](https://github.com/MadMatt34/ha-monitoring/actions/workflows/tests.yml)

[❗ README in ENGLISH 🇬🇧 ❗](README.md)

**HA Monitoring** est une intégration personnalisée pour Home Assistant conçue pour surveiller l'état de santé du système et d'autres composants en temps réel. Elle centralise certaines informations système, et la détection des dysfonctionnements (applications, intégrations, automatisations, scripts), des entités indisponibles, des appareils hors ligne, des batteries faibles, des mises à jour et des réparations en attente, de l'état des sauvegardes.

> [!IMPORTANT]
> Cette intégration n'a pas vocation à corriger les erreurs, uniquement centraliser toutes ces informations souvent invisibles ou difficilement accessibles au premier abord. A vous de construire ensuite les automatisations qui vous conviennent.

---

## ⚡ Fonctionnalités principales

- 🖥️ **Informations système :** Indique les versions et date/heure des démarrages de HAOS et de HA, les quantités des différents éléments, taille de base et paramètres du recorder.
- 🛡️ **Surveillance globale :**
  - 🔄 **Mises à jour & Réparations :** Suivi des mises à jour et des alertes de réparation.
  - 💾 **Sauvegardes :** Vérification de l'état de la dernière sauvegarde et attributs de suivi.
  - 🧩 **Applications (Addons) & Intégrations :** Détection des composants stoppés et en erreur.
  - 🔋 **Appareils alimentés par batterie :** Signaler ceux dont le niveau de batterie passe sous un seuil configurable.
  - ⚠️ **Traces d'Automatisations et de Scripts :** Détection des erreurs d'exécution.
  - 📡 **Entités & Appareils :** Suivi des entités indisponibles (`unavailable`) et des appareils hors ligne (`offline`).
  - 🏷️ **Nommage des IDs d'entités :** Détecte les entités dont l'ID actuel diffère de celui attendu par le format de nommage configuré dans Home Assistant.
- 🎛️ **Activation indépendante des catégories :** Activez ou désactivez individuellement chaque catégorie de surveillance depuis l'action **Reconfigurer** de l'appareil, sans affecter les autres catégories.
- 🏠 **Appareil centralisé ("Home Assistant") :** Toutes les entités (capteurs, boutons, binaires) sont regroupées sous une seule fiche d'appareil qui affiche la version actuelle de HA Core ainsi qu'un lien direct vers votre instance.
- 📣 **Événements de surveillance :** Déclenche des événements Home Assistant lorsqu'un des compteurs de surveillance augmente ou diminue, selon les options configurées.
- ⏳ **Temporisation au démarrage :** Évite les fausses alertes pendant le chargement initial de Home Assistant.
- 🔄 **Scan Forcé Manuellement :** Permet de forcer un rafraîchissement immédiat de toutes les collectes.
- 🔧 **Mode Maintenance :** Permet de suspendre temporairement les scans de supervision pendant une opération de maintenance sur HA.
- ⚙️ **Personnalisation fine via l'interface graphique :** Définition des fréquences de scan et sélection granulaire d'éléments à exclure de la surveillance.

<!-- ha-marketplace:exclude-start -->
---

## 🧩 Installation

> 📋 **Prérequis :** Home Assistant **2026.11.0 ou supérieur** est requis.

### - Option 1 : Installation via Marketplace (📌 recommandée)

1. Ouvrir l'intégration **HA Monitoring** dans **Marketplace** dans Home Assistant\
    [![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=MadMatt34&repository=ha-monitoring)
2. Cliquer sur **Installer**, puis suivre les étapes de Configuration de l'Intégration.

### - Option 2 : Installation manuelle

1. Télécharger la dernière **Release** de ce dépôt.
2. Copier le dossier `ha_monitoring` dans `/config/custom_components/`.
3. Redémarrer Home Assistant pour faire détecter la nouvelle intégration.
4. Après le redémarrage, aller dans **Paramètres** → **Appareils et services**.\
   [![Open your Home Assistant instance and show your integrations.](https://my.home-assistant.io/badges/integrations.svg)](https://my.home-assistant.io/redirect/integrations/)
5. Cliquer sur **Ajouter une intégration** (en bas à droite).
6. Rechercher **HA Monitoring** et le sélectionner, puis suivre les étapes de Configuration de l'Intégration.

<!-- ha-marketplace:exclude-end -->
---

## 🚀 Configuration de l'intégration

L'installation se fait **100 % via l'interface graphique** de Home Assistant.

1. Renseigner les paramètres initiaux (ou laisser les valeurs par défaut) et valider.

---

## 🔧 Reconfiguration

1. Aller dans **Paramètres → Appareils et services → HA Monitoring**.\
    [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Sélectionner le menu ⋮ *(trois points)* de l'appareil. Puis, choisir **Reconfigurer**.
3. **Activer ou désactiver les catégories** de surveillance souhaitées.
4. Valider. L'intégration se rechargera automatiquement.

> [!NOTE]
> Chaque catégorie est contrôlée indépendamment. La désactivation d'une catégorie arrête sa surveillance et supprime les entités qui lui sont associées. Sa réactivation recrée les entités avec leurs identifiants d'origine.\
> Toutes les catégories sont activées par défaut.

---

## ⚙️ Modification des paramètres

Vous pouvez modifier les paramètres de surveillance, les événements et les listes d'exclusions à tout moment :

1. Aller dans **Paramètres** → **Appareils et services** → **HA Monitoring**.\
   [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Cliquer sur le bouton **CONFIGURER** *(roue crantée)*.
3. Régler les paramètres souhaités :
    - **Délais, fréquences et seuils** : délai de grâce au démarrage, intervalles de scan, seuil d'inactivité hors ligne et seuil de batterie faible.
    - **Exclusions** : sélectionner les applications, intégrations, réparations, mises à jour, automatisations, scripts, appareils, entités et éléments de nommage à ignorer.
    - **Événements de surveillance** : activer indépendamment les événements lorsque les compteurs de surveillance augmentent ou diminuent.

> [!IMPORTANT]
> Cliquer sur **Enregistrer & Terminer** pour appliquer les modifications dans les options de l'intégration. L'activation des catégories est enregistrée séparément depuis l'action **Reconfigurer** de l'appareil.

> [!NOTE]
> Seuls les paramètres correspondant aux catégories activées sont affichés. Les réglages des catégories désactivées sont conservés et redeviennent disponibles lorsque la catégorie est réactivée.

---

## 📦 Événements et Entités fournis

Toutes les entités sont rattachées à l'appareil **Home Assistant**.

> [!NOTE]
> Les entités de surveillance sont créées uniquement pour les catégories activées. Désactiver une catégorie supprime ses entités associées ; la réactiver les recrée avec les mêmes identifiants. Le capteur binaire Statut Global reste disponible indépendamment de la sélection des catégories.

### - 📡 Événement  : `ha_monitoring_event`

Émis instantanément dès l'augmentation ou la réduction d'un compteur, suivant les fréquences de scans choisies.

**Données transmises dans** `trigger.event.data`:

- `type`: la valeur est toujours `counter_changed`.
- `counter`: compteur de monitoring concerné\
(peut être : `applications`, `integrations`, `automations`, `scripts`, `updates`, `repairs`, `unavailable_entities`, `offline_devices`, ou `low_battery`).
- `change`: la valeur est `increased` ou `decreased`.
- `previous`: valeur de compteur précédente.
- `current`: valeur de compteur actuelle.
- `delta`: différence de valeur entre `previous` et `current`.
- `entity_id`: entité de monitoring entity associée au compteur concerné.

### - 📊 Capteurs (`sensor.*`)

| Entité | Nom | Description / Attributs |
| :--- | :--- | :--- |
| `sensor.monitoring_applications` | Monitoring Applications stoppées | Nombre et liste d'applications à l'arrêt. |
| `sensor.monitoring_automations` | Monitoring Automatisations en erreur | Nombre et liste d'automatisations ayant levé une erreur. |
| `sensor.monitoring_integrations` | Monitoring Intégrations en erreur | Nombre et liste d'intégrations en échec. |
| `sensor.monitoring_low_battery` | Monitoring Batteries faibles | Nombre d’appareils dont le niveau de batterie est strictement inférieur au seuil configuré. |
| `sensor.monitoring_offline_devices` | Monitoring Appareils hors ligne | Nombre et liste des appareils inactifs depuis le délai configuré. |
| `sensor.monitoring_repairs` | Monitoring Réparations en attente | Nombre et liste de réparations en attente. |
| `sensor.monitoring_scripts` | Monitoring Scripts en erreur | Nombre et liste de scripts ayant levé une erreur. |
| `sensor.monitoring_unavailable_entities` | Monitoring Entités indisponibles | Nombre et liste des entités actuellement indisponibles. |
| `sensor.monitoring_id_naming` | Monitoring Nommage des IDs d'entités | Nombre et liste des entités actives dont l'ID diffère de celui attendu ; expose aussi l'attribut `checked` et `entity_id_format`. |
| `sensor.monitoring_updates` | Monitoring Mises à jour en attente | Nombre et liste de mises à jour en attente. |

> [!NOTE]
> La liste `list` de chaque capteur de surveillance est limitée aux **100** premiers éléments. L'attribut `total` conserve toujours le nombre complet d'éléments détectés et `list_truncated` vaut `true` lorsque des éléments supplémentaires ne sont pas exposés (`false` dans le cas contraire).\
> Cette limite s'applique à tous les capteurs de surveillance qui exposent une liste.

> [!TIP]
> Utilisez **Paramètres** → **Outils** → **Etats** pour explorer tous les attributs.\
> [![Open your Home Assistant instance and show your state tools.](https://my.home-assistant.io/badges/tools_states.svg)](https://my.home-assistant.io/redirect/tools_states/)

### - 🔘 Capteurs binaires (`binary_sensor.*`)

| Entité | Device Class | Nom | Description |
| :--- | :--- | :--- | :--- |
| `binary_sensor.monitoring_global_status` | `problem` | Monitoring Statut Global | Passe à `on` si au moins un problème critique (application, intégration, automatisation ou script) est détecté. Informations système fournies en attributs. |
| `binary_sensor.monitoring_backup` | - | Monitoring État de la sauvegarde | Passe à `off` si la dernière sauvegarde a échoué. Fournit en attributs les dates et la taille de la sauvegarde, la raison de l'éventuel échec. |

### - ▶️ Boutons (`button.*`)

| Entité | Nom | Description |
| :--- | :--- | :--- |
| `button.monitoring_force_scan` | Monitoring Forcer le scan | Permet de déclencher manuellement et instantanément un scan complet (sauf backup). Les attributs exposent les horodatages et les durées en secondes des dernières analyses. |

### - 🎚️ Interrupteur (`switch.*`)

| Entité | Nom | Description |
| :--- | :--- | :--- |
| `switch.monitoring_maintenance` | Monitoring Mode Maintenance | Active ou désactive le mode maintenance. |

Pendant le mode maintenance, les capteurs de supervision concernés sont réinitialisés à `0` et exposent l'attribut `maintenance: true`.

---

## 💡 Précisions complémentaires

### - ⏳ Précisions sur la période de grâce au démarrage

Le premier scan qui suit un démarrage de Home Assistant attendra la fin de la période de grâce configurée dans les paramètres (par défaut 2 min). Cela évite d'obtenir des valeurs fausses si l'ensemble des intégrations et capteurs n'ont pas été chargés.

> [!TIP]
> Utilisez l'attribut `startup_delay = False` comme condition pour le lancement de vos scripts/automatisations ou pour l'affichage de vos tableaux de bord.

---

### - 🕒 Précisions sur les délais d'actualisation des données

- **Informations système et contrôle du nommage des IDs :** ces données sont actualisées suivant la fréquence du scan système définie dans les paramètres (24 heures par défaut).
- **Durée du scan système :** la durée du dernier scan système inclut la collecte des informations système et le contrôle du nommage des IDs, exécutés au cours du même scan, selon les fonctionnalités activées.
- **Capteur backup :** ce capteur et ses attributs sont actualisés après l'exécution d'une sauvegarde.
- **Tous les autres capteurs :** ils sont actualisés suivant la fréquence de rafraîchissement définie dans les paramètres (3 min par défaut).

> [!NOTE]
> L'ensemble des capteurs et leurs attributs sont actualisés au démarrage de l'intégration, lors de l'utilisation du bouton `Forcer le scan` ou après la modification de paramètres de l'intégration.

---

### - 🔎 Précisions sur certains capteurs et attributs

- **Capteur Nommage des IDs d'entités :** Contrôle les entrées actives du registre avec le mécanisme natif de régénération de Home Assistant et le format d'ID courant. Les entités désactivées sont ignorées. Aucun ID n'est modifié. `checked` indique le nombre d'entités contrôlées. Les entités sans entrée dans le registre ne peuvent pas être évaluées. Chaque élément de `list` contient également `area`, qui indique le nom de la zone associée ou `null` si aucune zone n'est attribuée. L'attribut `entity_id_format` affiche l'ordre effectif des éléments du format défini dans les paramètres Home Assistant, ou l'ordre par défaut si aucun format personnalisé n'est configuré.
- **Capteur Sauvegarde :** Seule l'intégration `Backup` officielle est prise en compte ; son fonctionnement actuel ne permet pas d'avoir des messages d'échec explicites. L'état de sauvegarde en échec est perdu au redémarrage ; l’intégration suit les événements Home Assistant correspondant à une sauvegarde terminée avec succès ou ayant échoué. Elle ne conserve pas d’historique permanent des exécutions de sauvegardes. Les informations reflètent les événements de sauvegarde reçus par l’intégration.
- **Capteur Appareils hors ligne :** Le scan se base sur une entité de l'appareil, de type `sensor`, de classe `timestamp` avec un suffixe `last_seen` ou localisé, et son état est une date au format ISO *(ce qui est fait par Z-Wave, Zigbee2MQTT par exemple)*.
- **Capteur Applications :** Le scan remonte les applications configurées avec les paramètres `Lancer au démarrage` et `Chien de garde` activés, et qui ne seraient pas démarrées.
- **Attributs Informations système du capteur Statut Global :**
  - Nombre d'intégrations  : comptabilise les intégrations visibles dans l'interface utilisateur, à l'exeption de celles configurées en yaml (impossible).
  - Nombre d'appareils : les appareils désactivés ne sont pas comptabilisés.
  - Nombre d'entités : les entités désactivées ne sont pas comptabilisées, et les entités pour les scripts et automatisations non plus.
  - Taille de la base de donnée : uniquement l'installation standard est considérée (SQLLite)
- **Capteur Batteries :** Le scan se base sur les entités de type `sensor` et de classe `battery`.\
Lorsqu'un appareil expose plusieurs capteurs de batterie, il n'est signalé qu'une seule fois, avec le niveau de batterie le plus faible.

---

### - 🚫 Précisions sur les exclusions en texte-libre

- **Exclusion Applications :** Par nom convivial ou une partie, par nom technique ou une partie.
- **Exclusions Intégrations :** Par nom convivial ou une partie, par nom technique ou une partie, par domaine, par ID ou une partie.
- **Exclusions Réparations :** Par nom convivial ou une partie, par domaine, par ID ou une partie.
- **Exclusions Entités et ID d'entités :** Par nom convivial ou une partie, par ID ou une partie.

> [!NOTE]
> ***Filtrage par partie (Globs) :***
>
> - Insensible à la casse.
> - \* → n'importe quelle séquence de caractères.
> - ? → un seul caractère.
> - Une chaîne sans caractère générique est cherchée comme une correspondance exacte.

---

### - 📣 Précisions sur les événements de surveillance

HA Monitoring peut générer l'événement `ha_monitoring_event` lorsqu'un compteur de surveillance augmente ou diminue.

Chaque direction (`augmentation` / `diminution`) peut être activée ou désactivée indépendamment dans les options de l'intégration pour chacun des compteurs.

> [!NOTE]
> Aucun événement n'est généré lors du premier scan après le démarrage ou le rechargement de l'intégration : celui-ci sert uniquement à établir la valeur de référence.

---

### - 🔧 Précisions sur le Mode Maintenance

- **le scan principal de supervision est en *pause*** ;
- **les scans des traces des automatisations et des scripts sont en *pause***.

Pendant le mode maintenance, les capteurs de supervision concernés sont réinitialisés à `0` et exposent l'attribut `maintenance: true`.

> [!NOTE]
> **La surveillance des sauvegardes et la collecte des informations système continuent normalement**.

Lorsque le mode maintenance est désactivé, HA Monitoring déclenche immédiatement un nouveau rafraîchissement afin que les capteurs retrouvent leur état actuel sans attendre le prochain scan planifié.\
L'état du mode maintenance est persistant et est restauré après un rechargement de l'intégration ou un redémarrage de Home Assistant.

---

## 🤖 Exemples d'automatisations & Dashboard

### - Exemple 1 : Notification en cas de problème système

```yaml
alias: "Alerte : Problème Système Détecté"
description: "Envoie une notification mobile si un élément tombe en erreur"
trigger:
  - platform: state
    entity_id: binary_sensor.monitoring_global_status
    to: "on"
condition: []
action:
  - action: notify.notify
    data:
      title: "⚠️ HA Monitoring - Alerte Système"
      message: >
        Problème détecté sur votre système :
        - Applications en erreur : {{ states('sensor.monitoring_applications') }}
        - Intégrations : {{ states('sensor.monitoring_integrations') }}
        - Automations : {{ states('sensor.monitoring_automations') }}
        - Entités indisponibles : {{ states('sensor.monitoring_unavailable_entities') }}
mode: single
```

### - Exemple 2 : Notification en cas d'échec de sauvegarde

```yaml
alias: "Alerte : Échec Sauvegarde"
description: "Alerte si la dernière sauvegarde a échoué"
trigger:
  - platform: state
    entity_id: binary_sensor.monitoring_backup
    to: "off"
action:
  - service: notify.notify
    data:
      title: "🚨 Échec de Sauvegarde Home Assistant"
      message: "La dernière sauvegarde a échoué ou aucune sauvegarde n'a été trouvée."
```

### - Exemple 3 : Carte Markdown Dashboard

Affichez un rapport détaillé et dynamique directement sur votre tableau de bord :

```yaml
type: markdown
title: 🛡️ État du Système
content: >
  {% if is_state('binary_sensor.monitoring_global_status', 'off') %}
    ✅ **Système stable** — Aucun problème majeur détecté.
  {% else %}
    ⚠️ **Des anomalies ont été détectées !**
  {% endif %}

  ---

  {% if states('sensor.monitoring_applications') | int > 0 %}
  **Applications en erreur :**
  {% for item in state_attr('sensor.monitoring_applications', 'list') %}
    - {{ item }}
  {% endfor %}
  {% endif %}

  {% if states('sensor.monitoring_integrations') | int > 0 %}
  **Intégrations en erreur :**
  {% for item in state_attr('sensor.monitoring_integrations', 'list') %}
    - {{ item }}
  {% endfor %}
  {% endif %}

  {% if states('sensor.monitoring_unavailable_entities') | int > 0 %}
  **Entités indisponibles ({{ states('sensor.monitoring_unavailable_entities') }}) :**
  {% for item in state_attr('sensor.monitoring_unavailable_entities', 'list')[:5] %}
    - {{ item }}
  {% endfor %}
  {% if state_attr('sensor.monitoring_unavailable_entities', 'list') | count > 5 %}
    *...et {{ state_attr('sensor.monitoring_unavailable_entities', 'list') | count - 5 }} autre(s).*
  {% endif %}
  {% endif %}

  ---
  💾 **Dernière sauvegarde :** {{ state_attr('binary_sensor.monitoring_backup', 'date_last_run') }} ({{ state_attr('binary_sensor.monitoring_backup', 'size') }})
```

### - Exemple 4 : Notification sur augmentation d'un compteur

```yaml
alias: "Alerte : nouvel élément indisponible"
description: "Notifie lorsqu'un nouvel élément devient indisponible"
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
        Le nombre d'entités indisponibles est passé de
        {{ trigger.event.data.previous }}
        à
        {{ trigger.event.data.current }}.
mode: single
```

---

## 🏆 Qualité de l'intégration

La CI vérifie systématiquement, à chaque modification, le typage strict, la qualité du code et l'ensemble des tests techniques et fonctionnels. La version minimale déclarée de Home Assistant (2026.11.0) et la dernière version stable sont testées.

---

## 🚧 Limitations et problèmes connus

- L'intégration utilise certains mécanismes non documentés.
- Les installations Home Assistant comportant des configurations _très_ volumineuses (nombreuses entités, automatisations, scripts, etc.) peuvent nécessiter davantage de mémoire pendant les scans de surveillance. La consommation dépend notamment du volume de données traité.

---

## 🛠️ Dépannage

- Consultez les logs : **Paramètres → Système → Journaux**\
[![Open your Home Assistant instance and show your Home Assistant logs.](https://my.home-assistant.io/badges/logs.svg)](https://my.home-assistant.io/redirect/logs/)
- Déclaration de bugs & demandes de fonctionnalités : [ouvrir un suivi sur GitHub](https://github.com/MadMatt34/ha-monitoring/issues/new), avec le maximum d'informations pour aider à l'analyse.

**[Ouvrir un suivi sur GitHub](https://github.com/MadMatt34/ha-monitoring/issues/new)** :\
💡 Pour proposer des fonctionnalités ou des évolutions, indiquez le maximum de précisions.\
🐛 Pour signaler un problème, indiquer la version de Home Assistant et de l'intégration, les journaux pertinents et les étapes de reproduction. Ne jamais publier de mot de passe ni de jeton d'accès.

> [!NOTE]
> **Diagnostics & Vie privée** :\
> Exportez vos fichiers de diagnostic en toute sécurité lors de l'ouverture d'un ticket sur GitHub ; vos jetons d'accès, identifiants et données personnelles sont automatiquement anonymisés.

---

## 🗑️ Supprimer l'intégration

Pour supprimer l'intégration de Home Assistant

1. Aller dans **Paramètres → Appareils et services** et choisir la carte de l'intégration **HA Monitoring**.\
   [![Open your Home Assistant instance and show an integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=ha_monitoring)
2. Dans la liste des appareils, pointer l'instance à supprimer.
3. A côté de cette entrée, sélectionner le menu ⋮ avec trois points. Puis, choisir **Supprimer**.

---

## 🌐 Langues prises en charge

🇬🇧 English • 🇫🇷 Français

---

## ❤️ Soutenir ce projet

Vous trouvez cette intégration utile ? Ajoutez une ⭐ au projet sur GitHub !

---

## ⚖️ Licence

Ce projet est distribué sous **licence MIT** ; voir le fichier [LICENSE](LICENSE) pour les details.

---

## ⚠️ Avertissement

*Cette intégration n'est pas officielle. Elle n'est ni affiliée à, ni approuvée, ou prise en charge par Home Assistant.*
