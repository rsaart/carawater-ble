"""Carawater ISP (Seaflo) smart water pump over Bluetooth LE: sensors, on/off, pressure level and fault reset."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

import json

from .const import CONF_LANGUAGE, DOMAIN, STATIC_URL
from .pump import CarawaterPump

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH, Platform.SELECT, Platform.BUTTON, Platform.NUMBER]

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
    lang = entry.options.get(CONF_LANGUAGE, "auto")
    if lang != "auto":
        pump.names = await hass.async_add_executor_job(_load_names, lang)
    entry.runtime_data = pump
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await pump.start()
    return True


def _load_names(lang: str) -> dict:
    """Entity/device names in a fixed language (option), instead of the HA system language."""
    path = Path(__file__).parent / "translations" / f"{lang}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    names = {"_device": data["device"]["pump"]["name"]}
    for platform in data["entity"].values():
        names.update({k: v["name"] for k, v in platform.items()})
    return names


async def _reload(hass: HomeAssistant, entry: CarawaterConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: CarawaterConfigEntry) -> bool:
    await entry.runtime_data.stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
