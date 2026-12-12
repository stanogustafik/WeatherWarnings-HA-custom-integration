"""Integrácia meteorologických výstrah SHMÚ pre okresy Slovenska."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ShmuClient
from .const import DOMAIN
from .coordinator import ShmuConfigEntry, ShmuCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


def _get_client(hass: HomeAssistant) -> ShmuClient:
    """Jeden zdieľaný klient (a cache) pre všetky okresy."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if "client" not in domain_data:
        domain_data["client"] = ShmuClient(async_get_clientsession(hass))
    return domain_data["client"]


async def async_setup_entry(hass: HomeAssistant, entry: ShmuConfigEntry) -> bool:
    """Nastavenie jedného okresu."""
    coordinator = ShmuCoordinator(hass, entry, _get_client(hass))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ShmuConfigEntry) -> bool:
    """Odstránenie okresu."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded


async def _async_reload_entry(hass: HomeAssistant, entry: ShmuConfigEntry) -> None:
    """Po zmene možností integráciu znovu načíta."""
    await hass.config_entries.async_reload(entry.entry_id)
