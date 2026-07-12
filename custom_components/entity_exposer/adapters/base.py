"""Base adapter for exposure targets."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from homeassistant.core import HomeAssistant


class ExposureAdapter(ABC):
    """Abstract adapter for a single exposure target."""

    target_id: str
    display_name: str

    @abstractmethod
    async def async_is_available(self, hass: HomeAssistant) -> bool:
        """Return whether this target can be managed."""

    @abstractmethod
    async def async_get_exposed(self, hass: HomeAssistant, entity_id: str) -> bool:
        """Return whether an entity is currently exposed."""

    @abstractmethod
    async def async_get_effective(
        self, hass: HomeAssistant, entity_id: str
    ) -> dict[str, Any]:
        """Return exposure details including explicit/default state."""

    @abstractmethod
    async def async_set_exposed(
        self,
        hass: HomeAssistant,
        entity_ids: list[str],
        should_expose: bool,
    ) -> None:
        """Set exposure for one or more entities."""

    @abstractmethod
    async def async_list_exposed(self, hass: HomeAssistant) -> dict[str, bool]:
        """Return exposure status for all relevant entities."""
