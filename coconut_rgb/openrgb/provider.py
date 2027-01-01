"""OpenRGB as a provider for the effect runner."""

from __future__ import annotations

from typing import List, Optional, Sequence

from ..color import RGB
from ..model import Device
from .client import OpenRgbClient

__all__ = ["OpenRgbProvider"]


class OpenRgbProvider:
    """Wraps :class:`OpenRgbClient` in the provider interface.

    A missing server, a wrong port or a server still scanning all resolve to "no devices" plus a
    reason in :attr:`last_error` - never an exception.
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 6742,
        client_name: str = "CoconutRGB",
        timeout: float = 5.0,
    ) -> None:
        self._client = OpenRgbClient(host=host, port=port, client_name=client_name, timeout=timeout)
        self._devices: List[Device] = []
        self.last_error: Optional[str] = None

    @property
    def name(self) -> str:
        return "OpenRGB"

    @property
    def connected(self) -> bool:
        return self._client.connected

    def refresh(self) -> Sequence[Device]:
        try:
            if not self._client.connected:
                self._client.connect()
            self._devices = self._client.devices()
            self.last_error = None
        except Exception as exc:  # a dead server is a normal state, not a crash
            self.last_error = f"{type(exc).__name__}: {exc}"
            self._devices = []
            self._client.close()
        return self._devices

    def set_colors(self, device: Device, colors: Sequence[RGB]) -> None:
        try:
            index = int(device.id.rsplit(":", 1)[-1])
        except ValueError:
            return

        frame: List[RGB] = list(colors[: device.led_count])
        if len(frame) < device.led_count:
            frame.extend([RGB(0, 0, 0)] * (device.led_count - len(frame)))

        try:
            self._client.set_colors(index, frame)
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            self._client.close()
            raise

    def close(self) -> None:
        self._client.close()
