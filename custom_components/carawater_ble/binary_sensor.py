from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    p = entry.runtime_data
    add([Sees(p, "sees", "Sisse lülitatud"), Tootab(p, "tootab", "Töötab"), Uhendus(p, "uhendus", "Bluetooth ühendus olek")])


PILT = "/local/carawater/pump_{}.svg?v=1"


class Sees(CarawaterEntity, BinarySensorEntity):
    _attr_icon = "mdi:pump"

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def entity_picture(self) -> str:
        d = self.pump.data
        return PILT.format("tootab" if d.tootab else "sees" if d.sees else "valjas")

    @property
    def is_on(self):
        return self.pump.data.sees


class Tootab(Sees):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self):
        return self.pump.data.tootab


class Uhendus(CarawaterEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self):
        return self.pump.connected
