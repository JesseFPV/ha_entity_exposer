"""Entity Exposer integration setup."""

from __future__ import annotations

import logging
import os

import voluptuous as vol

from homeassistant.components import panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    ATTR_ENTITY_IDS,
    ATTR_SHOULD_EXPOSE,
    ATTR_TARGETS,
    CONF_HOMEKIT_ENTRIES,
    CONF_MANAGE_GOOGLE,
    CONF_MANAGE_HOMEKIT,
    DOMAIN,
    PANEL_ICON,
    PANEL_TITLE,
    SERVICE_SET_EXPOSURE,
    SERVICE_SYNC,
    TARGET_GOOGLE,
    TARGET_HOMEKIT,
)
from .exposure_manager import ExposureManager
from .websocket_api import async_register_websocket_handlers

_LOGGER = logging.getLogger(__name__)

PANEL_URL = f"/{DOMAIN}_panel"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Entity Exposer from a config entry."""
    manager = ExposureManager(hass, entry.entry_id)
    await manager.async_load()
    await manager.async_update_options(dict(entry.data))

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = manager

    async_register_websocket_handlers(hass)
    await _async_register_panel(hass)

    async def handle_set_exposure(call: ServiceCall) -> None:
        await manager.async_set_exposure(
            call.data[ATTR_ENTITY_IDS],
            call.data[ATTR_TARGETS],
            call.data[ATTR_SHOULD_EXPOSE],
        )

    async def handle_sync(call: ServiceCall) -> None:
        _LOGGER.info("Entity Exposer sync requested (no-op: changes apply immediately)")

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_EXPOSURE,
        handle_set_exposure,
        schema=vol.Schema(
            {
                vol.Required(ATTR_ENTITY_IDS): cv.entity_ids,
                vol.Required(ATTR_TARGETS): vol.All(cv.ensure_list, [cv.string]),
                vol.Required(ATTR_SHOULD_EXPOSE): cv.boolean,
            }
        ),
    )
    hass.services.async_register(DOMAIN, SERVICE_SYNC, handle_sync)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload Entity Exposer."""
    hass.data[DOMAIN].pop(entry.entry_id, None)
    if not hass.data[DOMAIN]:
        hass.services.async_remove(DOMAIN, SERVICE_SET_EXPOSURE)
        hass.services.async_remove(DOMAIN, SERVICE_SYNC)
        hass.data.pop(DOMAIN)
    return True


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Register the sidebar panel."""
    if hass.data.get(DOMAIN, {}).get("_panel_registered"):
        return

    panel_path = os.path.join(os.path.dirname(__file__), "frontend")
    await hass.http.async_register_static_paths(
        [StaticPathConfig(PANEL_URL, panel_path, cache_headers=False)]
    )

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="entity-exposer-panel",
        frontend_url_path=DOMAIN,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{PANEL_URL}/entity-exposer-panel.js",
        embed_iframe=False,
        require_admin=True,
        config={
            "targets": {
                TARGET_GOOGLE: {"id": TARGET_GOOGLE, "label": "Google Home"},
                TARGET_HOMEKIT: {"id": TARGET_HOMEKIT, "label": "HomeKit"},
            }
        },
    )

    hass.data.setdefault(DOMAIN, {})["_panel_registered"] = True
