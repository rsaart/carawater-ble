"""Lülitid: „Veepump“ (pumba sisse/välja – etapp B, Rene 22.12) ja „Bluetooth ühendus“
(välja = HA vabastab ühenduse, telefoni äpp saab ühenduda; pumpa see ei lülita)."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .const import PICTURE
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    p = entry.runtime_data
    add([Pump(p, "pump", "Pump"), Hoia(p, "hoia_uhendust", "Bluetooth ühendus")])


class Pump(CarawaterEntity, SwitchEntity):
    """Pumba sisse/välja. Olek tuleb pumbalt (b2 bit0), mitte eeldusest."""

    _attr_icon = "mdi:pump"

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    @property
    def is_on(self):
        return self.pump.data.sees

    @property
    def entity_picture(self) -> str:
        d = self.pump.data
        return PICTURE.format("tootab" if d.tootab else "sees" if d.sees else "valjas")

    async def async_turn_on(self, **kwargs) -> None:
        await self.pump.send_mode(sees=True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.pump.send_mode(sees=False)


class Hoia(CarawaterEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:bluetooth-connect"

    @property
    def is_on(self) -> bool:
        return self.pump.hoia_uhendust

    async def async_turn_on(self, **kwargs) -> None:
        await self.pump.set_hoia(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.pump.set_hoia(False)
