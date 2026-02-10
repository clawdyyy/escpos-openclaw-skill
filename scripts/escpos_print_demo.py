#!/usr/bin/env python3
"""Print a small ESC/POS demo ticket to a RAW 9100 network printer.

This script is dependency-free.

Env:
  ESCPOS_HOST (required)
  ESCPOS_PORT (default 9100)
  ESCPOS_ENCODING (default gbk)
  ESCPOS_CHINESE_MODE (default 1)
  ESCPOS_TWO_COLOR (default 0)

Usage:
  python3 scripts/escpos_print_demo.py [--color red|black]
"""

from __future__ import annotations

import argparse
import os
import socket
from datetime import datetime


ESC = b"\x1b"
GS = b"\x1d"
FS = b"\x1c"


def env_int(name: str, default: int) -> int:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    try:
        return int(v)
    except ValueError:
        return default


def get_encoding() -> str:
    return os.getenv("ESCPOS_ENCODING", "gbk")


def enc(text: str) -> bytes:
    return (text or "").encode(get_encoding(), errors="replace")


def build_payload(color: str = "black") -> bytes:
    chinese_mode = env_int("ESCPOS_CHINESE_MODE", 1) == 1
    two_color = env_int("ESCPOS_TWO_COLOR", 0) == 1

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    b = b""
    b += ESC + b"@"  # init

    if two_color:
        if color.lower() in {"red", "r", "1"}:
            b += ESC + b"r" + b"\x01"
        else:
            b += ESC + b"r" + b"\x00"

    # Big centered title
    b += ESC + b"a" + b"\x01"  # center
    b += ESC + b"E" + b"\x01"  # bold on
    b += GS + b"!" + b"\x11"   # 2x width + 2x height
    b += b"UNICS\n"
    b += GS + b"!" + b"\x00"
    b += ESC + b"E" + b"\x00"  # bold off

    b += b"\n"

    if chinese_mode:
        b += FS + b"&"
        b += enc("Boredom eviction ticket ✅\n")
        b += enc(f"Time: {now}\n")
        b += enc("You asked to be annoyed. Consider this official.\n")
        b += enc("(If you see garbled text, switch encoding/codepage.)\n")
        b += FS + b"."
    else:
        b += f"Time: {now}\n".encode("utf-8")
        b += b"Hello from ESC/POS!\n"

    b += b"\n"
    b += ESC + b"a" + b"\x00"  # left
    b += enc("- printer works\n")
    b += enc("- you are not bored anymore\n")
    b += enc("- touch grass (later)\n")

    # extra feed
    b += ESC + b"d" + b"\x08"

    # always switch back to black if supported
    if two_color:
        b += ESC + b"r" + b"\x00"

    # cut
    b += GS + b"V" + b"\x01"

    return b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--color", default="black", choices=["black", "red"])
    args = ap.parse_args()

    host = os.environ.get("ESCPOS_HOST")
    if not host:
        raise SystemExit("ESCPOS_HOST is required")
    port = env_int("ESCPOS_PORT", 9100)

    payload = build_payload(color=args.color)

    with socket.create_connection((host, port), timeout=5) as s:
        s.sendall(payload)

    print(f"sent {len(payload)} bytes to {host}:{port} (color={args.color})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
