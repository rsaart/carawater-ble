"""Carawater ISP (Seaflo) BLE – constants."""
DOMAIN = "carawater_ble"
MANUFACTURER_ID = 35204  # 0x8984, nähtud Lumilinnu pumbal 21.12.2026
CHAR_NOTIFY = "0000ff01-0000-1000-8000-00805f9b34fb"
CHAR_WRITE = "0000ff02-0000-1000-8000-00805f9b34fb"
FRAME_LEN = 150
PSI_TO_BAR = 0.0689476
STATIC_URL = "/carawater_ble_static"
PICTURE = STATIC_URL + "/pump_{}.svg?v=2"
CONF_LANGUAGE = "language"
LANGUAGES = ["auto", "et", "en", "de"]
