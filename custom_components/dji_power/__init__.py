"""The DJI Power Station integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DjiPowerApiClient
from .const import (
    CONF_API_URL,
    CONF_DEVICE_SN,
    CONF_LOCALE,
    CONF_USER_TOKEN,
    DEFAULT_API_URL,
    DEFAULT_LOCALE,
    DOMAIN,
)
from .coordinator import DjiPowerCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up DJI Power Station from a config entry."""
    session = async_get_clientsession(hass)
    api = DjiPowerApiClient(
        session,
        token=entry.data[CONF_USER_TOKEN],
        device_sn=entry.data[CONF_DEVICE_SN],
        api_url=entry.data.get(CONF_API_URL, DEFAULT_API_URL),
        locale=entry.data.get(CONF_LOCALE, DEFAULT_LOCALE),
    )
    coordinator = DjiPowerCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: DjiPowerCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload on options update."""
    await hass.config_entries.async_reload(entry.entry_id)
