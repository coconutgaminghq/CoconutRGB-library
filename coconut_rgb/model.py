"""The device model every provider speaks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Sequence, Tuple

__all__ = ["Zone", "Device"]


@dataclass(frozen=True, slots=True)
class Zone:
    """One addressable zone. ``offset`` is its first LED in the device-wide colour list."""

    index: int
    name: str
    led_count: int
    offset: int = 0

    @property
    def end(self) -> int:
        return self.offset + self.led_count


@dataclass(frozen=True, slots=True)
class Device:
    """A device, as reported by a provider."""

    id: str
    name: str
    led_count: int
    provider: str
    vendor: str = ""
    description: str = ""
    zones: Sequence[Zone] = ()

    def zone_ranges(self) -> Iterator[Tuple[Zone, slice]]:
        """Pairs each zone with the slice of the colour list it owns.

        A slice, so it can be used directly:

        ```python
        for zone, span in device.zone_ranges():
            buffer[span] = [RGB(255, 0, 0)] * len(buffer[span])
        ```
        """
        for zone in self.zones:
            yield zone, slice(zone.offset, zone.end)
