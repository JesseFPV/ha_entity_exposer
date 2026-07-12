# Entity Exposer

Centraal beheer voor welke Home Assistant entities exposed worden naar externe diensten — beginnend met **Google Home (Nabu Casa)** en **HomeKit**.

Home Assistant heeft per integratie eigen instellingen voor entity exposure. Entity Exposer geeft je één overzichtelijk panel om alles te zien en te wijzigen.

## Functies

- Sidebar-panel met zoek-, domein- en ruimtefilters
- Per entity zien of deze exposed is naar Google Home en HomeKit
- Individueel of bulk exposen/verbergen
- Services voor automatiseringen

## Ondersteunde doelen

| Doel            | Mechanisme                                                            | Vereiste                                             |
| --------------- | --------------------------------------------------------------------- | ---------------------------------------------------- |
| **Google Home** | Self-hosted (`entity_config`) of Nabu Casa (`cloud.google_assistant`) | `google_assistant` integratie **of** Nabu Casa Cloud |
| HomeKit         | HomeKit bridge filter (`include_entities` / `exclude_entities`)       | HomeKit integratie                                   |

### Belangrijke beperkingen

- **Google (zelf-gehost)** werkt via `entity_config` in de `google_assistant` integratie. Entity Exposer past dit automatisch aan (config entry) en triggert een sync.
- **Google (Nabu Casa)** gebruikt het Voice Assistants expose-systeem.
- **Google (alleen YAML zonder config entry)** is read-only — wijzigingen moeten handmatig in `configuration.yaml`.
- **HomeKit** werkt via filterregels. Entity Exposer voegt entities toe aan `include_entities` of `exclude_entities` en herlaadt de bridge. Bestaande domein/glob-filters blijven actief.

## Installatie

### HACS (aanbevolen)

1. Open HACS → **Integrations** → menu (⋮) → **Custom repositories**
2. Voeg toe: `https://github.com/JesseFPV/ha_entity_exposer` — categorie **Integration**
3. Zoek **Entity Exposer** in HACS en installeer
4. Herstart Home Assistant
5. Ga naar **Instellingen → Apparaten & diensten → Integratie toevoegen** → zoek **Entity Exposer**

### Handmatig

Kopieer de map `custom_components/entity_exposer` naar je Home Assistant `custom_components` directory en herstart.

## Gebruik

Na installatie verschijnt **Entity Exposer** in de sidebar (admin-only).

1. Kies bij setup welke doelen je wilt beheren (Google / HomeKit).
2. Selecteer optioneel welke HomeKit-bridge(s) je wilt beheren.
3. Open het panel om entities te filteren, selecteren en exposen/verbergen.

## Services

### `entity_exposer.set_exposure`

```yaml
service: entity_exposer.set_exposure
data:
  entity_ids:
    - light.woonkamer
    - switch.lamp
  targets:
    - google
    - homekit
  should_expose: true
```

### `entity_exposer.sync`

Wijzigingen worden direct toegepast; deze service is beschikbaar voor toekomstige sync-scenario's.

## Architectuur

```
Entity Exposer panel
        │
        ▼
ExposureManager
   ├── GoogleCloudAdapter → homeassistant.exposed_entities
   └── HomeKitAdapter     → homekit config entry filter
```

## Roadmap

- Alexa (Nabu Casa)
- Assist exposure
- Labels als bron van waarheid ("expose:google")
- Regels op basis van area/domein
- Self-hosted Google Assistant (YAML)

## Licentie

MIT
