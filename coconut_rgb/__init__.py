"""CoconutRGB - a small, MIT-licensed library for controlling RGB hardware.

OpenRGB is the only backend for now: it covers most motherboards, RAM, fans, coolers, keyboards,
mice and many GPUs from every brand, with no vendor SDK in your app. See SUPPORT.md for the
per-vendor details, and docs/samples.md for copy-paste examples.
"""

from __future__ import annotations

from .color import BLACK, WHITE, RGB
from .effects import Breathing, Effect, Gradient, Off, Rainbow, Solid
from .model import Device, Zone
from .openrgb import OpenRgbClient, OpenRgbProvider
from .provider import Provider
from .runner import EffectRunner

__version__ = "0.1.0"

__all__ = [
    "BLACK",
    "WHITE",
    "Breathing",
    "Device",
    "Effect",
    "EffectRunner",
    "Gradient",
    "Off",
    "OpenRgbClient",
    "OpenRgbProvider",
    "Provider",
    "RGB",
    "Rainbow",
    "Solid",
    "Zone",
]
