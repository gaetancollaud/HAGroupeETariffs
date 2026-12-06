"""Groupe E Tariffs: dynamic electricity prices from Groupe E (Switzerland)."""

from __future__ import annotations

from datetime import timedelta
import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import BASE_URL, ApiError, build_params, parse
from .const import CONF_TARIFF, DOMAIN

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]

type GroupeEConfigEntry = ConfigEntry[GroupeECoordinator]


class GroupeECoordinator(DataUpdateCoordinator[list[dict]]):
    """Fetches today's and tomorrow's 15-min slots once an hour.

    Tomorrow is published ~14:45 the day before, so it shows up by ~15:45.
    Sensors re-read the cached slots every quarter hour; no extra API calls.
    """

    config_entry: GroupeEConfigEntry

    def __init__(self, hass: HomeAssistant, entry: GroupeEConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=1),
        )
        self.tariff: str = entry.data[CONF_TARIFF]

    async def _async_update_data(self) -> list[dict]:
        start = dt_util.start_of_local_day()
        params = build_params(self.tariff, start, start + timedelta(days=2))
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                BASE_URL, params=params, timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                payload = await resp.json(content_type=None)
            return parse(payload)
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, ApiError) as err:
            raise UpdateFailed(f"Groupe E API: {err}") from err


async def async_setup_entry(hass: HomeAssistant, entry: GroupeEConfigEntry) -> bool:
    coordinator = GroupeECoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GroupeEConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
