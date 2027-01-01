# Samples

Copy-paste starting points for `coconut-rgb`. Everything here uses only this package.

---

## 1. List what is connected

```python
from coconut_rgb import EffectRunner, OpenRgbProvider

provider = OpenRgbProvider()          # 127.0.0.1:6742 by default
runner = EffectRunner()
runner.add_provider(provider)

for device in runner.refresh():
    print(f"{device.name} ({device.vendor}) - {device.led_count} LEDs")
    for zone in device.zones:
        print(f"    {zone.name}: {zone.led_count} LEDs at offset {zone.offset}")

if provider.last_error:
    print("no devices because:", provider.last_error)

runner.close()
```

`refresh()` never raises because OpenRGB is missing. You get an empty list and
`provider.last_error` explains why - which is what you want on a UI thread.

---

## 2. Run an effect

```python
import time
from coconut_rgb import EffectRunner, OpenRgbProvider, Rainbow

runner = EffectRunner(Rainbow(), fps=30, on_error=lambda message: print("!", message))
runner.add_provider(OpenRgbProvider())
runner.refresh()

with runner:                     # start() on enter, stop() on exit
    time.sleep(10)
```

`stop()` leaves the hardware dark rather than frozen on the last frame. Built-in effects:
`Off`, `Solid(color)`, `Rainbow()`, `Breathing(color)`, `Gradient(start, end)`.

To change effect while it runs, just assign:

```python
from coconut_rgb import Solid, RGB
runner.effect = Solid(RGB.from_hex("00A0FF"))
```

---

## 3. Write your own effect

An effect fills a list of `RGB`, one entry per LED, and gets the seconds since the loop started.

```python
from coconut_rgb import RGB

class Pulse:
    """A 1 Hz pulse, brighter and dimmer."""

    def __init__(self, color: RGB) -> None:
        self.color = color

    @property
    def name(self) -> str:
        return "Pulse"

    def render(self, buffer: list[RGB], device, time: float) -> None:
        import math
        level = 0.5 + 0.5 * math.sin(time * 2 * math.pi)
        buffer[:] = [self.color.scale(level)] * len(buffer)
```

---

## 4. Per-zone effects

Zones carry their LED offsets, so "front white, rear red" is a slice assignment:

```python
class FrontRear:
    name = "Front/rear split"

    def render(self, buffer, device, time) -> None:
        for zone, span in device.zone_ranges():
            buffer[span] = [RGB(255, 255, 255) if zone.index == 0 else RGB(255, 0, 0)] * len(buffer[span])
```

---

## 5. Talk to OpenRGB on another machine

```python
from coconut_rgb import OpenRgbProvider

provider = OpenRgbProvider("192.168.1.40", 6742)
```

The SDK is a TCP protocol, so the app does not have to run on the same PC as the lights. Enable the
server on a reachable interface on that machine.

---

## 6. Add your own device source

Implement the four members of the provider interface and hand it to the runner.

```python
from typing import Sequence
from coconut_rgb import Device, RGB, Zone

class DeskStrip:
    """A WLED strip, say - anything you can push colours to."""

    name = "Desk strip"
    connected = True

    def __init__(self, host: str) -> None:
        self.host = host
        self.device = Device(
            id="strip:1",
            name="Desk strip",
            led_count=60,
            provider="Desk strip",
            zones=(Zone(0, "Strip", 60, 0),),
        )

    def refresh(self) -> Sequence[Device]:
        return [self.device]

    def set_colors(self, device: Device, colors: Sequence[RGB]) -> None:
        # push colors somewhere, e.g. an HTTP POST to the strip
        ...

    def close(self) -> None:
        ...
```

---

## 7. Using it from a GUI

The runner owns a background thread, so it is safe to start it and return to your event loop:

```python
runner = EffectRunner(Rainbow())
runner.add_provider(OpenRgbProvider())
runner.refresh()
runner.start()
# ... your GUI main loop ...
runner.stop()        # on quit
runner.close()
```

`refresh()` blocks for the round trip, so call it off the UI thread if the server is remote.

---

## 8. Why vendor SDKs are not the Python path

On .NET, RGB.NET wraps Asus, Corsair, MSI, Logitech, Razer and SteelSeries behind one API. **Python
has no equivalent.** The only way to talk to those SDKs from Python is `ctypes` against the vendor's
DLL, which means:

- the DLL must be on the machine (installed by the vendor app - do not ship it);
- you declare the function signatures yourself, in each architecture;
- the vendor's licence still governs it. Corsair's forbids reverse engineering and transfer of the
  software; MSI's and Logitech's SDK documents are marked Confidential.

For a permissive Python project the sane route is to let OpenRGB drive the hardware - it already
does the vendor work, and this package talks to OpenRGB. See `SUPPORT.md` for what each vendor needs
installed for OpenRGB to see it.

---

## 9. Windows Dynamic Lighting, if you want a second provider

Devices that implement the open HID LampArray standard are reachable through WinRT:

```python
from winrt.windows.devices.enumeration import DeviceInformation
from winrt.windows.devices.lights import LampArray

for info in DeviceInformation.find_all_async(LampArray.get_device_selector()):
    ...
```

Most motherboards and RAM do not implement LampArray, so this complements OpenRGB rather than
replacing it. It is the natural next provider to add.
