"""Generate deterministic synthetic image assets without opening application data."""
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "synthetic-demo"


def png(path, base, mark):
    width = height = 96
    rows = []
    for y in range(height):
        row = bytearray()
        for x in range(width):
            color = mark if 35 <= x < 61 and 35 <= y < 61 else base
            row.extend(color)
        rows.append(b"\0" + bytes(row))
    raw = b"".join(rows)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    content = b"\x89PNG\r\n\x1a\n"
    content += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    content += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(content)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    png(DEST / "quality-reference.png", (90, 100, 110), (90, 100, 110))
    png(DEST / "quality-inspection.png", (90, 100, 110), (130, 100, 90))
    print("Generated two SYNTHETIC QualityVision PNG assets; no database was accessed.")
