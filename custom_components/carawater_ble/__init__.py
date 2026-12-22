"""Carawater ISP (Seaflo) smart water pump over Bluetooth LE: sensors, on/off and pressure level."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, STATIC_URL
from .pump import CarawaterPump

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH, Platform.SELECT]

type CarawaterConfigEntry = ConfigEntry[CarawaterPump]


async def _register_static(hass: HomeAssistant) -> None:
    """Serve the pump pictures from the integration folder (no /config/www needed)."""
    if hass.data.setdefault(DOMAIN, {}).get("static"):
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "static"), True)]
    )
    hass.data[DOMAIN]["static"] = True


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry) -> bool:
    await _register_static(hass)
    pump = CarawaterPump(hass, entry.data[CONF_ADDRESS], entry.title)
    entry.runtime_data = pump
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await pump.start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CarawaterConfigEntry) -> bool:
    await entry.runtime_data.stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
