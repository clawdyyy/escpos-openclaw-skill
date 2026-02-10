#!/usr/bin/env python3
"""Print a PNG to an ESC/POS network printer (RAW TCP 9100).

This uses the classic *bit image* command (`ESC * m nL nH ...`) similar to
unics' escpos-webhook approach.

It converts the input image to monochrome (1-bit) and sends it as vertical
8-dot stripes.

Env:
  ESCPOS_HOST (required)
  ESCPOS_PORT (default 9100)
  ESCPOS_TWO_COLOR (default 0)  -> if 1, allow red/black via `ESC r n`

Notes:
  - Two-color support is printer-specific (often Epson red/black models).
  - Always switches back to black after printing when two-color is enabled.

Usage:
  python3 scripts/escpos_print_png.py path/to/image.png \
    --width 384 --threshold 180 --dense --color red

"""

from __future__ import annotations

import argparse
import os
import socket
from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

from PIL import Image


ESC = b"\x1b"
GS = b"\x1d"


def env_int(name: str, default: int) -> int:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    try:
        return int(v)
    except ValueError:
        return default


def env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class BitImageStripe:
    """A single ESC * stripe.

    `data` is a sequence of bytes, one byte per column.
    Each byte packs 8 vertical pixels (MSB is top).
    """

    m: int
    nL: int
    nH: int
    data: bytes

    def to_escpos(self) -> bytes:
        return ESC + b"*" + bytes([self.m, self.nL, self.nH]) + self.data


def _composite_alpha_to_white(img: Image.Image) -> Image.Image:
    if img.mode in {"RGBA", "LA"} or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    return img


def image_to_mono_bits(
    img: Image.Image,
    width: Optional[int] = None,
    height: Optional[int] = None,
    threshold: int = 180,
    invert: bool = False,
) -> List[List[int]]:
    """Convert an image to a 2D bit array (rows x cols) of 0/1.

    1 == black dot (printed), 0 == white dot (blank).
    """

    img = _composite_alpha_to_white(img)

    if width is not None or height is not None:
        w0, h0 = img.size
        if width is None:
            width = int(round(w0 * (height / h0)))
        if height is None:
            height = int(round(h0 * (width / w0)))
        width = max(1, int(width))
        height = max(1, int(height))
        img = img.resize((width, height))

    g = img.convert("L")
    w, h = g.size
    px = g.load()

    bits: List[List[int]] = []
    for y in range(h):
        row: List[int] = []
        for x in range(w):
            v = int(px[x, y])
            dot = 1 if v < threshold else 0
            if invert:
                dot = 1 - dot
            row.append(dot)
        bits.append(row)
    return bits


def bits_to_escpos_stripes(bits: List[List[int]], dense: bool = False) -> List[BitImageStripe]:
    """Pack 2D bits into ESC * stripes (8-dot height per stripe)."""

    if not bits:
        return []
    h = len(bits)
    w = len(bits[0])
    if any(len(r) != w for r in bits):
        raise ValueError("bits must be a rectangular array")

    stripes: List[BitImageStripe] = []
    m = 1 if dense else 0

    y = 0
    while y < h:
        row_bytes = bytearray()
        for x in range(w):
            b = 0
            for j in range(8):
                yy = y + j
                if yy < h and bits[yy][x]:
                    b |= 1 << (7 - j)
            row_bytes.append(b)

        n = len(row_bytes)
        nL = n & 0xFF
        nH = (n >> 8) & 0xFF
        stripes.append(BitImageStripe(m=m, nL=nL, nH=nH, data=bytes(row_bytes)))
        y += 8

    return stripes


def escpos_set_color(color: str) -> bytes:
    """ESC r n: n=0 black, n=1 red (printer-specific)."""

    c = color.strip().lower()
    n = 1 if c in {"red", "r", "1"} else 0
    return ESC + b"r" + bytes([n])


def build_payload_for_png(
    png_path: str,
    width: Optional[int],
    height: Optional[int],
    threshold: int,
    dense: bool,
    invert: bool,
    color: str,
    two_color: bool,
    center: bool,
    feed_lines: int,
    cut: bool,
) -> Tuple[bytes, Tuple[int, int]]:
    img = Image.open(png_path)
    bits = image_to_mono_bits(img, width=width, height=height, threshold=threshold, invert=invert)

    h = len(bits)
    w = len(bits[0]) if h else 0

    stripes = bits_to_escpos_stripes(bits, dense=dense)

    b = b""
    b += ESC + b"@"  # init

    if two_color:
        b += escpos_set_color(color)

    if center:
        b += ESC + b"a" + b"\x01"

    for stripe in stripes:
        b += stripe.to_escpos() + b"\n"
        # Small relative feed after each stripe improves some printers.
        b += ESC + b"K" + b"\x14"  # rfeed

    # extra feed
    if feed_lines > 0:
        b += ESC + b"d" + bytes([min(255, int(feed_lines))])

    # always switch back to black if supported
    if two_color:
        b += escpos_set_color("black")

    if cut:
        b += GS + b"V" + b"\x01"

    return b, (w, h)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png", help="Path to PNG/JPG/etc (Pillow-supported)")
    ap.add_argument("--width", type=int, default=None, help="Resize to this width (pixels)")
    ap.add_argument("--height", type=int, default=None, help="Resize to this height (pixels)")
    ap.add_argument("--threshold", type=int, default=180, help="0-255 threshold (lower => darker)")
    ap.add_argument("--dense", action="store_true", help="Use double-density (m=1)")
    ap.add_argument("--invert", action="store_true", help="Invert black/white")
    ap.add_argument("--center", action="store_true", help="Center-align while printing")
    ap.add_argument("--feed", type=int, default=2, help="Extra feed lines after image")
    ap.add_argument("--no-cut", action="store_true", help="Disable cut")
    ap.add_argument("--color", default="black", choices=["black", "red"], help="Two-color: black/red")
    ap.add_argument("--dry-run", action="store_true", help="Do not connect; print payload stats")
    args = ap.parse_args()

    host = os.environ.get("ESCPOS_HOST")
    if not host and not args.dry_run:
        raise SystemExit("ESCPOS_HOST is required (or use --dry-run)")
    port = env_int("ESCPOS_PORT", 9100)

    two_color = env_bool("ESCPOS_TWO_COLOR", False)

    payload, (w, h) = build_payload_for_png(
        args.png,
        width=args.width,
        height=args.height,
        threshold=max(0, min(255, int(args.threshold))),
        dense=bool(args.dense),
        invert=bool(args.invert),
        color=args.color,
        two_color=two_color,
        center=bool(args.center),
        feed_lines=int(args.feed),
        cut=not args.no_cut,
    )

    if args.dry_run:
        print(f"image: {args.png} -> {w}x{h} px")
        print(f"two_color={two_color} color={args.color}")
        print(f"payload: {len(payload)} bytes")
        # Print the first few bytes for debugging.
        print(payload[:64])
        return 0

    with socket.create_connection((host, port), timeout=5) as s:
        s.sendall(payload)

    print(f"sent {len(payload)} bytes to {host}:{port} ({w}x{h}px)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
