#!/usr/bin/env python3
"""Generate the rev-0.1 prototype fabrication and core-SMT package."""

from __future__ import annotations

import csv
import hashlib
import subprocess
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJECT = "usb-c-pd-trigger"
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


def clear_generated(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.iterdir():
        if path.is_file():
            path.unlink()


def main() -> None:
    if not KICAD.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD}")
    for directory in (GERBERS, DRILLS, PREVIEWS):
        clear_generated(directory)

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

    fields = "Reference,Value,Footprint,Manufacturer,MPN,Qualification,AssemblyVariant,Datasheet,QUANTITY,DNP"
    labels = "Reference,Value,Footprint,Manufacturer,MPN,Qualification,AssemblyVariant,Datasheet,Quantity,DNP"
    run(
        "sch", "export", "bom", str(SCHEMATIC), "--exclude-dnp",
        "--fields", fields, "--labels", labels,
        "--sort-field", "Reference", "--output", str(HERE / "bom-core-smt.csv"),
    )
    run(
        "sch", "export", "bom", str(SCHEMATIC),
        "--fields", fields, "--labels", labels,
        "--sort-field", "Reference", "--output", str(HERE / "bom-all-options.csv"),
    )
    run(
        "pcb", "export", "pos", str(BOARD), "--format", "csv", "--units", "mm",
        "--side", "both", "--smd-only", "--exclude-dnp",
        "--output", str(HERE / "positions-core-smt.csv"),
    )
    run("pcb", "export", "ipcd356", str(BOARD), "--output", str(HERE / f"{PROJECT}.d356"))
    run(
        "pcb", "export", "stats", str(BOARD), "--format", "report", "--units", "mm",
        "--subtract-holes-from-board", "--output", str(HERE / "board-statistics.rpt"),
    )

    run(
        "sch", "export", "pdf", str(SCHEMATIC), "--black-and-white",
        "--output", str(PREVIEWS / "schematic.pdf"),
    )
    run(
        "pcb", "export", "pdf", str(BOARD), "--layers", "F.Fab,Edge.Cuts",
        "--exclude-value", "--sketch-pads-on-fab-layers",
        "--crossout-DNP-footprints-on-fab-layers", "--mode-single",
        "--output", str(PREVIEWS / "assembly-front.pdf"),
    )
    for side, layers in (
        ("top", "F.Cu,F.Mask,F.SilkS,Edge.Cuts"),
        ("bottom", "B.Cu,B.Mask,B.SilkS,Edge.Cuts"),
    ):
        run(
            "pcb", "export", "svg", str(BOARD), "--layers", layers,
            "--subtract-soldermask", "--fit-page-to-board", "--exclude-drawing-sheet",
            "--mode-single", "--output", str(PREVIEWS / f"board-{side}.svg"),
        )

    with (HERE / "mechanical-bom.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Item", "Manufacturer", "MPN", "Quantity", "Purpose", "Assembly"])
        writer.writerows([
            ["SW1", "Grayhill", "56A36-01-2-05N", 1, "Non-shorting DP5T selector", "External harness"],
            ["J2 housing", "JST", "SHR-12V-S-B", 1, "Selector PCB mate", "External harness"],
            ["J4 housing", "Molex", "43645-0200", 1, "Full-load output mate", "External harness"],
            ["J4 contacts", "Molex", "43030-0038", 2, "18 AWG female contacts", "External harness"],
        ])

    with (HERE / "bom-core-smt.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    missing = [
        row["Reference"] for row in rows
        if not row["Manufacturer"] or not row["MPN"] or not row["Qualification"]
    ]
    if missing:
        raise RuntimeError(f"Core SMT BOM has unresolved orderable fields: {missing}")

    package_files = sorted(
        [
            *GERBERS.glob("*"), *DRILLS.glob("*"),
            HERE / "bom-core-smt.csv", HERE / "positions-core-smt.csv",
            HERE / "mechanical-bom.csv", HERE / f"{PROJECT}.d356",
            HERE / "board-statistics.rpt", HERE / "fabrication-notes.md",
            HERE / "selector-harness-spec.md",
        ],
        key=lambda path: path.as_posix(),
    )
    checksum_lines = [
        f"{sha256(path)}  {path.relative_to(HERE)}"
        for path in package_files if path.is_file()
    ]
    (HERE / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="ascii")
    package_files.append(HERE / "SHA256SUMS")

    archive = HERE / f"{PROJECT}-rev0.1-prototype-fab.zip"
    if archive.exists():
        archive.unlink()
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
