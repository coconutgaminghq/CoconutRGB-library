"""A client for the OpenRGB SDK server (OpenRGB running with its SDK server enabled)."""

from __future__ import annotations

import socket
import struct
from typing import List, Optional, Sequence, Set

from ..color import RGB
from ..model import Device
from . import protocol as p

__all__ = ["OpenRgbClient"]


class OpenRgbClient:
    """Blocking client for one OpenRGB server.

    No OpenRGB code is vendored here: this speaks its published network protocol, so the
    server's GPL-2.0 licence does not reach this package.

    ```python
    with OpenRgbClient() as client:
        for device in client.devices():
            print(device.name, device.led_count)
        client.set_colors(0, [RGB(255, 0, 0)] * client.devices()[0].led_count)
    ```
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = p.DEFAULT_PORT,
        client_name: str = "CoconutRGB",
        timeout: float = 5.0,
        negotiation_timeout: float = 2.0,
    ) -> None:
        self.host = host
        self.port = port
        self.client_name = client_name
        self.timeout = timeout
        self.negotiation_timeout = negotiation_timeout

        self.protocol_version: int = 0
        self._sock: Optional[socket.socket] = None
        self._custom_mode_sent: Set[int] = set()

    # -- lifecycle ----------------------------------------------------------------------------

    def connect(self) -> None:
        if self._sock is not None:
            return
        self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self._sock.settimeout(self.timeout)
        self._custom_mode_sent.clear()
        self.protocol_version = self._negotiate()
        self._send(0, p.SET_CLIENT_NAME, self.client_name.encode() + b"\0")

    @property
    def connected(self) -> bool:
        return self._sock is not None

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    def __enter__(self) -> "OpenRgbClient":
        self.connect()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        state = "connected" if self.connected else "disconnected"
        return f"OpenRgbClient({self.host}:{self.port}, {state}, protocol={self.protocol_version})"

    # -- protocol -----------------------------------------------------------------------------

    def _negotiate(self) -> int:
        """The server answers with its highest version. Silence means a protocol-0 server."""
        assert self._sock is not None
        self._send(0, p.REQUEST_PROTOCOL_VERSION, struct.pack("<I", p.CLIENT_PROTOCOL_VERSION))

        self._sock.settimeout(self.negotiation_timeout)
        try:
            packet = self._read_packet()
        except (socket.timeout, TimeoutError):
            return 0
        finally:
            if self._sock is not None:
                self._sock.settimeout(self.timeout)

        if packet.packet_id == p.REQUEST_PROTOCOL_VERSION and len(packet.payload) >= 4:
            server = struct.unpack_from("<I", packet.payload)[0]
            return min(server, p.CLIENT_PROTOCOL_VERSION)
        return 0

    def devices(self) -> List[Device]:
        """Ask the server for every controller it knows about."""
        self._send(0, p.REQUEST_CONTROLLER_COUNT)
        packet = self._read_packet()
        if packet.packet_id != p.REQUEST_CONTROLLER_COUNT or len(packet.payload) < 4:
            raise RuntimeError(f"unexpected reply {packet.packet_id} to controller count")

        count = struct.unpack_from("<I", packet.payload)[0]
        found: List[Device] = []

        for index in range(count):
            self._send(index, p.REQUEST_CONTROLLER_DATA, struct.pack("<I", self.protocol_version))
            data = self._read_packet()
            if data.packet_id != p.REQUEST_CONTROLLER_DATA:
                raise RuntimeError(f"unexpected reply {data.packet_id} to controller data")
            found.append(p.parse_device(index, data.payload, self.protocol_version, "openrgb"))

        return found

    def set_colors(self, device_index: int, colors: Sequence[RGB]) -> None:
        """Push one full frame. Sends custom mode first, once per device."""
        if device_index not in self._custom_mode_sent:
            self._send(device_index, p.SET_CUSTOM_MODE)
            self._custom_mode_sent.add(device_index)
        self._send(device_index, p.UPDATE_LEDS, p.update_leds_payload(colors))

    # -- socket -------------------------------------------------------------------------------

    def _send(self, device_id: int, packet_id: int, payload: bytes = b"") -> None:
        if self._sock is None:
            raise RuntimeError("not connected")
        self._sock.sendall(p.build_packet(device_id, packet_id, payload))

    def _recv_exact(self, count: int) -> bytes:
        assert self._sock is not None
        chunks = bytearray()
        while len(chunks) < count:
            chunk = self._sock.recv(count - len(chunks))
            if not chunk:
                raise ConnectionError("OpenRGB closed the connection")
            chunks += chunk
        return bytes(chunks)

    def _read_packet(self) -> p.Packet:
        header = self._recv_exact(p.HEADER_SIZE)
        magic, device_id, packet_id, size = struct.unpack("<4sIII", header)
        if magic != p.MAGIC:
            raise ConnectionError(f"not an OpenRGB packet (magic {magic!r})")
        payload = self._recv_exact(size) if size else b""
        return p.Packet(device_id, packet_id, payload)
