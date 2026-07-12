#!/usr/bin/env python3
"""Generate a provisional +5V_PROTECTED trunk and regulator-feed trial."""

from __future__ import annotations

import csv
import heapq
import math
from pathlib import Path

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT
from generate_regulator_layout_trial import distance_to_segment


INPUT = ROOT / "routing" / "aruvix-ecp5-pd-pphv-plane-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-regulator-distribution-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "regulator-distribution-trial.csv"
REPORT = ROOT / "routing" / "regulator-distribution-trial.md"

NET_NAME = "+5V_PROTECTED"
LAYER = pcbnew.In3_Cu
GRID = 0.25
TRUNK_WIDTH = 2.50
BRANCH_WIDTH = 1.00
LOCAL_WIDTH = 0.80
PIN_NECK_WIDTH = 0.20
CLEARANCE = 0.20
VIA_DIAMETER = 0.80
VIA_DRILL = 0.40
HANDOFF_VIAS = (
    (118.4, 93.8),
    (119.2, 93.8),
    (118.4, 94.6),
    (119.2, 94.6),
    (118.4, 95.4),
    (119.2, 95.4),
)
TRUNK_ENTRY = (120.5, 94.6)
TRUNK_X = 191.0
TRUNK_Y = 90.0
BRANCH_BOUNDS = (175.0, 96.5, 191.0, 124.5)
DESTINATIONS = (
    ("3.3 V regulator", "C1", (176.8, 100.75)),
    ("1.2 V regulator", "C4", (176.8, 110.75)),
    ("2.5 V regulator", "C7", (176.8, 120.75)),
)


def via_position(via: pcbnew.PCB_VIA) -> tuple[float, float]:
    at = via.GetPosition()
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


def add_track(
    board: pcbnew.BOARD,
    start: tuple[float, float],
    end: tuple[float, float],
    width: float,
    name: str,
    layer: int = LAYER,
) -> pcbnew.PCB_TRACK:
    if math.dist(start, end) < 1e-6:
        raise ValueError(f"zero-length distribution track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(NET_NAME))
    track.SetLocked(True)
    set_uuid(track, f"regulator-distribution/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    points: list[tuple[float, float]],
    width: float,
    name: str,
    layer: int = LAYER,
) -> list[pcbnew.PCB_TRACK]:
    return [
        add_track(board, start, end, width, f"{name}/{index}", layer)
        for index, (start, end) in enumerate(zip(points, points[1:]))
        if math.dist(start, end) >= 1e-6
    ]


def add_via(
    board: pcbnew.BOARD,
    at: tuple[float, float],
    name: str,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet(NET_NAME))
    via.SetLocked(True)
    set_uuid(via, f"regulator-distribution/{name}")
    board.Add(via)
    return via


def snap(value: float) -> float:
    return round(round(value / GRID) * GRID, 3)


def snapped(at: tuple[float, float]) -> tuple[float, float]:
    return (snap(at[0]), snap(at[1]))


def obstacles(
    board: pcbnew.BOARD,
    width: float,
) -> list[tuple[tuple[float, float], float, str]]:
    result = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA) or item.GetNetname() == NET_NAME:
            continue
        at = via_position(item)
        if not (
            BRANCH_BOUNDS[0] - 2 <= at[0] <= BRANCH_BOUNDS[2] + 2
            and BRANCH_BOUNDS[1] - 2 <= at[1] <= BRANCH_BOUNDS[3] + 2
        ):
            continue
        result.append(
            (
                at,
                pcbnew.ToMM(item.GetWidth(LAYER)) / 2 + CLEARANCE + width / 2,
                item.GetNetname(),
            )
        )
    return result


def move_is_clear(
    start: tuple[float, float],
    end: tuple[float, float],
    blocked: list[tuple[tuple[float, float], float, str]],
) -> bool:
    return all(
        distance_to_segment(at, start, end) + 1e-6 >= required
        for at, required, _net in blocked
    )


def route_branch(
    start: tuple[float, float],
    end: tuple[float, float],
    blocked: list[tuple[tuple[float, float], float, str]],
) -> list[tuple[float, float]]:
    start = snapped(start)
    end = snapped(end)
    directions = (
        (-GRID, 0.0, 1.0),
        (GRID, 0.0, 1.0),
        (0.0, -GRID, 1.0),
        (0.0, GRID, 1.0),
        (-GRID, -GRID, math.sqrt(2)),
        (-GRID, GRID, math.sqrt(2)),
        (GRID, -GRID, math.sqrt(2)),
        (GRID, GRID, math.sqrt(2)),
    )

    def heuristic(node: tuple[float, float]) -> float:
        return math.dist(node, end) / GRID

    queue = [(heuristic(start), 0.0, start)]
    parents: dict[tuple[float, float], tuple[float, float] | None] = {start: None}
    costs = {start: 0.0}
    while queue:
        _score, cost, current = heapq.heappop(queue)
        if current == end:
            path = []
            node: tuple[float, float] | None = current
            while node is not None:
                path.append(node)
                node = parents[node]
            return simplify(list(reversed(path)))
        if cost > costs[current] + 1e-9:
            continue
        for dx, dy, move_cost in directions:
            neighbor = (round(current[0] + dx, 3), round(current[1] + dy, 3))
            if not (
                BRANCH_BOUNDS[0] <= neighbor[0] <= BRANCH_BOUNDS[2]
                and BRANCH_BOUNDS[1] <= neighbor[1] <= BRANCH_BOUNDS[3]
            ):
                continue
            if not move_is_clear(current, neighbor, blocked):
                continue
            new_cost = cost + move_cost
            if new_cost + 1e-9 >= costs.get(neighbor, math.inf):
                continue
            costs[neighbor] = new_cost
            parents[neighbor] = current
            heapq.heappush(queue, (new_cost + heuristic(neighbor), new_cost, neighbor))
    raise ValueError(f"no +5V_PROTECTED branch route from {start} to {end}")


def simplify(path: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if len(path) <= 2:
        return path
    result = [path[0]]
    previous_direction = None
    for first, second in zip(path, path[1:]):
        direction = (
            round((second[0] - first[0]) / GRID),
            round((second[1] - first[1]) / GRID),
        )
        if previous_direction is not None and direction != previous_direction:
            result.append(first)
        previous_direction = direction
    result.append(path[-1])
    return result


def validate_copper(board: pcbnew.BOARD, generated_uuids: set[str]) -> None:
    new_items = [
        item
        for item in board.GetTracks()
        if item.m_Uuid.AsString() in generated_uuids
    ]
    new_tracks = [item for item in new_items if not isinstance(item, pcbnew.PCB_VIA)]
    new_vias = [item for item in new_items if isinstance(item, pcbnew.PCB_VIA)]
    if len(new_vias) != 9:
        raise ValueError(f"distribution trial has {len(new_vias)} vias, expected 9")
    if not new_tracks:
        raise ValueError("distribution trial contains no copper")

    clearance = pcbnew.FromMM(CLEARANCE)
    other_vias = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA)
        and item.m_Uuid.AsString() not in generated_uuids
        and item.GetNetname() != NET_NAME
    ]
    pads = [
        candidate
        for footprint in board.GetFootprints()
        for candidate in footprint.Pads()
        if candidate.GetNetCode() > 0
    ]
    for track in new_tracks:
        shape = track.GetEffectiveShape(track.GetLayer())
        for via in other_vias:
            if not via.IsOnLayer(track.GetLayer()):
                continue
            if shape.Collide(via.GetEffectiveShape(track.GetLayer()), clearance):
                raise ValueError(
                    f"+5V_PROTECTED track violates clearance to {via.GetNetname()} via"
                )
        for candidate in pads:
            if (
                candidate.GetNetname() == NET_NAME
                or not candidate.IsOnLayer(track.GetLayer())
            ):
                continue
            if shape.Collide(candidate.GetEffectiveShape(track.GetLayer()), clearance):
                raise ValueError(
                    "+5V_PROTECTED track violates clearance to "
                    f"{candidate.GetParentFootprint().GetReference()} pad "
                    f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                )
    for via in new_vias:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            shape = via.GetEffectiveShape(layer)
            for candidate in pads:
                if (
                    candidate.GetNetname() == NET_NAME
                    or not candidate.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(candidate.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        "+5V_PROTECTED via violates clearance to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )


def write_reports(
    rows: list[dict[str, str]],
    unconnected_before: int,
    unconnected_after: int,
    connected_refs: set[str],
) -> None:
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    branch_lengths = [
        float(row["Length mm"])
        for row in rows
        if row["Section"].startswith("Branch")
    ]
    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 regulator distribution trial",
                "",
                "Status: generated corridor and connectivity trial; not fabrication approved.",
                "",
                f"- L4 trunk width: {TRUNK_WIDTH:.2f} mm",
                f"- L4 branch width: {BRANCH_WIDTH:.2f} mm",
                f"- Local F.Cu feed width: {LOCAL_WIDTH:.2f} mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- Reused parallel U9 PPHV handoff vias: 6",
                "- Parallel vias per regulator transition: 3",
                f"- Longest regulator branch: {max(branch_lengths):.3f} mm",
                f"- Unfilled-zone ratsnest: {unconnected_before} -> {unconnected_after}",
                f"- Ratsnest edges closed: {unconnected_before - unconnected_after}",
                "- End-to-end references: U9, C140, C141, C142, C1, C4, C7 PASS",
                f"- Total connected protected-output references: {len(connected_refs)}",
                "",
                "The trial reuses the filled local PPHV plane and its six U9",
                "handoff vias,",
                "runs around the top and right perimeter, and feeds C1/C4/C7 through",
                "obstacle-routed branches with three vias at each destination. Both",
                "solid ground planes remain untouched.",
                "The handoff count follows TI's May-2026 TPS25751A requirement for",
                "at least six PPHV vias per layer change. The three-via regulator",
                "arrays follow the general approximately-1 A-per-via guidance, subject",
                "to confirmation with the PCB fabricator.",
                "",
                "## Blocking review",
                "",
                "- The local PPHV and thermal geometry remains trial-only and unpromoted.",
                "- The 2.50/1.00 mm geometry is an assumption, not a 3 A current-density proof.",
                "- Output-rail plane necks and PG/SEQ_EN routing remain open.",
                "- KiCad DRC, filled-zone review, and human power-layout review remain required.",
                "",
                "Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> tuple[int, int]:
    board = pcbnew.LoadBoard(str(INPUT))
    board.BuildConnectivity()
    unconnected_before = board.GetConnectivity().GetUnconnectedCount(False)
    original_uuids = {item.m_Uuid.AsString() for item in board.GetTracks()}
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}

    if pad(footprints["U9"], "20").GetNetname() != NET_NAME:
        raise ValueError("U9 pad 20 is not the protected 5 V output")
    existing_handoff_sites = {
        (
            round(pcbnew.ToMM(item.GetPosition().x), 3),
            round(pcbnew.ToMM(item.GetPosition().y), 3),
        )
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetname() == NET_NAME
    }
    if not set(HANDOFF_VIAS) <= existing_handoff_sites:
        raise ValueError("distribution input is missing the six PPHV handoff vias")
    for index, handoff in enumerate(HANDOFF_VIAS):
        add_path(
            board,
            [handoff, TRUNK_ENTRY],
            BRANCH_WIDTH,
            f"u9-l4-entry-{index}",
        )

    rows = []
    trunk_points = [
        TRUNK_ENTRY,
        (TRUNK_ENTRY[0], TRUNK_Y),
        (TRUNK_X, TRUNK_Y),
        (TRUNK_X, 120.75),
    ]
    add_path(board, trunk_points, TRUNK_WIDTH, "main-trunk")
    rows.append(
        {
            "Section": "Main trunk",
            "Layer": "In3.Cu",
            "Width mm": f"{TRUNK_WIDTH:.2f}",
            "Length mm": f"{sum(math.dist(a, b) for a, b in zip(trunk_points, trunk_points[1:])):.3f}",
            "Points mm": " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in trunk_points),
        }
    )

    blocked = obstacles(board, BRANCH_WIDTH)
    for label, reference, destination in DESTINATIONS:
        source = (TRUNK_X, destination[1])
        path = route_branch(source, destination, blocked)
        add_path(board, path, BRANCH_WIDTH, f"branch-{reference}")
        destination_vias = (
            (destination[0], destination[1] - 0.8),
            destination,
            (destination[0], destination[1] + 0.8),
        )
        add_path(
            board,
            list(destination_vias),
            BRANCH_WIDTH,
            f"{reference}-via-array-l4",
        )
        for index, via_at in enumerate(destination_vias):
            add_via(board, via_at, f"{reference}-input-{index}")
        cap_pad = pad_position(footprints[reference], "1")
        local_length = 0.0
        local_points = []
        for index, via_at in enumerate(destination_vias):
            local_path = [cap_pad, via_at]
            add_path(
                board,
                local_path,
                LOCAL_WIDTH,
                f"local-{reference}-{index}",
                pcbnew.F_Cu,
            )
            local_length += math.dist(*local_path)
            local_points.append(
                " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in local_path)
            )
        rows.append(
            {
                "Section": f"Branch {label}",
                "Layer": "In3.Cu",
                "Width mm": f"{BRANCH_WIDTH:.2f}",
                "Length mm": f"{sum(math.dist(a, b) for a, b in zip(path, path[1:])):.3f}",
                "Points mm": " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in path),
            }
        )
        rows.append(
            {
                "Section": f"Local {reference}",
                "Layer": "F.Cu",
                "Width mm": f"{LOCAL_WIDTH:.2f}",
                "Length mm": f"{local_length:.3f}",
                "Points mm": " | ".join(local_points),
            }
        )

    board.GetTitleBlock().SetRevision("1.8-regulator-distribution-trial")
    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    if not generated_uuids:
        raise ValueError("distribution trial did not create generated copper")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_copper(saved, generated_uuids)
    saved.BuildConnectivity()
    unconnected_after = saved.GetConnectivity().GetUnconnectedCount(False)
    if unconnected_after >= unconnected_before:
        raise ValueError("distribution trial did not reduce the canonical ratsnest")
    saved_footprints = {
        footprint.GetReference(): footprint for footprint in saved.GetFootprints()
    }
    u9_pad = pad(saved_footprints["U9"], "20")
    connected_refs = {
        item.GetParentFootprint().GetReference()
        for item in saved.GetConnectivity().GetConnectedItems(u9_pad)
        if isinstance(item, pcbnew.PAD) and item.GetNetname() == NET_NAME
    }
    connected_refs.add("U9")
    required_refs = {"U9", "C140", "C141", "C142", "C1", "C4", "C7"}
    if not required_refs <= connected_refs:
        raise ValueError(
            "distribution trial lacks end-to-end protected-output connectivity: "
            + ", ".join(sorted(required_refs - connected_refs))
        )
    write_reports(rows, unconnected_before, unconnected_after, connected_refs)
    return len(rows), unconnected_before - unconnected_after


def main() -> None:
    sections, closed = generate()
    print(
        f"PASS: generated {sections} distribution sections; "
        f"closed {closed} ratsnest edges"
    )


if __name__ == "__main__":
    main()
