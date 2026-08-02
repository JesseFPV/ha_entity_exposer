"""Google Home exposure adapter (self-hosted and Nabu Casa)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, split_entity_id
from homeassistant.helpers import entity_registry as er

from ..const import GOOGLE_ASSISTANT, TARGET_GOOGLE
from .base import ExposureAdapter

_LOGGER = logging.getLogger(__name__)

GA_DOMAIN = "google_assistant"
GA_CONF_ENTITY_CONFIG = "entity_config"
GA_CONF_EXPOSE = "expose"
GA_CONF_EXPOSE_BY_DEFAULT = "expose_by_default"
GA_CONF_EXPOSED_DOMAINS = "exposed_domains"
GA_DEFAULT_EXPOSED_DOMAINS = [
    "alarm_control_panel",
    "binary_sensor",
    "climate",
    "cover",
    "event",
    "fan",
    "group",
    "humidifier",
    "input_boolean",
    "input_select",
    "lawn_mower",
    "light",
    "lock",
    "media_player",
    "scene",
    "script",
    "select",
    "sensor",
    "switch",
    "vacuum",
    "valve",
    "water_heater",
]


def _local_should_expose(config: dict[str, Any], hass: HomeAssistant, entity_id: str) -> bool:
    """Mirror GoogleConfig.should_expose for self-hosted setups."""
    expose_by_default = config.get(GA_CONF_EXPOSE_BY_DEFAULT, True)
    exposed_domains = config.get(GA_CONF_EXPOSED_DOMAINS, GA_DEFAULT_EXPOSED_DOMAINS)
    entity_config = config.get(GA_CONF_ENTITY_CONFIG, {})

    registry = er.async_get(hass)
    registry_entry = registry.async_get(entity_id)
    if registry_entry:
        auxiliary_entity = (
            registry_entry.entity_category is not None
            or registry_entry.hidden_by is not None
        )
    else:
        auxiliary_entity = False

    explicit_expose = entity_config.get(entity_id, {}).get(GA_CONF_EXPOSE)
    domain_exposed_by_default = (
        expose_by_default and split_entity_id(entity_id)[0] in exposed_domains
    )
    entity_exposed_by_default = domain_exposed_by_default and not auxiliary_entity
    is_default_exposed = entity_exposed_by_default and explicit_expose is not False

    return is_default_exposed or explicit_expose is True


class GoogleAdapter(ExposureAdapter):
    """Manage Google Home exposure via self-hosted or Nabu Casa backends."""

    target_id = TARGET_GOOGLE
    display_name = "Google Home"

    def _mode(self, hass: HomeAssistant) -> str | None:
        """Return active Google backend mode."""
        if GA_DOMAIN in hass.config.components:
            return "local"
        if "cloud" in hass.config.components:
            return "cloud"
        return None

    def _local_configs(self, hass: HomeAssistant) -> list[dict[str, Any]]:
        """Return self-hosted Google Assistant config dicts."""
        configs: list[dict[str, Any]] = []
        for entry in hass.config_entries.async_entries(GA_DOMAIN):
            configs.append(dict(entry.data))
        if configs:
            return configs

        yaml_config = hass.config.get(GA_DOMAIN)
        if yaml_config:
            if isinstance(yaml_config, list):
                return [dict(item) for item in yaml_config]
            return [dict(yaml_config)]
        return []

    def _local_config_entries(self, hass: HomeAssistant):
        """Return editable Google Assistant config entries."""
        return hass.config_entries.async_entries(GA_DOMAIN)

    async def async_is_available(self, hass: HomeAssistant) -> bool:
        """Return whether a supported Google backend is available."""
        return self._mode(hass) is not None

    async def async_get_exposed(self, hass: HomeAssistant, entity_id: str) -> bool:
        """Return effective Google exposure for an entity."""
        mode = self._mode(hass)
        if mode == "local":
            return any(
                _local_should_expose(config, hass, entity_id)
                for config in self._local_configs(hass)
            )

        if mode == "cloud":
            from homeassistant.components.homeassistant.exposed_entities import (
                async_should_expose,
            )

            return async_should_expose(hass, GOOGLE_ASSISTANT, entity_id)

        return False

    async def async_get_effective(
        self, hass: HomeAssistant, entity_id: str
    ) -> dict[str, Any]:
        """Return Google exposure with backend metadata."""
        mode = self._mode(hass)
        exposed = await self.async_get_exposed(hass, entity_id)

        if mode == "local":
            configs = self._local_configs(hass)
            explicit = None
            for config in configs:
                entity_config = config.get(GA_CONF_ENTITY_CONFIG, {}).get(entity_id, {})
                if GA_CONF_EXPOSE in entity_config:
                    explicit = entity_config[GA_CONF_EXPOSE]
                    break

            return {
                "exposed": exposed,
                "source": "explicit" if explicit is not None else "default",
                "explicit": explicit,
                "backend": "local",
            }

        if mode == "cloud":
            from homeassistant.components.homeassistant.exposed_entities import (
                async_get_assistant_settings,
            )

            settings = async_get_assistant_settings(hass, GOOGLE_ASSISTANT, entity_id)
            if settings is None:
                return {
                    "exposed": exposed,
                    "source": "default",
                    "explicit": None,
                    "backend": "cloud",
                }
            return {
                "exposed": exposed,
                "source": "explicit",
                "explicit": settings.get("should_expose"),
                "backend": "cloud",
            }

        return {"exposed": False, "source": "unavailable", "explicit": None}

    async def async_set_exposed(
        self,
        hass: HomeAssistant,
        entity_ids: list[str],
        should_expose: bool,
    ) -> None:
        """Set Google exposure on the active backend."""
        mode = self._mode(hass)
        if mode == "local":
            await self._async_set_local_exposed(hass, entity_ids, should_expose)
            return

        if mode == "cloud":
            from homeassistant.components.homeassistant.exposed_entities import (
                async_expose_entity,
            )

            for entity_id in entity_ids:
                await async_expose_entity(
                    hass, GOOGLE_ASSISTANT, entity_id, should_expose
                )

    async def _async_set_local_exposed(
        self,
        hass: HomeAssistant,
        entity_ids: list[str],
        should_expose: bool,
    ) -> None:
        """Update self-hosted Google Assistant entity_config."""
        entries = self._local_config_entries(hass)
        if not entries:
            raise RuntimeError(
                "Self-hosted Google Assistant has no config entry; "
                "update configuration.yaml manually."
            )

        for entry in entries:
            data = dict(entry.data)
            entity_config = dict(data.get(GA_CONF_ENTITY_CONFIG, {}))

            for entity_id in entity_ids:
                current = dict(entity_config.get(entity_id, {}))
                current[GA_CONF_EXPOSE] = should_expose
                entity_config[entity_id] = current

            data[GA_CONF_ENTITY_CONFIG] = entity_config
            hass.config_entries.async_update_entry(entry, data=data)
            # Prefer live config mutation over reload: google_assistant has no
            # update listener, and reload often fails with FAILED_UNLOAD.
            if not self._sync_live_config(entry, entity_config):
                await self._async_safe_reload(hass, entry)

        if hass.services.has_service(GA_DOMAIN, "request_sync"):
            await hass.services.async_call(GA_DOMAIN, "request_sync")

    @staticmethod
    def _sync_live_config(entry, entity_config: dict[str, Any]) -> bool:
        """Apply entity_config to the running GoogleConfig without a full reload."""
        google_config = getattr(entry, "runtime_data", None)
        if google_config is None:
            return False
        live_config = getattr(google_config, "_config", None)
        if not isinstance(live_config, dict):
            return False
        live_config[GA_CONF_ENTITY_CONFIG] = entity_config
        return True

    @staticmethod
    async def _async_safe_reload(hass: HomeAssistant, entry) -> None:
        """Reload only when safe; never fail the expose/hide action on reload errors."""
        if entry.state == ConfigEntryState.FAILED_UNLOAD:
            _LOGGER.warning(
                "Skipping Google Assistant reload for %s; entry is in FAILED_UNLOAD. "
                "Exposure changes were saved; restart Home Assistant to apply them live.",
                entry.entry_id,
            )
            return
        if entry.state != ConfigEntryState.LOADED:
            _LOGGER.debug(
                "Skipping Google Assistant reload for %s; state is %s",
                entry.entry_id,
                entry.state,
            )
            return
        try:
            await hass.config_entries.async_reload(entry.entry_id)
        except Exception as err:  # noqa: BLE001 - surface soft failure only
            _LOGGER.warning(
                "Could not reload Google Assistant entry %s after exposure update: %s. "
                "Changes are saved; restart Home Assistant if Google does not pick them up.",
                entry.entry_id,
                err,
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

    def get_backend_label(self, hass: HomeAssistant) -> str:
        """Return a human-readable backend label."""
        mode = self._mode(hass)
        if mode == "local":
            return "Self-hosted"
        if mode == "cloud":
            return "Nabu Casa"
        return "Unavailable"
