"""Effects: the only thing most users write."""

from __future__ import annotations

import math
from typing import List, Protocol, Sequence, runtime_checkable

from .color import BLACK, RGB
from .model import Device

__all__ = [
    "Effect",
    "Off",
    "Solid",
    "Rainbow",
    "Breathing",
    "Gradient",
]


@runtime_checkable
class Effect(Protocol):
    """Fills a device-sized colour buffer for one frame."""

    @property
    def name(self) -> str:
        ...

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        """Write one colour per LED into ``buffer``.

        ``buffer`` already holds the previous frame and is exactly ``device.led_count`` long.
        ``time`` is seconds since the runner started.
        """
        ...


class Off:
    """Everything dark."""

    @property
    def name(self) -> str:
        return "Off"

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        buffer[:] = [BLACK] * len(buffer)


class Solid:
    """One colour everywhere."""

    def __init__(self, color: RGB) -> None:
        self.color = color

    @property
    def name(self) -> str:
        return f"Solid {self.color}"

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        buffer[:] = [self.color] * len(buffer)


class Rainbow:
    """A hue wheel that drifts along the device over time."""

    def __init__(self, cycles_per_second: float = 0.08, saturation: float = 1.0) -> None:
        self.cycles_per_second = cycles_per_second
        self.saturation = saturation

    @property
    def name(self) -> str:
        return "Rainbow"

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        count = len(buffer)
        if count == 0:
            return
        base = time * self.cycles_per_second * 360.0
        for index in range(count):
            buffer[index] = RGB.from_hsv(base + 360.0 * index / count, self.saturation, 1.0)


class Breathing:
    """Fade a colour in and out."""

    def __init__(self, color: RGB, period_seconds: float = 3.0) -> None:
        if period_seconds <= 0:
            raise ValueError("period_seconds must be positive")
        self.color = color
        self.period_seconds = period_seconds

    @property
    def name(self) -> str:
        return f"Breathing {self.color}"

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        phase = (time % self.period_seconds) / self.period_seconds
        level = 0.5 - 0.5 * math.cos(phase * 2 * math.pi)
        buffer[:] = [self.color.scale(0.05 + 0.95 * level)] * len(buffer)


class Gradient:
    """A static blend from one colour to another across the device."""

    def __init__(self, start: RGB, end: RGB) -> None:
        self.start = start
        self.end = end

    @property
    def name(self) -> str:
        return f"Gradient {self.start} -> {self.end}"

    def render(self, buffer: List[RGB], device: Device, time: float) -> None:
        count = len(buffer)
        for index in range(count):
            t = 0.0 if count <= 1 else index / (count - 1)
            buffer[index] = self.start.lerp(self.end, t)
