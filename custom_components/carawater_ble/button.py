"""Buttons: "Reset fault" (app "Reset") and "Reset water usage" (app "Flow Reset")."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .entity import CarawaterEntity


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    p = entry.runtime_data
    add([Lahtesta(p, "lahtesta_viga", "Lähtesta viga"), NulliVool(p, "nulli_veekulu", "Nulli veekulu")])


class Lahtesta(CarawaterEntity, ButtonEntity):
    _attr_icon = "mdi:restore-alert"

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    async def async_press(self) -> None:
        await self.pump.reset_fault()


class NulliVool(CarawaterEntity, ButtonEntity):
    _attr_icon = "mdi:counter"

    @property
    def available(self) -> bool:
        return self.pump.connected and self.pump.data.viimane is not None

    async def async_press(self) -> None:
        await self.pump.reset_flow()
