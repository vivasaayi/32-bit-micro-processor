#!/usr/bin/env python3
"""Regenerate the USB-C 5 V breakout fabrication and assembly outputs."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJECT = "usb-c-5v-breakout"
BOARD = ROOT / f"{PROJECT}.kicad_pcb"
SOURCE_BOM = ROOT / "bom" / f"{PROJECT}-bom.csv"
KICAD = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
GERBERS = HERE / "gerbers"
DRILLS = HERE / "drill"
ASSEMBLY = HERE / "assembly"
REVIEW = HERE / "review"


def run(*args: str) -> None:
    command = [str(KICAD), *args]
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if completed.returncode:
        raise RuntimeError(
            f"Command failed ({completed.returncode}): {' '.join(command)}\n"
            f"{completed.stdout}\n{completed.stderr}"
        )


def clear_generated(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.iterdir():
        if path.is_file():
            path.unlink()


def normalize_generated_text(path: Path) -> None:
    """Remove exporter-only trailing whitespace for stable review diffs."""
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


def main() -> None:
    if not KICAD.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD}")
    for directory in (GERBERS, DRILLS, REVIEW):
        clear_generated(directory)
    ASSEMBLY.mkdir(parents=True, exist_ok=True)

    run(
        "pcb", "export", "gerbers", str(BOARD),
        "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--precision", "6", "--no-protel-ext", "--check-zones", "--output", str(GERBERS),
    )
    run(
        "pcb", "export", "drill", str(BOARD),
        "--format", "excellon", "--excellon-units", "mm",
        "--excellon-separate-th", "--generate-map", "--map-format", "svg",
        "--generate-report", "--report-path", str(DRILLS / f"{PROJECT}-drill.rpt"),
        "--output", str(DRILLS),
    )
    run(
        "pcb", "export", "pos", str(BOARD), "--format", "csv", "--units", "mm",
        "--side", "both", "--exclude-dnp", "--output", str(ASSEMBLY / f"{PROJECT}-pos.csv"),
    )
    shutil.copy2(SOURCE_BOM, ASSEMBLY / f"{PROJECT}-bom.csv")
    run("pcb", "export", "ipcd356", str(BOARD), "--output", str(HERE / f"{PROJECT}.d356"))
    run(
        "pcb", "export", "stats", str(BOARD), "--format", "report", "--units", "mm",
        "--subtract-holes-from-board", "--output", str(HERE / "board-statistics.rpt"),
    )

    plots = (
        ("top.svg", "F.Cu,F.Mask,F.SilkS,Edge.Cuts", True),
        ("bottom.svg", "B.Cu,B.Mask,B.SilkS,Edge.Cuts", True),
        ("in1-vdd.svg", "In1.Cu,Edge.Cuts", False),
        ("in2-signals.svg", "In2.Cu,Edge.Cuts", False),
    )
    for filename, layers, subtract_mask in plots:
        args = [
            "pcb", "export", "svg", str(BOARD), "--layers", layers,
            "--fit-page-to-board", "--exclude-drawing-sheet", "--mode-single",
            "--output", str(REVIEW / filename),
        ]
        if subtract_mask:
            args.insert(6, "--subtract-soldermask")
        run(*args)
        normalize_generated_text(REVIEW / filename)

    print(
        f"Generated {len(list(GERBERS.glob('*')))} Gerber artifacts, "
        f"{len(list(DRILLS.glob('*')))} drill artifacts, assembly BOM/PnP, "
        "IPC-D-356, statistics, and four review plots"
    )


if __name__ == "__main__":
    main()
