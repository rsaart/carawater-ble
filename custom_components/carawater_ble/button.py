"""Button "Reset fault": same as the app's "Reset" button."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    add([Lahtesta(entry.runtime_data, "lahtesta_viga", "Lähtesta viga")])


class Lahtesta(CarawaterEntity, ButtonEntity):
    _attr_icon = "mdi:restore-alert"

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    async def async_press(self) -> None:
        await self.pump.reset_fault()
