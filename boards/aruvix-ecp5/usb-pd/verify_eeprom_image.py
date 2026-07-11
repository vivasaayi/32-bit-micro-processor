#!/usr/bin/env python3
"""Validate a TPS25751A full-flash image and optional EEPROM readback."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


EEPROM_SIZE = 64 * 1024
FULL_FLASH_LOW_REGION_OFFSET = b"\x00\x08"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="TI-generated full-flash binary")
    parser.add_argument(
        "--readback",
        type=Path,
        help="optional EEPROM readback; its image-length prefix must match",
    )
    return parser.parse_args()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    args = parse_args()
    image = args.image.read_bytes()

    if not image:
        raise SystemExit("error: image is empty")
    if len(image) > EEPROM_SIZE:
        raise SystemExit(
            f"error: image is {len(image)} bytes; U10 capacity is {EEPROM_SIZE} bytes"
        )
    if not image.startswith(FULL_FLASH_LOW_REGION_OFFSET):
        raise SystemExit(
            "error: image does not start with 00 08; export TI's full-flash binary"
        )

    print(f"image: {args.image}")
    print(f"bytes: {len(image)}")
    print(f"sha256: {digest(image)}")

    if args.readback is not None:
        readback = args.readback.read_bytes()
        if len(readback) < len(image):
            raise SystemExit(
                f"error: readback is {len(readback)} bytes, shorter than the "
                f"{len(image)}-byte image"
            )
        actual = readback[: len(image)]
        if actual != image:
            offset = next(
                index
                for index, (expected, observed) in enumerate(zip(image, actual))
                if expected != observed
            )
            raise SystemExit(
                f"error: readback mismatch at offset 0x{offset:04X}: "
                f"expected 0x{image[offset]:02X}, observed 0x{actual[offset]:02X}"
            )
        print(f"readback: {args.readback}")
        print(f"readback_prefix_sha256: {digest(actual)}")
        print("readback_match: yes")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
