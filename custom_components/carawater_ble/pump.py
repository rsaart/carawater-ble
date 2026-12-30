"""Pump link: BLE connection, FF01 notifications, 150-byte frame parsing, control commands.

The pump streams a frame every 2 s without any ACK. An ACK (55 MM HH WD CS) is sent only
when no data arrives for a while; it sets the pump clock and does not switch the pump.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import CHAR_NOTIFY, CHAR_WRITE, FRAME_LEN, PSI_TO_BAR

_LOGGER = logging.getLogger(__name__)
RECONNECT_DELAY = 15
ACK_AFTER = 20  # seconds without data -> send one ACK


@dataclass
class PumpData:
    sees: bool | None = None
    tootab: bool | None = None
    aste: int | None = None
    pinge: float | None = None
    vool: float | None = None
    rohk_toores: float | None = None
    rohk_bar: float | None = None
    vee_temp: float | None = None
    vooluhulk: float | None = None
    tana_l: int | None = None
    kokku_l: int | None = None
    veakood: int | None = None
    b2: int | None = None
    b3: int | None = None
    b4: int | None = None
    b5: int | None = None
    lekketuvastus: bool | None = None
    helisignaal: bool | None = None
    viivitus_min: int | None = None
    taimerid: bytes | None = None  # frame b21..b70: 10 app timers x 5 bytes
    paise: int | None = None
    viimane: datetime | None = None
    extra: dict = field(default_factory=dict)


def parse_frame(b: bytes) -> PumpData | None:
    """Parse a 150-byte frame. Returns None if the header or checksum does not match."""
    if len(b) < FRAME_LEN or b[0] != 0xAA or b[1] not in (0x93, 0x45):
        return None
    if sum(b[0:149]) & 0xFF != b[149]:
        return None
    u16 = lambda i: b[i] | (b[i + 1] << 8)  # noqa: E731
    d = PumpData()
    d.paise = b[1]
    d.b2, d.b3, d.b4, d.b5 = b[2], b[3], b[4], b[5]
    d.sees = bool(b[2] & 0x01)
    d.lekketuvastus = bool(b[2] & 0x04)  # app setting "Leakage Switch"
    d.helisignaal = bool(b[2] & 0x08)  # app setting "Buzzer"
    d.tootab = bool(b[2] & 0x10)
    d.aste = (b[2] >> 5) & 0x03
    d.viivitus_min = b[5] * 60 + b[4]
    d.taimerid = bytes(b[21:71])
    d.pinge = b[6] / 10
    d.vool = b[8] / 10
    d.rohk_toores = u16(10) / 10            # assumption: psi
    d.rohk_bar = round(d.rohk_toores * PSI_TO_BAR, 2)  # to be verified against the app
    d.vee_temp = u16(12) / 10
    d.vooluhulk = b[14] / 10
    d.tana_l = u16(16)
    d.kokku_l = u16(18)
    d.veakood = b[20]
    d.viimane = dt_util.utcnow()
    return d


class CarawaterPump:
    """Keeps the BLE connection and notifies entities."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self.hass = hass
        self.address = address
        self.name = name
        self.data = PumpData()
        self.connected = False
        self.names: dict | None = None  # fixed-language names (option)
        self.hoia_uhendust = True  # "Bluetooth connection" switch (off = phone app can connect)
        self._client: BleakClient | None = None
        self._buf = bytearray()
        self._listeners: list[Callable[[], None]] = []
        self._task: asyncio.Task | None = None
        self._stop = False
        self._last_frame = 0.0

    # --- entities ---
    @callback
    def add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb)

    @callback
    def _notify(self) -> None:
        for cb in list(self._listeners):
            cb()

    # --- lifecycle ---
    async def start(self) -> None:
        self._stop = False
        self._task = self.hass.async_create_background_task(self._loop(), f"carawater_{self.address}")

    async def stop(self) -> None:
        self._stop = True
        if self._task:
            self._task.cancel()
        await self._disconnect()

    async def set_hoia(self, hoia: bool) -> None:
        self.hoia_uhendust = hoia
        if not hoia:
            await self._disconnect()
        self._notify()

    async def _disconnect(self) -> None:
        if self._client:
            try:
                await self._client.disconnect()
            except BleakError:
                pass
        self._client = None
        self.connected = False
        self._notify()

    async def _loop(self) -> None:
        while not self._stop:
            if not self.hoia_uhendust:
                await asyncio.sleep(5)
                continue
            dev = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
            if dev is None:
                _LOGGER.debug("%s: pump not in range", self.address)
                await asyncio.sleep(RECONNECT_DELAY)
                continue
            try:
                self._client = await establish_connection(
                    BleakClientWithServiceCache, dev, self.name,
                    disconnected_callback=self._on_disconnect, max_attempts=3,
                )
                await self._client.start_notify(CHAR_NOTIFY, self._on_rx)
                self.connected = True
                self._last_frame = self.hass.loop.time()
                _LOGGER.info("%s: connected", self.address)
                self._notify()
                ack_sent = False
                while self._client and self._client.is_connected and self.hoia_uhendust and not self._stop:
                    await asyncio.sleep(5)
                    if not ack_sent and self.hass.loop.time() - self._last_frame > ACK_AFTER:
                        await self._send_ack()
                        ack_sent = True
            except (BleakError, TimeoutError, asyncio.TimeoutError) as err:
                _LOGGER.debug("%s: connection failed: %s", self.address, err)
            finally:
                await self._disconnect()
            await asyncio.sleep(RECONNECT_DELAY)

    @callback
    def _on_disconnect(self, _client: BleakClient) -> None:
        self.connected = False
        _LOGGER.info("%s: disconnected", self.address)
        self.hass.loop.call_soon_threadsafe(self._notify)

    async def _send_ack(self) -> None:
        t = dt_util.now()
        v = bytearray([0x55, t.minute, t.hour, t.isoweekday()])
        v.append(sum(v) & 0xFF)
        try:
            await self._client.write_gatt_char(CHAR_WRITE, bytes(v), response=False)
            _LOGGER.debug("%s: ACK %s", self.address, v.hex(" "))
        except BleakError as err:
            _LOGGER.debug("%s: ACK failed: %s", self.address, err)

    async def send_mode(self, sees: bool | None = None, aste: int | None = None) -> None:
        """Switch on/off and/or set the pressure level (1-3)."""
        b2 = self._b2()
        if sees is None:
            sees = bool(b2 & 0x01)
        if aste is None:
            aste = (b2 >> 5) & 0x03 or 1
        mode = (b2 & 0x0C) | ((aste & 0x03) << 5) | (0x01 if sees else 0x00)
        await self._send(mode, f"sees={sees}, aste={aste}")

    async def set_setting(self, bit: int, on: bool) -> None:
        """App setting bit in MODE: 0x04 leakage detection, 0x08 buzzer."""
        b2 = self._b2()
        mode = (b2 & 0x6D & ~bit) | (bit if on else 0)
        await self._send(mode, f"setting 0x{bit:02X}={on}")

    async def reset_fault(self) -> None:
        """Clear the fault, same as the app's "Reset" button (resetSwitch = MODE bit1)."""
        b2 = self._b2()
        mode = (b2 & 0x6D) | 0x02  # keep on/off, leakage, buzzer, level; clear running bit
        await self._send(mode, "reset")

    def _b2(self) -> int:
        if not (self._client and self._client.is_connected):
            raise BleakError("No connection to the pump")
        return self.data.b2 if self.data.b2 is not None else 0x20

    async def set_min_level(self, value: int) -> None:
        """App setting "Minimum Level" (b3)."""
        await self._send(self._b2() & 0x6D, f"min={value}", min_level=value)

    async def set_delay(self, minutes: int) -> None:
        """App "Delay Shutdown": pump switches off after this time (0 = not enabled)."""
        await self._send(self._b2() & 0x6D, f"delay={minutes} min", delay=minutes)

    async def reset_flow(self) -> None:
        """App "Flow Reset": clears the water usage counters (MODE bit7, level in bit5-6)."""
        b2 = self._b2()
        await self._send((b2 & 0x6D) | 0x80, "flow reset", allow_bit7=True)

    async def _send(self, mode: int, what: str, min_level: int | None = None,
                    delay: int | None = None, allow_bit7: bool = False) -> None:
        """Control command, 60 bytes (app v1.0.4 sendControlCommand):
        AA 39 MODE MIN DLY_MIN DLY_H MM HH WD T0..T9 (5 B each) CS
        MODE bit0 on, bit1 reset fault, bit2 leakage detection, bit3 buzzer, bit5-6 level,
        bit7 flow counter reset. MIN = minimum level, DLY = delay shutdown, T = app timers.
        Values not being changed are copied from the pump's own frame, so app settings
        and timers stay as they are.
        """
        d = self.data
        t = dt_util.now()
        v = bytearray(60)
        v[0], v[1], v[2] = 0xAA, 0x39, mode & (0xEF if allow_bit7 else 0x6F)
        v[3] = (d.b3 or 0) if min_level is None else min_level & 0xFF
        if delay is None:
            v[4], v[5] = d.b4 or 0, d.b5 or 0
        else:
            v[4], v[5] = delay % 60, delay // 60
        v[6], v[7], v[8] = t.minute, t.hour, t.isoweekday()
        if d.taimerid and len(d.taimerid) == 50:
            v[9:59] = d.taimerid
            for i in range(10):
                v[9 + i * 5 + 2] &= 0x1F  # app sends the hour byte without upper bits
        v[59] = sum(v[0:59]) & 0xFF
        _LOGGER.info("%s: command MODE=0x%02X (%s): %s", self.address, v[2], what, v[:9].hex(" "))
        await self._client.write_gatt_char(CHAR_WRITE, bytes(v), response=False)

    def _on_rx(self, _char, data: bytearray) -> None:
        self._buf.extend(data)
        _LOGGER.debug("%s RX %d B: %s", self.address, len(data), data.hex(" "))
        while self._buf and self._buf[0] != 0xAA:
            del self._buf[0]
        if len(self._buf) > 600:
            self._buf.clear()
        while len(self._buf) >= FRAME_LEN:
            raw = bytes(self._buf[:FRAME_LEN])
            d = parse_frame(raw)
            if d is None:
                _LOGGER.warning("%s: invalid frame b1=%02X", self.address, self._buf[1])
                del self._buf[0]
                while self._buf and self._buf[0] != 0xAA:
                    del self._buf[0]
                continue
            del self._buf[:FRAME_LEN]
            if d.veakood and d.veakood != self.data.veakood:
                _LOGGER.warning("%s: pump fault %s, frame: %s", self.address, d.veakood, raw.hex(" "))
            self.data = d
            self._last_frame = self.hass.loop.time()
            self.hass.loop.call_soon_threadsafe(self._notify)
