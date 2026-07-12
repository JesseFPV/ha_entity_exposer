"""WebSocket API for the Entity Exposer panel."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, TARGET_GOOGLE, TARGET_HOMEKIT
from .exposure_manager import get_manager


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/list"})
@websocket_api.async_response
async def ws_list_entities(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
) -> None:
    """Return entity exposure overview."""
    manager = get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Entity Exposer is not loaded")
        return

    entities = await manager.async_get_entity_overview()
    targets = await manager.async_get_targets_status()
    connection.send_result(
        msg["id"],
        {
            "entities": entities,
            "targets": targets,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set",
        vol.Required("entity_ids"): [str],
        vol.Required("targets"): [str],
        vol.Required("should_expose"): bool,
    }
)
@websocket_api.async_response
async def ws_set_exposure(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
) -> None:
    """Set exposure for entities on selected targets."""
    manager = get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Entity Exposer is not loaded")
        return

    await manager.async_set_exposure(
        msg["entity_ids"],
        msg["targets"],
        msg["should_expose"],
    )
    connection.send_result(msg["id"], {"success": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/targets"})
@websocket_api.async_response
async def ws_get_targets(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
) -> None:
    """Return configured target status."""
    manager = get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Entity Exposer is not loaded")
        return

    targets = await manager.async_get_targets_status()
    connection.send_result(msg["id"], {"targets": targets})


@callback
def async_register_websocket_handlers(hass: HomeAssistant) -> None:
    """Register websocket commands."""
    websocket_api.async_register_command(hass, ws_list_entities)
    websocket_api.async_register_command(hass, ws_set_exposure)
    websocket_api.async_register_command(hass, ws_get_targets)
