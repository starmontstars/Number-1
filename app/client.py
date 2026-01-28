#!/usr/bin/env python3
"""Basic desktop sharing client.

Connects to host and renders incoming JPEG frames.
"""

from __future__ import annotations

import argparse
import io
import socket
import struct
import threading

from PIL import Image, ImageTk
import tkinter as tk


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="View a shared desktop stream.")
    parser.add_argument("host", help="Host IP or name")
    parser.add_argument("--port", type=int, default=5901, help="TCP port")
    parser.add_argument("--relay", help="Relay server host (enables relay mode)")
    parser.add_argument("--relay-port", type=int, default=7000, help="Relay TCP port")
    parser.add_argument("--session", default="default", help="Relay session id")
    return parser


def recv_exact(sock: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Connection closed")
        data += chunk
    return data


class ViewerApp:
    def __init__(self, root: tk.Tk, sock: socket.socket) -> None:
        self.root = root
        self.sock = sock
        self.image_label = tk.Label(root)
        self.image_label.pack()
        self.current_image = None
        self._running = True

        self.thread = threading.Thread(target=self._recv_loop, daemon=True)
        self.thread.start()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._update_ui()

    def _recv_loop(self) -> None:
        try:
            while self._running:
                header = recv_exact(self.sock, 4)
                (length,) = struct.unpack(">I", header)
                payload = recv_exact(self.sock, length)
                image = Image.open(io.BytesIO(payload))
                self.current_image = ImageTk.PhotoImage(image)
        except Exception as exc:  # noqa: BLE001
            print(f"Disconnected: {exc}")
            self._running = False

    def _update_ui(self) -> None:
        if not self._running:
            self.close()
            return
        if self.current_image is not None:
            self.image_label.configure(image=self.current_image)
        self.root.after(30, self._update_ui)

    def close(self) -> None:
        self._running = False
        try:
            self.sock.close()
        finally:
            self.root.destroy()


def connect_via_relay(relay_host: str, relay_port: int, session: str) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((relay_host, relay_port))
    handshake = f"ROLE CLIENT {session}\n".encode("utf-8")
    sock.sendall(handshake)
    return sock


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.relay:
        sock = connect_via_relay(args.relay, args.relay_port, args.session)
    else:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((args.host, args.port))

    with sock:
        root = tk.Tk()
        root.title("Desktop Viewer")
        ViewerApp(root, sock)
        root.mainloop()


if __name__ == "__main__":
    main()
