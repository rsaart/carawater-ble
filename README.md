# Carawater ISP (BLE) – Home Assistant integration

Unofficial Home Assistant custom integration for **Carawater ISP** (Seaflo-based) smart water pumps used in motorhomes and caravans. Connects over Bluetooth LE through Home Assistant's own Bluetooth stack (local adapter or ESPHome Bluetooth proxy). No cloud.

**Status:** early (v0.3.0), tested on one pump (ISP 15). Sensors: voltage, current, pressure, water temperature, flow, litres today/total, on/running state. Controls: pump on/off and pressure level.

## Install (Marketplace, HA 2026.11+)
1. Settings → Marketplace → **Add from link** → `rsaart/carawater-ble` → Add.
2. Open it from the list and install. (Older HA with HACS: add as a custom repository, category *Integration*.)
3. Close the Carawater phone app completely (the pump accepts one connection).
4. Settings → Devices & services → the pump is discovered automatically, or add *Carawater ISP (BLE)* manually.

The switch **"Bluetooth connection"** releases the pump so the phone app can connect; turn it back on afterwards.

## Disclaimer
Not affiliated with Carawater or Seaflo. Protocol reverse engineered from BLE traffic. Use at your own risk.

## License
MIT
