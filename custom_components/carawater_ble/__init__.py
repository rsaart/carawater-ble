"""Carawater ISP (Seaflo) veepump Bluetoothi kaudu – Lumilind, etapp B (lugemine + sisse/välja + rõhuaste, Rene 22.12)."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .pump import CarawaterPump

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH, Platform.SELECT]

type CarawaterConfigEntry = ConfigEntry[CarawaterPump]


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry) -> bool:
    pump = CarawaterPump(hass, entry.data[CONF_ADDRESS], entry.title)
    entry.runtime_data = pump
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await pump.start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CarawaterConfigEntry) -> bool:
    await entry.runtime_data.stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
