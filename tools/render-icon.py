#!/usr/bin/env python3
"""Writes icon.svg and images/campertron.png from Campertron's approved canonical icon.

The source is assets/icon/campertron-icon.svg in https://github.com/ShaunAnthonyHathaway/Campertron. This script refuses
any other bytes: icon.svg is an exact copy of the source, and images/campertron.png is the source rendered at 512 by 512
pixels by rsvg-convert, keeping only the IHDR, IDAT and IEND chunks (as Campertron's own icon generator does), so the
same rsvg-convert version always gives the same bytes. It never redesigns, resizes another raster or uses the network.

Needs Python 3 (standard library only) and rsvg-convert (librsvg). Run from anywhere:
    python3 -I tools/render-icon.py PATH/TO/Campertron/assets/icon/campertron-icon.svg
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_SHA256 = "0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb"
SIZE = 512


def fail(message):
    sys.exit(f"render-icon: {message}")


def main():
    if len(sys.argv) != 2:
        fail("usage: python3 -I tools/render-icon.py PATH/TO/campertron-icon.svg")
    source = open(sys.argv[1], "rb").read()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        fail("the source is not Campertron's approved campertron-icon.svg")
    with tempfile.TemporaryDirectory(prefix="campertron-unraid-icon-") as folder:
        svg = os.path.join(folder, "source.svg")
        raw = os.path.join(folder, "raw.png")
        with open(svg, "wb") as out:
            out.write(source)
        subprocess.run(["rsvg-convert", "--width", str(SIZE), "--height", str(SIZE), "--format", "png",
                        "--output", raw, svg], check=True)
        data = open(raw, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("the render is not a PNG")
    if struct.unpack(">IIBB", data[16:26]) != (SIZE, SIZE, 8, 6):
        fail("the render is not a 512 by 512 8-bit RGBA image")
    kept, kinds, i = data[:8], [], 8
    while i < len(data):
        length, kind = struct.unpack(">I4s", data[i:i + 8])
        kinds.append(kind)
        if kind in (b"IHDR", b"IDAT", b"IEND"):
            kept += data[i:i + 12 + length]
        elif kind[0:1].isupper():
            fail(f"the render has an unexpected critical chunk {kind!r}")
        i += 12 + length
    if kinds[0] != b"IHDR" or kinds[-1] != b"IEND" or b"IDAT" not in kinds:
        fail(f"the render is not a complete PNG: {kinds}")
    with open(os.path.join(ROOT, "icon.svg"), "wb") as out:
        out.write(source)
    os.makedirs(os.path.join(ROOT, "images"), exist_ok=True)
    with open(os.path.join(ROOT, "images", "campertron.png"), "wb") as out:
        out.write(kept)
    print(f"icon.svg {len(source)} bytes, sha256 {SOURCE_SHA256}")
    print(f"images/campertron.png {len(kept)} bytes, sha256 {hashlib.sha256(kept).hexdigest()}")


if __name__ == "__main__":
    main()
