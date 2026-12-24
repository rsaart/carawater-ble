"""Config flow: Bluetooth discovery (manufacturer ID 0x8984 / name ISP_ / SEAFLO_) or manual MAC."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import BluetoothServiceInfoBleak, async_discovered_service_info
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode
from homeassistant.const import CONF_ADDRESS

from .const import CONF_LANGUAGE, DOMAIN, LANGUAGES, MANUFACTURER_ID


def _is_pump(info: BluetoothServiceInfoBleak) -> bool:
    name = info.name or ""
    return MANUFACTURER_ID in info.manufacturer_data or name.startswith(("ISP_", "SEAFLO_"))


class CarawaterConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return CarawaterOptionsFlow()

    def __init__(self) -> None:
        self._info: BluetoothServiceInfoBleak | None = None

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._info = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name or discovery_info.address}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._info
        if user_input is not None:
            return self.async_create_entry(title="Carawater ISP", data={CONF_ADDRESS: self._info.address})
        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._info.name or "", "address": self._info.address},
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            address = user_input[CONF_ADDRESS].upper()
            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="Carawater ISP", data={CONF_ADDRESS: address})
        found = [i.address for i in async_discovered_service_info(self.hass, connectable=True) if _is_pump(i)]
        default = found[0] if found else ""
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_ADDRESS, default=default): str})
        )


class CarawaterOptionsFlow(OptionsFlow):
    """Language of entity and device names: auto (HA system language) or fixed."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_LANGUAGE, "auto")
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_LANGUAGE, default=current): SelectSelector(
                    SelectSelectorConfig(options=LANGUAGES, translation_key="language", mode=SelectSelectorMode.LIST)
                )
            }),
        )
