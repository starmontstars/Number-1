#!/usr/bin/env python3
"""Basic desktop sharing host.

Streams JPEG frames over TCP. Intended for LAN/testing only.
"""

from __future__ import annotations

import argparse
import io
import socket
import struct
import time

from mss import mss
from PIL import Image


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Share the local desktop over TCP.")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address")
    parser.add_argument("--port", type=int, default=5901, help="TCP port")
    parser.add_argument("--fps", type=int, default=8, help="Frames per second")
    parser.add_argument("--quality", type=int, default=50, help="JPEG quality (1-95)")
    parser.add_argument("--relay", help="Relay server host (enables relay mode)")
    parser.add_argument("--relay-port", type=int, default=7000, help="Relay TCP port")
    parser.add_argument("--session", default="default", help="Relay session id")
    return parser


def send_frames(conn: socket.socket, fps: int, quality: int) -> None:
    frame_delay = 1 / max(fps, 1)
    with mss() as sct:
        monitor = sct.monitors[1]
        while True:
            start = time.time()
            shot = sct.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=quality, optimize=True)
            payload = buffer.getvalue()
            header = struct.pack(">I", len(payload))
            conn.sendall(header + payload)
            elapsed = time.time() - start
            sleep_for = frame_delay - elapsed
            if sleep_for > 0:
                time.sleep(sleep_for)


def connect_via_relay(relay_host: str, relay_port: int, session: str) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((relay_host, relay_port))
    handshake = f"ROLE HOST {session}\n".encode("utf-8")
    sock.sendall(handshake)
    return sock


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.relay:
        print(f"Connecting to relay {args.relay}:{args.relay_port}...")
        with connect_via_relay(args.relay, args.relay_port, args.session) as conn:
            print("Relay connection established.")
            send_frames(conn, fps=args.fps, quality=args.quality)
    else:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((args.host, args.port))
            server.listen(1)
            print(f"Listening on {args.host}:{args.port}...")
            conn, addr = server.accept()
            print(f"Client connected from {addr}")
            with conn:
                send_frames(conn, fps=args.fps, quality=args.quality)


if __name__ == "__main__":
    main()
