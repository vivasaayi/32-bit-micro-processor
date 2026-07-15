#!/usr/bin/env python3
"""Generate the configuration-control trial with isolated pcbnew workers."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path


WORKER = Path(__file__).with_name("minimum_boot_phase3_config_worker.py")
CONTROL_SEQUENCE = (
    "FPGA_CFG1",
    "FPGA_CFG2",
    "FPGA_INITN",
    "FPGA_CFG0",
    "FPGA_PROGRAMN",
    "FPGA_DONE",
)


def run(*arguments: str) -> None:
    subprocess.run([sys.executable, str(WORKER), *arguments], check=True)
    time.sleep(1.0)


def main() -> None:
    run("--initialize")
    for net_name in CONTROL_SEQUENCE:
        run("--append-control", net_name)
    run("--append-program-switch")
    run("--append-program-ground")
    run("--append-program-header")
    run("--finalize")


if __name__ == "__main__":
    main()
