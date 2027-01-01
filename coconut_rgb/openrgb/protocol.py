"""The OpenRGB SDK wire format, from Documentation/OpenRGBSDK.md in the OpenRGB repository.

Little-endian throughout. A packet is a 16-byte header - magic ``ORGB``, device id, packet id,
payload size - followed by the payload.
"""

from __future__ import annotations

import struct
from typing import List, Sequence

from ..color import RGB
from ..model import Device, Zone

__all__ = [
    "DEFAULT_PORT",
    "CLIENT_PROTOCOL_VERSION",
    "MAGIC",
    "HEADER_SIZE",
    "Packet",
    "build_packet",
    "parse_device",
    "update_leds_payload",
]

DEFAULT_PORT = 6742

#: Highest protocol version this client speaks. 5 keeps parsing simple: no unique device ids,
#: no per-zone modes, no display-name or configuration blocks.
CLIENT_PROTOCOL_VERSION = 5

MAGIC = b"ORGB"
HEADER_SIZE = 16

# Packet ids
REQUEST_CONTROLLER_COUNT = 0
REQUEST_CONTROLLER_DATA = 1
ACK = 10
REQUEST_PROTOCOL_VERSION = 40
SET_CLIENT_NAME = 50
SET_SERVER_NAME = 51
DEVICE_LIST_UPDATED = 100
UPDATE_LEDS = 1050
SET_CUSTOM_MODE = 1100

_HEADER = struct.Struct("<4sIII")


class Packet:
    """One decoded packet."""

    __slots__ = ("device_id", "packet_id", "payload")

    def __init__(self, device_id: int, packet_id: int, payload: bytes) -> None:
        self.device_id = device_id
        self.packet_id = packet_id
        self.payload = payload

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Packet(device_id={self.device_id}, packet_id={self.packet_id}, {len(self.payload)}B)"


def build_packet(device_id: int, packet_id: int, payload: bytes = b"") -> bytes:
    return _HEADER.pack(MAGIC, device_id, packet_id, len(payload)) + payload


def update_leds_payload(colors: Sequence[RGB]) -> bytes:
    """``data_size``, ``num_colors``, then one uint per LED (R, G, B, 0)."""
    data_size = 4 + 2 + len(colors) * 4
    body = struct.pack("<IH", data_size, len(colors))
    return body + b"".join(struct.pack("<I", color.to_int()) for color in colors)


class _Reader:
    """Sequential little-endian reader over a device-data block."""

    __slots__ = ("_data", "_pos")

    def __init__(self, data: bytes) -> None:
        self._data = data
        self._pos = 0

    def u32(self) -> int:
        value: int = struct.unpack_from("<I", self._data, self._pos)[0]
        self._pos += 4
        return value

    def i32(self) -> int:
        value: int = struct.unpack_from("<i", self._data, self._pos)[0]
        self._pos += 4
        return value

    def u16(self) -> int:
        value: int = struct.unpack_from("<H", self._data, self._pos)[0]
        self._pos += 2
        return value

    def string(self) -> str:
        length = self.u16()
        if length == 0:
            return ""
        raw = self._data[self._pos : self._pos + length]
        self._pos += length
        return raw.split(b"\0", 1)[0].decode("utf-8", errors="replace")

    def skip(self, count: int) -> None:
        self._pos += count


def parse_device(index: int, payload: bytes, protocol_version: int, provider: str) -> Device:
    """Decode one controller-data payload (protocol 0-5)."""
    reader = _Reader(payload)
    reader.u32()  # data_size

    _type = reader.i32()
    name = reader.string()
    vendor = reader.string() if protocol_version >= 1 else ""
    description = reader.string()
    reader.string()  # version
    reader.string()  # serial
    reader.string()  # location

    mode_count = reader.u16()
    reader.i32()  # active mode
    for _ in range(mode_count):
        reader.string()  # mode name
        if protocol_version < 6:
            reader.i32()  # mode value
        reader.u32()  # flags
        reader.u32()  # speed min
        reader.u32()  # speed max
        if protocol_version >= 3:
            reader.u32()  # brightness min
            reader.u32()  # brightness max
        reader.u32()  # colors min
        reader.u32()  # colors max
        reader.u32()  # speed
        if protocol_version >= 3:
            reader.u32()  # brightness
        reader.u32()  # direction
        reader.u32()  # color mode
        mode_colors = reader.u16()
        reader.skip(mode_colors * 4)

    zone_count = reader.u16()
    zones: List[Zone] = []
    offset = 0

    for zone_index in range(zone_count):
        zone_name = reader.string()
        reader.i32()  # zone type
        reader.u32()  # leds min
        reader.u32()  # leds max
        led_count = reader.u32()

        matrix_length = reader.u16()
        if matrix_length:
            reader.skip(matrix_length)

        if protocol_version >= 4:
            for _ in range(reader.u16()):  # segments
                reader.string()  # segment name
                reader.i32()  # segment type
                reader.u32()  # start index
                reader.u32()  # leds count

        if protocol_version >= 5:
            reader.u32()  # zone flags

        zones.append(Zone(index=zone_index, name=zone_name, led_count=led_count, offset=offset))
        offset += led_count

    led_count = reader.u16()
    for _ in range(led_count):
        reader.string()  # led name
        if protocol_version < 6:
            reader.u32()  # led value

    color_count = reader.u16()
    reader.skip(color_count * 4)

    if protocol_version >= 5:
        for _ in range(reader.u16()):  # led display names
            reader.string()
        reader.u32()  # controller flags

    return Device(
        id=f"{provider}:{index}",
        name=name,
        led_count=led_count,
        provider=provider,
        vendor=vendor,
        description=description or f"OpenRGB controller type {_type}",
        zones=tuple(zones),
    )
