"""Number: app setting "Minimum Level" (b3)."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    add([MinTase(entry.runtime_data, "min_tase", "Minimaalne tase")])


class MinTase(CarawaterEntity, NumberEntity):
    """Minimum flow level at which the pump stops if it does not stop when the tap is closed.
    Unit as in the app (raw value, app default 0)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:water-minus"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 50
    _attr_native_step = 1

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    @property
    def native_value(self):
        return self.pump.data.b3

    async def async_set_native_value(self, value: float) -> None:
        await self.pump.set_min_level(int(value))
