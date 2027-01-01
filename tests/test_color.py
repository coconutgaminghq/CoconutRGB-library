from __future__ import annotations

import pytest

from coconut_rgb.color import BLACK, WHITE, RGB


def test_hex_round_trip() -> None:
    assert RGB.from_hex("#00A0FF") == RGB(0, 160, 255)
    assert RGB.from_hex("00a0ff") == RGB(0, 160, 255)
    assert RGB(0, 160, 255).to_hex() == "#00A0FF"


def test_bad_hex_is_rejected() -> None:
    with pytest.raises(ValueError):
        RGB.from_hex("00A0F")


def test_channels_are_range_checked() -> None:
    with pytest.raises(ValueError):
        RGB(256, 0, 0)
    with pytest.raises(ValueError):
        RGB(-1, 0, 0)


def test_openrgb_packing_is_rgb_little_endian() -> None:
    assert RGB(1, 2, 3).to_int() == 0x030201


def test_hsv_endpoints() -> None:
    assert RGB.from_hsv(0) == RGB(255, 0, 0)
    assert RGB.from_hsv(120) == RGB(0, 255, 0)
    assert RGB.from_hsv(240) == RGB(0, 0, 255)
    assert RGB.from_hsv(360) == RGB(255, 0, 0)


def test_lerp_and_scale() -> None:
    assert BLACK.lerp(WHITE, 0.5) == RGB(128, 128, 128)
    assert BLACK.lerp(WHITE, 0) == BLACK
    assert BLACK.lerp(WHITE, 1) == WHITE
    assert WHITE.scale(0) == BLACK
    assert RGB(200, 100, 50).scale(0.5) == RGB(100, 50, 25)


def test_add_saturates() -> None:
    assert (RGB(250, 0, 0) + RGB(50, 0, 0)) == RGB(255, 0, 0)
