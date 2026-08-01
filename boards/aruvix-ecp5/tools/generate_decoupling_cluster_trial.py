#!/usr/bin/env python3
"""Generate a separate plane-coupled 0201 FPGA bypass cluster trial."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pcbnew

from generate_decoupling_placement_trial import CLEARANCE, pad_box
from generate_placement_board import stabilize_footprint_uuids
from generate_provisional_placement import body_box, boxes_intersect, inflate_box
from generate_working_layout import (
    OUTPUT as WORKING_BOARD,
    ROOT,
    decoupling_associations,
    distance_to_segment,
    point,
    power_dogbone_sites,
    segment_distance,
    segment_intersects_box,
    set_uuid,
)


OUTPUT = ROOT / "placement" / "aruvix-ecp5-decoupling-cluster-trial.kicad_pcb"
PLAN = ROOT / "placement" / "fpga-decoupling-cluster-plan.csv"
CORRIDORS = ROOT / "placement" / "fpga-decoupling-cluster-corridors.json"
SUMMARY = ROOT / "placement" / "fpga-decoupling-cluster-trial.md"

FOOTPRINT_LIBRARY = Path(
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Capacitor_SMD.pretty"
)
FOOTPRINT_NAME = "C_0201_0603Metric"

TRACK_WIDTH = 0.20
VIA_DIAMETER = 0.45
VIA_DRILL = 0.20
VIA_OFFSET = 0.55
BODY_HALF_X = 0.725
BODY_HALF_Y = 0.375
PAD_OFFSET = 0.320
PAD_HALF_X = 0.230
PAD_HALF_Y = 0.200
BODY_CLEARANCE = 0.05
GRID_PITCH = 1.60

CLUSTERS = {
    "+3V3": {
        "count": 24,
        "regions": (
            {
                "name": "NORTH_3V3",
                "side": "north",
                "rotation": 0.0,
                "normal": (0.0, -1.0),
                "rings": (1.15, 2.75, 4.35, 5.95, 7.55),
            },
            {
                "name": "EAST_3V3",
                "side": "east",
                "rotation": 90.0,
                "normal": (1.0, 0.0),
                "rings": (1.15, 2.75, 4.35, 5.95, 7.55),
            },
        ),
    },
    "+1V2": {
        "count": 24,
        "regions": (
            {
                "name": "SOUTH_1V2",
                "side": "south",
                "rotation": 0.0,
                "normal": (0.0, 1.0),
                "rings": (1.15, 2.75, 4.35, 5.95, 7.55),
            },
        ),
    },
    "+2V5": {
        "count": 9,
        "regions": (
            {
                "name": "WEST_2V5",
                "side": "west",
                "rotation": 90.0,
                "normal": (-1.0, 0.0),
                "rings": (1.15, 2.75, 4.35, 5.95, 7.55),
            },
        ),
    },
}

FIELDNAMES = [
    "Reference",
    "Rail",
    "U1 ball",
    "Cluster",
    "X mm",
    "Y mm",
    "Rotation deg",
    "Rail via X mm",
    "Rail via Y mm",
    "Ground via X mm",
    "Ground via Y mm",
    "Pad-to-via mm",
    "Ball dogbone to rail via mm",
]


def rotate(offset: tuple[float, float], rotation: float) -> tuple[float, float]:
    angle = math.radians(rotation)
    return (
        offset[0] * math.cos(angle) - offset[1] * math.sin(angle),
        offset[0] * math.sin(angle) + offset[1] * math.cos(angle),
    )


def point_box(
    center: tuple[float, float], half_x: float, half_y: float, rotation: float
) -> tuple[float, float, float, float]:
    if int(rotation) % 180 == 90:
        half_x, half_y = half_y, half_x
    return (
        center[0] - half_x,
        center[1] - half_y,
        center[0] + half_x,
        center[1] + half_y,
    )


def pad_geometry(
    center: tuple[float, float], rotation: float
) -> tuple[tuple[float, float], tuple[float, float]]:
    # KiCad mirrors footprint rotation after flipping the part to B.Cu.
    rail_offset = rotate((-PAD_OFFSET, 0.0), -rotation)
    ground_offset = rotate((PAD_OFFSET, 0.0), -rotation)
    return (
        (center[0] + rail_offset[0], center[1] + rail_offset[1]),
        (center[0] + ground_offset[0], center[1] + ground_offset[1]),
    )


def slot_geometry(
    center: tuple[float, float], region: dict, rail: str
) -> dict:
    rotation = region["rotation"]
    rail_pad, ground_pad = pad_geometry(center, rotation)
    normal = region["normal"]
    rail_via = (
        round(rail_pad[0] + normal[0] * VIA_OFFSET, 3),
        round(rail_pad[1] + normal[1] * VIA_OFFSET, 3),
    )
    ground_via = (
        round(ground_pad[0] + normal[0] * VIA_OFFSET, 3),
        round(ground_pad[1] + normal[1] * VIA_OFFSET, 3),
    )
    return {
        "rail": rail,
        "cluster": region["name"],
        "side": region["side"],
        "center": center,
        "rotation": rotation,
        "body": inflate_box(
            point_box(center, BODY_HALF_X, BODY_HALF_Y, rotation), BODY_CLEARANCE
        ),
        "pads": [
            (rail, inflate_box(point_box(rail_pad, PAD_HALF_X, PAD_HALF_Y, rotation), CLEARANCE)),
            ("GND", inflate_box(point_box(ground_pad, PAD_HALF_X, PAD_HALF_Y, rotation), CLEARANCE)),
        ],
        "connections": [(rail_pad, rail_via, rail), (ground_pad, ground_via, "GND")],
        "vias": [(rail_via, rail), (ground_via, "GND")],
    }


def board_context(board: pcbnew.BOARD) -> dict:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    associations = decoupling_associations()
    bypass_set = {
        reference
        for reference, association in associations.items()
        if association["U1 ball"]
    }
    fixed_bottom_boxes = [
        inflate_box(body_box(footprint), BODY_CLEARANCE)
        for footprint in footprints.values()
        if footprint.GetLayer() == pcbnew.B_Cu
        and footprint.GetReference() not in bypass_set
    ]
    fixed_bottom_pads = [
        pad
        for footprint in footprints.values()
        if footprint.GetReference() not in bypass_set
        for pad in footprint.Pads()
        if pad.GetLayerSet().Contains(pcbnew.B_Cu)
    ]
    all_fixed_pads = [
        pad
        for footprint in footprints.values()
        if footprint.GetReference() not in bypass_set
        for pad in footprint.Pads()
        if pad.IsOnCopperLayer()
    ]
    vias = []
    tracks = []
    for item in board.GetTracks():
        start = item.GetStart()
        end = item.GetEnd()
        if isinstance(item, pcbnew.PCB_VIA):
            position = item.GetPosition()
            vias.append(
                {
                    "position": (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)),
                    "radius": pcbnew.ToMM(item.GetWidth(pcbnew.B_Cu)) / 2,
                    "net": item.GetNetname(),
                }
            )
        else:
            tracks.append(
                {
                    "start": (pcbnew.ToMM(start.x), pcbnew.ToMM(start.y)),
                    "end": (pcbnew.ToMM(end.x), pcbnew.ToMM(end.y)),
                    "width": pcbnew.ToMM(item.GetWidth()),
                    "layer": item.GetLayer(),
                    "net": item.GetNetname(),
                }
            )
    return {
        "footprints": footprints,
        "associations": associations,
        "bypass_set": bypass_set,
        "fixed_bottom_boxes": fixed_bottom_boxes,
        "fixed_bottom_pads": fixed_bottom_pads,
        "all_fixed_pads": all_fixed_pads,
        "vias": vias,
        "tracks": tracks,
        "dogbones": power_dogbone_sites(footprints),
        "u1_box": body_box(footprints["U1"]),
    }


def valid_against_board(candidate: dict, context: dict) -> bool:
    if any(
        boxes_intersect(candidate["body"], fixed_box)
        for fixed_box in context["fixed_bottom_boxes"]
    ):
        return False
    for pad_net, candidate_pad in candidate["pads"]:
        for fixed_pad in context["fixed_bottom_pads"]:
            if fixed_pad.GetNetname() == pad_net:
                continue
            if boxes_intersect(candidate_pad, inflate_box(pad_box(fixed_pad), CLEARANCE)):
                return False
    for position, net_name in candidate["vias"]:
        for fixed_pad in context["all_fixed_pads"]:
            if fixed_pad.GetNetname() == net_name:
                continue
            expanded = inflate_box(pad_box(fixed_pad), VIA_DIAMETER / 2 + CLEARANCE)
            if expanded[0] <= position[0] <= expanded[2] and expanded[1] <= position[1] <= expanded[3]:
                return False
        for via in context["vias"]:
            if via["net"] == net_name:
                continue
            required = VIA_DIAMETER / 2 + via["radius"] + CLEARANCE
            if math.dist(position, via["position"]) + 1e-6 < required:
                return False
        for track in context["tracks"]:
            if track["net"] == net_name:
                continue
            required = VIA_DIAMETER / 2 + track["width"] / 2 + CLEARANCE
            if distance_to_segment(position, track["start"], track["end"]) + 1e-6 < required:
                return False
    for start, end, net_name in candidate["connections"]:
        for fixed_pad in context["fixed_bottom_pads"]:
            if fixed_pad.GetNetname() == net_name:
                continue
            if segment_intersects_box(
                start,
                end,
                inflate_box(pad_box(fixed_pad), TRACK_WIDTH / 2 + CLEARANCE),
            ):
                return False
        for via in context["vias"]:
            if via["net"] == net_name:
                continue
            required = TRACK_WIDTH / 2 + via["radius"] + CLEARANCE
            if distance_to_segment(via["position"], start, end) + 1e-6 < required:
                return False
        for track in context["tracks"]:
            if track["layer"] != pcbnew.B_Cu or track["net"] == net_name:
                continue
            required = TRACK_WIDTH / 2 + track["width"] / 2 + CLEARANCE
            if segment_distance(start, end, track["start"], track["end"]) + 1e-6 < required:
                return False
    return True


def candidates_compatible(first: dict, second: dict) -> bool:
    if boxes_intersect(first["body"], second["body"]):
        return False
    for position, net_name in first["vias"]:
        for other_position, other_net in second["vias"]:
            if net_name == other_net:
                continue
            if math.dist(position, other_position) + 1e-6 < VIA_DIAMETER + CLEARANCE:
                return False
        for pad_net, box in second["pads"]:
            if pad_net == net_name:
                continue
            expanded = inflate_box(box, VIA_DIAMETER / 2)
            if expanded[0] <= position[0] <= expanded[2] and expanded[1] <= position[1] <= expanded[3]:
                return False
    for position, net_name in second["vias"]:
        for pad_net, box in first["pads"]:
            if pad_net == net_name:
                continue
            expanded = inflate_box(box, VIA_DIAMETER / 2)
            if expanded[0] <= position[0] <= expanded[2] and expanded[1] <= position[1] <= expanded[3]:
                return False
    for start, end, net_name in first["connections"]:
        for pad_net, box in second["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
        for other_start, other_end, other_net in second["connections"]:
            if other_net == net_name:
                continue
            if segment_distance(start, end, other_start, other_end) + 1e-6 < TRACK_WIDTH + CLEARANCE:
                return False
    for start, end, net_name in second["connections"]:
        for pad_net, box in first["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
    return True


def cluster_centers(u1_box: tuple[float, float, float, float], cluster: dict) -> list[tuple[float, float, int]]:
    centers = []
    if cluster["side"] in {"north", "south"}:
        start = u1_box[0] + 1.175
        end = u1_box[2] - 1.175
        count = int(math.floor((end - start) / GRID_PITCH)) + 1
        tangential = [start + index * GRID_PITCH for index in range(count)]
        for ring_index, ring in enumerate(cluster["rings"], start=1):
            y = u1_box[1] - ring if cluster["side"] == "north" else u1_box[3] + ring
            centers.extend((round(x, 3), round(y, 3), ring_index) for x in tangential)
    else:
        start = u1_box[1] + 1.175
        end = u1_box[3] - 1.175
        count = int(math.floor((end - start) / GRID_PITCH)) + 1
        tangential = [start + index * GRID_PITCH for index in range(count)]
        for ring_index, ring in enumerate(cluster["rings"], start=1):
            x = (
                u1_box[0] - ring
                if cluster["side"] == "west"
                else u1_box[2] + ring
            )
            centers.extend((round(x, 3), round(y, 3), ring_index) for y in tangential)
    return centers


def select_slots(context: dict) -> dict[str, list[dict]]:
    selected_by_rail = {}
    all_selected = []
    for rail in ("+3V3", "+1V2", "+2V5"):
        cluster_definition = CLUSTERS[rail]
        valid = []
        for region_order, region in enumerate(cluster_definition["regions"]):
            for x, y, ring in cluster_centers(context["u1_box"], region):
                candidate = slot_geometry((x, y), region, rail)
                candidate["ring"] = ring
                candidate["region_order"] = region_order
                if valid_against_board(candidate, context):
                    valid.append(candidate)
        valid.sort(
            key=lambda item: (
                item["ring"],
                item["region_order"],
                item["center"][0],
                item["center"][1],
            )
        )
        selected = []
        for candidate in valid:
            if all(candidates_compatible(candidate, prior) for prior in all_selected + selected):
                selected.append(candidate)
            if len(selected) == cluster_definition["count"]:
                break
        if len(selected) != cluster_definition["count"]:
            raise ValueError(
                f"{rail} selected {len(selected)}/{cluster_definition['count']} slots "
                f"from {len(valid)} individually valid candidates"
            )
        selected_by_rail[rail] = selected
        all_selected.extend(selected)
    return selected_by_rail


def assign_references(context: dict, selected_by_rail: dict[str, list[dict]]) -> list[dict]:
    assignments = []
    for rail, slots in selected_by_rail.items():
        references = [
            reference
            for reference, association in context["associations"].items()
            if association["U1 ball"] and association["Rail"] == rail
        ]
        references.sort(key=lambda reference: int(reference[1:]))
        remaining_slots = list(slots)
        remaining_references = set(references)
        while remaining_references:
            reference, slot = min(
                (
                    (reference, slot)
                    for reference in remaining_references
                    for slot in remaining_slots
                ),
                key=lambda item: (
                    math.dist(
                        context["dogbones"][context["associations"][item[0]]["U1 ball"]],
                        item[1]["vias"][0][0],
                    ),
                    int(item[0][1:]),
                    item[1]["center"],
                ),
            )
            assigned = dict(slot)
            assigned["reference"] = reference
            assigned["ball"] = context["associations"][reference]["U1 ball"]
            assigned["dogbone"] = context["dogbones"][assigned["ball"]]
            assignments.append(assigned)
            remaining_references.remove(reference)
            remaining_slots.remove(slot)
    assignments.sort(key=lambda item: int(item["reference"][1:]))
    return assignments


def replace_with_0201(
    board: pcbnew.BOARD, old: pcbnew.FOOTPRINT, assignment: dict
) -> pcbnew.FOOTPRINT:
    footprint = pcbnew.FootprintLoad(str(FOOTPRINT_LIBRARY), FOOTPRINT_NAME)
    if footprint is None:
        raise ValueError(f"unable to load {FOOTPRINT_NAME} from {FOOTPRINT_LIBRARY}")
    footprint.SetReference(old.GetReference())
    footprint.SetValue(old.GetValue())
    footprint.SetPosition(point(*assignment["center"]))
    for pad in footprint.Pads():
        if not pad.GetNumber():
            continue
        old_pad = old.FindPadByNumber(pad.GetNumber())
        if old_pad is None:
            raise ValueError(f"{old.GetReference()} has no pad {pad.GetNumber()}")
        pad.SetNet(old_pad.GetNet())
    board.Remove(old)
    board.Add(footprint)
    footprint.Flip(footprint.GetPosition(), False)
    footprint.SetOrientationDegrees(assignment["rotation"])
    footprint.SetLocked(True)
    stabilize_footprint_uuids(footprint)
    return footprint


def add_copper(board: pcbnew.BOARD, assignment: dict, footprint: pcbnew.FOOTPRINT) -> None:
    pads = {pad.GetNumber(): pad for pad in footprint.Pads() if pad.GetNumber()}
    expected = {"1": assignment["rail"], "2": "GND"}
    actual = {number: pad.GetNetname() for number, pad in pads.items()}
    if actual != expected:
        raise ValueError(f"{assignment['reference']} pad nets do not match: {actual}")
    for pad_number, (via_position, net_name) in zip(("1", "2"), assignment["vias"]):
        pad = pads[pad_number]
        pad_position = pad.GetPosition()
        start = (pcbnew.ToMM(pad_position.x), pcbnew.ToMM(pad_position.y))
        planned_start = assignment["connections"][int(pad_number) - 1][0]
        if not all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(start, planned_start)):
            raise ValueError(f"{assignment['reference']} pad geometry differs from plan")
        net = board.FindNet(net_name)
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*start))
        track.SetEnd(point(*via_position))
        track.SetWidth(pcbnew.FromMM(TRACK_WIDTH))
        track.SetLayer(pcbnew.B_Cu)
        track.SetNet(net)
        set_uuid(track, f"decoupling-cluster/{assignment['reference']}/pad{pad_number}/track")
        board.Add(track)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(point(*via_position))
        via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
        via.SetDrill(pcbnew.FromMM(VIA_DRILL))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(net)
        set_uuid(via, f"decoupling-cluster/{assignment['reference']}/pad{pad_number}/via")
        board.Add(via)


def validate_materialized_board(
    board: pcbnew.BOARD, assignments: list[dict], context: dict
) -> None:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    assigned_references = {assignment["reference"] for assignment in assignments}
    if len(assigned_references) != 57:
        raise ValueError("materialized cluster reference count is not 57")
    for assignment in assignments:
        footprint = footprints[assignment["reference"]]
        if str(footprint.GetFPID().GetLibItemName()) != FOOTPRINT_NAME:
            raise ValueError(f"{assignment['reference']} is not {FOOTPRINT_NAME}")
        position = footprint.GetPosition()
        actual_position = (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y))
        if not all(
            math.isclose(actual, expected, abs_tol=1e-6)
            for actual, expected in zip(actual_position, assignment["center"])
        ):
            raise ValueError(f"{assignment['reference']} materialized at wrong position")
        actual_nets = {
            pad.GetNumber(): pad.GetNetname()
            for pad in footprint.Pads()
            if pad.GetNumber()
        }
        if actual_nets != {"1": assignment["rail"], "2": "GND"}:
            raise ValueError(f"{assignment['reference']} materialized with wrong nets")
        candidate_box = body_box(footprint)
        conflicts = [
            other.GetReference()
            for other in footprints.values()
            if other.GetReference() != assignment["reference"]
            and other.GetLayer() == pcbnew.B_Cu
            and boxes_intersect(candidate_box, body_box(other))
        ]
        if conflicts:
            raise ValueError(
                f"{assignment['reference']} overlaps bottom footprints: "
                + ", ".join(sorted(conflicts))
            )
    via_count = sum(isinstance(item, pcbnew.PCB_VIA) for item in board.GetTracks())
    track_count = sum(not isinstance(item, pcbnew.PCB_VIA) for item in board.GetTracks())
    if via_count != len(context["vias"]) + len(assignments) * 2:
        raise ValueError("materialized cluster via count does not match plan")
    if track_count != len(context["tracks"]) + len(assignments) * 2:
        raise ValueError("materialized cluster track count does not match plan")


def write_reports(assignments: list[dict], selected_by_rail: dict[str, list[dict]]) -> None:
    rows = []
    for assignment in assignments:
        rail_via = assignment["vias"][0][0]
        ground_via = assignment["vias"][1][0]
        rows.append(
            {
                "Reference": assignment["reference"],
                "Rail": assignment["rail"],
                "U1 ball": assignment["ball"],
                "Cluster": assignment["cluster"],
                "X mm": f"{assignment['center'][0]:.3f}",
                "Y mm": f"{assignment['center'][1]:.3f}",
                "Rotation deg": f"{assignment['rotation']:.0f}",
                "Rail via X mm": f"{rail_via[0]:.3f}",
                "Rail via Y mm": f"{rail_via[1]:.3f}",
                "Ground via X mm": f"{ground_via[0]:.3f}",
                "Ground via Y mm": f"{ground_via[1]:.3f}",
                "Pad-to-via mm": f"{VIA_OFFSET:.3f}",
                "Ball dogbone to rail via mm": f"{math.dist(assignment['dogbone'], rail_via):.3f}",
            }
        )
    with PLAN.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    cluster_counts = {}
    cluster_sides = {}
    for rail, slots in selected_by_rail.items():
        for slot in slots:
            key = (slot["cluster"], rail)
            cluster_counts[key] = cluster_counts.get(key, 0) + 1
            cluster_sides[key] = slot["side"]
    corridor_data = {
        "schema": 1,
        "status": "placement trial only; L4 corridor geometry not approved",
        "topology": "plane-coupled perimeter clusters",
        "via": {
            "type": "through",
            "diameter_mm": VIA_DIAMETER,
            "drill_mm": VIA_DRILL,
            "filled_capped": False,
        },
        "clusters": [
            {
                "name": name,
                "rail": rail,
                "side": cluster_sides[(name, rail)],
                "capacitors": count,
                "plane_action": (
                    "extend the existing L4 rail region to this perimeter cluster"
                    if rail in {"+1V2", "+3V3"}
                    else "create a routed-feed L4 local region isolated from +1V2 and +3V3"
                ),
            }
            for (name, rail), count in sorted(cluster_counts.items())
        ],
    }
    CORRIDORS.write_text(json.dumps(corridor_data, indent=2) + "\n", encoding="ascii")

    distances = [math.dist(assignment["dogbone"], assignment["vias"][0][0]) for assignment in assignments]
    SUMMARY.write_text(
        "\n".join(
            [
                "# FPGA 0201 plane-coupled cluster trial",
                "",
                "Status: **geometrically feasible fallback; electrical feasibility pending; canonical board unchanged**.",
                "",
                f"- Bypass capacitors placed: {len(assignments)}/57",
                f"- +1V2 south-cluster capacitors: {len(selected_by_rail['+1V2'])}",
                f"- +2V5 west-cluster capacitors: {len(selected_by_rail['+2V5'])}",
                f"- +3V3 north/east-cluster capacitors: {len(selected_by_rail['+3V3'])}",
                f"- Local copper: {len(assignments) * 2} x {VIA_OFFSET:.2f} mm B.Cu stubs",
                f"- New ordinary through vias: {len(assignments) * 2} x {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                f"- Minimum assigned ball-dogbone to capacitor rail-via distance: {min(distances):.3f} mm",
                f"- Maximum assigned ball-dogbone to capacitor rail-via distance: {max(distances):.3f} mm",
                f"- Mean assigned ball-dogbone to capacitor rail-via distance: {sum(distances) / len(distances):.3f} mm",
                "- Filled/capped via-in-pad: not used",
                "- Existing canonical routing and placement: not modified",
                "",
                "The local capacitor loops are short, but the rail vias are intentionally coupled to the FPGA through L4 plane regions rather than unique direct ball traces. The reported ball-to-via distance is therefore a spreading-inductance input, not a routed trace length.",
                "",
                "The 9-29 mm spreading distances are too large to treat this as an approved high-frequency bypass solution from geometry alone. Before promotion, extend and refill the provisional L4 rail regions, verify that no cluster via is isolated, run a PDN impedance/spreading-inductance review, and obtain assembler approval for 0201 placement. The +2V5 west cluster still requires a dedicated L4 feed that does not split either ground reference plane.",
                "",
                "The next comparison should place 0201 parts locally under the BGA using filled/capped or stacked microvia geometry. That option raises fabrication cost but directly targets the spreading-distance limitation demonstrated here.",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> None:
    board = pcbnew.LoadBoard(str(WORKING_BOARD))
    context = board_context(board)
    selected_by_rail = select_slots(context)
    assignments = assign_references(context, selected_by_rail)
    if len(assignments) != 57:
        raise ValueError(f"cluster plan contains {len(assignments)}/57 bypass capacitors")
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    for assignment in assignments:
        footprint = replace_with_0201(board, footprints[assignment["reference"]], assignment)
        add_copper(board, assignment, footprint)
    validate_materialized_board(board, assignments, context)
    board.SetFileName(str(OUTPUT))
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_reports(assignments, selected_by_rail)
    print(
        f"PASS: placed 57 plane-coupled 0201 bypass capacitors with "
        f"{len(assignments) * 2} ordinary through vias"
    )


if __name__ == "__main__":
    generate()
