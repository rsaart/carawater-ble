"""Pressure level 1/2/3 (pump setting, b2 bit5-6)."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity

VALIKUD = ["1", "2", "3"]


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    add([Aste(entry.runtime_data, "aste_valik", "Rõhuaste seade")])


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
