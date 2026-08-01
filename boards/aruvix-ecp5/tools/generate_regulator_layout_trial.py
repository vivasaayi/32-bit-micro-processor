#!/usr/bin/env python3
"""Generate and validate the Prototype-0 three-rail regulator layout trial."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-power-escape-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-regulator-layout-trial.kicad_pcb"
PLACEMENT_REPORT = ROOT / "placement" / "regulator-layout-trial.csv"
ROUTE_REPORT = ROOT / "routing" / "regulator-layout-trial.csv"
REPORT = ROOT / "routing" / "regulator-layout-trial.md"

POWER_WIDTH = 0.80
GROUND_WIDTH = 0.60
FEEDBACK_WIDTH = 0.20
PIN_NECK_WIDTH = 0.20
VIA_DIAMETER = 0.60
VIA_DRILL = 0.30
BODY_CLEARANCE = 0.20
COPPER_CLEARANCE = 0.10

CHANNELS = (
    {
        "name": "3.3 V",
        "rail": "+3V3",
        "u": "U2",
        "l": "L1",
        "cin": "C1",
        "cout": ("C2", "C3"),
        "rtop": "R1",
        "rbot": "R2",
        "cff": "C10",
        "y": 103.0,
    },
    {
        "name": "1.2 V",
        "rail": "+1V2",
        "u": "U3",
        "l": "L2",
        "cin": "C4",
        "cout": ("C5", "C6"),
        "rtop": "R3",
        "rbot": "R4",
        "cff": "C11",
        "y": 113.0,
    },
    {
        "name": "2.5 V",
        "rail": "+2V5",
        "u": "U4",
        "l": "L3",
        "cin": "C7",
        "cout": ("C8", "C9"),
        "rtop": "R5",
        "rbot": "R6",
        "cff": "C12",
        "y": 123.0,
    },
)


def footprint_box(
    footprint: pcbnew.FOOTPRINT,
) -> tuple[float, float, float, float]:
    box = footprint.GetBoundingBox(False, False)
    return (
        pcbnew.ToMM(box.GetX()),
        pcbnew.ToMM(box.GetY()),
        pcbnew.ToMM(box.GetRight()),
        pcbnew.ToMM(box.GetBottom()),
    )


def distance_to_segment(
    position: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    delta_x = end[0] - start[0]
    delta_y = end[1] - start[1]
    length_squared = delta_x * delta_x + delta_y * delta_y
    if length_squared <= 1e-12:
        return math.dist(position, start)
    fraction = (
        (position[0] - start[0]) * delta_x
        + (position[1] - start[1]) * delta_y
    ) / length_squared
    fraction = min(1.0, max(0.0, fraction))
    projection = (
        start[0] + fraction * delta_x,
        start[1] + fraction * delta_y,
    )
    return math.dist(position, projection)


def position(footprint: pcbnew.FOOTPRINT) -> tuple[float, float]:
    at = footprint.GetPosition()
    return (pcbnew.ToMM(at.x), pcbnew.ToMM(at.y))


def pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if len(matches) != 1:
        raise ValueError(
            f"{footprint.GetReference()} pad {number} count is {len(matches)}, expected 1"
        )
    return matches[0]


def pad_position(footprint: pcbnew.FOOTPRINT, number: str) -> tuple[float, float]:
    at = pad(footprint, number).GetPosition()
    return (pcbnew.ToMM(at.x), pcbnew.ToMM(at.y))


def move(
    footprint: pcbnew.FOOTPRINT,
    at: tuple[float, float],
    rotation: float,
) -> None:
    footprint.SetPosition(point(*at))
    footprint.SetOrientationDegrees(rotation)
    footprint.SetLocked(True)


def add_track(
    board: pcbnew.BOARD,
    net: pcbnew.NETINFO_ITEM,
    start: tuple[float, float],
    end: tuple[float, float],
    width: float,
    name: str,
    layer: int = pcbnew.F_Cu,
) -> pcbnew.PCB_TRACK:
    if math.dist(start, end) < 1e-6:
        raise ValueError(f"zero-length regulator trial track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width))
    track.SetLayer(layer)
    track.SetNet(net)
    track.SetLocked(True)
    set_uuid(track, f"regulator-trial/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    net: pcbnew.NETINFO_ITEM,
    points: list[tuple[float, float]],
    width: float,
    name: str,
    layer: int = pcbnew.F_Cu,
) -> list[pcbnew.PCB_TRACK]:
    return [
        add_track(board, net, start, end, width, f"{name}/{index}", layer)
        for index, (start, end) in enumerate(zip(points, points[1:]))
        if math.dist(start, end) >= 1e-6
    ]


def add_via(
    board: pcbnew.BOARD,
    net: pcbnew.NETINFO_ITEM,
    at: tuple[float, float],
    name: str,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    via.SetLocked(True)
    set_uuid(via, f"regulator-trial/{name}")
    board.Add(via)
    return via


def expanded(
    box: tuple[float, float, float, float], clearance: float
) -> tuple[float, float, float, float]:
    return (
        box[0] - clearance,
        box[1] - clearance,
        box[2] + clearance,
        box[3] + clearance,
    )


def overlaps(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> bool:
    return not (
        first[2] <= second[0]
        or second[2] <= first[0]
        or first[3] <= second[1]
        or second[3] <= first[1]
    )


def apply_placement(
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> list[dict[str, str]]:
    rows = []
    for channel in CHANNELS:
        y = channel["y"]
        definitions = (
            (channel["u"], (178.0, y), 180.0, "converter"),
            (channel["l"], (182.0, y), 180.0, "inductor"),
            (channel["cin"], (178.0, y - 3.2), 90.0, "input capacitor"),
            (channel["cout"][0], (186.3, y - 1.3), 0.0, "output capacitor"),
            (channel["cout"][1], (186.3, y + 1.3), 0.0, "output capacitor"),
            (channel["cff"], (174.0, y - 2.4), 0.0, "feed-forward capacitor"),
            (channel["rtop"], (174.0, y - 0.6), 0.0, "upper feedback resistor"),
            (channel["rbot"], (174.0, y + 1.2), 180.0, "lower feedback resistor"),
        )
        for reference, at, rotation, role in definitions:
            move(footprints[reference], at, rotation)
            rows.append(
                {
                    "Channel": channel["name"],
                    "Rail": channel["rail"],
                    "Reference": reference,
                    "Role": role,
                    "X mm": f"{at[0]:.3f}",
                    "Y mm": f"{at[1]:.3f}",
                    "Rotation deg": f"{rotation:.1f}",
                    "Side": "F",
                }
            )
    return rows


def route_channel(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    channel: dict,
) -> list[dict[str, str]]:
    u = footprints[channel["u"]]
    inductor = footprints[channel["l"]]
    cin = footprints[channel["cin"]]
    cout_a = footprints[channel["cout"][0]]
    cout_b = footprints[channel["cout"][1]]
    rtop = footprints[channel["rtop"]]
    rbot = footprints[channel["rbot"]]
    cff = footprints[channel["cff"]]
    name = channel["name"].replace(" ", "-").replace(".", "p")
    y = channel["y"]

    expected_nets = {
        (channel["u"], "1"): "GND",
        (channel["u"], "2"): f"Net-({channel['u']}-SW)",
        (channel["u"], "3"): "+5V_PROTECTED",
        (channel["u"], "5"): f"Net-({channel['u']}-FB)",
        (channel["l"], "1"): channel["rail"],
        (channel["l"], "2"): f"Net-({channel['u']}-SW)",
        (channel["cin"], "1"): "+5V_PROTECTED",
        (channel["cin"], "2"): "GND",
        (channel["cout"][0], "1"): channel["rail"],
        (channel["cout"][0], "2"): "GND",
        (channel["cout"][1], "1"): channel["rail"],
        (channel["cout"][1], "2"): "GND",
        (channel["rtop"], "1"): channel["rail"],
        (channel["rtop"], "2"): f"Net-({channel['u']}-FB)",
        (channel["rbot"], "1"): f"Net-({channel['u']}-FB)",
        (channel["rbot"], "2"): "GND",
        (channel["cff"], "1"): channel["rail"],
        (channel["cff"], "2"): f"Net-({channel['u']}-FB)",
    }
    for (reference, number), expected in expected_nets.items():
        actual = pad(footprints[reference], number).GetNetname()
        if actual != expected:
            raise ValueError(
                f"{reference} pad {number} is {actual}, expected {expected}"
            )

    rows: list[dict[str, str]] = []

    def record(
        route_name: str,
        net_name: str,
        width,
        layer: str,
        points: list[tuple[float, float]],
    ) -> None:
        rows.append(
            {
                "Channel": channel["name"],
                "Route": route_name,
                "Net": net_name,
                "Layer": layer,
                "Width mm": width if isinstance(width, str) else f"{width:.2f}",
                "Length mm": f"{sum(math.dist(a, b) for a, b in zip(points, points[1:])):.3f}",
                "Points mm": " -> ".join(f"{x:.3f}/{y_value:.3f}" for x, y_value in points),
            }
        )

    sw_net = pad(u, "2").GetNet()
    sw_start = pad_position(u, "2")
    sw_neck = (sw_start[0] + 0.8, sw_start[1])
    sw_end = pad_position(inductor, "2")
    add_path(
        board,
        sw_net,
        [sw_start, sw_neck],
        PIN_NECK_WIDTH,
        f"{name}/sw-neck",
    )
    add_path(
        board,
        sw_net,
        [sw_neck, sw_end],
        POWER_WIDTH,
        f"{name}/sw-wide",
    )
    sw_points = [sw_start, sw_neck, sw_end]
    record(
        "SW",
        sw_net.GetNetname(),
        f"{PIN_NECK_WIDTH:.2f}/{POWER_WIDTH:.2f}",
        "F.Cu",
        sw_points,
    )

    rail_net = pad(inductor, "1").GetNet()
    output_junction = (184.8, y)
    output_a = pad_position(cout_a, "1")
    output_b = pad_position(cout_b, "1")
    for suffix, points in (
        ("vout-main", [pad_position(inductor, "1"), output_junction]),
        ("vout-upper", [output_junction, output_a]),
        ("vout-lower", [output_junction, output_b]),
    ):
        add_path(board, rail_net, points, POWER_WIDTH, f"{name}/{suffix}")
        record(suffix, rail_net.GetNetname(), POWER_WIDTH, "F.Cu", points)

    vin_net = pad(u, "3").GetNet()
    vin_end = pad_position(u, "3")
    vin_neck = (vin_end[0], vin_end[1] - 0.8)
    vin_points = [pad_position(cin, "1"), vin_neck, vin_end]
    add_path(board, vin_net, vin_points[:2], POWER_WIDTH, f"{name}/vin-wide")
    add_path(
        board,
        vin_net,
        vin_points[1:],
        PIN_NECK_WIDTH,
        f"{name}/vin-neck",
    )
    record(
        "VIN",
        vin_net.GetNetname(),
        f"{POWER_WIDTH:.2f}/{PIN_NECK_WIDTH:.2f}",
        "F.Cu",
        vin_points,
    )
    if channel["u"] == "U2":
        enable_strap = [pad_position(u, "3"), pad_position(u, "4")]
        add_path(
            board,
            vin_net,
            enable_strap,
            FEEDBACK_WIDTH,
            f"{name}/enable-strap",
        )
        record(
            "EN strap",
            vin_net.GetNetname(),
            FEEDBACK_WIDTH,
            "F.Cu",
            enable_strap,
        )

    ground_net = pad(u, "1").GetNet()
    for reference, endpoint, via_at in (
        ("CIN GND", pad_position(cin, "2"), (178.0, y - 5.0)),
        ("COUT1 GND", pad_position(cout_a, "2"), (188.35, y - 1.3)),
        ("COUT2 GND", pad_position(cout_b, "2"), (188.35, y + 1.3)),
    ):
        points = [endpoint, via_at]
        add_path(board, ground_net, points, GROUND_WIDTH, f"{name}/{reference}")
        add_via(board, ground_net, via_at, f"{name}/{reference}-via")
        record(reference, "GND", GROUND_WIDTH, "F.Cu", points)

    ic_ground_start = pad_position(u, "1")
    ic_ground_neck = (ic_ground_start[0], ic_ground_start[1] + 0.8)
    ic_ground_via = (ic_ground_start[0], y + 1.8)
    add_path(
        board,
        ground_net,
        [ic_ground_start, ic_ground_neck],
        PIN_NECK_WIDTH,
        f"{name}/IC-GND-neck",
    )
    add_path(
        board,
        ground_net,
        [ic_ground_neck, ic_ground_via],
        GROUND_WIDTH,
        f"{name}/IC-GND-wide",
    )
    add_via(board, ground_net, ic_ground_via, f"{name}/IC-GND-via")
    record(
        "IC GND",
        "GND",
        f"{PIN_NECK_WIDTH:.2f}/{GROUND_WIDTH:.2f}",
        "F.Cu",
        [ic_ground_start, ic_ground_neck, ic_ground_via],
    )

    fb_net = pad(u, "5").GetNet()
    fb_junction = pad_position(rtop, "2")
    for suffix, points in (
        ("FB sense", [pad_position(u, "5"), fb_junction]),
        ("FB lower", [fb_junction, pad_position(rbot, "1")]),
        ("FB CFF", [fb_junction, pad_position(cff, "2")]),
    ):
        add_path(board, fb_net, points, FEEDBACK_WIDTH, f"{name}/{suffix}")
        record(suffix, fb_net.GetNetname(), FEEDBACK_WIDTH, "F.Cu", points)

    lower_ground_via = (172.0, y + 1.2)
    lower_ground_points = [pad_position(rbot, "2"), lower_ground_via]
    add_path(
        board,
        ground_net,
        lower_ground_points,
        FEEDBACK_WIDTH,
        f"{name}/divider-ground",
    )
    add_via(board, ground_net, lower_ground_via, f"{name}/divider-ground-via")
    record("Divider GND", "GND", FEEDBACK_WIDTH, "F.Cu", lower_ground_points)

    sense_source_via = (output_a[0], output_a[1] - 0.8)
    sense_target_via = (176.0, y - 3.8)
    add_path(
        board,
        rail_net,
        [output_a, sense_source_via],
        FEEDBACK_WIDTH,
        f"{name}/sense-source",
    )
    add_via(board, rail_net, sense_source_via, f"{name}/sense-source-via")
    add_path(
        board,
        rail_net,
        [sense_source_via, sense_target_via],
        FEEDBACK_WIDTH,
        f"{name}/sense-bottom",
        pcbnew.B_Cu,
    )
    add_via(board, rail_net, sense_target_via, f"{name}/sense-target-via")
    sense_front_points = [
        sense_target_via,
        (172.6, y - 3.8),
        pad_position(cff, "1"),
        pad_position(rtop, "1"),
    ]
    add_path(
        board,
        rail_net,
        sense_front_points,
        FEEDBACK_WIDTH,
        f"{name}/sense-front",
    )
    record(
        "VOUT sense",
        rail_net.GetNetname(),
        FEEDBACK_WIDTH,
        "F.Cu/B.Cu",
        [
            output_a,
            sense_source_via,
            sense_target_via,
            (172.6, y - 3.8),
            pad_position(cff, "1"),
            pad_position(rtop, "1"),
        ],
    )

    return rows


def validate_placement(
    board: pcbnew.BOARD,
    moved_references: set[str],
) -> None:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    for reference in sorted(moved_references):
        footprint = footprints[reference]
        if footprint.GetLayer() != pcbnew.F_Cu:
            raise ValueError(f"{reference} regulator component is not on F.Cu")
        first = expanded(footprint_box(footprint), BODY_CLEARANCE)
        for other_reference, other in footprints.items():
            if other_reference == reference or other.GetLayer() != pcbnew.F_Cu:
                continue
            if other_reference in moved_references and other_reference < reference:
                continue
            if overlaps(first, footprint_box(other)):
                raise ValueError(
                    f"{reference} regulator placement violates {BODY_CLEARANCE:.2f} mm "
                    f"body clearance to {other_reference}"
                )


def validate_routes(board: pcbnew.BOARD, rows: list[dict[str, str]]) -> None:
    sw_rows = [row for row in rows if row["Route"] == "SW"]
    if len(sw_rows) != len(CHANNELS):
        raise ValueError("regulator trial must contain one SW route per channel")
    if any(float(row["Length mm"]) > 2.25 for row in sw_rows):
        raise ValueError("regulator switch node exceeds the 2.25 mm trial limit")

    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    for channel in CHANNELS:
        sw_start = pad_position(footprints[channel["u"]], "2")
        sw_end = pad_position(footprints[channel["l"]], "2")
        fb_start = pad_position(footprints[channel["u"]], "5")
        fb_end = pad_position(footprints[channel["rtop"]], "2")
        if distance_to_segment(fb_start, sw_start, sw_end) < 1.0:
            raise ValueError(f"{channel['name']} feedback pin is too close to SW")
        if distance_to_segment(fb_end, sw_start, sw_end) < 1.0:
            raise ValueError(f"{channel['name']} feedback divider is too close to SW")

    expected_route_groups = 43
    if len(rows) != expected_route_groups:
        raise ValueError(
            f"regulator trial has {len(rows)} route groups, expected "
            f"{expected_route_groups}"
        )

    trial_tracks = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_TRACK)
        and not isinstance(item, pcbnew.PCB_VIA)
        and item.IsLocked()
        and min(
            pcbnew.ToMM(item.GetStart().x),
            pcbnew.ToMM(item.GetEnd().x),
        ) > 170.0
    ]
    pads = [
        candidate
        for footprint in board.GetFootprints()
        for candidate in footprint.Pads()
        if candidate.GetNetCode() > 0
    ]
    clearance = pcbnew.FromMM(COPPER_CLEARANCE)
    for track in trial_tracks:
        shape = track.GetEffectiveShape(track.GetLayer())
        for candidate in pads:
            if (
                candidate.GetNetCode() == track.GetNetCode()
                or not candidate.IsOnLayer(track.GetLayer())
            ):
                continue
            if shape.Collide(
                candidate.GetEffectiveShape(track.GetLayer()), clearance
            ):
                raise ValueError(
                    f"{track.GetNetname()} trial track violates "
                    f"{COPPER_CLEARANCE:.2f} mm clearance to "
                    f"{candidate.GetParentFootprint().GetReference()} "
                    f"pad {candidate.GetNumber()} ({candidate.GetNetname()})"
                )

    for index, first in enumerate(trial_tracks):
        first_shape = first.GetEffectiveShape(first.GetLayer())
        for second in trial_tracks[index + 1 :]:
            if (
                first.GetLayer() != second.GetLayer()
                or first.GetNetCode() == second.GetNetCode()
            ):
                continue
            if first_shape.Collide(
                second.GetEffectiveShape(second.GetLayer()), clearance
            ):
                raise ValueError(
                    f"{first.GetNetname()} and {second.GetNetname()} regulator "
                    f"trial tracks violate {COPPER_CLEARANCE:.2f} mm clearance"
                )

    all_vias = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetCode() > 0
    ]
    trial_vias = [
        via
        for via in all_vias
        if via.IsLocked() and pcbnew.ToMM(via.GetPosition().x) > 170.0
    ]
    for track in trial_tracks:
        shape = track.GetEffectiveShape(track.GetLayer())
        for via in all_vias:
            if (
                via.GetNetCode() == track.GetNetCode()
                or not via.IsOnLayer(track.GetLayer())
            ):
                continue
            if shape.Collide(via.GetEffectiveShape(track.GetLayer()), clearance):
                raise ValueError(
                    f"{track.GetNetname()} trial track violates clearance to "
                    f"{via.GetNetname()} via"
                )

    for via in trial_vias:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            shape = via.GetEffectiveShape(layer)
            for candidate in pads:
                if (
                    candidate.GetNetCode() == via.GetNetCode()
                    or not candidate.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(candidate.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        f"{via.GetNetname()} trial via violates clearance to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )
        for other in all_vias:
            if other is via or other.GetNetCode() == via.GetNetCode():
                continue
            if via.GetEffectiveShape(pcbnew.F_Cu).Collide(
                other.GetEffectiveShape(pcbnew.F_Cu), clearance
            ):
                raise ValueError(
                    f"{via.GetNetname()} trial via violates clearance to "
                    f"{other.GetNetname()} via"
                )


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_report(
    placement_rows: list[dict[str, str]],
    route_rows: list[dict[str, str]],
    unconnected_before: int,
    unconnected_after: int,
) -> None:
    sw_lengths = {
        row["Channel"]: row["Length mm"]
        for row in route_rows
        if row["Route"] == "SW"
    }
    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 regulator layout trial",
                "",
                "Status: generated and geometry-validated layout trial; not fabrication approved.",
                "",
                "## Result",
                "",
                f"- Regulator channels placed: {len(CHANNELS)}",
                f"- Local power/feedback parts placed: {len(placement_rows)}",
                f"- Recorded route groups: {len(route_rows)}",
                f"- 3.3 V SW length: {sw_lengths['3.3 V']} mm",
                f"- 1.2 V SW length: {sw_lengths['1.2 V']} mm",
                f"- 2.5 V SW length: {sw_lengths['2.5 V']} mm",
                f"- Power trace width: {POWER_WIDTH:.2f} mm",
                f"- Feedback trace width: {FEEDBACK_WIDTH:.2f} mm",
                f"- Local via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                f"- SOT-563 pin neck width: {PIN_NECK_WIDTH:.2f} mm",
                f"- Unfilled-zone ratsnest: {unconnected_before} -> {unconnected_after}",
                f"- Ratsnest edges closed by local routing: {unconnected_before - unconnected_after}",
                f"- Different-net copper audit clearance: {COPPER_CLEARANCE:.2f} mm",
                "",
                "Each TPS62A03A is rotated so SW faces the inductor. CIN is adjacent",
                "to VIN, both output capacitors are adjacent to the inductor output,",
                "and the divider is on the FB side of the IC. The VOUT sense path uses",
                "a short B.Cu transfer so it does not cross the F.Cu switching node.",
                "Short 0.20 mm necks escape the 0.5 mm-pitch converter pins before the",
                "power and ground paths widen.",
                "",
                "## Remaining gates",
                "",
                "- Compare the generated placement visually with TI Figure 8-10.",
                "- Add the board-level +5V_PROTECTED feed and rail-plane necks.",
                "- Refill zones and run KiCad DRC when the local CLI crash is resolved.",
                "- Run loop-stability and PDN analysis before fabrication release.",
                "- Obtain layout review for thermal and EMI behavior.",
                "",
            ]
        ),
        encoding="ascii",
    )


def apply_regulator_layout(
    board: pcbnew.BOARD,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    placement_rows = apply_placement(footprints)
    moved_references = {row["Reference"] for row in placement_rows}
    validate_placement(board, moved_references)
    route_rows = []
    for channel in CHANNELS:
        route_rows.extend(route_channel(board, footprints, channel))
    validate_routes(board, route_rows)
    return placement_rows, route_rows


def validate_regulator_layout(
    board: pcbnew.BOARD,
    placement_rows: list[dict[str, str]],
    route_rows: list[dict[str, str]],
) -> None:
    validate_placement(board, {row["Reference"] for row in placement_rows})
    validate_routes(board, route_rows)


def generate() -> tuple[int, int]:
    board = pcbnew.LoadBoard(str(INPUT))
    board.BuildConnectivity()
    unconnected_before = board.GetConnectivity().GetUnconnectedCount(False)
    placement_rows, route_rows = apply_regulator_layout(board)

    board.GetTitleBlock().SetRevision("1.7-regulator-layout-trial")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_regulator_layout(saved, placement_rows, route_rows)
    saved.BuildConnectivity()
    unconnected_after = saved.GetConnectivity().GetUnconnectedCount(False)
    if unconnected_after >= unconnected_before:
        raise ValueError("regulator trial did not reduce the canonical ratsnest")
    write_csv(PLACEMENT_REPORT, placement_rows)
    write_csv(ROUTE_REPORT, route_rows)
    write_report(
        placement_rows,
        route_rows,
        unconnected_before,
        unconnected_after,
    )
    return len(placement_rows), len(route_rows)


def main() -> None:
    placement_count, route_count = generate()
    print(
        "PASS: generated regulator trial with "
        f"{placement_count} placed parts and {route_count} route groups"
    )


if __name__ == "__main__":
    main()
