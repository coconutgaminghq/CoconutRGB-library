#!/usr/bin/env python3
"""A stand-in OpenRGB SDK server, for developing CoconutRGB without hardware.

Speaks protocol 5 with one made-up controller (two zones, ten LEDs) and prints what it receives,
so you can watch the effect loop push frames.

    python3 tools/mock-openrgb.py --port 6742
    coconut-rgb list
    coconut-rgb demo --effect rainbow --seconds 5
"""
import argparse
import socket
import struct
import sys

MAGIC = b"ORGB"
DEVICE_NAME = "Mock Board (CoconutRGB dev server)"
VENDOR = "Coconut"
ZONES = [("Front strip", 6), ("Rear fan", 4)]


def s(text: str) -> bytes:
    raw = text.encode() + b"\0"
    return struct.pack("<H", len(raw)) + raw


def device_payload() -> bytes:
    body = bytearray()
    body += struct.pack("<i", 0)          # type
    body += s(DEVICE_NAME)
    body += s(VENDOR)                      # protocol >= 1
    body += s("Mock controller for development")
    body += s("1.0")
    body += s("")
    body += s("")
    body += struct.pack("<H", 1)           # num modes
    body += struct.pack("<i", 0)           # active mode
    body += s("Direct")
    body += struct.pack("<i", 0)           # mode value (protocol < 6)
    body += struct.pack("<I", 0)           # flags
    body += struct.pack("<I", 0)           # speed min
    body += struct.pack("<I", 0)           # speed max
    body += struct.pack("<I", 0)           # brightness min
    body += struct.pack("<I", 0)           # brightness max
    body += struct.pack("<I", 0)           # colors min
    body += struct.pack("<I", 0)           # colors max
    body += struct.pack("<I", 0)           # speed
    body += struct.pack("<I", 0)           # brightness
    body += struct.pack("<I", 0)           # direction
    body += struct.pack("<I", 0)           # color mode
    body += struct.pack("<H", 0)           # mode colors

    body += struct.pack("<H", len(ZONES))
    for name, leds in ZONES:
        body += s(name)
        body += struct.pack("<i", 1)       # linear
        body += struct.pack("<I", 1)       # leds min
        body += struct.pack("<I", 64)      # leds max
        body += struct.pack("<I", leds)    # leds count
        body += struct.pack("<H", 0)       # matrix length
        body += struct.pack("<H", 0)       # segments (protocol >= 4)
        body += struct.pack("<I", 0)       # zone flags (protocol >= 5)

    total = sum(z[1] for z in ZONES)
    body += struct.pack("<H", total)
    for i in range(total):
        body += s(f"LED {i}")
        body += struct.pack("<I", 0)       # led value (protocol < 6)

    body += struct.pack("<H", total)
    body += b"\0\0\0\0" * total
    body += struct.pack("<H", 0)           # led display names
    body += struct.pack("<I", 0)           # controller flags

    return struct.pack("<I", len(body) + 4) + bytes(body)


def send(conn, device_id, packet_id, payload=b""):
    conn.sendall(MAGIC + struct.pack("<III", device_id, packet_id, len(payload)) + payload)


def serve(port: int, protocol: int):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", port))
        srv.listen(1)
        print(f"mock OpenRGB server on 127.0.0.1:{port} (protocol {protocol})", flush=True)
        while True:
          conn, _ = srv.accept()
          with conn:
            print("client connected", flush=True)
            frames = 0
            while True:
                header = conn.recv(16)
                if len(header) < 16:
                    print("client disconnected", flush=True)
                    break
                if header[:4] != MAGIC:
                    print("bad magic, closing", file=sys.stderr)
                    break
                device_id, packet_id, size = struct.unpack("<III", header[4:])
                payload = b""
                while len(payload) < size:
                    chunk = conn.recv(size - len(payload))
                    if not chunk:
                        break
                    payload += chunk

                if packet_id == 40:
                    if protocol > 0:
                        send(conn, 0, 40, struct.pack("<I", protocol))
                elif packet_id == 50:
                    name = payload.split(b"\0")[0].decode(errors="replace")
                    print("client name: " + name, flush=True)
                elif packet_id == 0:
                    send(conn, 0, 0, struct.pack("<I", 1))
                elif packet_id == 1:
                    send(conn, device_id, 1, device_payload())
                elif packet_id == 1100:
                    print(f"device {device_id}: custom mode requested", flush=True)
                elif packet_id == 1050:
                    frames += 1
                    count = struct.unpack("<H", payload[4:6])[0]
                    first = struct.unpack("<I", payload[6:10])[0]
                    r, g, b = first & 0xFF, (first >> 8) & 0xFF, (first >> 16) & 0xFF
                    if frames % 25 == 1:
                        print(f"frame {frames}: {count} colours, LED0 = #{r:02X}{g:02X}{b:02X}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=6742)
    parser.add_argument("--protocol", type=int, default=5)
    args = parser.parse_args()
    try:
        serve(args.port, args.protocol)
    except KeyboardInterrupt:
        pass
