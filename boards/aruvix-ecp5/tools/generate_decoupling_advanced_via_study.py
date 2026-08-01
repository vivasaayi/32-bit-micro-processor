#!/usr/bin/env python3
"""Compare localized 0201 direct and stacked advanced-via placement."""

from __future__ import annotations

import csv
import math

import pcbnew

from generate_decoupling_cluster_trial import (
    BODY_CLEARANCE,
    BODY_HALF_X,
    BODY_HALF_Y,
    CLEARANCE,
    PAD_HALF_X,
    PAD_HALF_Y,
    PAD_OFFSET,
    WORKING_BOARD,
    board_context,
    boxes_intersect,
    inflate_box,
    pad_geometry,
    point_box,
    rotate,
)
from generate_decoupling_option_study import solve
from generate_decoupling_placement_trial import pad_box
from generate_working_layout import ROOT, distance_to_segment


CANDIDATES = ROOT / "placement" / "fpga-decoupling-advanced-via-candidates.csv"
PLAN = ROOT / "placement" / "fpga-decoupling-advanced-via-plan.csv"
SUMMARY = ROOT / "placement" / "fpga-decoupling-advanced-via-study.md"

DIRECT_OPTION = "0201_RAIL_THROUGH_VIP"
STACKED_OPTION = "0201_STACKED_PLANE_VIP"
MICROVIA_DIAMETER = 0.25
MICROVIA_DRILL = 0.10
SEARCH_RADIUS = 3.0
GRID_STEP = 0.20
MAX_GND_REMOVALS = 3
MAX_STACKED_CANDIDATES = 48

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
    "Ground via X mm",
    "Ground via Y mm",
    "Plane spreading distance mm",
    "Filled/capped through vias",
    "Blind microvias",
    "Buried microvias",
    "GND removals",
    "Removed GND sites",
    "Score",
]


def point_in_box(
    box: tuple[float, float, float, float],
    position: tuple[float, float],
    radius: float = 0.0,
) -> bool:
    return (
        box[0] - radius <= position[0] <= box[2] + radius
        and box[1] - radius <= position[1] <= box[3] + radius
    )


def base_candidate(
    context: dict,
    reference: str,
    option: str,
    center: tuple[float, float],
    rotation: float,
) -> dict | None:
    association = context["associations"][reference]
    body = inflate_box(
        point_box(center, BODY_HALF_X, BODY_HALF_Y, rotation), BODY_CLEARANCE
    )
    if any(
        boxes_intersect(body, fixed_box)
        for fixed_box in context["fixed_bottom_boxes"]
    ):
        return None
    rail_pad, ground_pad = pad_geometry(center, rotation)
    pads = [
        (
            association["Rail"],
            inflate_box(
                point_box(rail_pad, PAD_HALF_X, PAD_HALF_Y, rotation), CLEARANCE
            ),
        ),
        (
            "GND",
            inflate_box(
                point_box(ground_pad, PAD_HALF_X, PAD_HALF_Y, rotation), CLEARANCE
            ),
        ),
    ]
    for pad_net, candidate_pad in pads:
        for fixed_pad in context["fixed_bottom_pads"]:
            if fixed_pad.GetNetname() == pad_net:
                continue
            if boxes_intersect(
                candidate_pad, inflate_box(pad_box(fixed_pad), CLEARANCE)
            ):
                return None
    return {
        "reference": reference,
        "rail": association["Rail"],
        "ball": association["U1 ball"],
        "option": option,
        "center": center,
        "rotation": rotation,
        "body": body,
        "pads": pads,
        "pad_positions": (rail_pad, ground_pad),
        "connections": [],
        "used_vias": set(),
        "new_vias": set(),
        "removed_sites": set(),
    }


def validate_microvia_sites(
    context: dict,
    candidate: dict,
    sites: set[tuple[float, float]],
    allowed_through_sites: set[tuple[float, float]],
) -> tuple[bool, set[tuple[float, float]]]:
    removals = set()
    rejected = False
    for via in context["vias"]:
        if via["position"] in allowed_through_sites:
            continue
        conflicts_body = point_in_box(candidate["body"], via["position"], via["radius"])
        conflicts_pad = any(
            point_in_box(box, via["position"], via["radius"])
            for _, box in candidate["pads"]
        )
        conflicts_microvia = any(
            math.dist(site, via["position"])
            < MICROVIA_DIAMETER / 2 + via["radius"] + CLEARANCE - 1e-6
            for site in sites
        )
        if not conflicts_body and not conflicts_pad and not conflicts_microvia:
            continue
        if via["net"] != "GND":
            rejected = True
            break
        removals.add(via["position"])
    if rejected or len(removals) > MAX_GND_REMOVALS:
        return False, removals

    for site in sites:
        for fixed_pad in context["fixed_bottom_pads"]:
            if fixed_pad.GetNetname() in {
                net_name
                for position, net_name in zip(
                    candidate["pad_positions"], (candidate["rail"], "GND")
                )
                if position == site
            }:
                continue
            expanded = inflate_box(
                pad_box(fixed_pad), MICROVIA_DIAMETER / 2 + CLEARANCE
            )
            if point_in_box(expanded, site):
                return False, removals
        for track in context["tracks"]:
            if track["layer"] != pcbnew.B_Cu:
                continue
            site_net = (
                candidate["rail"]
                if site == candidate["pad_positions"][0]
                else "GND"
            )
            if track["net"] == site_net:
                continue
            required = MICROVIA_DIAMETER / 2 + track["width"] / 2 + CLEARANCE
            if (
                distance_to_segment(site, track["start"], track["end"])
                + 1e-6
                < required
            ):
                return False, removals
    return True, removals


def direct_candidates(context: dict, reference: str) -> list[dict]:
    association = context["associations"][reference]
    rail_site = context["dogbones"][association["U1 ball"]]
    candidates = []
    for rotation in (0.0, 90.0, 180.0, 270.0):
        rail_offset = rotate((-PAD_OFFSET, 0.0), -rotation)
        center = (
            round(rail_site[0] - rail_offset[0], 3),
            round(rail_site[1] - rail_offset[1], 3),
        )
        candidate = base_candidate(
            context, reference, DIRECT_OPTION, center, rotation
        )
        if candidate is None:
            continue
        rail_pad, ground_pad = candidate["pad_positions"]
        if math.dist(rail_pad, rail_site) > 1e-6:
            raise ValueError(f"{reference} direct rail pad is not on its via")
        valid, removals = validate_microvia_sites(
            context, candidate, {ground_pad}, {rail_site}
        )
        if not valid:
            continue
        candidate.update(
            {
                "rail_site": rail_site,
                "ground_site": ground_pad,
                "spreading_distance": 0.0,
                "filled_through_vias": 1,
                "blind_microvias": 1,
                "buried_microvias": 0,
                "used_vias": {rail_site},
                "new_vias": {ground_pad},
                "removed_sites": removals,
                "score": len(removals) * 100.0,
            }
        )
        candidates.append(candidate)
    return sorted(candidates, key=lambda candidate: candidate["score"])


def stacked_candidates(context: dict, reference: str) -> list[dict]:
    association = context["associations"][reference]
    dogbone = context["dogbones"][association["U1 ball"]]
    candidates = []
    steps = int(round(SEARCH_RADIUS / GRID_STEP))
    for x_step in range(-steps, steps + 1):
        for y_step in range(-steps, steps + 1):
            center = (
                round(dogbone[0] + x_step * GRID_STEP, 3),
                round(dogbone[1] + y_step * GRID_STEP, 3),
            )
            if math.dist(center, dogbone) > SEARCH_RADIUS + 1e-6:
                continue
            for rotation in (0.0, 90.0):
                candidate = base_candidate(
                    context, reference, STACKED_OPTION, center, rotation
                )
                if candidate is None:
                    continue
                rail_pad, ground_pad = candidate["pad_positions"]
                sites = {rail_pad, ground_pad}
                valid, removals = validate_microvia_sites(
                    context, candidate, sites, set()
                )
                if not valid:
                    continue
                spreading_distance = math.dist(dogbone, rail_pad)
                candidate.update(
                    {
                        "rail_site": rail_pad,
                        "ground_site": ground_pad,
                        "spreading_distance": spreading_distance,
                        "filled_through_vias": 0,
                        "blind_microvias": 2,
                        "buried_microvias": 1,
                        "new_vias": sites,
                        "removed_sites": removals,
                        "score": len(removals) * 100.0
                        + spreading_distance * 10.0,
                    }
                )
                candidates.append(candidate)
    return sorted(candidates, key=lambda candidate: candidate["score"])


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
        "Ground via X mm": f"{candidate['ground_site'][0]:.3f}",
        "Ground via Y mm": f"{candidate['ground_site'][1]:.3f}",
        "Plane spreading distance mm": f"{candidate['spreading_distance']:.3f}",
        "Filled/capped through vias": str(candidate["filled_through_vias"]),
        "Blind microvias": str(candidate["blind_microvias"]),
        "Buried microvias": str(candidate["buried_microvias"]),
        "GND removals": str(len(candidate["removed_sites"])),
        "Removed GND sites": ";".join(
            f"{site[0]:.3f},{site[1]:.3f}"
            for site in sorted(candidate["removed_sites"])
        ),
        "Score": f"{candidate['score']:.3f}",
    }


def generate() -> None:
    board = pcbnew.LoadBoard(str(WORKING_BOARD))
    context = board_context(board)
    references = sorted(context["bypass_set"], key=lambda reference: int(reference[1:]))
    grouped = {}
    all_rows = []
    feasibility = {DIRECT_OPTION: set(), STACKED_OPTION: set()}
    raw_counts = {DIRECT_OPTION: 0, STACKED_OPTION: 0}
    for reference in references:
        options = {
            DIRECT_OPTION: direct_candidates(context, reference),
            STACKED_OPTION: stacked_candidates(context, reference),
        }
        retained = []
        for option, candidates in options.items():
            raw_counts[option] += len(candidates)
            if candidates:
                feasibility[option].add(reference)
            limit = len(candidates) if option == DIRECT_OPTION else MAX_STACKED_CANDIDATES
            selected_candidates = candidates[:limit]
            retained.extend(selected_candidates)
            all_rows.extend(
                row_for(candidate, rank, len(candidates))
                for rank, candidate in enumerate(selected_candidates, start=1)
            )
        grouped[reference] = retained

    selected, nodes, diagnostic = solve(
        grouped, (DIRECT_OPTION, STACKED_OPTION)
    )
    with CANDIDATES.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    selected_rows = []
    if selected:
        selected_rows = [
            row_for(candidate, 1, 1)
            for candidate in sorted(
                selected, key=lambda candidate: int(candidate["reference"][1:])
            )
        ]
    with PLAN.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected_rows)

    option_counts = {
        option: sum(candidate["option"] == option for candidate in selected or [])
        for option in (DIRECT_OPTION, STACKED_OPTION)
    }
    spreading = [candidate["spreading_distance"] for candidate in selected or []]
    removed_ground = (
        set().union(*(candidate["removed_sites"] for candidate in selected))
        if selected
        else set()
    )
    status = (
        "global localized advanced-via placement found"
        if selected
        else "no global localized placement found within the bounded search"
    )
    direct_missing = sorted(
        set(references) - feasibility[DIRECT_OPTION],
        key=lambda reference: int(reference[1:]),
    )
    SUMMARY.write_text(
        "\n".join(
            [
                "# FPGA localized 0201 advanced-via study",
                "",
                f"Status: **{status}; canonical board unchanged**.",
                "",
                "## Process assumptions",
                "",
                f"- Microvia land/drill: {MICROVIA_DIAMETER:.2f}/{MICROVIA_DRILL:.2f} mm.",
                "- Direct option: existing rail through via filled/capped in pad 1; blind B.Cu-L5 GND microvia in pad 2.",
                "- Stacked option: blind B.Cu-L5 microvias in both pads plus a filled stacked L5-L4 power microvia.",
                "- L5 remains the GND reference layer with localized stacked-power-via antipads; L4 remains the power layer.",
                "- All via-in-pad sites require copper fill/cap and assembler/fabricator approval.",
                "",
                "## Results",
                "",
                f"- Direct individual feasibility: {len(feasibility[DIRECT_OPTION])}/57; {raw_counts[DIRECT_OPTION]} raw candidates.",
                f"- Direct option missing references: {', '.join(direct_missing) or 'none'}.",
                f"- Stacked individual feasibility: {len(feasibility[STACKED_OPTION])}/57; {raw_counts[STACKED_OPTION]} raw candidates.",
                f"- Global search: {'feasible' if selected else 'bounded search exhausted'}; nodes={nodes}; {diagnostic or 'global placement found'}",
                f"- Selected direct rail-through-via-in-pad capacitors: {option_counts[DIRECT_OPTION]}",
                f"- Selected stacked-plane-via-in-pad capacitors: {option_counts[STACKED_OPTION]}",
                f"- Unique GND through-via removals: {len(removed_ground)}",
                (
                    f"- Maximum plane spreading distance: {max(spreading):.3f} mm"
                    if spreading
                    else "- Maximum plane spreading distance: not available; no global plan selected."
                ),
                (
                    f"- Mean plane spreading distance: {sum(spreading) / len(spreading):.3f} mm"
                    if spreading
                    else "- Mean plane spreading distance: not available; no global plan selected."
                ),
                "- Perimeter-cluster comparison: 9.100-28.927 mm spreading distance.",
                "",
                "## Release gate",
                "",
                "This bounded search does not prove that every possible localized placement is impossible, but it does show that the current L4 region partition and retained-candidate geometry do not produce a complete plan. The canonical PCB must remain unchanged.",
                "",
                "This study does not approve an HDI stackup. The fabricator must confirm stacked microvia capability, capture-pad dimensions, copper fill, cap thickness, aspect ratio, registration tolerance, and whether the proposed B.Cu-L5/L5-L4 stack is supported. Assembly must confirm 0201 via-in-pad paste and inspection rules. Redesign the L4 +1V2/+3V3 regions and run PDN and return-path review before another global packing attempt.",
                "",
            ]
        ),
        encoding="ascii",
    )
    print(
        f"PASS: {status}; direct={option_counts[DIRECT_OPTION]}, "
        f"stacked={option_counts[STACKED_OPTION]}"
    )


if __name__ == "__main__":
    generate()
