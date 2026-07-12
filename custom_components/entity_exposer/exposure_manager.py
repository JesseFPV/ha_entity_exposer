"""Central exposure manager."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from .adapters.base import ExposureAdapter
from .adapters.google import GoogleAdapter
from .adapters.homekit import HomeKitAdapter
from .const import (
    CONF_HOMEKIT_ENTRIES,
    CONF_MANAGE_GOOGLE,
    CONF_MANAGE_HOMEKIT,
    DOMAIN,
    STORAGE_KEY,
    STORAGE_VERSION,
    TARGET_GOOGLE,
    TARGET_HOMEKIT,
)

_LOGGER = logging.getLogger(__name__)


class ExposureManager:
    """Coordinates exposure state across external service adapters."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the exposure manager."""
        self.hass = hass
        self.entry_id = entry_id
        self._store = Store(
            hass,
            STORAGE_VERSION,
            STORAGE_KEY,
            private=True,
        )
        self._data: dict[str, Any] = {}
        self._adapters: dict[str, ExposureAdapter] = {}

    async def async_load(self) -> None:
        """Load persisted configuration."""
        stored = await self._store.async_load()
        self._data = stored or {}
        self._setup_adapters()

    @callback
    def _setup_adapters(self) -> None:
        """Create adapters based on stored options."""
        self._adapters = {}

        if self._data.get(CONF_MANAGE_GOOGLE):
            self._adapters[TARGET_GOOGLE] = GoogleAdapter()

        if self._data.get(CONF_MANAGE_HOMEKIT):
            self._adapters[TARGET_HOMEKIT] = HomeKitAdapter(
                self._data.get(CONF_HOMEKIT_ENTRIES, [])
            )

    async def async_save(self) -> None:
        """Persist configuration."""
        await self._store.async_save(self._data)

    def get_options(self) -> dict[str, Any]:
        """Return current manager options."""
        return dict(self._data)

    def get_adapters(self) -> dict[str, ExposureAdapter]:
        """Return active adapters."""
        return self._adapters

    async def async_update_options(self, options: dict[str, Any]) -> None:
        """Update manager options and rebuild adapters."""
        self._data.update(options)
        self._setup_adapters()
        await self.async_save()

    async def async_get_entity_overview(self) -> list[dict[str, Any]]:
        """Build a full entity exposure overview."""
        registry = er.async_get(hass := self.hass)
        area_registry = ar.async_get(hass)
        device_registry = dr.async_get(hass)

        entities: list[dict[str, Any]] = []

        for entity_entry in registry.entities.values():
            if entity_entry.hidden or entity_entry.disabled_by is not None:
                continue

            entity_id = entity_entry.entity_id
            domain = entity_id.split(".", 1)[0]
            area_name = None
            device_name = None

            if entity_entry.area_id:
                area = area_registry.async_get_area(entity_entry.area_id)
                area_name = area.name if area else None
            elif entity_entry.device_id:
                device = device_registry.async_get(entity_entry.device_id)
                if device and device.area_id:
                    area = area_registry.async_get_area(device.area_id)
                    area_name = area.name if area else None

            if entity_entry.device_id:
                device = device_registry.async_get(entity_entry.device_id)
                device_name = device.name_by_user or (device.name if device else None)

            state = hass.states.get(entity_id)
            friendly_name = (
                entity_entry.name
                or entity_entry.original_name
                or (state.attributes.get("friendly_name") if state else None)
                or entity_id
            )

            targets: dict[str, Any] = {}
            for target_id, adapter in self._adapters.items():
                available = await adapter.async_is_available(hass)
                if not available:
                    targets[target_id] = {
                        "available": False,
                        "display_name": adapter.display_name,
                        "exposed": None,
                    }
                    continue

                effective = await adapter.async_get_effective(hass, entity_id)
                targets[target_id] = {
                    "available": True,
                    "display_name": adapter.display_name,
                    "exposed": effective.get("exposed"),
                    "source": effective.get("source"),
                    "details": effective,
                }

            entities.append(
                {
                    "entity_id": entity_id,
                    "friendly_name": friendly_name,
                    "domain": domain,
                    "area": area_name,
                    "device": device_name,
                    "targets": targets,
                }
            )

        entities.sort(key=lambda item: (item["area"] or "", item["friendly_name"]))
        return entities

    async def async_set_exposure(
        self,
        entity_ids: list[str],
        targets: list[str],
        should_expose: bool,
    ) -> None:
        """Set exposure on selected targets."""
        for target_id in targets:
            adapter = self._adapters.get(target_id)
            if adapter is None:
                _LOGGER.warning("Unknown or disabled target: %s", target_id)
                continue
            if not await adapter.async_is_available(self.hass):
                _LOGGER.warning("Target unavailable: %s", target_id)
                continue
            await adapter.async_set_exposed(self.hass, entity_ids, should_expose)

    async def async_get_targets_status(self) -> list[dict[str, Any]]:
        """Return availability status for configured targets."""
        result: list[dict[str, Any]] = []
        for target_id, adapter in self._adapters.items():
            available = await adapter.async_is_available(self.hass)
            item: dict[str, Any] = {
                "id": target_id,
                "display_name": adapter.display_name,
                "available": available,
            }
            if target_id == TARGET_GOOGLE and isinstance(adapter, GoogleAdapter):
                item["backend"] = adapter.get_backend_label(self.hass)
            if target_id == TARGET_HOMEKIT and isinstance(adapter, HomeKitAdapter):
                item["bridges"] = adapter.async_get_bridges(self.hass)
            result.append(item)
        return result


def get_manager(hass: HomeAssistant) -> ExposureManager | None:
    """Return the active exposure manager, if any."""
    domain_data = hass.data.get(DOMAIN)
    if not domain_data:
        return None
    for key, value in domain_data.items():
        if not key.startswith("_") and isinstance(value, ExposureManager):
            return value
    return None
