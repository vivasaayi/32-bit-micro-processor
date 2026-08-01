#!/usr/bin/env python3
"""Apply revisable major-component anchors to the generated staging PCB."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import pcbnew

from generate_placement_board import load_provisional_netclass_assignments, point
from generate_placement_manifest import ROOT


INPUT = ROOT / "placement" / "aruvix-ecp5-placement-staging.kicad_pcb"
ANCHORS = ROOT / "placement" / "provisional-anchors.csv"
BLOCKS = ROOT / "placement" / "provisional-blocks.csv"
OUTPUT = ROOT / "placement" / "aruvix-ecp5-provisional-placement.kicad_pcb"
REPORT = ROOT / "placement" / "provisional-placement-report.md"
BASE_PROJECT = ROOT / "aruvix-ecp5.kicad_pro"
BALL_MAP = ROOT / "pinout" / "u1-ball-map.csv"
CONTROLLED_PAIR_EGRESS = ROOT / "routing" / "controlled-pair-egress.json"
EDGE_REFERENCES = {"J1", "J3", "J4", "J5", "J6", "J7", "J8"}
BOARD_BOUNDS = (100.0, 80.0, 200.0, 150.0)
DOGBONE_TREATMENTS = {"ACTIVE", "FIXED", "RESERVED", "ROUTED"}
POWER_DOGBONE_TREATMENTS = {"CONNECT", "CONNECT DCU0"}
TOP_ESCAPE_CLASSES = {"DIFF100_PROVISIONAL", "CLOCK50_PROVISIONAL"}
DOGBONE_OFFSET = 0.4
DOGBONE_VIA_DIAMETER = 0.5
DOGBONE_CLEARANCE = 0.1


def load_anchors(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    references = [row["Reference"] for row in rows]
    if len(references) != len(set(references)):
        raise ValueError("provisional anchor table has duplicate references")
    return rows


def load_blocks(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="ascii") as source:
        return list(csv.DictReader(source))


def expand_references(expression: str) -> list[str]:
    references: list[str] = []
    for token in expression.split(","):
        token = token.strip()
        match = re.fullmatch(r"([A-Z]+)([0-9]+)-([A-Z]+)?([0-9]+)", token)
        if not match:
            references.append(token)
            continue
        prefix, first, repeated_prefix, last = match.groups()
        if repeated_prefix and repeated_prefix != prefix:
            raise ValueError(f"mixed-prefix reference range: {token}")
        references.extend(f"{prefix}{index}" for index in range(int(first), int(last) + 1))
    return references


def dogbone_sites(
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> tuple[dict[str, tuple[float, float]], list[str]]:
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    class_assignments = load_provisional_netclass_assignments()

    u1 = footprints["U1"]
    center_x = pcbnew.ToMM(u1.GetPosition().x)
    center_y = pcbnew.ToMM(u1.GetPosition().y)
    options: dict[str, list[tuple[float, float]]] = {}
    direct_top: list[str] = []
    locked_sites = controlled_pair_keepouts()
    for pad in u1.Pads():
        ball = pad.GetNumber()
        row = ball_rows.get(ball)
        if row is None or row["Treatment"] not in DOGBONE_TREATMENTS:
            continue
        assigned = class_assignments.get(pad.GetNetname(), [])
        assigned = assigned if isinstance(assigned, list) else [assigned]
        if TOP_ESCAPE_CLASSES.intersection(assigned):
            direct_top.append(ball)
            continue

        x_position = pcbnew.ToMM(pad.GetPosition().x)
        y_position = pcbnew.ToMM(pad.GetPosition().y)
        x_direction = -1 if x_position < center_x else 1
        y_direction = -1 if y_position < center_y else 1
        options[ball] = [
            (
                round(x_position + x_offset, 3),
                round(y_position + y_offset, 3),
            )
            for x_offset, y_offset in (
                (x_direction * DOGBONE_OFFSET, y_direction * DOGBONE_OFFSET),
                (x_direction * DOGBONE_OFFSET, -y_direction * DOGBONE_OFFSET),
                (-x_direction * DOGBONE_OFFSET, y_direction * DOGBONE_OFFSET),
                (-x_direction * DOGBONE_OFFSET, -y_direction * DOGBONE_OFFSET),
            )
        ]

    site_to_ball: dict[tuple[float, float], str] = {}

    def assign(ball: str, seen: set[tuple[float, float]]) -> bool:
        for site in options[ball]:
            if site in seen or site in locked_sites:
                continue
            seen.add(site)
            prior = site_to_ball.get(site)
            if prior is None or assign(prior, seen):
                site_to_ball[site] = ball
                return True
        return False

    failures = [
        ball
        for ball in sorted(options)
        if not assign(ball, set())
    ]
    if failures:
        raise ValueError("unable to assign dogbone sites: " + ", ".join(failures))
    return (
        {ball: site for site, ball in site_to_ball.items()},
        sorted(direct_top),
    )


def power_dogbone_sites(
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> dict[str, tuple[float, float]]:
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    signal_sites, _ = dogbone_sites(footprints)
    controlled_sites = controlled_pair_sites()
    controlled_keepouts = controlled_pair_keepouts()
    site_to_ball = {site: f"SIGNAL:{ball}" for ball, site in signal_sites.items()}
    site_to_ball.update(
        {site: f"CONTROLLED:{ball}" for ball, site in controlled_sites.items()}
    )
    site_to_ball.update(
        {site: f"KEEP_OUT:{index}" for index, site in enumerate(controlled_keepouts)}
    )
    locked_sites = set(site_to_ball)
    reserved_prefixes = ("SIGNAL:", "CONTROLLED:", "KEEP_OUT:")

    u1 = footprints["U1"]
    center_x = pcbnew.ToMM(u1.GetPosition().x)
    center_y = pcbnew.ToMM(u1.GetPosition().y)
    options: dict[str, list[tuple[float, float]]] = {}
    for pad in u1.Pads():
        ball = pad.GetNumber()
        row = ball_rows.get(ball)
        if row is None or row["Treatment"] not in POWER_DOGBONE_TREATMENTS:
            continue
        x_position = pcbnew.ToMM(pad.GetPosition().x)
        y_position = pcbnew.ToMM(pad.GetPosition().y)
        x_direction = -1 if x_position < center_x else 1
        y_direction = -1 if y_position < center_y else 1
        options[ball] = [
            (
                round(x_position + x_offset, 3),
                round(y_position + y_offset, 3),
            )
            for x_offset, y_offset in (
                (x_direction * DOGBONE_OFFSET, y_direction * DOGBONE_OFFSET),
                (x_direction * DOGBONE_OFFSET, -y_direction * DOGBONE_OFFSET),
                (-x_direction * DOGBONE_OFFSET, y_direction * DOGBONE_OFFSET),
                (-x_direction * DOGBONE_OFFSET, -y_direction * DOGBONE_OFFSET),
            )
        ]

    def assign(ball: str, seen: set[tuple[float, float]]) -> bool:
        for site in options[ball]:
            if site in seen or site in locked_sites:
                continue
            seen.add(site)
            prior = site_to_ball.get(site)
            if prior is None or (
                not prior.startswith(reserved_prefixes)
                and assign(prior, seen)
            ):
                site_to_ball[site] = ball
                return True
        return False

    failures = [ball for ball in sorted(options) if not assign(ball, set())]
    if failures:
        raise ValueError(
            "unable to assign power/ground dogbone sites: " + ", ".join(failures)
        )
    return {
        ball: site
        for site, ball in site_to_ball.items()
        if not ball.startswith(reserved_prefixes)
    }


def controlled_pair_sites() -> dict[str, tuple[float, float]]:
    source = json.loads(CONTROLLED_PAIR_EGRESS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported controlled-pair egress schema")
    sites: dict[str, tuple[float, float]] = {}
    for pair in source.get("pairs", []):
        balls = pair.get("balls", [])
        pair_sites = pair.get("sites_mm", [])
        if len(balls) != 2 or len(pair_sites) != 2:
            raise ValueError(f"controlled pair {pair.get('name')} must have two balls and sites")
        for ball, site in zip(balls, pair_sites):
            if ball in sites:
                raise ValueError(f"controlled-pair ball is repeated: {ball}")
            sites[ball] = (float(site[0]), float(site[1]))
    if len(set(sites.values())) != len(sites):
        raise ValueError("controlled-pair egress has duplicate via sites")
    return sites


def controlled_pair_keepouts() -> set[tuple[float, float]]:
    source = json.loads(CONTROLLED_PAIR_EGRESS.read_text(encoding="ascii"))
    keepouts = {
        (float(site[0]), float(site[1]))
        for site in source.get("via_keepouts_mm", [])
    }
    if keepouts.intersection(controlled_pair_sites().values()):
        raise ValueError("controlled-pair keepout overlaps a pair via site")
    return keepouts


def body_box(footprint: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    box = footprint.GetBoundingBox(False, False)
    return tuple(
        pcbnew.ToMM(value)
        for value in (box.GetX(), box.GetY(), box.GetRight(), box.GetBottom())
    )


def boxes_intersect(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> bool:
    return not (
        first[2] <= second[0]
        or second[2] <= first[0]
        or first[3] <= second[1]
        or second[3] <= first[1]
    )


def inflate_box(
    box: tuple[float, float, float, float], clearance: float
) -> tuple[float, float, float, float]:
    return (
        box[0] - clearance,
        box[1] - clearance,
        box[2] + clearance,
        box[3] + clearance,
    )


def validate_anchors(
    footprints: dict[str, pcbnew.FOOTPRINT], rows: list[dict[str, str]]
) -> None:
    anchored = [row["Reference"] for row in rows]
    missing = sorted(set(anchored) - set(footprints))
    if missing:
        raise ValueError("anchor table references unknown footprints: " + ", ".join(missing))

    boxes = {reference: body_box(footprints[reference]) for reference in anchored}
    for index, reference in enumerate(anchored):
        for other in anchored[index + 1 :]:
            if boxes_intersect(boxes[reference], boxes[other]):
                raise ValueError(f"provisional anchors overlap: {reference} and {other}")

    left, top, right, bottom = BOARD_BOUNDS
    outside = []
    for reference in anchored:
        if reference in EDGE_REFERENCES:
            continue
        x1, y1, x2, y2 = boxes[reference]
        if x1 < left or y1 < top or x2 > right or y2 > bottom:
            outside.append(reference)
    if outside:
        raise ValueError(
            "non-edge provisional anchors are outside the board: " + ", ".join(outside)
        )


def validate_complete_placement(
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> None:
    left, top, right, bottom = BOARD_BOUNDS
    outside = [
        reference
        for reference, footprint in footprints.items()
        if not (
            left <= pcbnew.ToMM(footprint.GetPosition().x) <= right
            and top <= pcbnew.ToMM(footprint.GetPosition().y) <= bottom
        )
    ]
    if outside:
        raise ValueError("footprint anchors are outside the board: " + ", ".join(outside))

    unlocked = [
        reference
        for reference, footprint in footprints.items()
        if not footprint.IsLocked()
    ]
    if unlocked:
        raise ValueError("provisional footprints are unlocked: " + ", ".join(unlocked))

    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        layer_footprints = [
            footprint
            for footprint in footprints.values()
            if footprint.GetLayer() == layer
        ]
        for index, footprint in enumerate(layer_footprints):
            box = body_box(footprint)
            for other in layer_footprints[index + 1 :]:
                if boxes_intersect(box, body_box(other)):
                    raise ValueError(
                        "same-side provisional bodies overlap: "
                        f"{footprint.GetReference()} and {other.GetReference()}"
                    )

    drilled_pads = []
    for owner in footprints.values():
        for pad in owner.Pads():
            drill = pad.GetDrillSize()
            if drill.x > 0 or drill.y > 0:
                box = pad.GetBoundingBox()
                drilled_pads.append(
                    (
                        owner.GetReference(),
                        pad.GetNumber(),
                        tuple(
                            pcbnew.ToMM(value)
                            for value in (
                                box.GetX(),
                                box.GetY(),
                                box.GetRight(),
                                box.GetBottom(),
                            )
                        ),
                    )
                )
    for footprint in footprints.values():
        if footprint.GetLayer() != pcbnew.B_Cu:
            continue
        box = body_box(footprint)
        for owner, pad_number, pad_box in drilled_pads:
            if owner != footprint.GetReference() and boxes_intersect(box, pad_box):
                raise ValueError(
                    f"bottom body {footprint.GetReference()} intersects drilled pad "
                    f"{owner}:{pad_number}"
                )


def set_side(footprint: pcbnew.FOOTPRINT, side: str) -> None:
    target_layer = pcbnew.F_Cu if side == "F" else pcbnew.B_Cu
    if footprint.GetLayer() != target_layer:
        footprint.Flip(footprint.GetPosition(), False)
    if footprint.GetLayer() != target_layer:
        raise ValueError(f"unable to place {footprint.GetReference()} on side {side}")


def candidate_points(
    bounds: tuple[float, float, float, float],
    anchor: pcbnew.FOOTPRINT,
    step: float = 0.5,
) -> list[tuple[float, float]]:
    left, top, right, bottom = bounds
    x_count = int(round((right - left) / step))
    y_count = int(round((bottom - top) / step))
    anchor_x = pcbnew.ToMM(anchor.GetPosition().x)
    anchor_y = pcbnew.ToMM(anchor.GetPosition().y)
    points = [
        (left + x_index * step, top + y_index * step)
        for y_index in range(y_count + 1)
        for x_index in range(x_count + 1)
    ]
    return sorted(
        points,
        key=lambda point_: (
            (point_[0] - anchor_x) ** 2 + (point_[1] - anchor_y) ** 2,
            point_[1],
            point_[0],
        ),
    )


def place_blocks(
    footprints: dict[str, pcbnew.FOOTPRINT],
    anchor_rows: list[dict[str, str]],
    block_rows: list[dict[str, str]],
) -> list[str]:
    anchor_references = {row["Reference"] for row in anchor_rows}
    drilled_pad_obstacles = []
    for reference in anchor_references:
        for pad in footprints[reference].Pads():
            drill = pad.GetDrillSize()
            if drill.x <= 0 and drill.y <= 0:
                continue
            box = pad.GetBoundingBox()
            drilled_pad_obstacles.append(
                (
                    f"{reference}:{pad.GetNumber()}",
                    tuple(
                        pcbnew.ToMM(value)
                        for value in (
                            box.GetX(),
                            box.GetY(),
                            box.GetRight(),
                            box.GetBottom(),
                        )
                    ),
                )
            )

    assigned_dogbones, _ = dogbone_sites(footprints)
    assigned_controlled_dogbones = controlled_pair_sites()
    controlled_keepouts = controlled_pair_keepouts()
    assigned_power_dogbones = power_dogbone_sites(footprints)
    dogbone_radius = DOGBONE_VIA_DIAMETER / 2 + DOGBONE_CLEARANCE
    dogbone_obstacles = [
        (
            f"U1:{ball}:dogbone",
            (
                x_position - dogbone_radius,
                y_position - dogbone_radius,
                x_position + dogbone_radius,
                y_position + dogbone_radius,
            ),
        )
        for ball, (x_position, y_position) in (
            assigned_dogbones
            | assigned_controlled_dogbones
            | {
                f"CONTROLLED_KEEP_OUT_{index}": site
                for index, site in enumerate(controlled_keepouts)
            }
            | assigned_power_dogbones
        ).items()
    ]

    occupied = {
        "F": [
            (reference, body_box(footprints[reference]))
            for reference in anchor_references
        ],
        "B": drilled_pad_obstacles + dogbone_obstacles,
    }
    placed: list[str] = []

    for row in block_rows:
        references = expand_references(row["References"])
        duplicates = sorted(set(references) & (anchor_references | set(placed)))
        if duplicates:
            raise ValueError(
                f"block {row['Block']} repeats placed references: " + ", ".join(duplicates)
            )
        missing = sorted(set(references) - set(footprints))
        if missing:
            raise ValueError(
                f"block {row['Block']} references unknown footprints: " + ", ".join(missing)
            )

        side = row["Side"]
        if side not in {"F", "B"}:
            raise ValueError(f"block {row['Block']} has invalid side {side}")
        bounds = tuple(
            float(row[name])
            for name in ("Left mm", "Top mm", "Right mm", "Bottom mm")
        )
        clearance = float(row["Clearance mm"])
        anchor = footprints[row["Anchor"]]
        points = candidate_points(bounds, anchor)

        ordered = []
        for reference in references:
            footprint = footprints[reference]
            set_side(footprint, side)
            footprint.SetOrientationDegrees(0)
            box = body_box(footprint)
            area = (box[2] - box[0]) * (box[3] - box[1])
            ordered.append((area, reference))

        for _, reference in sorted(ordered, key=lambda item: (-item[0], item[1])):
            footprint = footprints[reference]
            found = False
            for rotation in (0.0, 90.0):
                footprint.SetOrientationDegrees(rotation)
                for x_position, y_position in points:
                    footprint.SetPosition(point(x_position, y_position))
                    box = body_box(footprint)
                    if (
                        box[0] < bounds[0]
                        or box[1] < bounds[1]
                        or box[2] > bounds[2]
                        or box[3] > bounds[3]
                    ):
                        continue
                    expanded = inflate_box(box, clearance)
                    if any(
                        boxes_intersect(expanded, other_box)
                        for _, other_box in occupied[side]
                    ):
                        continue
                    occupied[side].append((reference, box))
                    footprint.SetLocked(True)
                    placed.append(reference)
                    found = True
                    break
                if found:
                    break
            if not found:
                raise ValueError(
                    f"unable to place {reference} in provisional block {row['Block']}"
                )
    return placed


def write_project(output: Path) -> None:
    project = json.loads(BASE_PROJECT.read_text(encoding="utf-8"))
    project.setdefault("net_settings", {})[
        "netclass_assignments"
    ] = load_provisional_netclass_assignments()
    project_path = output.with_suffix(".kicad_pro")
    project["meta"]["filename"] = project_path.name
    project_path.write_text(
        json.dumps(project, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
    )


def write_report(
    footprints: dict[str, pcbnew.FOOTPRINT],
    anchor_rows: list[dict[str, str]],
    block_rows: list[dict[str, str]],
) -> None:
    front_count = sum(
        footprint.GetLayer() == pcbnew.F_Cu for footprint in footprints.values()
    )
    back_count = len(footprints) - front_count
    assigned_dogbones, _ = dogbone_sites(footprints)
    assigned_controlled_dogbones = controlled_pair_sites()
    controlled_keepouts = controlled_pair_keepouts()
    assigned_power_dogbones = power_dogbone_sites(footprints)
    lines = [
        "# Provisional placement report",
        "",
        "Status: **complete assumption-driven footprint placement; not routed and not",
        "approved for fabrication**.",
        "",
        f"- Total footprints: {len(footprints)}",
        f"- Explicit major anchors: {len(anchor_rows)}",
        f"- Rule-placed local footprints: {sum(len(expand_references(row['References'])) for row in block_rows)}",
        f"- Front-side footprints: {front_count}",
        f"- Back-side footprints: {back_count}",
        f"- Reserved assigned-signal dogbone sites: {len(assigned_dogbones)}",
        f"- Reserved controlled-pair dogbone sites: {len(assigned_controlled_dogbones)}",
        f"- Reserved controlled-pair corridor keepouts: {len(controlled_keepouts)}",
        f"- Reserved power/ground dogbone sites: {len(assigned_power_dogbones)}",
        "- Unplaced footprints: 0",
        "- Unlocked footprints: 0",
        "",
        "## Placement blocks",
        "",
        "| Block | Count | Side | Anchor | Region (mm) |",
        "| --- | ---: | :---: | --- | --- |",
    ]
    for row in block_rows:
        count = len(expand_references(row["References"]))
        region = (
            f"{row['Left mm']}, {row['Top mm']} to "
            f"{row['Right mm']}, {row['Bottom mm']}"
        )
        lines.append(
            f"| {row['Block']} | {count} | {row['Side']} | "
            f"{row['Anchor']} | {region} |"
        )
    lines.extend(
        [
            "",
            "## Required review before routing",
            "",
            "- Confirm all connector and SFP cage overhangs against manufacturer drawings.",
            "- Review bottom-side assembly access, especially user controls and test points.",
            "- Reorder bypass capacitors by actual U1 rail-ball proximity during BGA fanout.",
            "- Check regulator orientation and switch-loop geometry before drawing copper.",
            "- Re-run placement after every anchor or block-region edit; generation rejects",
            "  same-side body overlaps and bottom-side conflicts with drilled anchor pads.",
            "- Do not interpret this placement as routing, impedance, thermal, or DFM approval.",
            "",
        ]
    )
    REPORT.write_text("\n".join(lines), encoding="ascii")


def generate(input_board: Path, anchors: Path, blocks: Path, output: Path) -> tuple[int, int]:
    board = pcbnew.LoadBoard(str(input_board))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    rows = load_anchors(anchors)
    block_rows = load_blocks(blocks)

    for row in rows:
        footprint = footprints[row["Reference"]]
        footprint.SetPosition(point(float(row["X mm"]), float(row["Y mm"])))
        footprint.SetOrientationDegrees(float(row["Rotation deg"]))
        footprint.SetLocked(True)

    validate_anchors(footprints, rows)
    placed = place_blocks(footprints, rows, block_rows)
    validate_complete_placement(footprints)
    board.GetTitleBlock().SetRevision("0.3-provisional-placement")
    output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(output), board)
    write_project(output)
    write_report(footprints, rows, block_rows)

    saved = pcbnew.LoadBoard(str(output))
    if len(list(saved.GetFootprints())) != len(footprints):
        raise ValueError("saved provisional board changed the footprint count")
    return len(rows), len(placed)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--anchors", type=Path, default=ANCHORS)
    parser.add_argument("--blocks", type=Path, default=BLOCKS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    anchor_count, block_count = generate(
        args.input, args.anchors, args.blocks, args.output
    )
    print(
        f"PASS: applied {anchor_count} anchors and {block_count} local placements "
        f"to {args.output}"
    )


if __name__ == "__main__":
    main()
