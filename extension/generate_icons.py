"""Generate the ClauseClear extension icons (no third-party dependencies).

Usage:
    python extension/generate_icons.py

Draws a rounded blue square with a white open ring ("C") using supersampling
for smooth edges, then writes PNGs with the standard library only.
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

SIZES = (16, 32, 48, 128)
OUT_DIR = Path(__file__).resolve().parent / "icons"
BLUE = (37, 99, 235)
WHITE = (255, 255, 255)
SUPERSAMPLE = 4


def _inside_rounded_rect(x: float, y: float, size: float, radius: float) -> bool:
    if x < 0 or y < 0 or x > size or y > size:
        return False
    cx = min(max(x, radius), size - radius)
    cy = min(max(y, radius), size - radius)
    dx = x - cx
    dy = y - cy
    return dx * dx + dy * dy <= radius * radius


def _sample(x: float, y: float, size: float) -> tuple[int, int, int, int]:
    radius = size * 0.22
    if not _inside_rounded_rect(x, y, size, radius):
        return (0, 0, 0, 0)

    cx = cy = size / 2
    dx = x - cx
    dy = y - cy
    distance = math.hypot(dx, dy)
    outer = size * 0.30
    inner = size * 0.17
    if inner <= distance <= outer:
        angle = math.degrees(math.atan2(dy, dx))
        if not (-42 <= angle <= 42):
            return (*WHITE, 255)
    return (*BLUE, 255)


def render(size: int) -> list[list[tuple[int, int, int, int]]]:
    rows = []
    scale = size / 128
    for py in range(size):
        row = []
        for px in range(size):
            r = g = b = a = 0
            for sy in range(SUPERSAMPLE):
                for sx in range(SUPERSAMPLE):
                    x = (px + (sx + 0.5) / SUPERSAMPLE) * scale
                    y = (py + (sy + 0.5) / SUPERSAMPLE) * scale
                    sr, sg, sb, sa = _sample(x, y, 128)
                    r += sr * sa
                    g += sg * sa
                    b += sb * sa
                    a += sa
            count = SUPERSAMPLE * SUPERSAMPLE
            if a == 0:
                row.append((0, 0, 0, 0))
            else:
                row.append((r // a, g // a, b // a, a // count))
        rows.append(row)
    return rows


def write_png(path: Path, rows: list[list[tuple[int, int, int, int]]]) -> None:
    height = len(rows)
    width = len(rows[0])
    raw = b"".join(
        b"\x00" + b"".join(bytes(pixel) for pixel in row) for row in rows
    )

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for size in SIZES:
        write_png(OUT_DIR / f"icon{size}.png", render(size))
        print(f"wrote {OUT_DIR / f'icon{size}.png'}")


if __name__ == "__main__":
    main()
