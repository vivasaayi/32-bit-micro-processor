#!/usr/bin/env python3
"""Generate and validate a provisional regulator PG/SEQ_EN routing trial."""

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


INPUT = ROOT / "routing" / "aruvix-ecp5-regulator-distribution-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-regulator-sequencing-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "regulator-sequencing-trial.csv"
REPORT = ROOT / "routing" / "regulator-sequencing-trial.md"

NET_NAME = "/POWER + U1 POWER BALLS/SEQ_EN"
INNER_LAYER = pcbnew.B_Cu
GRID = 0.25
TRACE_WIDTH = 0.20
CLEARANCE = 0.15
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
ROUTE_BOUNDS = (174.0, 101.5, 178.0, 136.0)
ENDPOINTS = (
    ("U2 PG", "U2", "6", (176.90, 103.60)),
    ("U3 EN", "U3", "4", (176.90, 112.40)),
    ("U4 EN", "U4", "4", (176.90, 122.40)),
)
TEST_VIA = (177.50, 135.50)
PULLUP_FEED_VIA = (171.675, 135.50)
PULLUP_TARGET_VIA = (177.20, 121.55)
PULLUP_FEED_PATH = (
    PULLUP_FEED_VIA,
    (170.50, 134.00),
    (189.00, 134.00),
    (189.00, 118.00),
    (179.50, 118.00),
    PULLUP_TARGET_VIA,
)


def pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if len(matches) != 1:
        raise ValueError(
            f"{footprint.GetReference()} pad {number} count is {len(matches)}, expected 1"
        )
    return matches[0]


def item_position(item: pcbnew.BOARD_ITEM) -> tuple[float, float]:
    at = item.GetPosition()
    return (pcbnew.ToMM(at.x), pcbnew.ToMM(at.y))


def add_track(
    board: pcbnew.BOARD,
    start: tuple[float, float],
    end: tuple[float, float],
    name: str,
    layer: int,
    net_name: str = NET_NAME,
) -> pcbnew.PCB_TRACK:
    if math.dist(start, end) < 1e-6:
        raise ValueError(f"zero-length sequencing track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(TRACE_WIDTH))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(net_name))
    track.SetLocked(True)
    set_uuid(track, f"regulator-sequencing/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    points: list[tuple[float, float]],
    name: str,
    layer: int,
    net_name: str = NET_NAME,
) -> list[pcbnew.PCB_TRACK]:
    return [
        add_track(board, start, end, f"{name}/{index}", layer, net_name)
        for index, (start, end) in enumerate(zip(points, points[1:]))
        if math.dist(start, end) >= 1e-6
    ]


def add_via(
    board: pcbnew.BOARD,
    at: tuple[float, float],
    name: str,
    net_name: str = NET_NAME,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet(net_name))
    via.SetLocked(True)
    set_uuid(via, f"regulator-sequencing/{name}")
    board.Add(via)
    return via


def snapped(at: tuple[float, float]) -> tuple[float, float]:
    return tuple(round(round(value / GRID) * GRID, 3) for value in at)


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


def inner_obstacles(board: pcbnew.BOARD) -> list[tuple[str, tuple, float, str]]:
    obstacles = []
    for item in board.GetTracks():
        if item.GetNetname() == NET_NAME or not item.IsOnLayer(INNER_LAYER):
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            at = item_position(item)
            radius = pcbnew.ToMM(item.GetWidth(INNER_LAYER)) / 2
            obstacles.append(("point", at, radius, item.GetNetname()))
        else:
            start = item.GetStart()
            end = item.GetEnd()
            obstacles.append(
                (
                    "segment",
                    (
                        (pcbnew.ToMM(start.x), pcbnew.ToMM(start.y)),
                        (pcbnew.ToMM(end.x), pcbnew.ToMM(end.y)),
                    ),
                    pcbnew.ToMM(item.GetWidth()) / 2,
                    item.GetNetname(),
                )
            )
    for footprint in board.GetFootprints():
        for candidate in footprint.Pads():
            if (
                candidate.GetNetCode() <= 0
                or candidate.GetNetname() == NET_NAME
                or not candidate.IsOnLayer(INNER_LAYER)
            ):
                continue
            size = candidate.GetSize()
            radius = max(pcbnew.ToMM(size.x), pcbnew.ToMM(size.y)) / 2
            obstacles.append(
                (
                    "point",
                    item_position(candidate),
                    radius,
                    f"{footprint.GetReference()} pad {candidate.GetNumber()}",
                )
            )
    return obstacles


def move_is_clear(
    start: tuple[float, float],
    end: tuple[float, float],
    obstacles: list[tuple[str, tuple, float, str]],
) -> bool:
    required_extra = TRACE_WIDTH / 2 + CLEARANCE
    for kind, geometry, radius, _name in obstacles:
        if kind == "point":
            separation = distance_to_segment(geometry, start, end)
        else:
            first, second = geometry
            separation = min(
                distance_to_segment(first, start, end),
                distance_to_segment(second, start, end),
                distance_to_segment(start, first, second),
                distance_to_segment(end, first, second),
            )
        if separation + 1e-6 < radius + required_extra:
            return False
    return True


def route(
    start: tuple[float, float],
    end: tuple[float, float],
    obstacles: list[tuple[str, tuple, float, str]],
) -> list[tuple[float, float]]:
    actual_start = start
    actual_end = end
    start = snapped(start)
    end = snapped(end)
    if not move_is_clear(actual_start, start, obstacles):
        raise ValueError(f"SEQ_EN start transition is blocked at {actual_start}")
    if not move_is_clear(end, actual_end, obstacles):
        raise ValueError(f"SEQ_EN end transition is blocked at {actual_end}")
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
    parents = {start: None}
    costs = {start: 0.0}
    while queue:
        _score, cost, current = heapq.heappop(queue)
        if current == end:
            path = []
            node = current
            while node is not None:
                path.append(node)
                node = parents[node]
            result = list(reversed(path))
            if math.dist(actual_start, result[0]) >= 1e-6:
                result.insert(0, actual_start)
            if math.dist(result[-1], actual_end) >= 1e-6:
                result.append(actual_end)
            return simplify(result)
        if cost > costs[current] + 1e-9:
            continue
        for dx, dy, move_cost in directions:
            neighbor = (round(current[0] + dx, 3), round(current[1] + dy, 3))
            if not (
                ROUTE_BOUNDS[0] <= neighbor[0] <= ROUTE_BOUNDS[2]
                and ROUTE_BOUNDS[1] <= neighbor[1] <= ROUTE_BOUNDS[3]
            ):
                continue
            if not move_is_clear(current, neighbor, obstacles):
                continue
            new_cost = cost + move_cost
            if new_cost + 1e-9 >= costs.get(neighbor, math.inf):
                continue
            costs[neighbor] = new_cost
            parents[neighbor] = current
            heapq.heappush(queue, (new_cost + heuristic(neighbor), new_cost, neighbor))
    raise ValueError(f"no SEQ_EN route from {start} to {end}")


def validate_clearance(board: pcbnew.BOARD, generated_uuids: set[str]) -> None:
    generated = [
        item for item in board.GetTracks() if item.m_Uuid.AsString() in generated_uuids
    ]
    new_tracks = [item for item in generated if not isinstance(item, pcbnew.PCB_VIA)]
    new_vias = [item for item in generated if isinstance(item, pcbnew.PCB_VIA)]
    if len(new_vias) != 5:
        raise ValueError(f"sequencing trial has {len(new_vias)} vias, expected 5")
    if not new_tracks:
        raise ValueError("sequencing trial contains no copper")
    clearance = pcbnew.FromMM(CLEARANCE)
    pads = [candidate for footprint in board.GetFootprints() for candidate in footprint.Pads()]
    existing = [
        item
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in generated_uuids and item.GetNetCode() > 0
    ]
    for track in new_tracks:
        layer = track.GetLayer()
        shape = track.GetEffectiveShape(layer)
        for candidate in pads:
            if (
                candidate.GetNetCode() <= 0
                or candidate.GetNetname() == track.GetNetname()
                or not candidate.IsOnLayer(layer)
            ):
                continue
            if shape.Collide(candidate.GetEffectiveShape(layer), clearance):
                raise ValueError(
                    "SEQ_EN track violates clearance to "
                    f"{candidate.GetParentFootprint().GetReference()} pad "
                    f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                )
        for other in existing + generated:
            if (
                other.m_Uuid.AsString() == track.m_Uuid.AsString()
                or other.GetNetname() == track.GetNetname()
                or not other.IsOnLayer(layer)
            ):
                continue
            if shape.Collide(other.GetEffectiveShape(layer), clearance):
                track_start = track.GetStart()
                track_end = track.GetEnd()
                start = (pcbnew.ToMM(track_start.x), pcbnew.ToMM(track_start.y))
                end = (pcbnew.ToMM(track_end.x), pcbnew.ToMM(track_end.y))
                if isinstance(other, pcbnew.PCB_VIA):
                    other_geometry = f"via at {item_position(other)}"
                else:
                    other_geometry = (
                        f"track {pcbnew.ToMM(other.GetStart().x), pcbnew.ToMM(other.GetStart().y)} -> "
                        f"{pcbnew.ToMM(other.GetEnd().x), pcbnew.ToMM(other.GetEnd().y)}"
                    )
                raise ValueError(
                    f"SEQ_EN track {start} -> {end} violates clearance to "
                    f"{other.GetNetname()} {other_geometry}"
                )
    for via in new_vias:
        for layer in (pcbnew.F_Cu, INNER_LAYER, pcbnew.In3_Cu, pcbnew.B_Cu):
            shape = via.GetEffectiveShape(layer)
            for candidate in pads:
                if (
                    candidate.GetNetCode() <= 0
                    or candidate.GetNetname() == via.GetNetname()
                    or not candidate.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(candidate.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        "SEQ_EN via violates clearance to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )
            for other in existing + generated:
                if (
                    other.m_Uuid.AsString() == via.m_Uuid.AsString()
                    or other.GetNetname() == via.GetNetname()
                    or not other.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(other.GetEffectiveShape(layer), clearance):
                    if isinstance(other, pcbnew.PCB_VIA):
                        other_geometry = f"via at {item_position(other)}"
                    else:
                        other_geometry = (
                            f"track {pcbnew.ToMM(other.GetStart().x), pcbnew.ToMM(other.GetStart().y)} -> "
                            f"{pcbnew.ToMM(other.GetEnd().x), pcbnew.ToMM(other.GetEnd().y)}"
                        )
                    raise ValueError(
                        f"{via.GetNetname()} via at {item_position(via)} violates "
                        f"clearance on {pcbnew.LayerName(layer)} to "
                        f"{other.GetNetname()} {other_geometry}"
                    )


def write_reports(
    rows: list[dict[str, str]],
    unconnected_before: int,
    unconnected_after: int,
) -> None:
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 regulator sequencing trial",
                "",
                "Status: generated routing and connectivity trial; not fabrication approved.",
                "",
                f"- Net: `{NET_NAME}`",
                f"- Trace geometry: {TRACE_WIDTH:.2f} mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- Signal layer: B.Cu with short F.Cu endpoint stubs",
                f"- Unfilled-zone ratsnest: {unconnected_before} -> {unconnected_after}",
                f"- Ratsnest edges closed: {unconnected_before - unconnected_after}",
                "- End-to-end references: U2, U3, U4, R7, TP5 PASS",
                "",
                "U2 power-good now reaches both downstream regulator enable pins,",
                "the 100 kOhm pull-up node, and TP5 without crossing the regulator",
                "feedback geometry or using the protected-power distribution layer.",
                "",
                "## Blocking review",
                "",
                "- R7 pad 1 reaches the existing +5V_PROTECTED input-via array on In3.Cu.",
                "- Startup timing and PG threshold behavior require simulation and bench testing.",
                "- The route remains trial-only until visual review and canonical promotion.",
                "- KiCad DRC and independent power-layout review remain release gates.",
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
    if board.FindNet(NET_NAME) is None:
        raise ValueError(f"missing sequencing net: {NET_NAME}")

    rows = []
    for label, reference, number, via_at in ENDPOINTS:
        endpoint = pad(footprints[reference], number)
        if endpoint.GetNetname() != NET_NAME:
            raise ValueError(f"{reference} pad {number} is not on SEQ_EN")
        start = item_position(endpoint)
        add_path(board, [start, via_at], f"stub-{reference}", pcbnew.F_Cu)
        add_via(board, via_at, f"via-{reference}")
        rows.append(
            {
                "Section": label,
                "Layer": "F.Cu",
                "Length mm": f"{math.dist(start, via_at):.3f}",
                "Points mm": f"{start[0]:.3f}/{start[1]:.3f} -> {via_at[0]:.3f}/{via_at[1]:.3f}",
            }
        )

    r7 = item_position(pad(footprints["R7"], "2"))
    tp5 = item_position(pad(footprints["TP5"], "1"))
    add_path(board, [r7, tp5], "stub-pullup", pcbnew.B_Cu)
    add_path(board, [tp5, TEST_VIA], "stub-test-via", pcbnew.F_Cu)
    add_via(board, TEST_VIA, "via-test")
    rows.append(
        {
            "Section": "Pull-up and test point",
            "Layer": "B.Cu / F.Cu",
            "Length mm": f"{math.dist(r7, tp5) + math.dist(tp5, TEST_VIA):.3f}",
            "Points mm": " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in (r7, tp5, TEST_VIA)),
        }
    )

    pullup = pad(footprints["R7"], "1")
    if pullup.GetNetname() != "+5V_PROTECTED":
        raise ValueError("R7 pad 1 is not on +5V_PROTECTED")
    if item_position(pullup) != (171.675, 134.50):
        raise ValueError("R7 pull-up feed start no longer matches pad 1")
    protected_sites = {
        (round(item_position(item)[0], 3), round(item_position(item)[1], 3))
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetname() == "+5V_PROTECTED"
    }
    if PULLUP_TARGET_VIA not in protected_sites:
        raise ValueError("regulator distribution is missing the R7 pull-up target via")
    add_path(
        board,
        [item_position(pullup), PULLUP_FEED_VIA],
        "pullup-feed-bottom",
        pcbnew.B_Cu,
        "+5V_PROTECTED",
    )
    add_via(board, PULLUP_FEED_VIA, "pullup-feed-via", "+5V_PROTECTED")
    add_path(
        board,
        list(PULLUP_FEED_PATH),
        "pullup-feed-inner",
        pcbnew.In3_Cu,
        "+5V_PROTECTED",
    )
    rows.append(
        {
            "Section": "R7 pull-up feed",
            "Layer": "B.Cu / In3.Cu",
            "Length mm": f"{math.dist(item_position(pullup), PULLUP_FEED_VIA) + sum(math.dist(a, b) for a, b in zip(PULLUP_FEED_PATH, PULLUP_FEED_PATH[1:])):.3f}",
            "Points mm": " -> ".join(
                f"{x:.3f}/{y:.3f}"
                for x, y in (item_position(pullup),) + PULLUP_FEED_PATH
            ),
        }
    )

    obstacles = inner_obstacles(board)
    route_points = [TEST_VIA, ENDPOINTS[2][3], ENDPOINTS[1][3], ENDPOINTS[0][3]]
    for index, (start, end) in enumerate(zip(route_points, route_points[1:])):
        path = route(start, end, obstacles)
        add_path(board, path, f"inner-spine-{index}", INNER_LAYER)
        rows.append(
            {
                "Section": f"In2 spine {index + 1}",
                "Layer": "B.Cu",
                "Length mm": f"{sum(math.dist(a, b) for a, b in zip(path, path[1:])):.3f}",
                "Points mm": " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in path),
            }
        )

    board.GetTitleBlock().SetRevision("1.9-regulator-sequencing-trial")
    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)

    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_clearance(saved, generated_uuids)
    saved.BuildConnectivity()
    unconnected_after = saved.GetConnectivity().GetUnconnectedCount(False)
    if unconnected_after >= unconnected_before:
        raise ValueError("sequencing trial did not reduce the ratsnest")
    saved_footprints = {footprint.GetReference(): footprint for footprint in saved.GetFootprints()}
    source = pad(saved_footprints["U2"], "6")
    connected_refs = {
        item.GetParentFootprint().GetReference()
        for item in saved.GetConnectivity().GetConnectedItems(source)
        if isinstance(item, pcbnew.PAD) and item.GetNetname() == NET_NAME
    }
    connected_refs.add("U2")
    required_refs = {"U2", "U3", "U4", "R7", "TP5"}
    if not required_refs <= connected_refs:
        raise ValueError(
            "sequencing trial lacks end-to-end connectivity: "
            + ", ".join(sorted(required_refs - connected_refs))
        )
    pullup_connected_refs = {
        item.GetParentFootprint().GetReference()
        for item in saved.GetConnectivity().GetConnectedItems(
            pad(saved_footprints["R7"], "1")
        )
        if isinstance(item, pcbnew.PAD) and item.GetNetname() == "+5V_PROTECTED"
    }
    if not {"R7", "C7"} <= (pullup_connected_refs | {"R7"}):
        raise ValueError("R7 pull-up is not connected to the protected regulator feed")
    write_reports(rows, unconnected_before, unconnected_after)
    return len(rows), unconnected_before - unconnected_after


def main() -> None:
    sections, closed = generate()
    print(f"PASS: generated {sections} sequencing sections; closed {closed} ratsnest edges")


if __name__ == "__main__":
    main()
