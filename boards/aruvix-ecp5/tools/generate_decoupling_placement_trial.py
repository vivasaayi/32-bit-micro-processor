#!/usr/bin/env python3
"""Generate candidate evidence for rail-aware FPGA bypass placement."""

from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path

import pcbnew

from generate_placement_board import point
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


REPORT = ROOT / "placement" / "fpga-decoupling-placement-candidates.csv"
GLOBAL_PLAN = ROOT / "placement" / "fpga-decoupling-placement-plan.csv"
SUMMARY = ROOT / "placement" / "fpga-decoupling-placement-trial.md"
TRACK_WIDTH = 0.20
CLEARANCE = 0.10
BODY_CLEARANCE = 0.05
MAX_CONNECTION = 2.5
MAX_GND_REMOVALS = 3
GRID_STEP = 0.20
SEARCH_RADIUS = 3.0
MAX_RETAINED_CANDIDATES = 60


def pad_box(pad: pcbnew.PAD) -> tuple[float, float, float, float]:
    box = pad.GetBoundingBox()
    return tuple(
        pcbnew.ToMM(value)
        for value in (box.GetX(), box.GetY(), box.GetRight(), box.GetBottom())
    )


def pad_position(pad: pcbnew.PAD) -> tuple[float, float]:
    position = pad.GetPosition()
    return pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)


def candidate_rows(board: pcbnew.BOARD) -> list[dict[str, str]]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    associations = decoupling_associations()
    assigned_sites = power_dogbone_sites(footprints)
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
                "item": item,
                "net": item.GetNetname(),
                "position": (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)),
                "radius": pcbnew.ToMM(item.GetWidth(pcbnew.B_Cu)) / 2,
            }
        )

    rows = []
    for reference in bypass_references:
        footprint = footprints[reference]
        association = associations[reference]
        rail_site = assigned_sites[association["U1 ball"]]
        original_position = footprint.GetPosition()
        original_orientation = footprint.GetOrientationDegrees()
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
                    footprint.SetPosition(point(*center))
                    footprint.SetOrientationDegrees(rotation)
                    candidate_box = inflate_box(body_box(footprint), BODY_CLEARANCE)
                    if any(boxes_intersect(candidate_box, fixed_box) for fixed_box in fixed_boxes):
                        continue
                    pads = list(footprint.Pads())
                    rail_pad = next(pad for pad in pads if pad.GetNetname() != "GND")
                    ground_pad = next(pad for pad in pads if pad.GetNetname() == "GND")
                    rail_pad_position = pad_position(rail_pad)
                    ground_pad_position = pad_position(ground_pad)
                    rail_distance = math.dist(rail_pad_position, rail_site)
                    if rail_distance > MAX_CONNECTION:
                        continue

                    removals: set[tuple[float, float]] = set()
                    rejected = False
                    for via in vias:
                        via_margin = via["radius"] + CLEARANCE
                        conflicts_body = (
                            candidate_box[0] - via["radius"]
                            <= via["position"][0]
                            <= candidate_box[2] + via["radius"]
                            and candidate_box[1] - via["radius"]
                            <= via["position"][1]
                            <= candidate_box[3] + via["radius"]
                        )
                        conflicts_pad = any(
                            pad_box_ [0] - via_margin
                            <= via["position"][0]
                            <= pad_box_[2] + via_margin
                            and pad_box_[1] - via_margin
                            <= via["position"][1]
                            <= pad_box_[3] + via_margin
                            for pad_box_ in (pad_box(rail_pad), pad_box(ground_pad))
                        )
                        if not conflicts_body and not conflicts_pad:
                            continue
                        if via["net"] != "GND":
                            rejected = True
                            break
                        removals.add(via["position"])
                    if rejected or len(removals) > MAX_GND_REMOVALS:
                        continue

                    ground_candidates = sorted(
                        [
                            (
                                math.dist(ground_pad_position, via["position"]),
                                via,
                            )
                            for via in vias
                            if via["net"] == "GND"
                            and via["position"] not in removals
                        ],
                        key=lambda candidate: candidate[0],
                    )
                    if not ground_candidates or ground_candidates[0][0] > MAX_CONNECTION:
                        continue
                    ground_distance, ground_via = ground_candidates[0]

                    connections = (
                        (rail_pad_position, rail_site, rail_pad.GetNetname()),
                        (ground_pad_position, ground_via["position"], "GND"),
                    )
                    for start, end, net_name in connections:
                        for via in vias:
                            if via["position"] in removals or via["position"] in {rail_site, ground_via["position"]}:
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
                        for fixed_reference, fixed_pad in fixed_pads:
                            if fixed_pad.GetNetname() == net_name:
                                continue
                            margin = TRACK_WIDTH / 2 + CLEARANCE
                            expanded = inflate_box(pad_box(fixed_pad), margin)
                            if segment_intersects_box(start, end, expanded):
                                rejected = True
                                break
                        if rejected:
                            break
                    if rejected or len(removals) > MAX_GND_REMOVALS:
                        continue

                    candidates.append(
                        {
                            "Reference": reference,
                            "Rail": association["Rail"],
                            "U1 ball": association["U1 ball"],
                            "X mm": f"{center[0]:.3f}",
                            "Y mm": f"{center[1]:.3f}",
                            "Rotation deg": f"{rotation:.0f}",
                            "Rail via X mm": f"{rail_site[0]:.3f}",
                            "Rail via Y mm": f"{rail_site[1]:.3f}",
                            "Rail distance mm": f"{rail_distance:.3f}",
                            "Ground via X mm": f"{ground_via['position'][0]:.3f}",
                            "Ground via Y mm": f"{ground_via['position'][1]:.3f}",
                            "Ground distance mm": f"{ground_distance:.3f}",
                            "GND removals": str(len(removals)),
                            "Removed GND sites": ";".join(
                                f"{position[0]:.3f},{position[1]:.3f}"
                                for position in sorted(removals)
                            ),
                            "Score": f"{len(removals) * 100 + max(rail_distance, ground_distance) * 10 + rail_distance + ground_distance:.3f}",
                        }
                    )
        footprint.SetPosition(original_position)
        footprint.SetOrientationDegrees(original_orientation)
        candidates.sort(key=lambda row: float(row["Score"]))
        for rank, candidate in enumerate(
            candidates[:MAX_RETAINED_CANDIDATES], start=1
        ):
            candidate["Rank"] = str(rank)
            candidate["Candidate count"] = str(len(candidates))
            rows.append(candidate)
        if not candidates:
            rows.append(
                {
                    "Reference": reference,
                    "Rail": association["Rail"],
                    "U1 ball": association["U1 ball"],
                    "Rank": "",
                    "Candidate count": "0",
                }
            )
    return rows


def materialize_candidate(
    footprint: pcbnew.FOOTPRINT, row: dict[str, str]
) -> dict:
    original_position = footprint.GetPosition()
    original_orientation = footprint.GetOrientationDegrees()
    footprint.SetPosition(point(float(row["X mm"]), float(row["Y mm"])))
    footprint.SetOrientationDegrees(float(row["Rotation deg"]))
    pads = list(footprint.Pads())
    rail_pad = next(pad for pad in pads if pad.GetNetname() != "GND")
    ground_pad = next(pad for pad in pads if pad.GetNetname() == "GND")
    rail_site = (float(row["Rail via X mm"]), float(row["Rail via Y mm"]))
    ground_site = (float(row["Ground via X mm"]), float(row["Ground via Y mm"]))
    removed_sites = {
        tuple(float(value) for value in entry.split(","))
        for entry in row["Removed GND sites"].split(";")
        if entry
    }
    candidate = {
        "row": row,
        "box": inflate_box(body_box(footprint), BODY_CLEARANCE),
        "pads": [
            (pad.GetNetname(), inflate_box(pad_box(pad), CLEARANCE))
            for pad in pads
        ],
        "connections": [
            (pad_position(rail_pad), rail_site, rail_pad.GetNetname()),
            (pad_position(ground_pad), ground_site, "GND"),
        ],
        "used_vias": {rail_site, ground_site},
        "removed_sites": removed_sites,
    }
    footprint.SetPosition(original_position)
    footprint.SetOrientationDegrees(original_orientation)
    return candidate


def candidates_compatible(first: dict, second: dict) -> bool:
    if boxes_intersect(first["box"], second["box"]):
        return False
    if first["removed_sites"].intersection(second["used_vias"]):
        return False
    if second["removed_sites"].intersection(first["used_vias"]):
        return False
    for start, end, net_name in first["connections"]:
        for pad_net, box in second["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
    for start, end, net_name in second["connections"]:
        for pad_net, box in first["pads"]:
            if pad_net != net_name and segment_intersects_box(start, end, box):
                return False
    for first_start, first_end, first_net in first["connections"]:
        for second_start, second_end, second_net in second["connections"]:
            if first_net == second_net:
                continue
            required = TRACK_WIDTH + CLEARANCE
            if (
                segment_distance(
                    first_start, first_end, second_start, second_end
                )
                + 1e-6
                < required
            ):
                return False
    return True


def select_global_candidates(
    board: pcbnew.BOARD, rows: list[dict[str, str]]
) -> tuple[list[dict] | None, int, str]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    grouped: dict[str, list[dict]] = {}
    candidate_counts = {}
    for row in rows:
        if not row.get("Rank"):
            continue
        reference = row["Reference"]
        candidate_counts[reference] = int(row["Candidate count"])
        grouped.setdefault(reference, []).append(
            materialize_candidate(footprints[reference], row)
        )
    candidates_by_id = {}
    candidate_id = 0
    for reference in sorted(grouped):
        for candidate in grouped[reference]:
            candidate["id"] = candidate_id
            candidates_by_id[candidate_id] = candidate
            candidate_id += 1

    @lru_cache(maxsize=None)
    def compatible(first_id: int, second_id: int) -> bool:
        if first_id > second_id:
            first_id, second_id = second_id, first_id
        return candidates_compatible(
            candidates_by_id[first_id], candidates_by_id[second_id]
        )

    selected: list[dict] = []
    nodes = 0
    node_limit = 500_000
    maximum_depth = 0
    blocked_reference = "unknown"

    def solve(
        domains: dict[str, tuple[dict, ...]],
        removed_sites: set[tuple[float, float]],
    ) -> bool:
        nonlocal blocked_reference, maximum_depth, nodes
        depth = len(grouped) - len(domains)
        maximum_depth = max(maximum_depth, depth)
        if not domains:
            return True
        reference = min(
            domains,
            key=lambda item: (
                len(domains[item]),
                candidate_counts[item],
                item,
            ),
        )
        candidates = sorted(
            domains[reference],
            key=lambda candidate: (
                len(candidate["removed_sites"] - removed_sites),
                float(candidate["row"]["Score"]),
            ),
        )
        for candidate in candidates:
            nodes += 1
            if nodes > node_limit:
                return False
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
            if solve(next_domains, removed_sites | candidate["removed_sites"]):
                return True
            selected.pop()
        return False

    initial_domains = {
        reference: tuple(candidates)
        for reference, candidates in grouped.items()
    }
    if not solve(initial_domains, set()):
        diagnostic = (
            f"no global bypass placement found within {nodes} candidate nodes; "
            f"maximum depth {maximum_depth}/{len(grouped)}; "
            f"blocked reference {blocked_reference}"
        )
        return None, nodes, diagnostic
    return selected, nodes, ""


def generate() -> None:
    board = pcbnew.LoadBoard(str(WORKING_BOARD))
    rows = candidate_rows(board)
    fieldnames = [
        "Reference",
        "Rail",
        "U1 ball",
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
        "GND removals",
        "Removed GND sites",
        "Score",
    ]
    with REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    selected, search_nodes, blocked_diagnostic = select_global_candidates(board, rows)
    selected_rows = (
        sorted(
            (candidate["row"] for candidate in selected),
            key=lambda row: int(row["Reference"][1:]),
        )
        if selected is not None
        else []
    )
    with GLOBAL_PLAN.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected_rows)
    removed_sites = (
        set().union(*(candidate["removed_sites"] for candidate in selected))
        if selected
        else set()
    )
    original_ground_vias = sum(
        isinstance(item, pcbnew.PCB_VIA) and item.GetNetname() == "GND"
        for item in board.GetTracks()
    )
    references = {row["Reference"] for row in rows}
    feasible = {
        row["Reference"]
        for row in rows
        if int(row.get("Candidate count") or 0) > 0
    }
    SUMMARY.write_text(
        "\n".join(
            [
                "# FPGA decoupling placement candidate trial",
                "",
                (
                    "Status: **global 0402/no-via-in-pad placement found; canonical "
                    "placement unchanged**."
                    if selected is not None
                    else "Status: **blocked: no global 0402/no-via-in-pad placement "
                    "found; canonical placement unchanged**."
                ),
                "",
                f"- Associated 100 nF bypass capacitors: {len(references)}",
                f"- References with at least one candidate: {len(feasible)}",
                f"- References with no candidate: {len(references - feasible)}",
                f"- Globally compatible selected placements: {len(selected_rows)}",
                f"- Global search nodes: {search_nodes}",
                f"- Blocked diagnostic: {blocked_diagnostic or 'none'}",
                f"- Unique GND dogbones proposed for consolidation: {len(removed_sites)}",
                f"- GND vias retained after proposed consolidation: {original_ground_vias - len(removed_sites)}/{original_ground_vias}",
                f"- Search radius: {SEARCH_RADIUS:.1f} mm around the assigned rail via",
                f"- Maximum direct connection: {MAX_CONNECTION:.1f} mm per pad",
                f"- Maximum removable GND dogbones per candidate: {MAX_GND_REMOVALS}",
                "- Via-in-pad and component-over-via placements: rejected",
                "",
                "This file does not approve removal of any GND dogbone. It only proves",
                "whether a globally compatible bypass placement exists before bulk",
                "capacitor placement, actual copper generation, and quadrant-level",
                "retained-ground-coverage review.",
                "",
            ]
        ),
        encoding="ascii",
    )
    if selected is None:
        print(
            f"PASS: enumerated {len(feasible)}/{len(references)} individual candidates; "
            "global 0402/no-via-in-pad placement is blocked"
        )
    else:
        print(
            f"PASS: selected rail-aware candidates for "
            f"{len(selected_rows)}/{len(references)} bypass capacitors"
        )


if __name__ == "__main__":
    generate()
