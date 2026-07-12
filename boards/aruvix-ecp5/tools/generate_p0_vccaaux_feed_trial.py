#!/usr/bin/env python3
"""Route a separate P0 +2V5/VCCAUX feed trial on L4."""

from __future__ import annotations

import csv
import heapq
import math
from pathlib import Path

import pcbnew

from generate_placement_manifest import ROOT
from generate_working_layout import distance_to_segment, point, set_uuid


INPUT = ROOT / "layout" / "aruvix-ecp5-reva-working.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-p0-vccaaux-feed-trial.kicad_pcb"
PROFILE = ROOT / "placement" / "fpga-decoupling-cluster-plan.csv"
POWER_ESCAPE = ROOT / "routing" / "power-escape-trial.csv"
CSV_REPORT = ROOT / "routing" / "p0-vccaaux-feed-trial.csv"
REPORT = ROOT / "routing" / "p0-vccaaux-feed-trial.md"

NET = "+2V5"
LAYER = pcbnew.In3_Cu
GRID = 0.10
TRACK_WIDTH = 0.10
CLEARANCE = 0.10
BOUNDS = (130.5, 103.0, 157.0, 126.5)


def snap(value: float) -> float:
    return round(round(value / GRID) * GRID, 3)


def snapped(position: tuple[float, float]) -> tuple[float, float]:
    return (snap(position[0]), snap(position[1]))


def grid_nodes_between(first: float, second: float) -> list[float]:
    low, high = sorted((snap(first), snap(second)))
    count = int(round((high - low) / GRID))
    return [round(low + index * GRID, 3) for index in range(count + 1)]


def via_position(via: pcbnew.PCB_VIA) -> tuple[float, float]:
    position = via.GetPosition()
    return (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y))


def obstacle_vias(board: pcbnew.BOARD) -> list[tuple[tuple[float, float], float, str]]:
    obstacles = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA) or item.GetNetname() == NET:
            continue
        position = via_position(item)
        if not (
            BOUNDS[0] - 1 <= position[0] <= BOUNDS[2] + 1
            and BOUNDS[1] - 1 <= position[1] <= BOUNDS[3] + 1
        ):
            continue
        obstacles.append(
            (
                position,
                pcbnew.ToMM(item.GetWidth(LAYER)) / 2 + CLEARANCE + TRACK_WIDTH / 2,
                item.GetNetname(),
            )
        )
    return obstacles


def move_is_clear(
    start: tuple[float, float],
    end: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], float, str]],
) -> bool:
    if math.dist(start, end) < 1e-9:
        return True
    return all(
        distance_to_segment(position, start, end) + 1e-6 >= required
        for position, required, _net in obstacles
    )


def route_to_tree(
    start: tuple[float, float],
    tree: set[tuple[float, float]],
    obstacles: list[tuple[tuple[float, float], float, str]],
) -> list[tuple[float, float]]:
    if start in tree:
        return [start]
    directions = (
        (-GRID, 0.0, 1.0), (GRID, 0.0, 1.0),
        (0.0, -GRID, 1.0), (0.0, GRID, 1.0),
        (-GRID, -GRID, math.sqrt(2)), (-GRID, GRID, math.sqrt(2)),
        (GRID, -GRID, math.sqrt(2)), (GRID, GRID, math.sqrt(2)),
    )
    targets = tuple(tree)

    def heuristic(node: tuple[float, float]) -> float:
        return min(
            abs(node[0] - target[0]) + abs(node[1] - target[1])
            for target in targets
        ) / GRID

    queue = [(heuristic(start), 0.0, start)]
    parents: dict[tuple[float, float], tuple[float, float] | None] = {start: None}
    costs = {start: 0.0}
    while queue:
        _score, cost, current = heapq.heappop(queue)
        if current in tree:
            path = []
            node: tuple[float, float] | None = current
            while node is not None:
                path.append(node)
                node = parents[node]
            return list(reversed(path))
        if cost > costs[current] + 1e-9:
            continue
        for delta_x, delta_y, move_cost in directions:
            neighbor = (
                round(current[0] + delta_x, 3),
                round(current[1] + delta_y, 3),
            )
            if not (
                BOUNDS[0] <= neighbor[0] <= BOUNDS[2]
                and BOUNDS[1] <= neighbor[1] <= BOUNDS[3]
            ):
                continue
            if not move_is_clear(current, neighbor, obstacles):
                continue
            new_cost = cost + move_cost
            if new_cost + 1e-9 >= costs.get(neighbor, math.inf):
                continue
            costs[neighbor] = new_cost
            parents[neighbor] = current
            heapq.heappush(
                queue,
                (new_cost + heuristic(neighbor), new_cost, neighbor),
            )
    raise ValueError(f"no L4 route from {start} to existing +2V5 tree")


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


def add_segment(
    board: pcbnew.BOARD,
    start: tuple[float, float],
    end: tuple[float, float],
    name: str,
) -> None:
    if math.dist(start, end) < 1e-6:
        return
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(TRACK_WIDTH))
    track.SetLayer(LAYER)
    track.SetNet(board.FindNet(NET))
    set_uuid(track, name)
    board.Add(track)


def read_endpoints() -> tuple[list[tuple[float, float]], list[tuple[str, tuple[float, float]]]]:
    with PROFILE.open(newline="", encoding="ascii") as source:
        cluster = [row for row in csv.DictReader(source) if row["Rail"] == NET]
    with POWER_ESCAPE.open(newline="", encoding="ascii") as source:
        bga = [row for row in csv.DictReader(source) if row["Net"] == NET]
    cluster_points = sorted(
        {
            (float(row["Rail via X mm"]), float(row["Rail via Y mm"]))
            for row in cluster
        }
    )
    bga_points = [
        (row["Ball"], (float(row["Via X mm"]), float(row["Via Y mm"])))
        for row in bga
    ]
    if len(cluster_points) != 9 or len(bga_points) != 9:
        raise ValueError("+2V5 feed trial requires nine cluster and nine BGA vias")
    return cluster_points, bga_points


def generate() -> None:
    board = pcbnew.LoadBoard(str(INPUT))
    obstacles = obstacle_vias(board)
    cluster_points, bga_points = read_endpoints()
    segments: list[dict[str, str]] = []

    def record(start: tuple[float, float], end: tuple[float, float], branch: str) -> None:
        if math.dist(start, end) < 1e-6:
            return
        add_segment(board, start, end, f"p0-vccaaux/{len(segments):03d}")
        segments.append(
            {
                "Branch": branch,
                "Start X mm": f"{start[0]:.3f}",
                "Start Y mm": f"{start[1]:.3f}",
                "End X mm": f"{end[0]:.3f}",
                "End Y mm": f"{end[1]:.3f}",
                "Length mm": f"{math.dist(start, end):.3f}",
                "Layer": "In3.Cu",
                "Width mm": f"{TRACK_WIDTH:.2f}",
                "Clearance mm": f"{CLEARANCE:.2f}",
            }
        )

    first_cluster = cluster_points[0]
    first_snapped = snapped(first_cluster)
    tree = {first_snapped}
    record(first_cluster, first_snapped, "CLUSTER_SEED")
    for index, position in enumerate(cluster_points[1:], start=1):
        start = snapped(position)
        if not move_is_clear(position, start, obstacles):
            raise ValueError(f"cluster endpoint {index} snap violates clearance")
        path = route_to_tree(start, tree, obstacles)
        reduced = simplify(path)
        record(position, start, f"CLUSTER_{index}")
        for first, second in zip(reduced, reduced[1:]):
            record(first, second, f"CLUSTER_{index}")
        tree.update(path)

    order = sorted(
        bga_points,
        key=lambda item: (item[1][0], item[1][1]),
    )
    routed_lengths = {}
    for ball, position in order:
        start = snapped(position)
        if not move_is_clear(position, start, obstacles):
            raise ValueError(f"{ball} endpoint snap violates clearance")
        path = route_to_tree(start, tree, obstacles)
        reduced = simplify(path)
        record(position, start, f"BGA_{ball}")
        for first, second in zip(reduced, reduced[1:]):
            record(first, second, f"BGA_{ball}")
        tree.update(path)
        routed_lengths[ball] = math.dist(position, start) + sum(
            math.dist(first, second) for first, second in zip(path, path[1:])
        )

    for segment in segments:
        start = (float(segment["Start X mm"]), float(segment["Start Y mm"]))
        end = (float(segment["End X mm"]), float(segment["End Y mm"]))
        if not move_is_clear(start, end, obstacles):
            raise ValueError(f"generated +2V5 segment violates via clearance: {segment}")

    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=list(segments[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(segments)

    maximum = max(routed_lengths.values())
    total = sum(float(segment["Length mm"]) for segment in segments)
    REPORT.write_text(
        "\n".join(
            [
                "# P0 +2V5/VCCAUX L4 feed trial",
                "",
                "Status: **geometrically routed trial; canonical board unchanged**.",
                "",
                f"- Cluster rail vias: {len(cluster_points)}",
                f"- BGA VCCAUX vias: {len(bga_points)}",
                f"- L4 segments: {len(segments)}",
                f"- Total generated copper: {total:.3f} mm",
                f"- Longest BGA-to-tree branch: {maximum:.3f} mm",
                f"- Geometry: {TRACK_WIDTH:.2f} mm width / {CLEARANCE:.2f} mm clearance",
                f"- Non-+2V5 via obstacles audited: {len(obstacles)}",
                "",
                "The trial keeps both GND planes untouched and routes only on L4.",
                "Different-net L4 zones must refill around this tree. Promotion requires",
                "zone-connectivity review, current-density/voltage-drop analysis, and a",
                "fabricator confirmation that the 0.10/0.10 mm geometry is supported.",
                "",
            ]
        ),
        encoding="ascii",
    )
    board.SetFileName(str(OUTPUT))
    pcbnew.SaveBoard(str(OUTPUT), board)
    print(
        f"PASS: routed nine +2V5 BGA vias to nine cluster vias with "
        f"{len(segments)} L4 segments"
    )


if __name__ == "__main__":
    generate()
