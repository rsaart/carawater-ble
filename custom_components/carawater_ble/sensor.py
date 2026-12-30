from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import (
    EntityCategory, UnitOfElectricCurrent, UnitOfElectricPotential, UnitOfPressure,
    UnitOfTemperature, UnitOfVolume, UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CarawaterConfigEntry
from .const import FAULT_OPTIONS, FAULTS
from .entity import CarawaterEntity

# key, name, unit, device_class, state_class, diagnostic, field
SENSORS = [
    ("pinge", "Pinge", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, False),
    ("vool", "Voolutarve", UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT, False),
    ("rohk_bar", "Rõhk", UnitOfPressure.BAR, SensorDeviceClass.PRESSURE, SensorStateClass.MEASUREMENT, False),
    ("rohk_toores", "Rõhk toores (psi?)", None, None, SensorStateClass.MEASUREMENT, True),
    ("vee_temp", "Vee temperatuur", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, SensorStateClass.MEASUREMENT, False),
    ("vooluhulk", "Vooluhulk", UnitOfVolumeFlowRate.LITERS_PER_MINUTE, SensorDeviceClass.VOLUME_FLOW_RATE, SensorStateClass.MEASUREMENT, False),
    ("tana_l", "Täna", UnitOfVolume.LITERS, SensorDeviceClass.WATER, SensorStateClass.TOTAL, False),
    ("kokku_l", "Kokku", UnitOfVolume.LITERS, SensorDeviceClass.WATER, SensorStateClass.TOTAL_INCREASING, False),
    ("aste", "Rõhuaste", None, None, None, False),
    ("veakood", "Veakood", None, None, None, True),
    ("b2", "Olekubait b2", None, None, None, True),
    ("b3", "Bait b3", None, None, None, True),
    ("viivitus_min", "Viivitus", "min", None, None, True),
    ("paise", "Paketi päis", None, None, None, True),
]


IKOONID = {
    "rohk_bar": "mdi:gauge", "vooluhulk": "mdi:waves-arrow-right", "tana_l": "mdi:water-outline",
    "kokku_l": "mdi:water", "aste": "mdi:speedometer", "veakood": "mdi:alert-circle-outline",
    "vee_temp": "mdi:thermometer-water", "pinge": "mdi:car-battery", "vool": "mdi:current-dc",
}


TAPSUS = {"pinge": 1, "vool": 1, "rohk_bar": 2, "rohk_toores": 1, "vee_temp": 1, "vooluhulk": 1, "tana_l": 0, "kokku_l": 0}


async def async_setup_entry(hass: HomeAssistant, entry: CarawaterConfigEntry, add: AddEntitiesCallback) -> None:
    add([*(PumpSensor(entry.runtime_data, *s) for s in SENSORS), FaultText(entry.runtime_data, "veakood_tekst", ""),
         Timers(entry.runtime_data, "taimerid", "Taimerid")])


class PumpSensor(CarawaterEntity, SensorEntity):
    def __init__(self, pump, key, name, unit, dc, sc, diag) -> None:
        super().__init__(pump, key, name)
        self._key = key
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = dc
        self._attr_state_class = sc
        if diag:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_icon = IKOONID.get(key)
        self._attr_suggested_display_precision = TAPSUS.get(key)

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def native_value(self):
        return getattr(self.pump.data, self._key)


class FaultText(CarawaterEntity, SensorEntity):
    """Fault code as text (translated enum)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = FAULT_OPTIONS
    _attr_icon = "mdi:alert-circle-outline"

    @property
    def available(self) -> bool:
        return self.pump.data.viimane is not None

    @property
    def native_value(self):
        code = self.pump.data.veakood
        return None if code is None else FAULTS.get(code, "unknown")

    @property
    def extra_state_attributes(self):
        return {"code": self.pump.data.veakood}


PAEVAD = ["E", "T", "K", "N", "R", "L", "P"]


class Timers(CarawaterEntity, SensorEntity):
    """App timers stored in the pump (frame b21..b70): number of enabled timers.
    Attributes list each timer. Byte meaning from the app code; start/end order not verified."""

    _attr_icon = "mdi:timer-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return self.pump.data.taimerid is not None

    def _list(self):
        t = self.pump.data.taimerid or b""
        out = []
        for i in range(0, min(len(t), 50), 5):
            b0, b1, b2, b3, b4 = t[i:i + 5]
            if not (b0 or b1 or b2 or b3 or b4):
                continue
            out.append({
                "sees": bool(b0 & 1),
                "paevad": [PAEVAD[d] for d in range(7) if (b0 >> 1) & (1 << d)],
                "aeg_1": f"{b2 & 0x1F:02d}:{b1:02d}",
                "aeg_2": f"{b4 & 0x1F:02d}:{b3:02d}",
                "aste": (b4 >> 5) & 7,
            })
        return out

    @property
    def native_value(self):
        return sum(1 for x in self._list() if x["sees"]) if self.pump.data.taimerid else None

    @property
    def extra_state_attributes(self):
        return {"taimerid": self._list()}
