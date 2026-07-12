"""Constants for the Entity Exposer integration."""

DOMAIN = "entity_exposer"

CONF_TARGETS = "targets"
CONF_MANAGE_GOOGLE = "manage_google"
CONF_MANAGE_HOMEKIT = "manage_homekit"
CONF_HOMEKIT_ENTRIES = "homekit_entries"

TARGET_GOOGLE = "google"
TARGET_HOMEKIT = "homekit"

STORAGE_KEY = "entity_exposer.storage"
STORAGE_VERSION = 1

GOOGLE_ASSISTANT = "cloud.google_assistant"

PANEL_TITLE = "Entity Exposer"
PANEL_ICON = "mdi:export-variant"

SERVICE_SET_EXPOSURE = "set_exposure"
SERVICE_SYNC = "sync"

ATTR_ENTITY_IDS = "entity_ids"
ATTR_TARGETS = "targets"
ATTR_SHOULD_EXPOSE = "should_expose"
