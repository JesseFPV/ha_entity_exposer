"""Config flow for Entity Exposer."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import (
    CONF_HOMEKIT_ENTRIES,
    CONF_MANAGE_GOOGLE,
    CONF_MANAGE_HOMEKIT,
    DOMAIN,
)

HOMEKIT_DOMAIN = "homekit"
_LOGGER = logging.getLogger(__name__)


class EntityExposerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Entity Exposer."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize config flow."""
        self._options: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._options.update(user_input)
            if user_input.get(CONF_MANAGE_HOMEKIT):
                return await self.async_step_homekit()
            return await self._create_entry()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MANAGE_GOOGLE, default=True): BooleanSelector(),
                    vol.Required(CONF_MANAGE_HOMEKIT, default=True): BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_homekit(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Select HomeKit bridges to manage."""
        if user_input is not None:
            homekit_entries = user_input.get(CONF_HOMEKIT_ENTRIES, [])
            if isinstance(homekit_entries, str):
                homekit_entries = [homekit_entries]
            self._options[CONF_HOMEKIT_ENTRIES] = homekit_entries
            return await self._create_entry()

        try:
            homekit_entries = self.hass.config_entries.async_entries(HOMEKIT_DOMAIN)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Failed to load HomeKit config entries")
            return self.async_abort(reason="homekit_unavailable")

        if not homekit_entries:
            self._options[CONF_HOMEKIT_ENTRIES] = []
            return await self._create_entry()

        options = [
            SelectOptionDict(value=entry.entry_id, label=entry.title)
            for entry in homekit_entries
        ]

        return self.async_show_form(
            step_id="homekit",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_HOMEKIT_ENTRIES,
                        default=[entry.entry_id for entry in homekit_entries],
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode="list",
                        )
                    ),
                }
            ),
        )

    async def _create_entry(self) -> ConfigFlowResult:
        """Create the config entry."""
        self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if CONF_HOMEKIT_ENTRIES not in self._options:
            self._options[CONF_HOMEKIT_ENTRIES] = []

        return self.async_create_entry(title="Entity Exposer", data=self._options)
