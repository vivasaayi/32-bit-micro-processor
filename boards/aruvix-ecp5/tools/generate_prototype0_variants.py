#!/usr/bin/env python3
"""Generate Prototype-0 staged assembly variants from the placement manifest."""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "placement" / "placement-manifest.csv"
OUTPUT = ROOT / "prototype-0" / "assembly-variants.csv"
REPORT = ROOT / "prototype-0" / "assembly-variants.md"


def references(start: str, first: int, last: int) -> set[str]:
    return {f"{start}{number}" for number in range(first, last + 1)}


P0_A = (
    references("C", 1, 12)
    | references("L", 1, 3)
    | references("R", 1, 7)
    | references("TP", 1, 5)
    | {"U2", "U3", "U4", "J3"}
    | references("C", 135, 143)
    | references("R", 83, 87)
    | {"J9", "U9", "U10", "U11"}
)

P0_B_ADDITIONS = (
    {"U1"}
    | references("C", 13, 81)
    | references("C", 82, 95)
    | references("FB", 1, 4)
    | {"R8", "R12"}
    | references("C", 102, 102)
    | references("R", 33, 49)
    | {"J2", "SW1", "U5"}
    | references("C", 103, 115)
    | references("R", 50, 57)
    | {"R60", "R61", "U6", "U7", "U8", "Y2"}
    | {"C116", "C117", "FB8", "R62", "Y3"}
    | references("D", 15, 22)
    | references("R", 73, 82)
    | {"SW2", "SW3"}
)


def rationale(reference: str, p0_a: bool, p0_b: bool) -> str:
    if p0_a:
        return "P0-A power-path, regulator, sequencing, or measurement population"
    if p0_b:
        return "P0-B FPGA configuration, clock, debug/UART, decoupling, or local UI"
    return "P0-C optional interface or full-feature population"


def main() -> None:
    with MANIFEST.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    by_reference = {row["Reference"]: row for row in rows}
    if len(rows) != 296 or len(by_reference) != len(rows):
        raise ValueError("placement manifest must contain 296 unique references")

    missing_a = P0_A - by_reference.keys()
    missing_b = P0_B_ADDITIONS - by_reference.keys()
    if missing_a or missing_b:
        raise ValueError(
            f"variant rules reference missing parts: A={sorted(missing_a)} "
            f"B={sorted(missing_b)}"
        )

    p0_b = P0_A | P0_B_ADDITIONS
    output_rows = []
    counts = {"P0-A": 0, "P0-B": 0, "P0-C": 0}
    for row in rows:
        reference = row["Reference"]
        baseline_dnp = row["DNP"] == "YES"
        populate_a = reference in P0_A and not baseline_dnp
        populate_b = reference in p0_b and not baseline_dnp
        populate_c = not baseline_dnp
        states = {
            "P0-A": "POPULATE" if populate_a else "DNP",
            "P0-B": "POPULATE" if populate_b else "DNP",
            "P0-C": "POPULATE" if populate_c else "DNP",
        }
        for variant, state in states.items():
            counts[variant] += state == "POPULATE"
        output_rows.append(
            {
                "Reference": reference,
                "Value": row["Value"],
                "Footprint": row["Footprint"],
                "P0-A power": states["P0-A"],
                "P0-B minimum FPGA": states["P0-B"],
                "P0-C full": states["P0-C"],
                "Rationale": rationale(reference, populate_a, populate_b),
            }
        )

    expected = {"P0-A": 46, "P0-B": 209, "P0-C": 279}
    if counts != expected:
        raise ValueError(f"variant population counts drifted: {counts} != {expected}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(output_rows[0])
    with OUTPUT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output_rows)

    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 assembly variants",
                "",
                "Status: **generated population intent; not an orderable BOM**.",
                "",
                "All variants use the same PCB fabrication data. `assembly-variants.csv`",
                "controls population only; manufacturer ordering codes, approved alternates,",
                "quantities, and distributor/fabricator part matching remain release gates.",
                "",
                "| Variant | Populated references | Purpose |",
                "| --- | ---: | --- |",
                f"| P0-A power | {counts['P0-A']} | USB-C PD, regulators, sequencing, and rail measurement without U1 |",
                f"| P0-B minimum FPGA | {counts['P0-B']} | P0-A plus U1, configuration, clocks, direct/USB JTAG, UART, and local UI |",
                f"| P0-C full | {counts['P0-C']} | Every non-DNP baseline feature |",
                "",
                "P0-B intentionally powers the captured DCU0 analog rails and keeps the",
                "R8/R12 unused-DCU straps populated even when its first bitstream does not",
                "exercise SFP+. J1, the SFP support circuit, and Y1 are reserved for P0-C.",
                "",
                "Baseline DNP parts remain DNP in all three variants. Any assembly-house",
                "variant export must be diffed against this file before ordering.",
                "",
            ]
        ),
        encoding="ascii",
    )
    print(
        f"PASS: generated P0 variants A={counts['P0-A']} "
        f"B={counts['P0-B']} C={counts['P0-C']}"
    )


if __name__ == "__main__":
    main()
