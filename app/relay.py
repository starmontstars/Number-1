#!/usr/bin/env python3
"""Simple relay server for pairing hosts and clients across networks."""

from __future__ import annotations

import argparse
import socket
import threading
from dataclasses import dataclass


@dataclass
class Session:
    host: socket.socket | None = None
    client: socket.socket | None = None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Relay server for desktop streams.")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address")
    parser.add_argument("--port", type=int, default=7000, help="TCP port")
    return parser


def pipe(source: socket.socket, dest: socket.socket) -> None:
    try:
        while True:
            data = source.recv(4096)
            if not data:
                break
            dest.sendall(data)
    finally:
        try:
            dest.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def bridge(host: socket.socket, client: socket.socket) -> None:
    thread_a = threading.Thread(target=pipe, args=(host, client), daemon=True)
    thread_b = threading.Thread(target=pipe, args=(client, host), daemon=True)
    thread_a.start()
    thread_b.start()
    thread_a.join()
    thread_b.join()
    host.close()
    client.close()


def handle_conn(conn: socket.socket, addr: tuple[str, int], sessions: dict[str, Session]) -> None:
    try:
        header = b""
        while not header.endswith(b"\n") and len(header) < 200:
            chunk = conn.recv(1)
            if not chunk:
                return
            header += chunk
        parts = header.decode("utf-8").strip().split()
        if len(parts) != 3 or parts[0] != "ROLE":
            conn.close()
            return
        role, session_id = parts[1], parts[2]
        session = sessions.setdefault(session_id, Session())
        if role == "HOST":
            if session.host:
                session.host.close()
            session.host = conn
            print(f"Host connected for session {session_id} from {addr}")
        elif role == "CLIENT":
            if session.client:
                session.client.close()
            session.client = conn
            print(f"Client connected for session {session_id} from {addr}")
        else:
            conn.close()
            return

        if session.host and session.client:
            host = session.host
            client = session.client
            sessions.pop(session_id, None)
            print(f"Bridging session {session_id}")
            bridge(host, client)
    except Exception as exc:  # noqa: BLE001
        print(f"Error handling {addr}: {exc}")
        try:
            conn.close()
        except OSError:
            pass


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    sessions: dict[str, Session] = {}
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((args.host, args.port))
        server.listen(10)
        print(f"Relay listening on {args.host}:{args.port}")
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(
                target=handle_conn, args=(conn, addr, sessions), daemon=True
            )
            thread.start()


if __name__ == "__main__":
    main()
