# Carawater ISP (BLE) – Home Assistant integration

Unofficial Home Assistant custom integration for **Carawater ISP** (Seaflo-based) smart water pumps used in motorhomes and caravans. Connects over Bluetooth LE through Home Assistant's own Bluetooth stack (local adapter or ESPHome Bluetooth proxy). No cloud.

**Status:** early (v0.8.0), tested on one pump (ISP 15). Sensors: voltage, current, pressure, water temperature, flow, litres today/total, on/running state. Controls: pump on/off, pressure level and **Reset fault** (same as the app's Reset button). Faults: fault code as text (dry running, leakage, over current, …) and a problem sensor. App settings in HA (v0.8.0): *leak detection*, *buzzer*, *minimum level*, *delay shutdown*, *reset water usage*; app timers are shown (read only) and kept.

## Install (Marketplace, HA 2026.11+)
1. Settings → Marketplace → **Add from link** → `rsaart/carawater-ble` → Add.
2. Open it from the list and install. (Older HA with HACS: add as a custom repository, category *Integration*.)
3. Close the Carawater phone app completely (the pump accepts one connection).
4. Settings → Devices & services → the pump is discovered automatically, or add *Carawater ISP (BLE)* manually.

The switch **"Bluetooth connection"** releases the pump so the phone app can connect; turn it back on afterwards.

## Languages
English, Estonian (eesti), German (Deutsch). Entity and device names follow the Home Assistant **system** language by default; choose a fixed language under *Configure* (integration options). Translations welcome (`custom_components/carawater_ble/translations/`).

## Notes and limits
- **Pressure scale is not yet verified** against the app (assumed psi/10 → bar). Raw value is exposed as a diagnostic sensor.
- **Do not switch the pump on with no water in the system** – it will run dry trying to build pressure.
- Commands copy minimum level, delay and the app timers from the pump's own frame, so app settings stay as they are (v0.8.0). Timers can not be edited in HA yet.
- The pump stops by itself on a fault (manual): leakage = 10 starts after the tap was closed (a dripping tap is enough), dry running = current < 3 A and pressure < 5 psi. Clear it with *Reset fault* after fixing the cause.
- After a Home Assistant restart the pump reconnects by itself, usually within a few minutes.
- Pump pictures (off / on / running) are served by the integration itself (`/carawater_ble_static/`).

## Credits
Protocol details cross-checked with [toms2k84/Blackforest-Vanlife-SmartCamper](https://github.com/toms2k84/Blackforest-Vanlife-SmartCamper) (ESPHome bridge, MIT) and [geierwally1978/carawater-isp15-ble](https://github.com/geierwally1978/carawater-isp15-ble).

## Disclaimer
Not affiliated with Carawater or Seaflo. Protocol reverse engineered from the official app and BLE traffic. Use at your own risk.

## License
MIT
