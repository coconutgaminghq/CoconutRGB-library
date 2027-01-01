# CoconutRGB

A small, MIT-licensed **Python library** for controlling RGB hardware through
[OpenRGB](https://openrgb.org). Typed, tested, no dependencies, no CLI, no GUI.

## Licence, first

This package is **MIT**. The alternative, `openrgb-python`, is **GPL-3.0**, and that decides which
one you want:

- **If you distribute your app**, GPL-3.0 means the app as a whole must be GPL-3.0, source included.
  A Python `import` is treated as linking, and GPL-3 has no linking exception. That is why this
  package exists.
- **If your app never leaves your machine**, GPL-3.0 costs you nothing. Use `openrgb-python`: it is
  better tested, has more users, and covers more of the API. This package is not an upgrade.

The only other permissive Python client, `OpenRGB-PyClient` (MIT), is abandoned - last release 2020.

| | coconut-rgb | openrgb-python | OpenRGB-PyClient |
|---|---|---|---|
| Licence | MIT | GPL-3.0 | MIT |
| Maintained | this repo | yes, 0.3.8, Oct 2026 | no, last release 2020 |
| Dependencies | none | none | none |
| Python | 3.10+ | 3.7+ | 3.6+ |

## Use it

```python
from coconut_rgb import EffectRunner, OpenRgbProvider, Rainbow

runner = EffectRunner(Rainbow(), fps=30)
runner.add_provider(OpenRgbProvider())

for device in runner.refresh():
    print(device.name, device.led_count, "LEDs")

with runner:                 # renders until the block ends
    import time; time.sleep(10)
```

## What it does

- `OpenRgbClient` - a client for OpenRGB's published TCP protocol (port 6742). It is a protocol
  client, not a copy of OpenRGB: no OpenRGB code is vendored, so its GPL-2.0 does not reach you.
- `OpenRgbProvider` - adapts that client to the provider interface, and turns "server not running"
  into an empty device list plus a reason instead of an exception.
- `Device` / `Zone` - a flat model with LED offsets, so effects never hardcode zone indexes.
- `EffectRunner` - a thread-based render loop at a fixed fps, pushing one frame per device.
- Effects: `Off`, `Solid`, `Rainbow`, `Breathing`, `Gradient`. Writing your own is one method.

## Install

```bash
pip install coconut-rgb          # once published
pip install -e ".[dev]"          # from a checkout, with pytest and mypy
```

## Requirements

- Python 3.10 or newer.
- OpenRGB installed and running, with **Enable SDK Server** ticked in its Settings tab
  (default `127.0.0.1:6742`).
- Only one program can own a controller at a time. Close MSI Center, Gigabyte Control Center, iCUE
  or Armoury Crate while OpenRGB is driving the board.

## Documentation

- [`docs/testing.md`](docs/testing.md) - how to test it on the real machine, and what to check when
  nothing is detected.
- [`SUPPORT.md`](SUPPORT.md) - every RGB stack on Windows: what must be installed, what it covers,
  what it cannot do, its licence in one line, and the official download. This is the "support files"
  part, as documentation rather than binaries.
- [`docs/samples.md`](docs/samples.md) - list devices, run an effect, write an effect, per-zone
  effects, a remote OpenRGB server, your own provider, and why vendor SDKs are not the Python path.

## Layout

```
coconut_rgb/
  color.py        RGB
  model.py        Device, Zone
  provider.py     the Provider protocol
  effects.py      Effect protocol and the built-in effects
  runner.py       EffectRunner
  openrgb/
    protocol.py   wire format, device parsing
    client.py     OpenRgbClient
    provider.py   OpenRgbProvider
tests/            fake OpenRGB server + 21 tests
tools/
  check.py        diagnostic: list devices, run an effect
  mock-openrgb.py a fake server, for developing without hardware
```

## Test

```bash
python -m pytest                              # 21 tests
python -m mypy coconut_rgb                    # strict, clean
python tools/check.py                         # against your own OpenRGB
python tools/mock-openrgb.py --port 6742      # a fake server, no hardware needed
```

## Not in this package

- Any vendor SDK, DLL, header or copied vendor document.
- A vendor-SDK adapter. Python has no RGB.NET equivalent; the honest route for vendor devices is to
  let OpenRGB drive them (see `SUPPORT.md`).
- Brightness, mode selection, profile save/load, per-LED addressing. Colours and effects only.
- Windows Dynamic Lighting. `Windows.Devices.Lights.LampArray` is reachable through `winrt` if
  someone wants to add it as a second provider.

## Licence

MIT, see `LICENSE`. OpenRGB is GPL-2.0; this package includes and links none of its code.
