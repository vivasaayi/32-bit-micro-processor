#!/usr/bin/env python3
"""Generate the provisional CABGA554 power and ground plane-entry trial."""

from __future__ import annotations

import csv
import math
from collections import Counter
from pathlib import Path

import pcbnew

from generate_bga_escape_trial import (
    DOGBONE_DRILL,
    DOGBONE_WIDTH,
    U1_LAND_DIAMETER,
    add_track,
    add_via,
    bottom_pad_conflicts,
    point_to_segment_distance,
    write_project,
)
from generate_placement_board import point
from generate_placement_manifest import ROOT
from generate_provisional_placement import (
    BALL_MAP,
    DOGBONE_CLEARANCE,
    DOGBONE_VIA_DIAMETER,
    power_dogbone_sites,
)


INPUT = ROOT / "routing" / "aruvix-ecp5-bga-escape-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-power-escape-trial.kicad_pcb"
REPORT = ROOT / "routing" / "power-escape-trial-report.md"
CSV_REPORT = ROOT / "routing" / "power-escape-trial.csv"
EXPECTED_SIGNAL_VIAS = 56
EXPECTED_SIGNAL_SEGMENTS = 61


def validate_power_geometry(
    board: pcbnew.BOARD,
    power_sites: dict[str, tuple[float, float]],
) -> None:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    items = list(board.GetTracks())
    vias = [item for item in items if isinstance(item, pcbnew.PCB_VIA)]
    segments = [item for item in items if not isinstance(item, pcbnew.PCB_VIA)]
    if len(vias) != EXPECTED_SIGNAL_VIAS + len(power_sites):
        raise ValueError(
            f"power escape trial has {len(vias)} vias, expected "
            f"{EXPECTED_SIGNAL_VIAS + len(power_sites)}"
        )
    if len(segments) != EXPECTED_SIGNAL_SEGMENTS + len(power_sites):
        raise ValueError(
            f"power escape trial has {len(segments)} segments, expected "
            f"{EXPECTED_SIGNAL_SEGMENTS + len(power_sites)}"
        )
    positions = [
        (
            round(pcbnew.ToMM(via.GetPosition().x), 3),
            round(pcbnew.ToMM(via.GetPosition().y), 3),
        )
        for via in vias
    ]
    if len(positions) != len(set(positions)):
        raise ValueError("signal and power escape trials share a via site")

    for ball, site in power_sites.items():
        conflicts = bottom_pad_conflicts(board, site)
        if conflicts:
            raise ValueError(
                f"power dogbone via for {ball} conflicts with bottom pads: "
                + ", ".join(conflicts)
            )
        source = pads[ball]
        start = (
            pcbnew.ToMM(source.GetPosition().x),
            pcbnew.ToMM(source.GetPosition().y),
        )
        for other_ball, other_pad in pads.items():
            other = (
                pcbnew.ToMM(other_pad.GetPosition().x),
                pcbnew.ToMM(other_pad.GetPosition().y),
            )
            via_gap = (
                math.hypot(site[0] - other[0], site[1] - other[1])
                - DOGBONE_VIA_DIAMETER / 2
                - U1_LAND_DIAMETER / 2
            )
            if via_gap + 1e-6 < DOGBONE_CLEARANCE:
                raise ValueError(
                    f"power via for {ball} has {via_gap:.3f} mm clearance "
                    f"to U1 pad {other_ball}"
                )
            if other_ball == ball:
                continue
            track_gap = (
                point_to_segment_distance(other, start, site)
                - U1_LAND_DIAMETER / 2
                - DOGBONE_WIDTH / 2
            )
            if track_gap + 1e-6 < DOGBONE_CLEARANCE:
                raise ValueError(
                    f"power track for {ball} has {track_gap:.3f} mm clearance "
                    f"to U1 pad {other_ball}"
                )


def write_reports(rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "Ball",
        "Net",
        "Treatment",
        "Start X mm",
        "Start Y mm",
        "Via X mm",
        "Via Y mm",
        "Trace mm",
        "Via mm",
    ]
    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["Net"] for row in rows)
    lines = [
        "# CABGA554 provisional power/ground escape report",
        "",
        "Status: **one-via-per-required-ball plane-entry experiment; not a",
        "fabrication route**.",
        "",
        f"- Power/ground/DCU0 balls exercised: {len(rows)}",
        f"- Ground dogbones: {counts['GND']}",
        f"- 1.2 V core dogbones: {counts['+1V2']}",
        f"- 2.5 V dogbones: {counts['+2V5']}",
        f"- 3.3 V dogbones: {counts['+3V3']}",
        f"- Filtered DCU0 dogbones: {sum(count for net, count in counts.items() if net.startswith('DCU0_'))}",
        f"- Combined signal and power through vias: {EXPECTED_SIGNAL_VIAS + len(rows)}",
        f"- Geometry: {DOGBONE_WIDTH:.2f} mm trace, "
        f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f} mm via",
        "- Bottom-pad conflicts: 0",
        "- Shared via sites: 0",
        "",
        "## Interpretation",
        "",
        "- Each required GND, core, bank, and used-DCU supply ball has a unique",
        "  through-via candidate suitable for connection to the intended plane.",
        "- The board still needs plane zones, return-path review, and decoupling",
        "  connection routing; this trial only proves local BGA plane entry.",
        "- One via per ball is intentionally conservative and may be reduced only",
        "  after PDN and fabricator review.",
        "- Optional unused-DCU strap balls are excluded from this trial.",
        "",
        "Per-ball geometry is recorded in `power-escape-trial.csv`.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="ascii")


def generate() -> int:
    board = pcbnew.LoadBoard(str(INPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    power_sites = power_dogbone_sites(footprints)
    report_rows = []
    for ball in sorted(power_sites):
        pad = pads[ball]
        site = power_sites[ball]
        endpoint = point(*site)
        add_track(board, ball, pad.GetNet(), pad.GetPosition(), endpoint, DOGBONE_WIDTH)
        add_via(board, ball, pad.GetNet(), endpoint)
        report_rows.append(
            {
                "Ball": ball,
                "Net": pad.GetNetname(),
                "Treatment": ball_rows[ball]["Treatment"],
                "Start X mm": f"{pcbnew.ToMM(pad.GetPosition().x):.3f}",
                "Start Y mm": f"{pcbnew.ToMM(pad.GetPosition().y):.3f}",
                "Via X mm": f"{site[0]:.3f}",
                "Via Y mm": f"{site[1]:.3f}",
                "Trace mm": f"{DOGBONE_WIDTH:.2f}",
                "Via mm": f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f}",
            }
        )

    board.GetTitleBlock().SetRevision("0.5-power-escape-trial")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    write_reports(sorted(report_rows, key=lambda row: row["Ball"]))
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_power_geometry(saved, power_sites)
    return len(power_sites)


def main() -> None:
    count = generate()
    print(f"PASS: generated {count} power/ground dogbones in {OUTPUT}")


if __name__ == "__main__":
    main()
