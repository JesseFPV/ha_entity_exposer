# Entity Exposer

<p align="center">
  <img src="images/icon@2x.png" alt="Entity Exposer" width="128" height="128">
</p>

<p align="center">
  <strong>One place to manage which Home Assistant entities are exposed to Google Home and HomeKit.</strong>
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge" alt="HACS"></a>
  <a href="https://github.com/JesseFPV/ha_entity_exposer/releases"><img src="https://img.shields.io/github/v/release/JesseFPV/ha_entity_exposer?style=for-the-badge" alt="Release"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2024.1%2B-41BDF5.svg?style=for-the-badge" alt="Home Assistant"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/JesseFPV/ha_entity_exposer?style=for-the-badge" alt="License"></a>
</p>

---

Home Assistant stores exposure settings separately per integration. That usually means jumping between Google Assistant settings, HomeKit filters, and voice-assistant screens.

**Entity Exposer** adds a dedicated sidebar panel so you can search, filter, sort, and expose or hide entities for every supported target from one screen.

## Features

- **Unified panel** in the Home Assistant sidebar (admin only)
- **Google Home** support for self-hosted Google Assistant and Nabu Casa
- **HomeKit** support via bridge include/exclude filters
- **Search & filters** by domain, area, and exposure status
- **Sorting** by name, area, domain, or exposure
- **Bulk actions** to expose or hide many entities at once
- **Optimistic UI** — no page jump or lost scroll position while toggling
- **Services** for automations and scripts

## Supported targets

| Target          | How it works                                            | Requirement                                    |
| --------------- | ------------------------------------------------------- | ---------------------------------------------- |
| **Google Home** | Self-hosted `entity_config`, or Nabu Casa expose API    | `google_assistant` **or** Home Assistant Cloud |
| **HomeKit**     | Bridge filter (`include_entities` / `exclude_entities`) | HomeKit Bridge / Accessory                     |

### Notes & limitations

- **Google (self-hosted):** updates are written to the Google Assistant config entry and applied live when possible.
- **Google (Nabu Casa):** uses Home Assistant’s Voice Assistants expose system.
- **Google (YAML-only, no config entry):** read-only in the panel; edit `configuration.yaml` manually.
- **HomeKit:** Entity Exposer updates include/exclude lists. Existing domain/glob filters stay active.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=JesseFPV&repository=ha_entity_exposer&category=integration)

1. In HACS go to **Integrations** → menu (**⋮**) → **Custom repositories**
2. Add `https://github.com/JesseFPV/ha_entity_exposer` as category **Integration**
3. Search for **Entity Exposer** and install it
4. Restart Home Assistant
5. Go to **Settings → Devices & services → Add integration** → **Entity Exposer**

### Manual

1. Copy `custom_components/entity_exposer` into your Home Assistant `custom_components` folder
2. Restart Home Assistant
3. Add the **Entity Exposer** integration

## Getting started

1. During setup, choose which targets to manage (**Google Home** / **HomeKit**)
2. Optionally select which HomeKit bridge(s) to manage
3. Open **Entity Exposer** in the sidebar
4. Filter, select, and expose or hide entities

## Services

### `entity_exposer.set_exposure`

Expose or hide one or more entities on selected targets.

```yaml
service: entity_exposer.set_exposure
data:
  entity_ids:
    - light.living_room
    - switch.lamp
  targets:
    - google
    - homekit
  should_expose: true
```

### `entity_exposer.sync`

Changes apply immediately. This service is reserved for future sync workflows.

## Architecture

```text
Entity Exposer panel
        │
        ▼
ExposureManager
   ├── GoogleAdapter  → self-hosted entity_config or Nabu Casa expose API
   └── HomeKitAdapter → HomeKit config entry filter
```

## Roadmap

- Alexa (Nabu Casa)
- Assist exposure management
- Labels as source of truth (for example `expose:google`)
- Rules based on area / domain / label

## Support

- Issues: [GitHub Issues](https://github.com/JesseFPV/ha_entity_exposer/issues)
- Discussions / feature requests welcome via issues

If something breaks after an update, include your Home Assistant version, whether you use Google self-hosted / Nabu Casa / HomeKit, and relevant log lines from **Settings → System → Logs**.

## License

MIT — see [LICENSE](LICENSE).
