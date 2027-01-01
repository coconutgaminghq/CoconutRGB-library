"""A stand-in OpenRGB server for tests: speaks protocol 5 and records what the client sends."""

from __future__ import annotations

import socket
import struct
import threading
from typing import List, Optional, Tuple

MAGIC = b"ORGB"
HEADER = struct.Struct("<4sIII")


def _string(text: str) -> bytes:
    raw = text.encode() + b"\0"
    return struct.pack("<H", len(raw)) + raw


class FakeOpenRgbServer:
    """Listens on a random port, accepts one client and answers the client's packets."""

    def __init__(self, protocol_version: int = 5, zones: Optional[List[Tuple[str, int]]] = None) -> None:
        self.protocol_version = protocol_version
        self.zones = zones if zones is not None else [("Front", 4), ("Rear", 2)]
        self.device_name = "Test Board"
        self.vendor = "Coconut"
        self.received: List[Tuple[int, int, bytes]] = []

        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(1)
        self.port: int = self._listener.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)

    # -- lifecycle ----------------------------------------------------------------------------

    def __enter__(self) -> "FakeOpenRgbServer":
        self._thread.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        self._stop.set()
        try:
            self._listener.close()
        except OSError:
            pass
        self._thread.join(timeout=2)

    # -- server -------------------------------------------------------------------------------

    def _serve(self) -> None:
        try:
            self._listener.settimeout(5)
            conn, _ = self._listener.accept()
        except OSError:
            return

        with conn:
            conn.settimeout(5)
            try:
                while not self._stop.is_set():
                    header = self._recv_exact(conn, 16)
                    if header is None:
                        return
                    _magic, device_id, packet_id, size = HEADER.unpack(header)
                    payload = self._recv_exact(conn, size) if size else b""
                    if payload is None:
                        return
                    self.received.append((device_id, packet_id, payload))
                    self._handle(conn, device_id, packet_id)
            except OSError:
                return

    def _handle(self, conn: socket.socket, device_id: int, packet_id: int) -> None:
        if packet_id == 40:
            if self.protocol_version > 0:
                self._send(conn, 0, 40, struct.pack("<I", self.protocol_version))
        elif packet_id == 0:
            self._send(conn, 0, 0, struct.pack("<I", 1))
        elif packet_id == 1:
            self._send(conn, device_id, 1, self._device_payload())

    def _device_payload(self) -> bytes:
        body = bytearray()
        body += struct.pack("<i", 0)
        body += _string(self.device_name)
        if self.protocol_version >= 1:
            body += _string(self.vendor)
        body += _string("A fake board")
        body += _string("1.0")
        body += _string("")
        body += _string("")

        body += struct.pack("<H", 1)  # num modes
        body += struct.pack("<i", 0)  # active mode
        body += _string("Direct")
        if self.protocol_version < 6:
            body += struct.pack("<i", 0)
        body += struct.pack("<I", 0)  # flags
        body += struct.pack("<I", 0)  # speed min
        body += struct.pack("<I", 0)  # speed max
        if self.protocol_version >= 3:
            body += struct.pack("<I", 0)
            body += struct.pack("<I", 0)
        body += struct.pack("<I", 0)  # colors min
        body += struct.pack("<I", 0)  # colors max
        body += struct.pack("<I", 0)  # speed
        if self.protocol_version >= 3:
            body += struct.pack("<I", 0)
        body += struct.pack("<I", 0)  # direction
        body += struct.pack("<I", 0)  # color mode
        body += struct.pack("<H", 0)  # mode colors

        body += struct.pack("<H", len(self.zones))
        for name, leds in self.zones:
            body += _string(name)
            body += struct.pack("<i", 1)  # linear
            body += struct.pack("<I", 1)  # leds min
            body += struct.pack("<I", 32)  # leds max
            body += struct.pack("<I", leds)
            body += struct.pack("<H", 0)  # matrix length
            if self.protocol_version >= 4:
                body += struct.pack("<H", 0)  # segments
            if self.protocol_version >= 5:
                body += struct.pack("<I", 0)  # zone flags

        total = sum(leds for _, leds in self.zones)
        body += struct.pack("<H", total)
        for index in range(total):
            body += _string(f"LED {index}")
            if self.protocol_version < 6:
                body += struct.pack("<I", 0)

        body += struct.pack("<H", total)
        body += b"\0\0\0\0" * total

        if self.protocol_version >= 5:
            body += struct.pack("<H", 0)  # display names
            body += struct.pack("<I", 0)  # controller flags

        return struct.pack("<I", len(body) + 4) + bytes(body)

    @staticmethod
    def _send(conn: socket.socket, device_id: int, packet_id: int, payload: bytes) -> None:
        conn.sendall(HEADER.pack(MAGIC, device_id, packet_id, len(payload)) + payload)

    @staticmethod
    def _recv_exact(conn: socket.socket, count: int) -> Optional[bytes]:
        buffer = bytearray()
        while len(buffer) < count:
            chunk = conn.recv(count - len(buffer))
            if not chunk:
                return None
            buffer += chunk
        return bytes(buffer)

    # -- assertions ---------------------------------------------------------------------------

    def packets(self, packet_id: int) -> List[Tuple[int, int, bytes]]:
        return [packet for packet in self.received if packet[1] == packet_id]

    def wait_for(self, packet_id: int, count: int = 1, timeout: float = 3.0) -> bool:
        deadline = threading.Event()
        waited = 0.0
        step = 0.02
        while waited < timeout:
            if len(self.packets(packet_id)) >= count:
                return True
            deadline.wait(step)
            waited += step
        return False
