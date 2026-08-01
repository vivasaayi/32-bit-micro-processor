#!/usr/bin/env python3
"""Generate the rev-0.1 fabrication and core-SMT assembly package."""

from __future__ import annotations

import csv
import hashlib
import subprocess
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJECT = "usb-c-multi-rail-power"
BOARD = ROOT / f"{PROJECT}.kicad_pcb"
SCHEMATIC = ROOT / f"{PROJECT}.kicad_sch"
KICAD = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
GERBERS = HERE / "gerbers"
DRILLS = HERE / "drills"
PREVIEWS = HERE / "previews"


def run(*args: str) -> None:
    command = [str(KICAD), *args]
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if completed.returncode:
        raise RuntimeError(
            f"Command failed ({completed.returncode}): {' '.join(command)}\n"
            f"{completed.stdout}\n{completed.stderr}"
        )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    for directory in (HERE, GERBERS, DRILLS, PREVIEWS):
        directory.mkdir(parents=True, exist_ok=True)

    run(
        "pcb", "export", "gerbers", str(BOARD),
        "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--precision", "6", "--check-zones", "--output", str(GERBERS),
    )
    run(
        "pcb", "export", "drill", str(BOARD),
        "--format", "excellon", "--excellon-units", "mm",
        "--excellon-separate-th", "--generate-map", "--map-format", "pdf",
        "--generate-report", "--report-path", str(DRILLS / "drill-report.txt"),
        "--output", str(DRILLS),
    )

    bom_fields = "Reference,Value,Footprint,Manufacturer,MPN,AssemblyVariant,QUANTITY,DNP"
    bom_labels = "Reference,Value,Footprint,Manufacturer,MPN,AssemblyVariant,Quantity,DNP"
    run(
        "sch", "export", "bom", str(SCHEMATIC), "--exclude-dnp",
        "--fields", bom_fields, "--labels", bom_labels,
        "--sort-field", "Reference", "--output", str(HERE / "bom-core-smt.csv"),
    )
    run(
        "sch", "export", "bom", str(SCHEMATIC),
        "--fields", bom_fields, "--labels", bom_labels,
        "--sort-field", "Reference", "--output", str(HERE / "bom-all-options.csv"),
    )
    run(
        "pcb", "export", "pos", str(BOARD), "--format", "csv", "--units", "mm",
        "--side", "both", "--smd-only", "--exclude-dnp",
        "--output", str(HERE / "positions-core-smt.csv"),
    )

    run(
        "sch", "export", "pdf", str(SCHEMATIC), "--black-and-white",
        "--output", str(PREVIEWS / "schematic.pdf"),
    )
    run(
        "pcb", "export", "pdf", str(BOARD), "--layers", "F.Fab,Edge.Cuts",
        "--exclude-value",
        "--sketch-pads-on-fab-layers", "--crossout-DNP-footprints-on-fab-layers",
        "--mode-single", "--output", str(PREVIEWS / "assembly-front.pdf"),
    )
    run(
        "pcb", "export", "svg", str(BOARD),
        "--layers", "F.Cu,F.Mask,F.SilkS,Edge.Cuts", "--subtract-soldermask",
        "--fit-page-to-board", "--exclude-drawing-sheet", "--mode-single",
        "--output", str(PREVIEWS / "board-top.svg"),
    )

    # Verify that the core BOM really is assembly-resolvable before packaging.
    with (HERE / "bom-core-smt.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    missing = [row["Reference"] for row in rows if not row["Manufacturer"] or not row["MPN"]]
    if missing:
        raise RuntimeError(f"Core SMT BOM has missing Manufacturer/MPN fields: {missing}")

    package_files = sorted(
        [*GERBERS.glob("*"), *DRILLS.glob("*"), HERE / "bom-core-smt.csv", HERE / "positions-core-smt.csv", HERE / "fabrication-notes.md"],
        key=lambda path: path.as_posix(),
    )
    checksum_lines = [f"{sha256(path)}  {path.relative_to(HERE)}" for path in package_files if path.is_file()]
    (HERE / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="ascii")
    package_files.append(HERE / "SHA256SUMS")

    archive = HERE / f"{PROJECT}-rev0.1-fab.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in package_files:
            if path.is_file():
                bundle.write(path, path.relative_to(HERE).as_posix())

    print(
        f"Generated {len(list(GERBERS.glob('*')))} Gerber artifacts, "
        f"{len(list(DRILLS.glob('*')))} drill artifacts, {len(rows)} core BOM rows, "
        f"and {archive.name}"
    )


if __name__ == "__main__":
    main()
