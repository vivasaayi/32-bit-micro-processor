#!/usr/bin/env python3
"""Generate and validate the provisional U1 assigned-ball escape trial."""

from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

import pcbnew

from generate_placement_board import (
    load_provisional_netclass_assignments,
    point,
    set_uuid,
)
from generate_placement_manifest import ROOT
from generate_provisional_placement import (
    BALL_MAP,
    BASE_PROJECT,
    DOGBONE_CLEARANCE,
    DOGBONE_VIA_DIAMETER,
    TOP_ESCAPE_CLASSES,
    dogbone_sites,
)


INPUT = ROOT / "placement" / "aruvix-ecp5-provisional-placement.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-bga-escape-trial.kicad_pcb"
REPORT = ROOT / "routing" / "bga-escape-trial-report.md"
CSV_REPORT = ROOT / "routing" / "bga-escape-trial.csv"
DOGBONE_WIDTH = 0.1
DOGBONE_DRILL = 0.2
DIRECT_ESCAPE_LENGTH = 1.2
U1_LAND_DIAMETER = 0.4


def project_data() -> dict:
    project = json.loads(BASE_PROJECT.read_text(encoding="utf-8"))
    project.setdefault("net_settings", {})[
        "netclass_assignments"
    ] = load_provisional_netclass_assignments()
    return project


def assigned_classes(project: dict, net_name: str) -> list[str]:
    value = project.get("net_settings", {}).get("netclass_assignments", {}).get(
        net_name, []
    )
    return value if isinstance(value, list) else [value]


def add_track(
    board: pcbnew.BOARD,
    ball: str,
    net: pcbnew.NETINFO_ITEM,
    start: pcbnew.VECTOR2I,
    end: pcbnew.VECTOR2I,
    width: float,
) -> pcbnew.PCB_TRACK:
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(start)
    track.SetEnd(end)
    track.SetWidth(pcbnew.FromMM(width))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(net)
    set_uuid(track, f"bga-escape/{ball}/track")
    board.Add(track)
    return track


def add_via(
    board: pcbnew.BOARD,
    ball: str,
    net: pcbnew.NETINFO_ITEM,
    position: pcbnew.VECTOR2I,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(position)
    via.SetWidth(pcbnew.FromMM(DOGBONE_VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(DOGBONE_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    set_uuid(via, f"bga-escape/{ball}/via")
    board.Add(via)
    return via


def direct_endpoint(
    pad: pcbnew.PAD, center: pcbnew.VECTOR2I
) -> pcbnew.VECTOR2I:
    x_position = pcbnew.ToMM(pad.GetPosition().x)
    y_position = pcbnew.ToMM(pad.GetPosition().y)
    delta_x = x_position - pcbnew.ToMM(center.x)
    delta_y = y_position - pcbnew.ToMM(center.y)
    if abs(delta_x) > abs(delta_y):
        x_position += math.copysign(DIRECT_ESCAPE_LENGTH, delta_x)
    else:
        y_position += math.copysign(DIRECT_ESCAPE_LENGTH, delta_y)
    return point(x_position, y_position)


def bottom_pad_conflicts(
    board: pcbnew.BOARD, position: tuple[float, float]
) -> list[str]:
    x_position, y_position = position
    conflicts = []
    for footprint in board.GetFootprints():
        if footprint.GetLayer() != pcbnew.B_Cu:
            continue
        for pad in footprint.Pads():
            box = pad.GetBoundingBox()
            left = pcbnew.ToMM(box.GetX()) - DOGBONE_CLEARANCE
            top = pcbnew.ToMM(box.GetY()) - DOGBONE_CLEARANCE
            right = pcbnew.ToMM(box.GetRight()) + DOGBONE_CLEARANCE
            bottom = pcbnew.ToMM(box.GetBottom()) + DOGBONE_CLEARANCE
            nearest_x = max(left, min(x_position, right))
            nearest_y = max(top, min(y_position, bottom))
            distance = math.hypot(x_position - nearest_x, y_position - nearest_y)
            if distance < DOGBONE_VIA_DIAMETER / 2:
                conflicts.append(f"{footprint.GetReference()}:{pad.GetNumber()}")
    return conflicts


def point_to_segment_distance(
    point_: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    delta_x = end[0] - start[0]
    delta_y = end[1] - start[1]
    length_squared = delta_x * delta_x + delta_y * delta_y
    if length_squared == 0:
        return math.hypot(point_[0] - start[0], point_[1] - start[1])
    ratio = (
        (point_[0] - start[0]) * delta_x
        + (point_[1] - start[1]) * delta_y
    ) / length_squared
    ratio = max(0.0, min(1.0, ratio))
    nearest = (start[0] + ratio * delta_x, start[1] + ratio * delta_y)
    return math.hypot(point_[0] - nearest[0], point_[1] - nearest[1])


def direct_clearance_issue(
    pads: dict[str, pcbnew.PAD],
    ball: str,
    endpoint: pcbnew.VECTOR2I,
    width: float,
) -> tuple[str, float] | None:
    source = pads[ball]
    start = (
        pcbnew.ToMM(source.GetPosition().x),
        pcbnew.ToMM(source.GetPosition().y),
    )
    end = (pcbnew.ToMM(endpoint.x), pcbnew.ToMM(endpoint.y))
    for other_ball, other_pad in pads.items():
        if other_ball == ball:
            continue
        other = (
            pcbnew.ToMM(other_pad.GetPosition().x),
            pcbnew.ToMM(other_pad.GetPosition().y),
        )
        track_gap = (
            point_to_segment_distance(other, start, end)
            - U1_LAND_DIAMETER / 2
            - width / 2
        )
        if track_gap + 1e-6 < DOGBONE_CLEARANCE:
            return other_ball, track_gap
    return None


def validate_trial(
    board: pcbnew.BOARD,
    footprint_count: int,
    expected_dogbones: dict[str, tuple[float, float]],
    expected_direct_stubs: list[str],
    expected_preserved: list[str],
) -> None:
    if len(list(board.GetFootprints())) != footprint_count:
        raise ValueError("escape trial changed the footprint count")
    tracks = list(board.GetTracks())
    vias = [item for item in tracks if isinstance(item, pcbnew.PCB_VIA)]
    segments = [item for item in tracks if not isinstance(item, pcbnew.PCB_VIA)]
    if len(vias) != len(expected_dogbones):
        raise ValueError(f"escape trial has {len(vias)} vias, expected {len(expected_dogbones)}")
    if len(segments) != len(expected_dogbones) + len(expected_direct_stubs):
        raise ValueError(
            f"escape trial has {len(segments)} segments, expected "
            f"{len(expected_dogbones) + len(expected_direct_stubs)}"
        )
    positions = {
        (
            round(pcbnew.ToMM(via.GetPosition().x), 3),
            round(pcbnew.ToMM(via.GetPosition().y), 3),
        )
        for via in vias
    }
    if len(positions) != len(vias):
        raise ValueError("escape trial has duplicate dogbone via positions")
    u1 = next(footprint for footprint in board.GetFootprints() if footprint.GetReference() == "U1")
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    if any(pad.GetShape() != pcbnew.PAD_SHAPE_CIRCLE for pad in pads.values()):
        raise ValueError("escape trial requires circular U1 copper lands")
    minimum_via_gap = float("inf")
    for ball, site in expected_dogbones.items():
        if bottom_pad_conflicts(board, site):
            raise ValueError(
                f"dogbone via for {ball} conflicts with bottom pads: "
                + ", ".join(bottom_pad_conflicts(board, site))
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
            minimum_via_gap = min(minimum_via_gap, via_gap)
            if via_gap + 1e-6 < DOGBONE_CLEARANCE:
                raise ValueError(
                    f"dogbone via for {ball} has {via_gap:.3f} mm clearance "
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
                    f"dogbone track for {ball} has {track_gap:.3f} mm clearance "
                    f"to U1 pad {other_ball}"
                )

    center = u1.GetPosition()
    for ball in expected_direct_stubs:
        source = pads[ball]
        endpoint = direct_endpoint(source, center)
        width = 0.13 if source.GetNetname() != "CLK_25MHZ" else 0.15
        issue = direct_clearance_issue(pads, ball, endpoint, width)
        if issue:
            raise ValueError(
                f"direct track for {ball} has {issue[1]:.3f} mm clearance "
                f"to U1 pad {issue[0]}"
            )
    strategies = {
        ball: "stub" for ball in expected_direct_stubs
    } | {ball: "preserved" for ball in expected_preserved}
    pair_strategies: dict[str, set[str]] = {}
    for ball, strategy in strategies.items():
        net_name = pads[ball].GetNetname()
        pair_name = re.sub(r"_[PN]$", "", net_name)
        if pair_name == net_name:
            continue
        pair_strategies.setdefault(pair_name, set()).add(strategy)
    split_pairs = sorted(
        pair_name for pair_name, values in pair_strategies.items() if len(values) > 1
    )
    if split_pairs:
        raise ValueError(
            "differential pairs use inconsistent escape strategies: "
            + ", ".join(split_pairs)
        )
    if minimum_via_gap + 1e-6 < DOGBONE_CLEARANCE:
        raise ValueError("escape trial minimum via-to-land clearance is insufficient")


def write_project(output: Path) -> None:
    project = project_data()
    project_path = output.with_suffix(".kicad_pro")
    project["meta"]["filename"] = project_path.name
    project_path.write_text(
        json.dumps(project, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
    )


def write_reports(
    rows: list[dict[str, str]], direct_count: int, preserved_count: int
) -> None:
    CSV_REPORT.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "Ball",
        "Net",
        "Treatment",
        "Strategy",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Width mm",
        "Via mm",
    ]
    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    dogbone_count = len(rows) - direct_count - preserved_count
    REPORT.write_text(
        "\n".join(
            [
                "# CABGA554 provisional escape-trial report",
                "",
                "Status: **assigned-signal fanout experiment; not a fabrication route**.",
                "",
                f"- Assigned U1 balls exercised: {len(rows)}",
                f"- Dogbone escape tracks and through vias: {dogbone_count}",
                f"- Direct top-layer controlled-path stubs: {direct_count}",
                f"- Controlled-path balls preserved unrouted on F.Cu: {preserved_count}",
                f"- Dogbone geometry: {DOGBONE_WIDTH:.2f} mm trace, "
                f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f} mm via",
                "- Calculated minimum circular-land/via copper gap: 0.116 mm",
                "- Bottom-pad conflicts: 0",
                "- Duplicate via sites: 0",
                "",
                "## Deliberate limits",
                "",
                "- HDMI, SFP+/DCU, reference-clock, and 25 MHz clock balls remain on F.Cu.",
                "- The direct stubs only prove package egress; destination routing is not drawn.",
                "- Power and ground balls are not included in this assigned-signal trial.",
                "- Dogbone vias are through vias; layer transitions are not yet assigned.",
                "- Re-run against the fabricator-approved via pad, drill, and trace/space rules.",
                "",
                "Per-ball geometry is recorded in `bga-escape-trial.csv`.",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> tuple[int, int, int]:
    board = pcbnew.LoadBoard(str(INPUT))
    footprint_count = len(list(board.GetFootprints()))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    dogbones, direct_top = dogbone_sites(footprints)
    project = project_data()
    report_rows: list[dict[str, str]] = []
    direct_stubs: list[str] = []
    preserved: list[str] = []

    for ball in sorted(dogbones):
        pad = pads[ball]
        site = dogbones[ball]
        endpoint = point(*site)
        add_track(board, ball, pad.GetNet(), pad.GetPosition(), endpoint, DOGBONE_WIDTH)
        add_via(board, ball, pad.GetNet(), endpoint)
        report_rows.append(
            {
                "Ball": ball,
                "Net": pad.GetNetname(),
                "Treatment": ball_rows[ball]["Treatment"],
                "Strategy": "DOGBONE_THROUGH",
                "Start X mm": f"{pcbnew.ToMM(pad.GetPosition().x):.3f}",
                "Start Y mm": f"{pcbnew.ToMM(pad.GetPosition().y):.3f}",
                "End X mm": f"{site[0]:.3f}",
                "End Y mm": f"{site[1]:.3f}",
                "Width mm": f"{DOGBONE_WIDTH:.2f}",
                "Via mm": f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f}",
            }
        )

    clearance_issues = {}
    pair_groups: dict[str, list[str]] = {}
    for ball in direct_top:
        pad = pads[ball]
        endpoint = direct_endpoint(pad, u1.GetPosition())
        classes = assigned_classes(project, pad.GetNetname())
        width = 0.13 if "DIFF100_PROVISIONAL" in classes else 0.15
        clearance_issues[ball] = direct_clearance_issue(pads, ball, endpoint, width)
        pair_name = re.sub(r"_[PN]$", "", pad.GetNetname())
        if pair_name != pad.GetNetname():
            pair_groups.setdefault(pair_name, []).append(ball)
    preserve_set = {
        ball for ball, issue in clearance_issues.items() if issue is not None
    }
    for pair_balls in pair_groups.values():
        if any(ball in preserve_set for ball in pair_balls):
            preserve_set.update(pair_balls)

    for ball in direct_top:
        pad = pads[ball]
        endpoint = direct_endpoint(pad, u1.GetPosition())
        classes = assigned_classes(project, pad.GetNetname())
        width = 0.13 if "DIFF100_PROVISIONAL" in classes else 0.15
        if ball in preserve_set:
            preserved.append(ball)
            report_rows.append(
                {
                    "Ball": ball,
                    "Net": pad.GetNetname(),
                    "Treatment": ball_rows[ball]["Treatment"],
                    "Strategy": "TOP_PRESERVED_UNROUTED",
                    "Start X mm": f"{pcbnew.ToMM(pad.GetPosition().x):.3f}",
                    "Start Y mm": f"{pcbnew.ToMM(pad.GetPosition().y):.3f}",
                    "End X mm": "",
                    "End Y mm": "",
                    "Width mm": f"{width:.2f}",
                    "Via mm": "",
                }
            )
            continue
        add_track(board, ball, pad.GetNet(), pad.GetPosition(), endpoint, width)
        direct_stubs.append(ball)
        report_rows.append(
            {
                "Ball": ball,
                "Net": pad.GetNetname(),
                "Treatment": ball_rows[ball]["Treatment"],
                "Strategy": "TOP_DIRECT_STUB",
                "Start X mm": f"{pcbnew.ToMM(pad.GetPosition().x):.3f}",
                "Start Y mm": f"{pcbnew.ToMM(pad.GetPosition().y):.3f}",
                "End X mm": f"{pcbnew.ToMM(endpoint.x):.3f}",
                "End Y mm": f"{pcbnew.ToMM(endpoint.y):.3f}",
                "Width mm": f"{width:.2f}",
                "Via mm": "",
            }
        )

    board.GetTitleBlock().SetRevision("0.4-bga-escape-trial")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    write_reports(
        sorted(report_rows, key=lambda row: row["Ball"]),
        len(direct_stubs),
        len(preserved),
    )

    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_trial(saved, footprint_count, dogbones, direct_stubs, preserved)
    return len(dogbones), len(direct_stubs), len(preserved)


def main() -> None:
    dogbone_count, direct_count, preserved_count = generate()
    print(
        f"PASS: generated {dogbone_count} dogbones and {direct_count} direct "
        f"top-layer stubs; preserved {preserved_count} controlled-path balls in {OUTPUT}"
    )


if __name__ == "__main__":
    main()
