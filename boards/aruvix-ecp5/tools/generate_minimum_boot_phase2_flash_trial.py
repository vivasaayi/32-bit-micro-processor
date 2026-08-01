#!/usr/bin/env python3
"""Generate the flash trial with isolated pcbnew worker processes."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path


WORKER = Path(__file__).with_name("minimum_boot_phase2_flash_worker.py")
PULL_SEQUENCE = (
    "FLASH_IO2_WP_N",
    "FLASH_MISO",
    "FLASH_CS_N",
    "FLASH_IO3_HOLD_N",
    "FLASH_MOSI",
    "FPGA_MCLK_RAW",
)


def run(*arguments: str) -> None:
    subprocess.run([sys.executable, str(WORKER), *arguments], check=True)
    time.sleep(1.0)


def main() -> None:
    run("--primary")
    for net_name in PULL_SEQUENCE:
        run("--append-pull", net_name)
    run("--finalize")


if __name__ == "__main__":
    main()
