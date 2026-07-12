# Entity Exposer

Central management for which Home Assistant entities are exposed to external services — starting with **Google Home** and **HomeKit**.

Home Assistant stores entity exposure settings separately per integration. Entity Exposer gives you one panel to view and manage everything.

## Features

- Sidebar panel with search, domain, and area filters
- See per entity whether it is exposed to Google Home and HomeKit
- Expose or hide entities individually or in bulk
- Services for automations

## Supported targets

| Target          | Mechanism                                                             | Requirement                                           |
| --------------- | --------------------------------------------------------------------- | ----------------------------------------------------- |
| **Google Home** | Self-hosted (`entity_config`) or Nabu Casa (`cloud.google_assistant`) | `google_assistant` integration **or** Nabu Casa Cloud |
| **HomeKit**     | HomeKit bridge filter (`include_entities` / `exclude_entities`)       | HomeKit integration                                   |

### Important limitations

- **Google (self-hosted)** uses `entity_config` in the `google_assistant` integration. Entity Exposer updates this automatically (config entry) and triggers a sync.
- **Google (Nabu Casa)** uses the Voice Assistants expose system.
- **Google (YAML-only without config entry)** is read-only — changes must be made manually in `configuration.yaml`.
- **HomeKit** works via filter rules. Entity Exposer adds entities to `include_entities` or `exclude_entities` and reloads the bridge. Existing domain/glob filters remain active.

## Installation

### HACS (recommended)

1. Open HACS → **Integrations** → menu (⋮) → **Custom repositories**
2. Add: `https://github.com/JesseFPV/ha_entity_exposer` — category **Integration**
3. Search for **Entity Exposer** in HACS and install
4. Restart Home Assistant
5. Go to **Settings → Devices & services → Add integration** → search for **Entity Exposer**

### Manual

Copy the `custom_components/entity_exposer` folder to your Home Assistant `custom_components` directory and restart.

## Usage

After installation, **Entity Exposer** appears in the sidebar (admin only).

1. During setup, choose which targets you want to manage (Google / HomeKit).
2. Optionally select which HomeKit bridge(s) to manage.
3. Open the panel to filter, select, and expose or hide entities.

## Services

### `entity_exposer.set_exposure`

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

Changes are applied immediately; this service is available for future sync scenarios.

## Architecture

```
Entity Exposer panel
        │
        ▼
ExposureManager
   ├── GoogleAdapter  → self-hosted entity_config or Nabu Casa expose API
   └── HomeKitAdapter → homekit config entry filter
```

## Roadmap

- Alexa (Nabu Casa)
- Assist exposure
- Labels as source of truth ("expose:google")
- Rules based on area/domain

## License

MIT
