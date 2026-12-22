from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .pump import CarawaterPump


class CarawaterEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, pump: CarawaterPump, key: str, name: str) -> None:
        self.pump = pump
        self._attr_unique_id = f"{pump.address}_{key}"
        self._attr_translation_key = key  # name from translations/<lang>.json
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, pump.address)},
            connections={(CONNECTION_BLUETOOTH, pump.address)},
            translation_key="pump", manufacturer="Carawater / Seaflo", model="ISP",
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.pump.add_listener(self.async_write_ha_state))
