"""Config flow for the DJI Power Station integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DjiPowerApiClient, DjiPowerApiError, DjiPowerAuthError
from .const import (
    CONF_API_URL,
    CONF_DEVICE_NAME,
    CONF_DEVICE_SN,
    CONF_LOCALE,
    CONF_USER_TOKEN,
    DEFAULT_API_URL,
    DEFAULT_DEVICE_NAME,
    DEFAULT_LOCALE,
    DOMAIN,
)


class DjiPowerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the DJI Power config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            sn = user_input[CONF_DEVICE_SN].strip()
            await self.async_set_unique_id(sn)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            api = DjiPowerApiClient(
                session,
                token=user_input[CONF_USER_TOKEN].strip(),
                device_sn=sn,
                api_url=user_input.get(CONF_API_URL, DEFAULT_API_URL).strip(),
                locale=user_input.get(CONF_LOCALE, DEFAULT_LOCALE).strip(),
            )
            try:
                await api.async_get_settings()
            except DjiPowerAuthError:
                errors["base"] = "invalid_auth"
            except DjiPowerApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=user_input.get(CONF_DEVICE_NAME) or DEFAULT_DEVICE_NAME,
                    data={
                        CONF_USER_TOKEN: user_input[CONF_USER_TOKEN].strip(),
                        CONF_DEVICE_SN: sn,
                        CONF_DEVICE_NAME: user_input.get(CONF_DEVICE_NAME)
                        or DEFAULT_DEVICE_NAME,
                        CONF_LOCALE: user_input.get(CONF_LOCALE, DEFAULT_LOCALE).strip(),
                        CONF_API_URL: user_input.get(CONF_API_URL, DEFAULT_API_URL).strip(),
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_USER_TOKEN): str,
                vol.Required(CONF_DEVICE_SN): str,
                vol.Optional(CONF_DEVICE_NAME, default=DEFAULT_DEVICE_NAME): str,
                vol.Optional(CONF_LOCALE, default=DEFAULT_LOCALE): str,
                vol.Optional(CONF_API_URL, default=DEFAULT_API_URL): str,
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )
