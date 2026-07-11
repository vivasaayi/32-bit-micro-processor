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
PAIR_ROUTES = ROOT / "routing" / "controlled-pair-local-routes.json"
LOCAL_ROUTE_REPORT = ROOT / "layout" / "controlled-pair-local-routes.csv"
LOCAL_LENGTH_REPORT = ROOT / "layout" / "controlled-pair-local-lengths.csv"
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
    "HDMI_D1": "N",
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


def local_route_definitions() -> dict:
    source = json.loads(PAIR_ROUTES.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported controlled-pair local-route schema")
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


def add_local_controlled_routes(
    board: pcbnew.BOARD,
    pads: dict[str, pcbnew.PAD],
    sites: dict[str, tuple[float, float]],
) -> list[dict[str, str]]:
    definitions = local_route_definitions()
    width = definitions["width_mm"]
    pair_names = {pair["name"] for pair in pair_definitions()}
    routed_pairs = {route["pair"] for route in definitions["routes"]}
    if routed_pairs != pair_names:
        raise ValueError("local-route pair set does not match controlled-pair source")

    rows = []
    routed_balls: set[str] = set()
    for route in definitions["routes"]:
        pair_name = route["pair"]
        layer = board.GetLayerID(route["layer"])
        if layer == pcbnew.UNDEFINED_LAYER:
            raise ValueError(f"local route references unknown layer: {route['layer']}")
        if len(route["conductors"]) != 2:
            raise ValueError(f"local route {pair_name} must have two conductors")
        for conductor in route["conductors"]:
            ball = conductor["ball"]
            if ball in routed_balls:
                raise ValueError(f"local-route ball is repeated: {ball}")
            routed_balls.add(ball)
            coordinates = [tuple(position) for position in conductor["points_mm"]]
            if len(coordinates) < 2:
                raise ValueError(f"local route {pair_name}/{ball} is too short")
            if coordinates[0] != sites[ball]:
                raise ValueError(
                    f"local route {pair_name}/{ball} does not start at its pair via"
                )
            net = pads[ball].GetNet()
            for index, (start, end) in enumerate(zip(coordinates, coordinates[1:])):
                track = pcbnew.PCB_TRACK(board)
                track.SetStart(point(*start))
                track.SetEnd(point(*end))
                track.SetWidth(pcbnew.FromMM(width))
                track.SetLayer(layer)
                track.SetNet(net)
                set_uuid(track, f"working-route/{pair_name}/{ball}/{index}")
                board.Add(track)
                rows.append(
                    {
                        "Pair": pair_name,
                        "Ball": ball,
                        "Net": net.GetNetname(),
                        "Layer": route["layer"],
                        "Segment": str(index + 1),
                        "Start X mm": f"{start[0]:.3f}",
                        "Start Y mm": f"{start[1]:.3f}",
                        "End X mm": f"{end[0]:.3f}",
                        "End Y mm": f"{end[1]:.3f}",
                        "Length mm": f"{math.dist(start, end):.3f}",
                    }
                )
    if routed_balls != set(sites):
        raise ValueError("local-route ball set does not match controlled-pair sites")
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


def segments_intersect(
    first_start: tuple[float, float],
    first_end: tuple[float, float],
    second_start: tuple[float, float],
    second_end: tuple[float, float],
) -> bool:
    def orientation(
        first: tuple[float, float],
        second: tuple[float, float],
        third: tuple[float, float],
    ) -> float:
        return (second[0] - first[0]) * (third[1] - first[1]) - (
            second[1] - first[1]
        ) * (third[0] - first[0])

    first_side = orientation(first_start, first_end, second_start)
    second_side = orientation(first_start, first_end, second_end)
    third_side = orientation(second_start, second_end, first_start)
    fourth_side = orientation(second_start, second_end, first_end)
    return first_side * second_side <= 0 and third_side * fourth_side <= 0


def segment_distance(
    first_start: tuple[float, float],
    first_end: tuple[float, float],
    second_start: tuple[float, float],
    second_end: tuple[float, float],
) -> float:
    if segments_intersect(first_start, first_end, second_start, second_end):
        return 0.0
    return min(
        distance_to_segment(first_start, second_start, second_end),
        distance_to_segment(first_end, second_start, second_end),
        distance_to_segment(second_start, first_start, first_end),
        distance_to_segment(second_end, first_start, first_end),
    )


def local_route_segments(board: pcbnew.BOARD) -> list[dict]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    pads = {pad.GetNumber(): pad for pad in footprints["U1"].Pads()}
    segments = []
    for route in local_route_definitions()["routes"]:
        for conductor in route["conductors"]:
            ball = conductor["ball"]
            points = [tuple(position) for position in conductor["points_mm"]]
            for start, end in zip(points, points[1:]):
                segments.append(
                    {
                        "pair": route["pair"],
                        "ball": ball,
                        "net": pads[ball].GetNetname(),
                        "layer": route["layer"],
                        "start": start,
                        "end": end,
                        "source": points[0],
                    }
                )
    return segments


def validate_local_route_clearance(board: pcbnew.BOARD) -> None:
    definitions = local_route_definitions()
    width = definitions["width_mm"]
    clearance = definitions["clearance_mm"]
    pair_gap = definitions["pair_gap_mm"]
    via_clearance = width / 2 + DOGBONE_VIA_DIAMETER / 2 + clearance
    segments = local_route_segments(board)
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

    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (
                round(pcbnew.ToMM(item.GetStart().x), 3),
                round(pcbnew.ToMM(item.GetStart().y), 3),
            ),
            (
                round(pcbnew.ToMM(item.GetEnd().x), 3),
                round(pcbnew.ToMM(item.GetEnd().y), 3),
            ),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in board.GetTracks()
        if not isinstance(item, pcbnew.PCB_VIA)
    }
    for segment in segments:
        specification = (
            segment["net"],
            segment["layer"],
            segment["start"],
            segment["end"],
            round(width, 3),
        )
        reverse = (
            segment["net"],
            segment["layer"],
            segment["end"],
            segment["start"],
            round(width, 3),
        )
        if specification not in saved_tracks and reverse not in saved_tracks:
            raise ValueError(
                f"saved board is missing {segment['pair']}/{segment['ball']} segment"
            )
        for x_position, y_position, net_name in vias:
            if net_name == segment["net"] and (
                x_position,
                y_position,
            ) == segment["source"]:
                continue
            separation = distance_to_segment(
                (x_position, y_position), segment["start"], segment["end"]
            )
            if separation + 1e-6 < via_clearance:
                raise ValueError(
                    f"local route {segment['pair']}/{segment['ball']} has only "
                    f"{separation:.3f} mm centerline clearance to "
                    f"{net_name or 'unconnected'} via at "
                    f"{x_position:.3f},{y_position:.3f}"
                )

    for index, first in enumerate(segments):
        for second in segments[index + 1 :]:
            if first["layer"] != second["layer"] or first["net"] == second["net"]:
                continue
            required = width + (
                pair_gap if first["pair"] == second["pair"] else clearance
            )
            separation = segment_distance(
                first["start"], first["end"], second["start"], second["end"]
            )
            if separation + 1e-6 < required:
                raise ValueError(
                    f"local routes {first['pair']}/{first['ball']} and "
                    f"{second['pair']}/{second['ball']} have only "
                    f"{separation:.3f} mm centerline separation"
                )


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
    local_segment_count = len(local_route_segments(board))
    if len(vias) != EXPECTED_INPUT_VIAS + len(sites):
        raise ValueError(
            f"working layout has {len(vias)} vias, expected "
            f"{EXPECTED_INPUT_VIAS + len(sites)}"
        )
    expected_segments = EXPECTED_INPUT_SEGMENTS + len(sites) + local_segment_count
    if len(segments) != expected_segments:
        raise ValueError(
            f"working layout has {len(segments)} segments, expected "
            f"{expected_segments}"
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
    validate_local_route_clearance(board)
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
    local_route_rows: list[dict[str, str]],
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
    local_route_fieldnames = [
        "Pair",
        "Ball",
        "Net",
        "Layer",
        "Segment",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Length mm",
    ]
    with LOCAL_ROUTE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=local_route_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(local_route_rows)
    conductor_lengths: dict[str, dict[str, float]] = {}
    for row in local_route_rows:
        pair_lengths = conductor_lengths.setdefault(row["Pair"], {})
        pair_lengths[row["Ball"]] = pair_lengths.get(row["Ball"], 0.0) + float(
            row["Length mm"]
        )
    length_rows = []
    for pair_name in sorted(conductor_lengths):
        lengths = conductor_lengths[pair_name]
        ordered = sorted(lengths.items())
        length_rows.append(
            {
                "Pair": pair_name,
                "First ball": ordered[0][0],
                "First length mm": f"{ordered[0][1]:.3f}",
                "Second ball": ordered[1][0],
                "Second length mm": f"{ordered[1][1]:.3f}",
                "Local mismatch mm": f"{abs(ordered[0][1] - ordered[1][1]):.3f}",
            }
        )
    length_fieldnames = [
        "Pair",
        "First ball",
        "First length mm",
        "Second ball",
        "Second length mm",
        "Local mismatch mm",
    ]
    with LOCAL_LENGTH_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=length_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(length_rows)
    maximum_local_mismatch = max(
        float(row["Local mismatch mm"]) for row in length_rows
    )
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
                f"- Routed local segments: {EXPECTED_INPUT_SEGMENTS + len(rows) + len(local_route_rows)}",
                "- Assigned low-speed/configuration dogbones: 56",
                "- Required power/ground dogbones: 229",
                f"- Controlled-pair dogbones: {len(rows)} across {len(pair_definitions())} pairs",
                f"- Controlled-pair local exit segments: {len(local_route_rows)} on L3",
                f"- Maximum uncompensated local pair mismatch: {maximum_local_mismatch:.3f} mm",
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
                "each pair. Validated L3 routes now leave the BGA field; routing from",
                "those endpoints to the HDMI support bank and SFP connector remains",
                "outstanding.",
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
                "HDMI D0, D2, and clock prefer westbound BGA exits. Each has zero",
                "external via blockers; the one reported interaction is the other via",
                "in the same horizontal pair and requires a short synchronized fanout.",
                "HDMI D1 uses the north corridor after relocating the RESET_N dogbone",
                "from its original 142.0,105.4 mm site.",
                "",
                "SFP TX prefers a southbound exit. AE7 GND has only the two SFP via",
                "sites and the two south-corridor sites as legal dogbones. Reserving",
                "the P-side corridor therefore moves its required GND via to",
                "145.2,123.8 mm. Both conductors use a coordinated left dogleg through",
                "the 0.6 mm window between adjacent GND vias under the current",
                "one-via-per-ground and through-via assumptions.",
                "",
                "The local fans intentionally stop before length compensation. HDMI",
                "D0/D2/clock each carry 0.833 mm local skew and SFP TX carries",
                "0.248 mm; downstream pair routing must compensate these values.",
                "",
                "## Next routing gates",
                "",
                "- Re-place the HDMI coupling/ESD bank into lane order, then route from",
                "  the L3 exit endpoints to the support bank and connector.",
                "- Extend SFP TX from its L3 endpoint to J1 and compensate the recorded",
                "  0.248 mm local skew without adding a test-point stub.",
                "- Fill and visually inspect the provisional zones in KiCad after each",
                "  routing or placement change.",
                "- Connect bottom-side decoupling capacitors to the assigned plane-entry vias.",
                "- Route regulator switch loops before board-level signal routing.",
                "",
                "Per-ball paired-via geometry is recorded in `controlled-pair-egress.csv`.",
                "Plane coverage is recorded in `plane-region-coverage.csv`.",
                "Straight-ray pair evidence is recorded in",
                "`controlled-pair-corridor-audit.csv`.",
                "Per-segment local escape geometry is recorded in",
                "`controlled-pair-local-routes.csv`.",
                "Local conductor lengths and required compensation are recorded in",
                "`controlled-pair-local-lengths.csv`.",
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

    local_route_rows = add_local_controlled_routes(board, pads, sites)
    plane_rows = add_plane_regions(board)
    corridor_rows = controlled_pair_corridor_audit(board)

    board.GetTitleBlock().SetRevision("0.8-pair-local-routes")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    write_reports(
        sorted(rows, key=lambda row: (row["Pair"], row["Ball"])),
        plane_rows,
        corridor_rows,
        local_route_rows,
    )
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_working_layout(saved, sites)
    return len(rows)


def main() -> None:
    count = generate()
    print(f"PASS: generated canonical working layout with {count} controlled-pair dogbones")


if __name__ == "__main__":
    main()
