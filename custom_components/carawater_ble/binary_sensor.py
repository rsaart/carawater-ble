from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .const import PICTURE
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    p = entry.runtime_data
    add([Sees(p, "sees", "Sisse lülitatud"), Tootab(p, "tootab", "Töötab"), Uhendus(p, "uhendus", "Bluetooth ühendus olek"), Viga(p, "viga", "Pumba viga"),
         Seade(p, "lekketuvastus", "Lekketuvastus", "lekketuvastus", "mdi:water-alert"),
         Seade(p, "helisignaal", "Helisignaal", "helisignaal", "mdi:volume-high")])


class Sees(CarawaterEntity, BinarySensorEntity):
    _attr_icon = "mdi:pump"

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def entity_picture(self) -> str:
        d = self.pump.data
        return PICTURE.format("tootab" if d.tootab else "sees" if d.sees else "valjas")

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


class Viga(CarawaterEntity, BinarySensorEntity):
    """On when the pump reports any fault (code != 0)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def is_on(self):
        c = self.pump.data.veakood
        return None if c is None else c != 0


class Seade(CarawaterEntity, BinarySensorEntity):
    """Pump setting made in the app (read only): leakage detection, buzzer."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, pump, key, name, field, icon) -> None:
        super().__init__(pump, key, name)
        self._field = field
        self._attr_icon = icon

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def is_on(self):
        return getattr(self.pump.data, self._field)
