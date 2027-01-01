#!/usr/bin/env python3
"""Diagnostic: show what OpenRGB reports, and optionally run an effect.

    python tools/check.py
    python tools/check.py --effect rainbow --seconds 10
    python tools/check.py --host 192.168.1.40

Not part of the library - just something to run at the PC when nothing lights up.
"""

from __future__ import annotations

import argparse
import sys
import time

from coconut_rgb import Breathing, EffectRunner, Gradient, OpenRgbProvider, Rainbow, Solid, RGB


def main() -> int:
    parser = argparse.ArgumentParser(description="List OpenRGB devices and test an effect.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=6742)
    parser.add_argument("--effect", default=None, help="off, solid, rainbow, breathing, gradient")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--color", default="00A0FF", help="RRGGBB for solid/breathing")
    args = parser.parse_args()

    provider = OpenRgbProvider(host=args.host, port=args.port)
    runner = EffectRunner(fps=30, on_error=lambda message: print("  !", message))
    runner.add_provider(provider)

    devices = runner.refresh()
    print(f"OpenRGB at {args.host}:{args.port} - {len(devices)} device(s)")
    for device in devices:
        print(f"  {device.name} [{device.vendor}] - {device.led_count} LEDs")
        for zone in device.zones:
            print(f"      {zone.name}: {zone.led_count} LEDs at offset {zone.offset}")

    if not devices:
        print(f"  nothing detected (last error: {provider.last_error})")
        print("  is OpenRGB running with Enable SDK Server ticked, and no other RGB app open?")
        runner.close()
        return 2

    if args.effect:
        color = RGB.from_hex(args.color)
        effects = {
            "off": None,
            "solid": Solid(color),
            "rainbow": Rainbow(),
            "breathing": Breathing(color),
            "gradient": Gradient(color, RGB(0, 0, 0)),
        }
        effect = effects.get(args.effect)
        if args.effect not in effects:
            print(f"  unknown effect {args.effect!r}; try one of {', '.join(effects)}")
            runner.close()
            return 1
        if effect is not None:
            runner.effect = effect
            print(f"  running {effect.name} for {args.seconds:g}s - look at the lights now")
            with runner:
                time.sleep(args.seconds)
            print("  done, hardware left dark")

    runner.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
