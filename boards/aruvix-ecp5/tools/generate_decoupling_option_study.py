#!/usr/bin/env python3
"""Compare 0201 bypass placement with 0402 filled/capped via-in-pad."""

from __future__ import annotations

import csv
import math
from functools import lru_cache

import pcbnew

from generate_decoupling_placement_trial import (
    BODY_CLEARANCE,
    CLEARANCE,
    MAX_GND_REMOVALS,
    TRACK_WIDTH,
    pad_box,
)
from generate_provisional_placement import body_box, boxes_intersect, inflate_box
from generate_working_layout import (
    OUTPUT as WORKING_BOARD,
    ROOT,
    decoupling_associations,
    distance_to_segment,
    power_dogbone_sites,
    segment_distance,
    segment_intersects_box,
)


CANDIDATE_REPORT = ROOT / "placement" / "fpga-decoupling-option-candidates.csv"
PLAN_REPORT = ROOT / "placement" / "fpga-decoupling-option-plan.csv"
SUMMARY = ROOT / "placement" / "fpga-decoupling-option-study.md"

GRID_STEP = 0.20
SEARCH_RADIUS = 2.50
MAX_CONNECTION = 2.00
MAX_CANDIDATES_PER_OPTION = 48
NODE_LIMIT = 250_000
VIP_DIAMETER = 0.45
VIP_DRILL = 0.20

MODELS = {
    "0201_STANDARD": {
        "body_half_x": 0.725,
        "body_half_y": 0.375,
        "pad_offset": 0.320,
        "pad_half_x": 0.230,
        "pad_half_y": 0.200,
    },
    "0402_FILLED_CAPPED_VIP": {
        "body_half_x": 0.935,
        "body_half_y": 0.485,
        "pad_offset": 0.480,
        "pad_half_x": 0.280,
        "pad_half_y": 0.310,
    },
}

FIELDNAMES = [
    "Reference",
    "Rail",
    "U1 ball",
    "Option",
    "Rank",
    "Candidate count",
    "X mm",
    "Y mm",
    "Rotation deg",
    "Rail via X mm",
    "Rail via Y mm",
    "Rail distance mm",
    "Ground via X mm",
    "Ground via Y mm",
    "Ground distance mm",
    "New filled/capped vias",
    "GND removals",
    "Removed GND sites",
    "Score",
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


def distance_to_box(
    position: tuple[float, float], box: tuple[float, float, float, float]
) -> float:
    dx = max(box[0] - position[0], 0.0, position[0] - box[2])
    dy = max(box[1] - position[1], 0.0, position[1] - box[3])
    return math.hypot(dx, dy)


def board_context(board: pcbnew.BOARD) -> dict:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    associations = decoupling_associations()
    bypass_references = sorted(
        (
            reference
            for reference, association in associations.items()
            if association["U1 ball"]
        ),
        key=lambda reference: int(reference[1:]),
    )
    bypass_set = set(bypass_references)
    fixed_boxes = [
        inflate_box(body_box(footprint), BODY_CLEARANCE)
        for footprint in footprints.values()
        if footprint.GetLayer() == pcbnew.B_Cu
        and footprint.GetReference() not in bypass_set
        and footprint.GetReference() not in associations
    ]
    fixed_pads = [
        (footprint.GetReference(), pad)
        for footprint in footprints.values()
        if footprint.GetReference() not in associations
        for pad in footprint.Pads()
        if pad.GetLayerSet().Contains(pcbnew.B_Cu)
    ]
    vias = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA):
            continue
        position = item.GetPosition()
        vias.append(
            {
                "net": item.GetNetname(),
                "position": (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)),
                "radius": pcbnew.ToMM(item.GetWidth(pcbnew.B_Cu)) / 2,
            }
        )
    return {
        "footprints": footprints,
        "associations": associations,
        "references": bypass_references,
        "rail_sites": power_dogbone_sites(footprints),
        "fixed_boxes": fixed_boxes,
        "fixed_pads": fixed_pads,
        "vias": vias,
    }


def pad_geometry(
    center: tuple[float, float], rotation: float, option: str
) -> tuple[tuple[float, float], tuple[float, float], list[tuple[float, float, float, float]]]:
    model = MODELS[option]
    rail_offset = rotate((-model["pad_offset"], 0.0), rotation)
    ground_offset = rotate((model["pad_offset"], 0.0), rotation)
    rail_pad = (center[0] + rail_offset[0], center[1] + rail_offset[1])
    ground_pad = (center[0] + ground_offset[0], center[1] + ground_offset[1])
    pad_boxes = [
        inflate_box(
            point_box(
                position,
                model["pad_half_x"],
                model["pad_half_y"],
                rotation,
            ),
            CLEARANCE,
        )
        for position in (rail_pad, ground_pad)
    ]
    return rail_pad, ground_pad, pad_boxes


def base_candidate(
    context: dict,
    reference: str,
    option: str,
    center: tuple[float, float],
    rotation: float,
) -> dict | None:
    association = context["associations"][reference]
    model = MODELS[option]
    body = inflate_box(
        point_box(
            center,
            model["body_half_x"],
            model["body_half_y"],
            rotation,
        ),
        BODY_CLEARANCE,
    )
    if any(boxes_intersect(body, fixed_box) for fixed_box in context["fixed_boxes"]):
        return None
    rail_pad, ground_pad, pad_boxes = pad_geometry(center, rotation, option)
    pad_nets = (association["Rail"], "GND")
    for pad_net, candidate_pad_box in zip(pad_nets, pad_boxes):
        for _, fixed_pad in context["fixed_pads"]:
            if fixed_pad.GetNetname() == pad_net:
                continue
            if boxes_intersect(candidate_pad_box, inflate_box(pad_box(fixed_pad), CLEARANCE)):
                return None
    return {
        "reference": reference,
        "rail": association["Rail"],
        "ball": association["U1 ball"],
        "option": option,
        "center": center,
        "rotation": rotation,
        "body": body,
        "pads": list(zip(pad_nets, pad_boxes)),
        "pad_positions": (rail_pad, ground_pad),
        "connections": [],
        "used_vias": set(),
        "new_vias": set(),
        "removed_sites": set(),
    }


def enumerate_0201(context: dict, reference: str) -> list[dict]:
    rail_site = context["rail_sites"][context["associations"][reference]["U1 ball"]]
    candidates = []
    steps = int(round(SEARCH_RADIUS / GRID_STEP))
    for x_step in range(-steps, steps + 1):
        for y_step in range(-steps, steps + 1):
            center = (
                round(rail_site[0] + x_step * GRID_STEP, 3),
                round(rail_site[1] + y_step * GRID_STEP, 3),
            )
            if math.dist(center, rail_site) > SEARCH_RADIUS + 1e-6:
                continue
            for rotation in (0.0, 90.0):
                candidate = base_candidate(
                    context, reference, "0201_STANDARD", center, rotation
                )
                if candidate is None:
                    continue
                rail_pad, ground_pad = candidate["pad_positions"]
                rail_distance = math.dist(rail_pad, rail_site)
                if rail_distance > MAX_CONNECTION:
                    continue
                removals = set()
                rejected = False
                for via in context["vias"]:
                    conflicts = distance_to_box(via["position"], candidate["body"]) < via["radius"]
                    conflicts |= any(
                        distance_to_box(via["position"], box) < via["radius"]
                        for _, box in candidate["pads"]
                    )
                    if not conflicts:
                        continue
                    if via["net"] != "GND":
                        rejected = True
                        break
                    removals.add(via["position"])
                if rejected or len(removals) > MAX_GND_REMOVALS:
                    continue
                ground_candidates = sorted(
                    (
                        (math.dist(ground_pad, via["position"]), via)
                        for via in context["vias"]
                        if via["net"] == "GND" and via["position"] not in removals
                    ),
                    key=lambda item: item[0],
                )
                if not ground_candidates or ground_candidates[0][0] > MAX_CONNECTION:
                    continue
                ground_distance, ground_via = ground_candidates[0]
                connections = (
                    (rail_pad, rail_site, candidate["rail"]),
                    (ground_pad, ground_via["position"], "GND"),
                )
                for start, end, net_name in connections:
                    for via in context["vias"]:
                        if via["position"] in removals or via["position"] in {
                            rail_site,
                            ground_via["position"],
                        }:
                            continue
                        required = TRACK_WIDTH / 2 + via["radius"] + CLEARANCE
                        if distance_to_segment(via["position"], start, end) + 1e-6 < required:
                            if via["net"] == "GND" and len(removals) < MAX_GND_REMOVALS:
                                removals.add(via["position"])
                            else:
                                rejected = True
                                break
                    if rejected:
                        break
                    for _, fixed_pad in context["fixed_pads"]:
                        if fixed_pad.GetNetname() == net_name:
                            continue
                        if segment_intersects_box(
                            start,
                            end,
                            inflate_box(pad_box(fixed_pad), TRACK_WIDTH / 2 + CLEARANCE),
                        ):
                            rejected = True
                            break
                    if rejected:
                        break
                if rejected or len(removals) > MAX_GND_REMOVALS:
                    continue
                candidate.update(
                    {
                        "rail_site": rail_site,
                        "ground_site": ground_via["position"],
                        "rail_distance": rail_distance,
                        "ground_distance": ground_distance,
                        "connections": list(connections),
                        "used_vias": {rail_site, ground_via["position"]},
                        "removed_sites": removals,
                        "score": len(removals) * 100
                        + max(rail_distance, ground_distance) * 10
                        + rail_distance
                        + ground_distance,
                    }
                )
                candidates.append(candidate)
    return sorted(candidates, key=lambda item: item["score"])


def enumerate_vip(context: dict, reference: str) -> list[dict]:
    rail_site = context["rail_sites"][context["associations"][reference]["U1 ball"]]
    rail_radius = next(
        via["radius"]
        for via in context["vias"]
        if via["position"] == rail_site
    )
    candidates = []
    for rotation in (0.0, 90.0, 180.0, 270.0):
        rail_offset = rotate((-MODELS["0402_FILLED_CAPPED_VIP"]["pad_offset"], 0.0), rotation)
        center = (
            round(rail_site[0] - rail_offset[0], 3),
            round(rail_site[1] - rail_offset[1], 3),
        )
        candidate = base_candidate(
            context, reference, "0402_FILLED_CAPPED_VIP", center, rotation
        )
        if candidate is None:
            continue
        rail_pad, ground_pad = candidate["pad_positions"]
        ground_site = (round(ground_pad[0], 3), round(ground_pad[1], 3))
        removals = set()
        rejected = False
        reused_ground = False
        for via in context["vias"]:
            if via["position"] == rail_site:
                continue
            if math.dist(via["position"], ground_site) < 1e-6 and via["net"] == "GND":
                reused_ground = True
                continue
            conflicts = distance_to_box(via["position"], candidate["body"]) < via["radius"]
            conflicts |= any(
                distance_to_box(via["position"], box) < via["radius"]
                for _, box in candidate["pads"]
            )
            if not conflicts:
                continue
            if via["net"] != "GND":
                rejected = True
                break
            removals.add(via["position"])
        if rejected or len(removals) > MAX_GND_REMOVALS:
            continue
        if not reused_ground:
            for via in context["vias"]:
                if via["position"] in removals or via["position"] == rail_site:
                    continue
                required = VIP_DIAMETER / 2 + via["radius"] + CLEARANCE
                if math.dist(ground_site, via["position"]) + 1e-6 < required:
                    rejected = True
                    break
        if rejected:
            continue
        candidate.update(
            {
                "rail_site": rail_site,
                "ground_site": ground_site,
                "rail_distance": 0.0,
                "ground_distance": 0.0,
                "used_vias": {rail_site} | ({ground_site} if reused_ground else set()),
                "new_vias": set() if reused_ground else {ground_site},
                "removed_sites": removals,
                "score": len(removals) * 100 + (0 if reused_ground else 10),
                "rail_via_radius": rail_radius,
            }
        )
        candidates.append(candidate)
    return sorted(candidates, key=lambda item: item["score"])


def candidates_compatible(first: dict, second: dict) -> bool:
    if boxes_intersect(first["body"], second["body"]):
        return False
    if first["removed_sites"].intersection(second["used_vias"]):
        return False
    if second["removed_sites"].intersection(first["used_vias"]):
        return False
    for new_site in first["new_vias"]:
        if distance_to_box(new_site, second["body"]) < VIP_DIAMETER / 2:
            return False
        for _, box in second["pads"]:
            if distance_to_box(new_site, box) < VIP_DIAMETER / 2:
                return False
    for new_site in second["new_vias"]:
        if distance_to_box(new_site, first["body"]) < VIP_DIAMETER / 2:
            return False
        for _, box in first["pads"]:
            if distance_to_box(new_site, box) < VIP_DIAMETER / 2:
                return False
    for first_site in first["new_vias"]:
        for second_site in second["new_vias"]:
            if math.dist(first_site, second_site) < VIP_DIAMETER + CLEARANCE:
                return False
    for start, end, net_name in first["connections"]:
        for pad_net, box in second["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
        for new_site in second["new_vias"]:
            if distance_to_segment(new_site, start, end) < TRACK_WIDTH / 2 + VIP_DIAMETER / 2 + CLEARANCE:
                return False
    for start, end, net_name in second["connections"]:
        for pad_net, box in first["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
        for new_site in first["new_vias"]:
            if distance_to_segment(new_site, start, end) < TRACK_WIDTH / 2 + VIP_DIAMETER / 2 + CLEARANCE:
                return False
    for first_start, first_end, first_net in first["connections"]:
        for second_start, second_end, second_net in second["connections"]:
            if first_net == second_net:
                continue
            if segment_distance(first_start, first_end, second_start, second_end) < TRACK_WIDTH + CLEARANCE:
                return False
    return True


def solve(
    grouped: dict[str, list[dict]], option_preference: tuple[str, ...]
) -> tuple[list[dict] | None, int, str]:
    if any(not candidates for candidates in grouped.values()):
        missing = sorted(reference for reference, candidates in grouped.items() if not candidates)
        return None, 0, "no candidates for " + ", ".join(missing)
    candidates_by_id = {}
    next_id = 0
    for reference in sorted(grouped):
        for candidate in grouped[reference]:
            candidate["id"] = next_id
            candidates_by_id[next_id] = candidate
            next_id += 1

    @lru_cache(maxsize=None)
    def compatible(first_id: int, second_id: int) -> bool:
        if first_id > second_id:
            first_id, second_id = second_id, first_id
        return candidates_compatible(candidates_by_id[first_id], candidates_by_id[second_id])

    preference = {option: index for index, option in enumerate(option_preference)}
    selected = []
    nodes = 0
    maximum_depth = 0
    blocked_reference = "unknown"
    exhausted = False

    def search(domains: dict[str, tuple[dict, ...]]) -> bool:
        nonlocal blocked_reference, exhausted, maximum_depth, nodes
        if exhausted:
            return False
        maximum_depth = max(maximum_depth, len(grouped) - len(domains))
        if not domains:
            return True
        reference = min(domains, key=lambda item: (len(domains[item]), item))
        ordered = sorted(
            domains[reference],
            key=lambda candidate: (
                preference.get(candidate["option"], len(preference)),
                len(candidate["removed_sites"]),
                candidate["score"],
            ),
        )
        for candidate in ordered:
            if nodes >= NODE_LIMIT:
                exhausted = True
                return False
            nodes += 1
            next_domains = {}
            valid = True
            for other_reference, other_candidates in domains.items():
                if other_reference == reference:
                    continue
                filtered = tuple(
                    other
                    for other in other_candidates
                    if compatible(candidate["id"], other["id"])
                )
                if not filtered:
                    blocked_reference = other_reference
                    valid = False
                    break
                next_domains[other_reference] = filtered
            if not valid:
                continue
            selected.append(candidate)
            if search(next_domains):
                return True
            selected.pop()
        return False

    if not search({reference: tuple(candidates) for reference, candidates in grouped.items()}):
        return (
            None,
            nodes,
            f"bounded search exhausted after {nodes} nodes; maximum depth "
            f"{maximum_depth}/{len(grouped)}; blocked reference {blocked_reference}",
        )
    return selected, nodes, ""


def row_for(candidate: dict, rank: int, count: int) -> dict[str, str]:
    return {
        "Reference": candidate["reference"],
        "Rail": candidate["rail"],
        "U1 ball": candidate["ball"],
        "Option": candidate["option"],
        "Rank": str(rank),
        "Candidate count": str(count),
        "X mm": f"{candidate['center'][0]:.3f}",
        "Y mm": f"{candidate['center'][1]:.3f}",
        "Rotation deg": f"{candidate['rotation']:.0f}",
        "Rail via X mm": f"{candidate['rail_site'][0]:.3f}",
        "Rail via Y mm": f"{candidate['rail_site'][1]:.3f}",
        "Rail distance mm": f"{candidate['rail_distance']:.3f}",
        "Ground via X mm": f"{candidate['ground_site'][0]:.3f}",
        "Ground via Y mm": f"{candidate['ground_site'][1]:.3f}",
        "Ground distance mm": f"{candidate['ground_distance']:.3f}",
        "New filled/capped vias": str(len(candidate["new_vias"])),
        "GND removals": str(len(candidate["removed_sites"])),
        "Removed GND sites": ";".join(
            f"{position[0]:.3f},{position[1]:.3f}"
            for position in sorted(candidate["removed_sites"])
        ),
        "Score": f"{candidate['score']:.3f}",
    }


def generate() -> None:
    board = pcbnew.LoadBoard(str(WORKING_BOARD))
    context = board_context(board)
    grouped = {}
    all_rows = []
    counts = {option: 0 for option in MODELS}
    feasible_references = {option: set() for option in MODELS}
    for reference in context["references"]:
        options = {
            "0201_STANDARD": enumerate_0201(context, reference),
            "0402_FILLED_CAPPED_VIP": enumerate_vip(context, reference),
        }
        retained = []
        for option, candidates in options.items():
            counts[option] += len(candidates)
            if candidates:
                feasible_references[option].add(reference)
            selected = candidates[:MAX_CANDIDATES_PER_OPTION]
            retained.extend(selected)
            all_rows.extend(
                row_for(candidate, rank, len(candidates))
                for rank, candidate in enumerate(selected, start=1)
            )
        grouped[reference] = retained

    pure_results = {}
    for option in MODELS:
        option_grouped = {
            reference: [candidate for candidate in candidates if candidate["option"] == option]
            for reference, candidates in grouped.items()
        }
        pure_results[option] = solve(option_grouped, (option,))
    selected, hybrid_nodes, hybrid_diagnostic = solve(
        grouped, ("0201_STANDARD", "0402_FILLED_CAPPED_VIP")
    )

    with CANDIDATE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    selected_rows = []
    if selected:
        selected_rows = [row_for(candidate, 1, 1) for candidate in sorted(selected, key=lambda item: int(item["reference"][1:]))]
    with PLAN_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected_rows)

    option_counts = {
        option: sum(candidate["option"] == option for candidate in selected or [])
        for option in MODELS
    }
    pure_lines = []
    for option, (pure_selected, nodes, diagnostic) in pure_results.items():
        result = (
            "feasible"
            if pure_selected
            else "infeasible: missing individual candidates"
            if diagnostic.startswith("no candidates")
            else "bounded search exhausted"
        )
        pure_lines.append(
            f"- Pure {option}: {result}; "
            f"nodes={nodes}; {diagnostic or 'global placement found'}"
        )
    status = (
        "hybrid placement found"
        if selected
        else "no global placement found within the bounded direct-per-ball search"
    )
    SUMMARY.write_text(
        "\n".join(
            [
                "# FPGA decoupling option study",
                "",
                f"Status: **{status}; canonical board unchanged**.",
                "",
                "## Assumptions",
                "",
                "- 57 x 100 nF bypass capacitors remain, one per VCC, VCCAUX, and VCCIO ball.",
                "- 0201 uses the KiCad nominal 0201 courtyard and pads with ordinary external vias.",
                "- 0402 via-in-pad places the assigned rail via in pad 1 and a 0.45/0.20 mm GND via in pad 2.",
                "- Every via under a capacitor pad is filled and copper capped; conductive versus non-conductive fill is not selected here.",
                f"- Maximum ordinary pad-to-via connection: {MAX_CONNECTION:.2f} mm.",
                f"- Track/clearance model: {TRACK_WIDTH:.2f}/{CLEARANCE:.2f} mm.",
                f"- Search retains up to {MAX_CANDIDATES_PER_OPTION} candidates per reference and option.",
                "",
                "## Results",
                "",
                f"- 0201 individual feasibility: {len(feasible_references['0201_STANDARD'])}/57 references; {counts['0201_STANDARD']} raw candidates.",
                f"- 0402 filled/capped via-in-pad individual feasibility: {len(feasible_references['0402_FILLED_CAPPED_VIP'])}/57 references; {counts['0402_FILLED_CAPPED_VIP']} raw candidates.",
                *pure_lines,
                f"- Preferred-0201 hybrid search: {'feasible' if selected else 'bounded search exhausted'}; nodes={hybrid_nodes}; {hybrid_diagnostic or 'global placement found'}",
                f"- Hybrid selection: {option_counts['0201_STANDARD']} x 0201 and {option_counts['0402_FILLED_CAPPED_VIP']} x 0402 filled/capped via-in-pad.",
                "",
                "## Decision gate",
                "",
                "Lattice FPGA-TN-02038-2.0 recommends 0201 as the preferred package for 0.1 uF bypassing and 0402 as next best. The generated hybrid is therefore ordered to prefer 0201. Do not update the schematic BOM or canonical PCB until an assembler confirms 0201 capability and a fabricator confirms the filled/capped via geometry, aspect ratio, fill type, cap thickness, and finished tolerances.",
                "",
                "The direct one-capacitor-to-one-ball-via placement model is now the limiting assumption. The next layout study must retain the Lattice capacitor count while allowing nearby capacitors to couple through short local power/ground plane entries rather than requiring a unique direct trace to every ball dogbone.",
                "",
                "This is a geometric feasibility study. It does not replace PDN impedance analysis, plane spreading-inductance review, or assembly/fabricator DFM.",
                "",
            ]
        ),
        encoding="ascii",
    )
    print(
        f"PASS: {status}; 0201={option_counts['0201_STANDARD']}, "
        f"0402 VIP={option_counts['0402_FILLED_CAPPED_VIP']}"
    )


if __name__ == "__main__":
    generate()
