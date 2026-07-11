#!/usr/bin/env python3
"""Generate and validate the rev-A PCB placement manifest from KiCad XML."""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMATIC = ROOT / "aruvix-ecp5.kicad_sch"
OUTPUT = ROOT / "placement" / "placement-manifest.csv"
DEFAULT_KICAD_CLI = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
DEFAULT_FOOTPRINTS = Path(
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
)

EDGE_CONNECTORS = {"J1", "J3", "J4", "J5", "J6", "J7", "J8"}
MECHANICAL_REVIEW = EDGE_CONNECTORS | {"U1"}

PLACEMENT_GROUPS = {
    "/POWER + U1 POWER BALLS/": "FPGA power and decoupling",
    "/I/O CONNECTORS/": "Board-edge I/O and expansion",
    "/SERDES + SFP+/": "DCU power and SERDES",
    "/FT2232H DEBUG BRIDGE/": "USB-C and debug",
    "/CONFIG + DEBUG/": "FPGA configuration and recovery",
    "/USB-C PD POWER INPUT/": "USB-C PD power",
    "/SFP+ INTERFACE/": "SFP+ board edge",
    "/CLOCKS/": "Clocking",
}

FIELDNAMES = [
    "Reference",
    "Value",
    "Footprint",
    "Sheet",
    "Placement Group",
    "Priority",
    "Board Edge",
    "DNP",
    "Manufacturer",
    "MPN",
    "Footprint Resolved",
    "Mechanical Review",
    "Placement State",
    "Schematic UUID",
    "Notes",
]


def reference_key(reference: str) -> tuple[str, int, str]:
    match = re.fullmatch(r"([^0-9]+)([0-9]+)(.*)", reference)
    if not match:
        return reference, -1, ""
    return match.group(1), int(match.group(2)), match.group(3)


def find_kicad_cli() -> Path:
    configured = os.environ.get("KICAD_CLI")
    if configured:
        return Path(configured).expanduser()
    discovered = shutil.which("kicad-cli")
    if discovered:
        return Path(discovered)
    return DEFAULT_KICAD_CLI


def export_netlist(output: Path) -> None:
    cli = find_kicad_cli()
    if not cli.is_file():
        raise FileNotFoundError(
            "kicad-cli not found; set KICAD_CLI or pass --netlist"
        )
    subprocess.run(
        [
            str(cli),
            "sch",
            "export",
            "netlist",
            str(SCHEMATIC),
            "--format",
            "kicadxml",
            "-o",
            str(output),
        ],
        check=True,
    )


def footprint_path(footprint: str) -> Path:
    try:
        library, name = footprint.split(":", 1)
    except ValueError as error:
        raise ValueError(f"invalid footprint identifier: {footprint}") from error
    if library == "AruviX_ECP5":
        library_path = ROOT / "AruviX_ECP5.pretty"
    else:
        stock_root = Path(os.environ.get("KICAD_FOOTPRINT_DIR", DEFAULT_FOOTPRINTS))
        library_path = stock_root / f"{library}.pretty"
    return library_path / f"{name}.kicad_mod"


def priority_for(reference: str, sheet: str) -> str:
    if reference in EDGE_CONNECTORS:
        return "10 - lock board edge"
    if reference == "U1":
        return "20 - FPGA datum"
    if sheet in {"/USB-C PD POWER INPUT/", "/FT2232H DEBUG BRIDGE/"}:
        return "30 - USB-C power/debug cluster"
    if sheet == "/POWER + U1 POWER BALLS/":
        return "40 - regulators and FPGA decoupling"
    if sheet in {"/CONFIG + DEBUG/", "/CLOCKS/"}:
        return "50 - configuration and clocks"
    if sheet in {"/SERDES + SFP+/", "/SFP+ INTERFACE/"}:
        return "60 - SERDES and SFP support"
    return "70 - remaining I/O support"


def note_for(reference: str, sheet: str) -> str:
    if reference in EDGE_CONNECTORS:
        return "Verify drawing, insertion direction, overhang, and courtyard before lock"
    if reference == "U1":
        return "Keep provisional until CABGA554 land pattern and escape process are approved"
    if sheet == "/POWER + U1 POWER BALLS/":
        return "Place by rail and quadrant; minimize regulator and decoupling loops"
    if sheet == "/CLOCKS/":
        return "Keep direct to assigned FPGA pins with no test-point stubs"
    if sheet in {"/SERDES + SFP+/", "/SFP+ INTERFACE/"}:
        return "Preserve direct 100-ohm differential paths and continuous reference"
    return ""


def parse_components(netlist: Path) -> list[dict[str, str]]:
    root = ET.parse(netlist).getroot()
    components = root.find("components")
    if components is None:
        raise ValueError("KiCad XML netlist has no components section")

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    missing_footprints: list[str] = []
    for component in components.findall("comp"):
        reference = component.get("ref", "").strip()
        if not reference or reference in seen:
            raise ValueError(f"missing or duplicate component reference: {reference!r}")
        seen.add(reference)

        footprint = (component.findtext("footprint") or "").strip()
        if not footprint:
            missing_footprints.append(reference)
            resolved = False
        else:
            resolved = footprint_path(footprint).is_file()
            if not resolved:
                missing_footprints.append(f"{reference} ({footprint})")

        fields = {
            field.get("name", ""): field.text or ""
            for field in component.findall("./fields/field")
        }
        properties = {
            prop.get("name", "").lower(): prop.get("value", "")
            for prop in component.findall("property")
        }
        sheet_node = component.find("sheetpath")
        sheet = sheet_node.get("names", "/") if sheet_node is not None else "/"
        group = PLACEMENT_GROUPS.get(sheet)
        if group is None:
            raise ValueError(f"unmapped schematic sheet for {reference}: {sheet}")

        rows.append(
            {
                "Reference": reference,
                "Value": component.findtext("value") or "",
                "Footprint": footprint,
                "Sheet": sheet,
                "Placement Group": group,
                "Priority": priority_for(reference, sheet),
                "Board Edge": "YES" if reference in EDGE_CONNECTORS else "NO",
                "DNP": "YES" if "dnp" in properties else "NO",
                "Manufacturer": fields.get("Manufacturer", ""),
                "MPN": fields.get("MPN", ""),
                "Footprint Resolved": "YES" if resolved else "NO",
                "Mechanical Review": "REQUIRED" if reference in MECHANICAL_REVIEW else "STANDARD",
                "Placement State": "UNPLACED" if reference != "U1" else "PROVISIONAL",
                "Schematic UUID": component.findtext("tstamps") or "",
                "Notes": note_for(reference, sheet),
            }
        )

    if missing_footprints:
        raise ValueError("unresolved footprints: " + ", ".join(missing_footprints))
    return sorted(rows, key=lambda row: reference_key(row["Reference"]))


def render_csv(rows: list[dict[str, str]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDNAMES, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlist", type=Path, help="existing KiCad XML netlist")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true", help="verify output is current")
    args = parser.parse_args()

    if args.netlist:
        rows = parse_components(args.netlist)
    else:
        with tempfile.TemporaryDirectory() as directory:
            netlist = Path(directory) / "aruvix-ecp5.xml"
            export_netlist(netlist)
            rows = parse_components(netlist)

    content = render_csv(rows)
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != content:
            raise SystemExit(f"FAIL: placement manifest is stale: {args.output}")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")

    edge_count = sum(row["Board Edge"] == "YES" for row in rows)
    dnp_count = sum(row["DNP"] == "YES" for row in rows)
    print(
        f"PASS: {len(rows)} placement items; all footprints resolved; "
        f"edge={edge_count}; dnp={dnp_count}"
    )


if __name__ == "__main__":
    main()
