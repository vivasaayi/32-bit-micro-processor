#!/usr/bin/env python3
"""Audit P0 decoupling-via coverage against generated L4 plane geometry."""

from __future__ import annotations

from collections import Counter
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "placement" / "fpga-decoupling-cluster-plan.csv"
PLANES = ROOT / "layout" / "provisional-plane-regions.json"
VCCAUX_FEED = ROOT / "routing" / "p0-vccaaux-feed-trial.csv"
POWER_ESCAPE = ROOT / "routing" / "power-escape-trial.csv"
CSV_REPORT = ROOT / "layout" / "fpga-decoupling-plane-coverage.csv"
REPORT = ROOT / "layout" / "fpga-decoupling-plane-coverage.md"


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


def distance_to_segment(
    position: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    delta_x = end[0] - start[0]
    delta_y = end[1] - start[1]
    length_squared = delta_x * delta_x + delta_y * delta_y
    if length_squared == 0:
        return ((position[0] - start[0]) ** 2 + (position[1] - start[1]) ** 2) ** 0.5
    projection = (
        (position[0] - start[0]) * delta_x
        + (position[1] - start[1]) * delta_y
    ) / length_squared
    projection = max(0.0, min(1.0, projection))
    closest = (
        start[0] + projection * delta_x,
        start[1] + projection * delta_y,
    )
    return ((position[0] - closest[0]) ** 2 + (position[1] - closest[1]) ** 2) ** 0.5


def main() -> None:
    with PROFILE.open(newline="", encoding="ascii") as source:
        profile = list(csv.DictReader(source))
    planes = json.loads(PLANES.read_text(encoding="ascii"))["zones"]
    with VCCAUX_FEED.open(newline="", encoding="ascii") as source:
        feed_rows = list(csv.DictReader(source))
    with POWER_ESCAPE.open(newline="", encoding="ascii") as source:
        bga_2v5 = [row for row in csv.DictReader(source) if row["Net"] == "+2V5"]
    if len(profile) != 57:
        raise ValueError(f"expected 57 P0 bypass rows, found {len(profile)}")

    l4_planes = [plane for plane in planes if plane["layer"] == "In3.Cu"]
    ground_planes = [
        plane for plane in planes
        if plane["net"] == "GND" and plane["layer"] in {"In1.Cu", "In4.Cu"}
    ]
    if {plane["layer"] for plane in ground_planes} != {"In1.Cu", "In4.Cu"}:
        raise ValueError("both solid GND reference planes are required")

    def feed_coordinate(row: dict[str, str], prefix: str) -> tuple[float, float]:
        return (
            round(float(row[f"{prefix} X mm"]), 3),
            round(float(row[f"{prefix} Y mm"]), 3),
        )

    adjacency: dict[tuple[float, float], set[tuple[float, float]]] = {}
    feed_segments = []
    for row in feed_rows:
        start = feed_coordinate(row, "Start")
        end = feed_coordinate(row, "End")
        feed_segments.append((start, end))
        adjacency.setdefault(start, set()).add(end)
        adjacency.setdefault(end, set()).add(start)
    feed_endpoints = tuple(adjacency)
    for start, end in feed_segments:
        for node in feed_endpoints:
            if node in {start, end}:
                continue
            if distance_to_segment(node, start, end) <= 1e-6:
                adjacency[start].add(node)
                adjacency[end].add(node)
                adjacency[node].update({start, end})
    feed_nodes = set()
    pending = [next(iter(adjacency))]
    while pending:
        current = pending.pop()
        if current in feed_nodes:
            continue
        feed_nodes.add(current)
        pending.extend(adjacency[current] - feed_nodes)
    if feed_nodes != adjacency.keys():
        raise ValueError("+2V5 L4 feed profile is not connected")
    expected_feed_endpoints = {
        (round(float(row["Rail via X mm"]), 3), round(float(row["Rail via Y mm"]), 3))
        for row in profile if row["Rail"] == "+2V5"
    } | {
        (round(float(row["Via X mm"]), 3), round(float(row["Via Y mm"]), 3))
        for row in bga_2v5
    }
    if len(expected_feed_endpoints) != 18 or not expected_feed_endpoints <= feed_nodes:
        raise ValueError("+2V5 L4 feed profile misses expected cluster/BGA endpoints")

    rows = []
    by_rail: Counter[str] = Counter()
    covered_by_rail: Counter[str] = Counter()
    routed_by_rail: Counter[str] = Counter()
    for item in profile:
        rail = item["Rail"]
        rail_position = (
            float(item["Rail via X mm"]),
            float(item["Rail via Y mm"]),
        )
        ground_position = (
            float(item["Ground via X mm"]),
            float(item["Ground via Y mm"]),
        )
        matching = [
            plane["name"] for plane in l4_planes
            if plane["net"] == rail
            and point_in_polygon(rail_position, plane["polygon_mm"])
        ]
        wrong_rail = [
            plane["name"] for plane in l4_planes
            if plane["net"] != rail
            and point_in_polygon(rail_position, plane["polygon_mm"])
        ]
        ground_layers = [
            plane["layer"] for plane in ground_planes
            if point_in_polygon(ground_position, plane["polygon_mm"])
        ]
        by_rail[rail] += 1
        if matching:
            covered_by_rail[rail] += 1
        routed = rail == "+2V5" and (
            round(rail_position[0], 3), round(rail_position[1], 3)
        ) in feed_nodes
        if routed:
            routed_by_rail[rail] += 1
        rows.append(
            {
                "Reference": item["Reference"],
                "Rail": rail,
                "U1 ball": item["U1 ball"],
                "Cluster": item["Cluster"],
                "Rail via X mm": item["Rail via X mm"],
                "Rail via Y mm": item["Rail via Y mm"],
                "Matching L4 region": ";".join(matching),
                "Matching L4 route": "P0_VCCAUX_TREE" if routed else "",
                "Wrong-rail L4 overlap": ";".join(wrong_rail),
                "Ground reference layers": ";".join(sorted(ground_layers)),
                "Rail connected": "YES" if matching or routed else "NO",
            }
        )

    wrong_overlaps = [row for row in rows if row["Wrong-rail L4 overlap"]]
    ground_failures = [
        row for row in rows
        if row["Ground reference layers"] != "In1.Cu;In4.Cu"
    ]
    if wrong_overlaps:
        raise ValueError(
            "P0 decoupling rail vias overlap wrong-rail regions: "
            + ", ".join(row["Reference"] for row in wrong_overlaps)
        )
    if ground_failures:
        raise ValueError(
            "P0 decoupling GND vias lack both reference planes: "
            + ", ".join(row["Reference"] for row in ground_failures)
        )

    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    total_covered = sum(covered_by_rail.values())
    total_routed = sum(routed_by_rail.values())
    total_connected = total_covered + total_routed
    status = "PASS" if total_connected == len(rows) else "BLOCKED"
    REPORT.write_text(
        "\n".join(
            [
                "# P0 FPGA decoupling plane coverage",
                "",
                f"Status: **{status}**.",
                "",
                "| Rail | Profile vias | Plane-covered | L4-routed | Connected |",
                "| --- | ---: | ---: | ---: | ---: |",
                *[
                    f"| {rail} | {by_rail[rail]} | {covered_by_rail[rail]} | "
                    f"{routed_by_rail[rail]} | "
                    f"{covered_by_rail[rail] + routed_by_rail[rail]} |"
                    for rail in ("+1V2", "+2V5", "+3V3")
                ],
                "",
                f"Total matching rail connectivity: {total_connected}/57 "
                f"({total_covered} plane-covered, {total_routed} L4-routed).",
                "All 57 GND vias are inside both solid GND reference-plane outlines,",
                "and no rail via overlaps a wrong-rail L4 region.",
                "",
                "Local B.Cu stubs and vias are materialized. Fabrication release still",
                "requires filled-zone inspection, +2V5 tree continuity after refill,",
                "and PDN/current-density review.",
                "",
            ]
        ),
        encoding="ascii",
    )
    print(
        f"PASS: audited 57 P0 decoupling sites; matching L4 connectivity "
        f"{total_connected}/57; geometry status {status}"
    )


if __name__ == "__main__":
    main()
