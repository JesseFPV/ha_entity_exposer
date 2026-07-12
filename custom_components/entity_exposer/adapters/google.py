"""Google Home / Nabu Casa Cloud exposure adapter."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ..const import GOOGLE_ASSISTANT, TARGET_GOOGLE
from .base import ExposureAdapter


class GoogleCloudAdapter(ExposureAdapter):
    """Manage exposure via the unified voice assistant system."""

    target_id = TARGET_GOOGLE
    display_name = "Google Home"

    async def async_is_available(self, hass: HomeAssistant) -> bool:
        """Google Cloud exposure requires Nabu Casa cloud integration."""
        return "cloud" in hass.config.components

    async def async_get_exposed(self, hass: HomeAssistant, entity_id: str) -> bool:
        """Return effective Google exposure for an entity."""
        from homeassistant.components.homeassistant.exposed_entities import (
            async_should_expose,
        )

        return async_should_expose(hass, GOOGLE_ASSISTANT, entity_id)

    async def async_get_effective(
        self, hass: HomeAssistant, entity_id: str
    ) -> dict[str, Any]:
        """Return Google exposure with explicit/default metadata."""
        from homeassistant.components.homeassistant.exposed_entities import (
            async_get_assistant_settings,
            async_should_expose,
        )

        settings = async_get_assistant_settings(hass, GOOGLE_ASSISTANT, entity_id)
        exposed = async_should_expose(hass, GOOGLE_ASSISTANT, entity_id)

        if settings is None:
            return {
                "exposed": exposed,
                "source": "default",
                "explicit": None,
            }

        return {
            "exposed": exposed,
            "source": "explicit",
            "explicit": settings.get("should_expose"),
        }

    async def async_set_exposed(
        self,
        hass: HomeAssistant,
        entity_ids: list[str],
        should_expose: bool,
    ) -> None:
        """Set Google exposure via the core expose API."""
        from homeassistant.components.homeassistant.exposed_entities import (
            async_expose_entity,
        )

        for entity_id in entity_ids:
            await async_expose_entity(
                hass, GOOGLE_ASSISTANT, entity_id, should_expose
            )

    async def async_list_exposed(self, hass: HomeAssistant) -> dict[str, bool]:
        """Return Google exposure for all entities."""
        registry = er.async_get(hass)
        result: dict[str, bool] = {}
        for entry in registry.entities.values():
            if entry.disabled_by is not None:
                continue
            result[entry.entity_id] = await self.async_get_exposed(hass, entry.entity_id)
        return result
