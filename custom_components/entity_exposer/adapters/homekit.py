"""HomeKit exposure adapter."""

from __future__ import annotations

import logging
from fnmatch import fnmatch
from typing import Any

from homeassistant.components.homekit.const import DOMAIN as HOMEKIT_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ..const import TARGET_HOMEKIT
from .base import ExposureAdapter

_LOGGER = logging.getLogger(__name__)


def _entity_matches_filter(entity_id: str, domain: str, filter_config: dict) -> bool:
    """Evaluate whether an entity matches a HomeKit filter config."""
    include_domains = filter_config.get("include_domains") or []
    include_entities = filter_config.get("include_entities") or []
    include_globs = filter_config.get("include_entity_globs") or []
    exclude_domains = filter_config.get("exclude_domains") or []
    exclude_entities = filter_config.get("exclude_entities") or []
    exclude_globs = filter_config.get("exclude_entity_globs") or []

    if entity_id in exclude_entities:
        return False
    if domain in exclude_domains:
        return False
    for pattern in exclude_globs:
        if fnmatch(entity_id, pattern):
            return False

    has_include_rules = bool(include_domains or include_entities or include_globs)
    if not has_include_rules:
        return True

    if entity_id in include_entities:
        return True
    if domain in include_domains:
        return True
    for pattern in include_globs:
        if fnmatch(entity_id, pattern):
            return True

    return False


class HomeKitAdapter(ExposureAdapter):
    """Manage exposure via HomeKit config entry filters."""

    target_id = TARGET_HOMEKIT
    display_name = "HomeKit"

    def __init__(self, entry_ids: list[str] | None = None) -> None:
        """Initialize with optional managed HomeKit entry IDs."""
        self._entry_ids = entry_ids or []

    def update_entry_ids(self, entry_ids: list[str]) -> None:
        """Update which HomeKit bridges are managed."""
        self._entry_ids = entry_ids

    def _get_managed_entries(self, hass: HomeAssistant):
        """Return HomeKit config entries managed by this integration."""
        entries = hass.config_entries.async_entries(HOMEKIT_DOMAIN)
        if not self._entry_ids:
            return entries
        return [entry for entry in entries if entry.entry_id in self._entry_ids]

    async def async_is_available(self, hass: HomeAssistant) -> bool:
        """HomeKit management requires at least one HomeKit config entry."""
        return bool(self._get_managed_entries(hass))

    async def async_get_exposed(self, hass: HomeAssistant, entity_id: str) -> bool:
        """Return whether any managed HomeKit bridge exposes the entity."""
        entries = self._get_managed_entries(hass)
        if not entries:
            return False

        registry = er.async_get(hass)
        entry = registry.async_get(entity_id)
        domain = entity_id.split(".", 1)[0]

        for config_entry in entries:
            filter_config = config_entry.options.get("filter", {})
            if _entity_matches_filter(entity_id, domain, filter_config):
                return True
        return False

    async def async_get_effective(
        self, hass: HomeAssistant, entity_id: str
    ) -> dict[str, Any]:
        """Return HomeKit exposure details per managed bridge."""
        entries = self._get_managed_entries(hass)
        domain = entity_id.split(".", 1)[0]
        bridges: list[dict[str, Any]] = []

        for config_entry in entries:
            filter_config = config_entry.options.get("filter", {})
            exposed = _entity_matches_filter(entity_id, domain, filter_config)
            bridges.append(
                {
                    "entry_id": config_entry.entry_id,
                    "name": config_entry.title,
                    "exposed": exposed,
                }
            )

        return {
            "exposed": any(bridge["exposed"] for bridge in bridges),
            "source": "filter",
            "bridges": bridges,
        }

    async def async_set_exposed(
        self,
        hass: HomeAssistant,
        entity_ids: list[str],
        should_expose: bool,
    ) -> None:
        """Update HomeKit include/exclude entity lists."""
        entries = self._get_managed_entries(hass)
        if not entries:
            return

        for config_entry in entries:
            options = dict(config_entry.options)
            filter_config = dict(options.get("filter", {}))
            include_entities = list(filter_config.get("include_entities") or [])
            exclude_entities = list(filter_config.get("exclude_entities") or [])

            for entity_id in entity_ids:
                if should_expose:
                    if entity_id not in include_entities:
                        include_entities.append(entity_id)
                    if entity_id in exclude_entities:
                        exclude_entities.remove(entity_id)
                else:
                    if entity_id in include_entities:
                        include_entities.remove(entity_id)
                    if entity_id not in exclude_entities:
                        exclude_entities.append(entity_id)

            filter_config["include_entities"] = include_entities
            filter_config["exclude_entities"] = exclude_entities
            options["filter"] = filter_config

            # HomeKit registers an update listener that reloads on options change.
            # Calling async_reload here as well causes double-reload / FAILED_UNLOAD.
            hass.config_entries.async_update_entry(config_entry, options=options)
            _LOGGER.debug(
                "Updated HomeKit filter for %s; reload handled by update listener",
                config_entry.entry_id,
            )

    async def async_list_exposed(self, hass: HomeAssistant) -> dict[str, bool]:
        """Return HomeKit exposure for all entities."""
        registry = er.async_get(hass)
        result: dict[str, bool] = {}
        for entry in registry.entities.values():
            if entry.disabled_by is not None:
                continue
            result[entry.entity_id] = await self.async_get_exposed(
                hass, entry.entity_id
            )
        return result

    def async_get_bridges(self, hass: HomeAssistant) -> list[dict[str, str]]:
        """Return managed HomeKit bridge metadata."""
        return [
            {"entry_id": entry.entry_id, "title": entry.title}
            for entry in self._get_managed_entries(hass)
        ]
