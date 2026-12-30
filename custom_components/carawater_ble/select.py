"""Selects: pressure level 1/2/3 (b2 bit5-6) and delay shutdown (b4/b5)."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity

VALIKUD = ["1", "2", "3"]


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    p = entry.runtime_data
    add([Aste(p, "aste_valik", "Rõhuaste seade"), Viivitus(p, "viivitus_valik", "Viivitusega väljalülitus")])


class Aste(CarawaterEntity, SelectEntity):
    _attr_icon = "mdi:speedometer"
    _attr_options = VALIKUD

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    @property
    def current_option(self):
        a = self.pump.data.aste
        return str(a) if a in (1, 2, 3) else None

    async def async_select_option(self, option: str) -> None:
        await self.pump.send_mode(aste=int(option))


VIIVITUS = {"off": 0, "30min": 30, "1h": 60, "2h": 120, "4h": 240, "8h": 480}


class Viivitus(CarawaterEntity, SelectEntity):
    """App "Delay Shutdown": the pump switches itself off after the chosen time."""

    _attr_icon = "mdi:timer-off-outline"
    _attr_options = list(VIIVITUS)
    _attr_translation_key = "viivitus_valik"

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    @property
    def current_option(self):
        m = self.pump.data.viivitus_min
        if m is None:
            return None
        if m == 0:
            return "off"
        # the pump counts down: show the nearest option at or above the remaining time
        for k, v in VIIVITUS.items():
            if v and m <= v:
                return k
        return "8h"

    async def async_select_option(self, option: str) -> None:
        await self.pump.set_delay(VIIVITUS[option])
