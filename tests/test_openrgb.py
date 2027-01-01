from __future__ import annotations

import socket
import struct
import time

from coconut_rgb import EffectRunner, OpenRgbClient, OpenRgbProvider, RGB, Solid
from coconut_rgb.openrgb import protocol as p

from .fake_server import FakeOpenRgbServer


def test_parses_devices_zones_and_offsets() -> None:
    with FakeOpenRgbServer() as server:
        with OpenRgbClient(port=server.port) as client:
            devices = client.devices()
            assert client.protocol_version == 5

    assert len(devices) == 1
    device = devices[0]
    assert device.name == "Test Board"
    assert device.vendor == "Coconut"
    assert device.led_count == 6
    assert [zone.name for zone in device.zones] == ["Front", "Rear"]
    assert device.zones[0].offset == 0
    assert device.zones[1].offset == 4
    assert device.id == "openrgb:0"


def test_sends_custom_mode_once_then_one_update_per_frame() -> None:
    frame = [
        RGB(255, 0, 0),
        RGB(0, 255, 0),
        RGB(0, 0, 255),
        RGB(1, 2, 3),
        RGB(4, 5, 6),
        RGB(7, 8, 9),
    ]

    with FakeOpenRgbServer() as server:
        with OpenRgbClient(port=server.port) as client:
            client.devices()
            client.set_colors(0, frame)
            client.set_colors(0, frame)

        assert server.wait_for(p.UPDATE_LEDS, count=2)

    ids = [packet_id for _, packet_id, _ in server.received if packet_id in (p.SET_CUSTOM_MODE, p.UPDATE_LEDS)]
    assert ids == [p.SET_CUSTOM_MODE, p.UPDATE_LEDS, p.UPDATE_LEDS]

    payload = server.packets(p.UPDATE_LEDS)[0][2]
    data_size, num_colors = struct.unpack_from("<IH", payload)
    assert data_size == 6 + len(frame) * 4
    assert num_colors == len(frame)
    assert struct.unpack_from("<I", payload, 6)[0] == 0x0000FF  # red
    assert struct.unpack_from("<I", payload, 10)[0] == 0x00FF00  # green
    assert struct.unpack_from("<I", payload, 14)[0] == 0xFF0000  # blue


def test_falls_back_to_protocol_zero_when_the_server_stays_silent() -> None:
    with FakeOpenRgbServer(protocol_version=0) as server:
        with OpenRgbClient(port=server.port, negotiation_timeout=0.2) as client:
            devices = client.devices()
            assert client.protocol_version == 0

    assert len(devices) == 1
    assert devices[0].name == "Test Board"
    assert devices[0].vendor == ""  # vendor arrived in protocol 1
    assert devices[0].led_count == 6


def test_provider_maps_devices_and_pads_short_frames() -> None:
    with FakeOpenRgbServer() as server:
        provider = OpenRgbProvider(port=server.port)
        devices = provider.refresh()
        assert len(devices) == 1
        assert provider.connected

        provider.set_colors(devices[0], [RGB(1, 2, 3)])  # short frame must be padded, not raise
        assert server.wait_for(p.UPDATE_LEDS)

        provider.close()

    payload = server.packets(p.UPDATE_LEDS)[0][2]
    assert struct.unpack_from("<H", payload, 4)[0] == 6


def test_provider_returns_nothing_when_no_server_is_running() -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]

    provider = OpenRgbProvider(port=free_port)
    assert list(provider.refresh()) == []
    assert provider.last_error is not None
    assert not provider.connected


def test_runner_pushes_frames_to_the_server() -> None:
    with FakeOpenRgbServer() as server:
        provider = OpenRgbProvider(port=server.port)
        errors: list[str] = []
        runner = EffectRunner(Solid(RGB(0, 160, 255)), fps=20, on_error=errors.append)
        runner.add_provider(provider)

        assert len(runner.refresh()) == 1
        runner.start()
        assert server.wait_for(p.UPDATE_LEDS, count=3, timeout=3.0)
        runner.stop()

        assert errors == []
        payload = server.packets(p.UPDATE_LEDS)[-1][2]
        colors = [
            struct.unpack_from("<I", payload, 6 + index * 4)[0] for index in range(6)
        ]
        assert colors[0] == RGB(0, 160, 255).to_int()

        runner.close()


def test_runner_does_not_raise_when_the_provider_is_dead() -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]

    provider = OpenRgbProvider(port=free_port)
    runner = EffectRunner(Solid(RGB(255, 0, 0)), fps=10)
    runner.add_provider(provider)

    assert len(runner.refresh()) == 0
    runner.start()
    time.sleep(0.2)
    runner.stop()
    runner.close()
