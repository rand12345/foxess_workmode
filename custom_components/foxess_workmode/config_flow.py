"""Config flow for FoxESS Workmode Switcher."""
import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required("api_key"): str,
        vol.Required("device_sn"): str,
    }
)


class FoxESSConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for FoxESS Workmode Switcher."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        _LOGGER.debug("Config flow - async_step_user called")
        errors = {}

        if user_input is not None:
            _LOGGER.info("Config flow - Processing user input for device: %s", user_input.get("device_sn"))
            _LOGGER.debug("API key provided: %s", "Yes" if user_input.get("api_key") else "No")

            # Set unique ID based on device serial number
            try:
                await self.async_set_unique_id(user_input["device_sn"])
                self._abort_if_unique_id_configured()
                _LOGGER.info("Config flow - Creating entry for device: %s", user_input["device_sn"])
            except Exception as err:
                _LOGGER.error("Config flow - Error setting unique ID: %s", err, exc_info=True)
                errors["base"] = "unknown"

            if not errors:
                return self.async_create_entry(
                    title=f"FoxESS {user_input['device_sn']}",
                    data=user_input,
                )

        _LOGGER.debug("Config flow - Showing user form")
        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
