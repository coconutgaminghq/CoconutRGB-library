"""An 8-bit RGB colour."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["RGB"]


@dataclass(frozen=True, slots=True)
class RGB:
    """A colour, each channel 0-255."""

    r: int
    g: int
    b: int

    def __post_init__(self) -> None:
        for name, value in (("r", self.r), ("g", self.g), ("b", self.b)):
            if not isinstance(value, int):
                raise TypeError(f"{name} must be an int, got {type(value).__name__}")
            if not 0 <= value <= 255:
                raise ValueError(f"{name} must be 0-255, got {value}")

    def __add__(self, other: object) -> RGB:
        if not isinstance(other, RGB):
            return NotImplemented
        return RGB(
            min(255, self.r + other.r),
            min(255, self.g + other.g),
            min(255, self.b + other.b),
        )

    @classmethod
    def from_hex(cls, value: str) -> RGB:
        """``"#00A0FF"`` or ``"00A0FF"``."""
        text = value.lstrip("#")
        if len(text) != 6:
            raise ValueError(f"expected 6 hex digits, got {value!r}")
        return cls(int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))

    @classmethod
    def from_hsv(cls, h: float, s: float = 1.0, v: float = 1.0) -> RGB:
        """``h`` in degrees, ``s`` and ``v`` in 0-1."""
        h = h % 360.0
        s = min(max(s, 0.0), 1.0)
        v = min(max(v, 0.0), 1.0)

        c = v * s
        x = c * (1 - abs(h / 60.0 % 2 - 1))
        m = v - c

        if h < 60:
            r, g, b = c, x, 0.0
        elif h < 120:
            r, g, b = x, c, 0.0
        elif h < 180:
            r, g, b = 0.0, c, x
        elif h < 240:
            r, g, b = 0.0, x, c
        elif h < 300:
            r, g, b = x, 0.0, c
        else:
            r, g, b = c, 0.0, x

        return cls(round((r + m) * 255), round((g + m) * 255), round((b + m) * 255))

    def lerp(self, other: RGB, t: float) -> RGB:
        """Blend towards ``other``; ``t`` is clamped to 0-1."""
        t = min(max(t, 0.0), 1.0)
        return RGB(
            round(self.r + (other.r - self.r) * t),
            round(self.g + (other.g - self.g) * t),
            round(self.b + (other.b - self.b) * t),
        )

    def scale(self, factor: float) -> RGB:
        """Dim by 0-1."""
        factor = min(max(factor, 0.0), 1.0)
        return RGB(round(self.r * factor), round(self.g * factor), round(self.b * factor))

    def to_int(self) -> int:
        """OpenRGB's wire form: one little-endian uint, byte 0 = red."""
        return self.r | (self.g << 8) | (self.b << 16)

    def to_hex(self) -> str:
        return f"#{self.r:02X}{self.g:02X}{self.b:02X}"

    def __str__(self) -> str:
        return self.to_hex()


BLACK = RGB(0, 0, 0)
WHITE = RGB(255, 255, 255)
