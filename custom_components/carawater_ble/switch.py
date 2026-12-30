"""Switches: "Pump" (on/off), "Bluetooth connection"
(off = HA releases the connection so the phone app can connect; does not switch the pump),
and the app settings "Leak detection" and "Buzzer"."""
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
    add([Pump(p, "pump", "Pump"), Hoia(p, "hoia_uhendust", "Bluetooth ühendus"),
         Seade(p, "lekketuvastus_seade", "Lekketuvastus", "lekketuvastus", 0x04, "mdi:water-alert"),
         Seade(p, "helisignaal_seade", "Helisignaal", "helisignaal", 0x08, "mdi:volume-high")])


class Pump(CarawaterEntity, SwitchEntity):
    """Pump on/off. State comes from the pump (b2 bit0), not assumed."""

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


class Seade(CarawaterEntity, SwitchEntity):
    """Pump setting, same as in the app: leakage detection (MODE bit2), buzzer (bit3)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, pump, key, name, field, bit, icon) -> None:
        super().__init__(pump, key, name)
        self._field, self._bit = field, bit
        self._attr_icon = icon

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    @property
    def is_on(self):
        return getattr(self.pump.data, self._field)

    async def async_turn_on(self, **kwargs) -> None:
        await self.pump.set_setting(self._bit, True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.pump.set_setting(self._bit, False)
