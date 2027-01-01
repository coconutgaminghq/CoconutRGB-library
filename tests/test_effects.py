from __future__ import annotations

from coconut_rgb.color import BLACK, WHITE, RGB
from coconut_rgb.effects import Breathing, Gradient, Off, Rainbow, Solid
from coconut_rgb.model import Device, Zone

DEVICE = Device(
    id="test:0",
    name="Test",
    led_count=6,
    provider="test",
    zones=(Zone(0, "A", 4, 0), Zone(1, "B", 2, 4)),
)


def _buffer() -> list[RGB]:
    return [RGB(9, 9, 9)] * DEVICE.led_count


def test_off_fills_black() -> None:
    buffer = _buffer()
    Off().render(buffer, DEVICE, 0.0)
    assert buffer == [BLACK] * DEVICE.led_count


def test_solid_fills_every_led() -> None:
    buffer = _buffer()
    Solid(WHITE).render(buffer, DEVICE, 1.0)
    assert buffer == [WHITE] * DEVICE.led_count


def test_rainbow_moves_over_time_and_covers_the_device() -> None:
    first, second = _buffer(), _buffer()
    Rainbow().render(first, DEVICE, 0.0)
    Rainbow().render(second, DEVICE, 5.0)

    assert first != second, "the wheel should have drifted"
    assert len(set(first)) > 1, "LEDs should differ from each other"
    assert all(0 <= channel <= 255 for color in first for channel in (color.r, color.g, color.b))


def test_breathing_stays_within_bounds_and_varies() -> None:
    effect = Breathing(WHITE, period_seconds=2.0)
    samples = []
    for step in range(0, 20):
        buffer = _buffer()
        effect.render(buffer, DEVICE, step * 0.1)
        samples.append(buffer[0])

    assert all(0 <= color.r <= 255 for color in samples)
    assert len(set(samples)) > 1, "breathing should change brightness"
    assert min(color.r for color in samples) < 40


def test_gradient_runs_end_to_end() -> None:
    buffer = _buffer()
    Gradient(BLACK, WHITE).render(buffer, DEVICE, 0.0)
    assert buffer[0] == BLACK
    assert buffer[-1] == WHITE
    assert buffer[0].r < buffer[3].r < buffer[5].r


def test_zone_ranges_match_the_buffer() -> None:
    covered = [index for _, span in DEVICE.zone_ranges() for index in range(span.start, span.stop)]
    assert covered == list(range(DEVICE.led_count))


def test_zone_slices_can_be_assigned_to() -> None:
    buffer = _buffer()
    for zone, span in DEVICE.zone_ranges():
        buffer[span] = [RGB(255, 0, 0) if zone.index == 0 else RGB(0, 0, 255)] * len(buffer[span])

    assert buffer[:4] == [RGB(255, 0, 0)] * 4
    assert buffer[4:] == [RGB(0, 0, 255)] * 2
