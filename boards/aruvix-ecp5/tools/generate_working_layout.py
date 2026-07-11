#!/usr/bin/env python3
"""Generate the canonical rev-A working PCB from validated layout trials."""

from __future__ import annotations

import csv
import json
import math

import pcbnew

from generate_bga_escape_trial import (
    DOGBONE_DRILL,
    DOGBONE_WIDTH,
    U1_LAND_DIAMETER,
    add_track,
    add_via,
    bottom_pad_conflicts,
    write_project,
)
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT
from generate_provisional_placement import (
    BALL_MAP,
    CONTROLLED_PAIR_EGRESS,
    DOGBONE_CLEARANCE,
    DOGBONE_VIA_DIAMETER,
    controlled_pair_sites,
)


INPUT = ROOT / "routing" / "aruvix-ecp5-power-escape-trial.kicad_pcb"
OUTPUT = ROOT / "layout" / "aruvix-ecp5-reva-working.kicad_pcb"
REPORT = ROOT / "layout" / "working-layout-report.md"
CSV_REPORT = ROOT / "layout" / "controlled-pair-egress.csv"
PLANE_REGIONS = ROOT / "layout" / "provisional-plane-regions.json"
PLANE_REPORT = ROOT / "layout" / "plane-region-coverage.csv"
CORRIDOR_REPORT = ROOT / "layout" / "controlled-pair-corridor-audit.csv"
EXPECTED_INPUT_VIAS = 285
EXPECTED_INPUT_SEGMENTS = 290
CORRIDOR_CLEARANCE = 0.415
CORRIDOR_LIMITS = {
    "N": (None, 101.8),
    "S": (None, 128.2),
    "W": (136.8, None),
    "E": (163.2, None),
}
CORRIDOR_RECOMMENDATIONS = {
    "HDMI_D0": "W",
    "HDMI_D1": "W",
    "HDMI_D2": "W",
    "HDMI_CLK": "W",
    "SFP_TX": "S",
}


def pair_definitions() -> list[dict]:
    source = json.loads(CONTROLLED_PAIR_EGRESS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported controlled-pair egress schema")
    return source.get("pairs", [])


def plane_definitions() -> dict:
    source = json.loads(PLANE_REGIONS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported provisional plane-region schema")
    return source


def point_in_polygon(
    position: tuple[float, float], polygon: list[list[float]]
) -> bool:
    x_position, y_position = position
    inside = False
    previous = polygon[-1]
    for current in polygon:
        x_first, y_first = previous
        x_second, y_second = current
        crosses = (y_first > y_position) != (y_second > y_position)
        if crosses:
            crossing_x = (
                (x_second - x_first)
                * (y_position - y_first)
                / (y_second - y_first)
                + x_first
            )
            if x_position < crossing_x:
                inside = not inside
        previous = current
    return inside


def add_plane_regions(board: pcbnew.BOARD) -> list[dict[str, str]]:
    definitions = plane_definitions()
    vias = [
        item for item in board.GetTracks() if isinstance(item, pcbnew.PCB_VIA)
    ]
    rows = []
    for definition in definitions["zones"]:
        net = board.FindNet(definition["net"])
        if net is None:
            raise ValueError(f"plane region references unknown net: {definition['net']}")
        layer = board.GetLayerID(definition["layer"])
        if layer == pcbnew.UNDEFINED_LAYER:
            raise ValueError(
                f"plane region references unknown layer: {definition['layer']}"
            )
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(net)
        zone.SetZoneName(definition["name"])
        zone.SetLocalClearance(pcbnew.FromMM(definition["clearance_mm"]))
        zone.SetAssignedPriority(definition["priority"])
        zone.SetMinThickness(pcbnew.FromMM(0.10))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = zone.Outline()
        outline.NewOutline()
        for x_position, y_position in definition["polygon_mm"]:
            outline.Append(point(x_position, y_position))
        set_uuid(zone, f"working-plane/{definition['name']}")
        board.Add(zone)

        matching_vias = [
            via
            for via in vias
            if via.GetNetname() == definition["net"]
            and point_in_polygon(
                (
                    pcbnew.ToMM(via.GetPosition().x),
                    pcbnew.ToMM(via.GetPosition().y),
                ),
                definition["polygon_mm"],
            )
        ]
        expected = definition["expected_vias"]
        if len(matching_vias) != expected:
            raise ValueError(
                f"plane region {definition['name']} covers {len(matching_vias)} "
                f"vias, expected {expected}"
            )
        rows.append(
            {
                "Region": definition["name"],
                "Layer": definition["layer"],
                "Net": definition["net"],
                "Priority": str(definition["priority"]),
                "Clearance mm": f"{definition['clearance_mm']:.2f}",
                "Covered vias": str(len(matching_vias)),
            }
        )
    return rows


def distance_to_segment(
    position: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    x_position, y_position = position
    x_start, y_start = start
    x_end, y_end = end
    x_delta = x_end - x_start
    y_delta = y_end - y_start
    projection = (
        (x_position - x_start) * x_delta
        + (y_position - y_start) * y_delta
    ) / (x_delta * x_delta + y_delta * y_delta)
    projection = max(0.0, min(1.0, projection))
    nearest = (
        x_start + projection * x_delta,
        y_start + projection * y_delta,
    )
    return math.hypot(x_position - nearest[0], y_position - nearest[1])


def controlled_pair_corridor_audit(board: pcbnew.BOARD) -> list[dict[str, str]]:
    vias = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA):
            continue
        position = item.GetPosition()
        vias.append(
            (
                pcbnew.ToMM(position.x),
                pcbnew.ToMM(position.y),
                item.GetNetname(),
            )
        )

    rows = []
    for pair in pair_definitions():
        sites = [tuple(site) for site in pair["sites_mm"]]
        for direction, limit in CORRIDOR_LIMITS.items():
            blockers: set[tuple[str, float, float]] = set()
            for start in sites:
                end = (
                    limit[0] if limit[0] is not None else start[0],
                    limit[1] if limit[1] is not None else start[1],
                )
                for x_position, y_position, net_name in vias:
                    if math.isclose(x_position, start[0], abs_tol=1e-6) and math.isclose(
                        y_position, start[1], abs_tol=1e-6
                    ):
                        continue
                    if distance_to_segment(
                        (x_position, y_position), start, end
                    ) < CORRIDOR_CLEARANCE - 1e-6:
                        blockers.add((net_name, x_position, y_position))
            mate_blockers = [
                blocker
                for blocker in blockers
                if (blocker[1], blocker[2]) in sites
            ]
            external_blockers = sorted(blockers - set(mate_blockers))
            rows.append(
                {
                    "Pair": pair["name"],
                    "Direction": direction,
                    "Recommended": (
                        "YES"
                        if CORRIDOR_RECOMMENDATIONS[pair["name"]] == direction
                        else "NO"
                    ),
                    "Mate via interactions": str(len(mate_blockers)),
                    "External blockers": str(len(external_blockers)),
                    "External blocker details": "; ".join(
                        f"{net}@{x_position:.1f},{y_position:.1f}"
                        for net, x_position, y_position in external_blockers
                    ),
                }
            )
    return rows


def validate_working_layout(
    board: pcbnew.BOARD,
    sites: dict[str, tuple[float, float]],
) -> None:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    items = list(board.GetTracks())
    vias = [item for item in items if isinstance(item, pcbnew.PCB_VIA)]
    segments = [item for item in items if not isinstance(item, pcbnew.PCB_VIA)]
    if len(vias) != EXPECTED_INPUT_VIAS + len(sites):
        raise ValueError(
            f"working layout has {len(vias)} vias, expected "
            f"{EXPECTED_INPUT_VIAS + len(sites)}"
        )
    if len(segments) != EXPECTED_INPUT_SEGMENTS + len(sites):
        raise ValueError(
            f"working layout has {len(segments)} segments, expected "
            f"{EXPECTED_INPUT_SEGMENTS + len(sites)}"
        )
    definitions = plane_definitions()["zones"]
    zones = list(board.Zones())
    if len(zones) != len(definitions):
        raise ValueError(
            f"working layout has {len(zones)} zones, expected {len(definitions)}"
        )
    actual_zones = {
        (
            zone.GetZoneName(),
            board.GetLayerName(zone.GetLayer()),
            zone.GetNetname(),
        )
        for zone in zones
    }
    expected_zones = {
        (definition["name"], definition["layer"], definition["net"])
        for definition in definitions
    }
    if actual_zones != expected_zones:
        raise ValueError("working layout plane-region set does not match its source")
    positions = [
        (
            round(pcbnew.ToMM(via.GetPosition().x), 3),
            round(pcbnew.ToMM(via.GetPosition().y), 3),
        )
        for via in vias
    ]
    if len(positions) != len(set(positions)):
        raise ValueError("working layout has shared via sites")

    for ball, site in sites.items():
        conflicts = bottom_pad_conflicts(board, site)
        if conflicts:
            raise ValueError(
                f"controlled-pair via for {ball} conflicts with bottom pads: "
                + ", ".join(conflicts)
            )
        source = pads[ball]
        distance = math.hypot(
            site[0] - pcbnew.ToMM(source.GetPosition().x),
            site[1] - pcbnew.ToMM(source.GetPosition().y),
        )
        copper_gap = distance - U1_LAND_DIAMETER / 2 - DOGBONE_VIA_DIAMETER / 2
        if copper_gap + 1e-6 < DOGBONE_CLEARANCE:
            raise ValueError(
                f"controlled-pair via for {ball} has only {copper_gap:.3f} mm land clearance"
            )

    for pair in pair_definitions():
        first, second = pair["balls"]
        separation = math.hypot(
            sites[first][0] - sites[second][0],
            sites[first][1] - sites[second][1],
        )
        if not math.isclose(separation, 0.8, abs_tol=1e-6):
            raise ValueError(
                f"controlled pair {pair['name']} via separation is {separation:.3f} mm"
            )


def write_reports(
    rows: list[dict[str, str]],
    plane_rows: list[dict[str, str]],
    corridor_rows: list[dict[str, str]],
) -> None:
    fieldnames = [
        "Pair",
        "Ball",
        "Net",
        "Via X mm",
        "Via Y mm",
        "Trace mm",
        "Via mm",
    ]
    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    plane_fieldnames = [
        "Region",
        "Layer",
        "Net",
        "Priority",
        "Clearance mm",
        "Covered vias",
    ]
    with PLANE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=plane_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(plane_rows)
    corridor_fieldnames = [
        "Pair",
        "Direction",
        "Recommended",
        "Mate via interactions",
        "External blockers",
        "External blocker details",
    ]
    with CORRIDOR_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=corridor_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(corridor_rows)
    routed_feeds = plane_definitions()["routed_feed_required"]
    routed_feed_count = sum(routed_feeds.values())
    REPORT.write_text(
        "\n".join(
            [
                "# AruviX ECP5 rev-A working-layout report",
                "",
                "Status: **canonical generated working PCB; incomplete routing and not",
                "approved for fabrication**.",
                "",
                "- Footprints: 296",
                "- Nets: 445",
                f"- Through vias: {EXPECTED_INPUT_VIAS + len(rows)}",
                f"- Routed local segments: {EXPECTED_INPUT_SEGMENTS + len(rows)}",
                "- Assigned low-speed/configuration dogbones: 56",
                "- Required power/ground dogbones: 229",
                f"- Controlled-pair dogbones: {len(rows)} across {len(pair_definitions())} pairs",
                "- Controlled-pair via separation: 0.80 mm",
                "- Shared via sites: 0",
                "- Bottom-pad conflicts: 0",
                f"- Provisional plane regions: {len(plane_rows)}",
                "- L2/L5 ground-plane coverage: 162 GND entries per layer",
                "- L4 local plane coverage: 56 power entries",
                f"- L4 entries requiring routed feeds: {routed_feed_count}",
                "",
                "## Current controlled-pair decision",
                "",
                "HDMI D0/D1/D2/clock and SFP TX use adjacent paired through vias because",
                "a symmetric straight F.Cu escape was not available for both members of",
                "each pair. Pair routing beyond the local dogbones remains outstanding.",
                "",
                "## Plane feasibility decision",
                "",
                "L2 and L5 remain uninterrupted GND reference planes. L4 uses a",
                "higher-priority +1V2 core island nested inside the +3V3 region, plus",
                "separate DCU0 VCCA and VCCAUX islands. These are local BGA regions;",
                "their regulator feeds and final neck widths remain outstanding.",
                "",
                "The nine +2V5 entries and the individual DCU0 TX/RX 1.2 V entries",
                "need routed feeds because their vias are interleaved with +3V3. They",
                "are deliberately excluded from L4 zones instead of creating isolated",
                "or misleading copper islands.",
                "",
                "## Controlled-pair corridor audit",
                "",
                "All four HDMI pairs prefer a westbound BGA exit. Each has zero",
                "external via blockers; the one reported interaction is the other via",
                "in the same horizontal pair and requires a short synchronized fanout.",
                "",
                "SFP TX prefers a southbound exit. AE7 GND has only the two SFP via",
                "sites and the two south-corridor sites as legal dogbones. Reserving",
                "the P-side corridor therefore moves its required GND via to",
                "145.2,123.8 mm; one synchronized N-side dogleg is unavoidable under",
                "the current one-via-per-ground and through-via assumptions.",
                "",
                "## Next routing gates",
                "",
                "- Route paired-via exits together and widen from the 0.10 mm BGA neck",
                "  to the fabricator-confirmed 100-ohm geometry outside the via field.",
                "- Fill and visually inspect the provisional zones in KiCad after each",
                "  routing or placement change.",
                "- Connect bottom-side decoupling capacitors to the assigned plane-entry vias.",
                "- Route regulator switch loops before board-level signal routing.",
                "",
                "Per-ball paired-via geometry is recorded in `controlled-pair-egress.csv`.",
                "Plane coverage is recorded in `plane-region-coverage.csv`.",
                "Straight-ray pair evidence is recorded in",
                "`controlled-pair-corridor-audit.csv`.",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> int:
    board = pcbnew.LoadBoard(str(INPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    sites = controlled_pair_sites()
    pair_by_ball = {
        ball: pair["name"]
        for pair in pair_definitions()
        for ball in pair["balls"]
    }
    rows = []
    for ball in sorted(sites):
        pad = pads[ball]
        site = sites[ball]
        endpoint = point(*site)
        add_track(board, ball, pad.GetNet(), pad.GetPosition(), endpoint, DOGBONE_WIDTH)
        add_via(board, ball, pad.GetNet(), endpoint)
        rows.append(
            {
                "Pair": pair_by_ball[ball],
                "Ball": ball,
                "Net": pad.GetNetname(),
                "Via X mm": f"{site[0]:.3f}",
                "Via Y mm": f"{site[1]:.3f}",
                "Trace mm": f"{DOGBONE_WIDTH:.2f}",
                "Via mm": f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f}",
            }
        )
        if ball_rows[ball]["Treatment"] not in {"ACTIVE", "ROUTED"}:
            raise ValueError(f"controlled-pair ball {ball} has unexpected treatment")

    plane_rows = add_plane_regions(board)
    corridor_rows = controlled_pair_corridor_audit(board)

    board.GetTitleBlock().SetRevision("0.7-plane-feasibility")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    write_reports(
        sorted(rows, key=lambda row: (row["Pair"], row["Ball"])),
        plane_rows,
        corridor_rows,
    )
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_working_layout(saved, sites)
    return len(rows)


def main() -> None:
    count = generate()
    print(f"PASS: generated canonical working layout with {count} controlled-pair dogbones")


if __name__ == "__main__":
    main()
