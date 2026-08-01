#!/usr/bin/env python3
"""Route and validate the Prototype-0 25 MHz clock and first status LED."""

from __future__ import annotations

import csv
import heapq
import math

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-regulator-output-handoff-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-minimum-boot-phase1-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "minimum-boot-phase1-trial.csv"
REPORT = ROOT / "routing" / "minimum-boot-phase1-trial.md"

WIDTH = 0.20
CLEARANCE = 0.15
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
RAW_CLOCK_VIA = (137.50, 102.25)
FPGA_CLOCK_VIA = (136.40, 105.00)
LED_VIA = (159.60, 98.00)
ROUTE_GRID = 0.20
LED_ROUTE_BOUNDS = (149.0, 94.0, 161.0, 107.0)


def pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if len(matches) != 1:
        raise ValueError(
            f"{footprint.GetReference()} pad {number} count is {len(matches)}, expected 1"
        )
    return matches[0]


def position(item: pcbnew.BOARD_ITEM) -> tuple[float, float]:
    at = item.GetPosition()
    return (pcbnew.ToMM(at.x), pcbnew.ToMM(at.y))


def add_track(
    board: pcbnew.BOARD,
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: int,
    name: str,
) -> pcbnew.PCB_TRACK:
    if math.dist(start, end) < 1e-6:
        raise ValueError(f"zero-length minimum-boot track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(WIDTH))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(net_name))
    track.SetLocked(True)
    set_uuid(track, f"minimum-boot-phase1/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    net_name: str,
    points: tuple[tuple[float, float], ...],
    layer: int,
    name: str,
) -> None:
    for index, (start, end) in enumerate(zip(points, points[1:])):
        add_track(board, net_name, start, end, layer, f"{name}/{index}")


def add_via(
    board: pcbnew.BOARD,
    net_name: str,
    at: tuple[float, float],
    name: str,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet(net_name))
    via.SetLocked(True)
    set_uuid(via, f"minimum-boot-phase1/{name}")
    board.Add(via)
    return via


def route_inner(
    board: pcbnew.BOARD,
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: int,
) -> list[tuple[float, float]]:
    obstacles = []
    for footprint in board.GetFootprints():
        for candidate in footprint.Pads():
            if (
                candidate.GetNetCode() > 0
                and candidate.GetNetname() != net_name
                and candidate.IsOnLayer(layer)
            ):
                obstacles.append(candidate.GetEffectiveShape(layer))
    for item in board.GetTracks():
        if (
            item.GetNetCode() > 0
            and item.GetNetname() != net_name
            and item.IsOnLayer(layer)
        ):
            obstacles.append(item.GetEffectiveShape(layer))

    def clear(first: tuple[float, float], second: tuple[float, float]) -> bool:
        probe = pcbnew.PCB_TRACK(board)
        probe.SetStart(point(*first))
        probe.SetEnd(point(*second))
        probe.SetWidth(pcbnew.FromMM(WIDTH))
        probe.SetLayer(layer)
        probe.SetNet(board.FindNet(net_name))
        shape = probe.GetEffectiveShape(layer)
        clearance = pcbnew.FromMM(CLEARANCE)
        return not any(shape.Collide(obstacle, clearance) for obstacle in obstacles)

    directions = (
        (-ROUTE_GRID, 0.0, 1.0),
        (ROUTE_GRID, 0.0, 1.0),
        (0.0, -ROUTE_GRID, 1.0),
        (0.0, ROUTE_GRID, 1.0),
        (-ROUTE_GRID, -ROUTE_GRID, math.sqrt(2)),
        (-ROUTE_GRID, ROUTE_GRID, math.sqrt(2)),
        (ROUTE_GRID, -ROUTE_GRID, math.sqrt(2)),
        (ROUTE_GRID, ROUTE_GRID, math.sqrt(2)),
    )

    def heuristic(node: tuple[float, float]) -> float:
        return math.dist(node, end) / ROUTE_GRID

    queue = [(heuristic(start), 0.0, start)]
    costs = {start: 0.0}
    parents = {start: None}
    while queue:
        _score, cost, current = heapq.heappop(queue)
        if current == end:
            path = []
            node = current
            while node is not None:
                path.append(node)
                node = parents[node]
            path.reverse()
            simplified = [path[0]]
            previous_direction = None
            for first, second in zip(path, path[1:]):
                direction = (
                    round((second[0] - first[0]) / ROUTE_GRID),
                    round((second[1] - first[1]) / ROUTE_GRID),
                )
                if previous_direction is not None and direction != previous_direction:
                    simplified.append(first)
                previous_direction = direction
            simplified.append(path[-1])
            return simplified
        if cost > costs[current] + 1e-9:
            continue
        for dx, dy, move_cost in directions:
            neighbor = (round(current[0] + dx, 3), round(current[1] + dy, 3))
            if not (
                LED_ROUTE_BOUNDS[0] <= neighbor[0] <= LED_ROUTE_BOUNDS[2]
                and LED_ROUTE_BOUNDS[1] <= neighbor[1] <= LED_ROUTE_BOUNDS[3]
            ):
                continue
            if not clear(current, neighbor):
                continue
            new_cost = cost + move_cost
            if new_cost + 1e-9 >= costs.get(neighbor, math.inf):
                continue
            costs[neighbor] = new_cost
            parents[neighbor] = current
            heapq.heappush(queue, (new_cost + heuristic(neighbor), new_cost, neighbor))
    raise ValueError(f"no {net_name} route from {start} to {end}")


def describe(item: pcbnew.PCB_TRACK) -> str:
    if isinstance(item, pcbnew.PCB_VIA):
        return f"via at {position(item)}"
    start = item.GetStart()
    end = item.GetEnd()
    return (
        f"track {(pcbnew.ToMM(start.x), pcbnew.ToMM(start.y))} -> "
        f"{(pcbnew.ToMM(end.x), pcbnew.ToMM(end.y))}"
    )


def validate_clearance(board: pcbnew.BOARD, generated_uuids: set[str]) -> None:
    generated = [
        item for item in board.GetTracks() if item.m_Uuid.AsString() in generated_uuids
    ]
    new_vias = [item for item in generated if isinstance(item, pcbnew.PCB_VIA)]
    if len(new_vias) != 3:
        raise ValueError(f"minimum-boot phase 1 has {len(new_vias)} vias, expected 3")
    pads = [candidate for footprint in board.GetFootprints() for candidate in footprint.Pads()]
    existing = [
        item
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in generated_uuids and item.GetNetCode() > 0
    ]
    clearance = pcbnew.FromMM(CLEARANCE)
    for item in generated:
        layers = (
            (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
            if isinstance(item, pcbnew.PCB_VIA)
            else (item.GetLayer(),)
        )
        for layer in layers:
            shape = item.GetEffectiveShape(layer)
            for candidate in pads:
                if (
                    candidate.GetNetCode() <= 0
                    or candidate.GetNetname() == item.GetNetname()
                    or not candidate.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(candidate.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        f"{item.GetNetname()} {describe(item)} violates clearance on "
                        f"{pcbnew.LayerName(layer)} to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )
            for other in existing + generated:
                if (
                    other.m_Uuid.AsString() == item.m_Uuid.AsString()
                    or other.GetNetname() == item.GetNetname()
                    or not other.IsOnLayer(layer)
                ):
                    continue
                if shape.Collide(other.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        f"{item.GetNetname()} {describe(item)} violates clearance on "
                        f"{pcbnew.LayerName(layer)} to {other.GetNetname()} "
                        f"{describe(other)}"
                    )


def connected_refs(
    board: pcbnew.BOARD,
    source: pcbnew.PAD,
    net_name: str,
) -> set[str]:
    refs = {
        item.GetParentFootprint().GetReference()
        for item in board.GetConnectivity().GetConnectedItems(source)
        if isinstance(item, pcbnew.PAD) and item.GetNetname() == net_name
    }
    refs.add(source.GetParentFootprint().GetReference())
    return refs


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
                "# Prototype-0 minimum-boot routing trial: phase 1",
                "",
                "Status: generated clock/LED routing trial; not fabrication approved.",
                "",
                f"- Trace geometry: {WIDTH:.2f} mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                f"- Unfilled-zone ratsnest: {unconnected_before} -> {unconnected_after}",
                f"- Ratsnest edges closed: {unconnected_before - unconnected_after}",
                "- CLK_25MHZ_RAW: Y3 to R62 PASS",
                "- CLK_25MHZ: R62 to U1 PASS",
                "- LED0: U1 to R73 PASS",
                "- LED0_A: R73 to D15 PASS",
                "",
                "## Blocking review",
                "",
                "- Clock return-path and edge-rate review remain required.",
                "- Flash, recovery JTAG, PROGRAMN, INITN, and DONE remain open.",
                "- Canonical promotion and KiCad DRC remain release gates.",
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
    rows = []

    raw_source = position(pad(footprints["Y3"], "3"))
    raw_target = position(pad(footprints["R62"], "1"))
    add_path(board, "CLK_25MHZ_RAW", (raw_source, RAW_CLOCK_VIA), pcbnew.F_Cu, "raw-clock-top")
    add_via(board, "CLK_25MHZ_RAW", RAW_CLOCK_VIA, "raw-clock-via")
    add_path(
        board,
        "CLK_25MHZ_RAW",
        (
            RAW_CLOCK_VIA,
            (137.5, 104.1),
            (136.9, 104.1),
            (136.9, 106.0),
            (133.5, 106.0),
            raw_target,
        ),
        pcbnew.B_Cu,
        "raw-clock-bottom",
    )
    rows.append({"Net": "CLK_25MHZ_RAW", "Source": "Y3.3", "Target": "R62.1"})

    clock_source = position(pad(footprints["R62"], "2"))
    add_path(
        board,
        "CLK_25MHZ",
        (clock_source, FPGA_CLOCK_VIA),
        pcbnew.B_Cu,
        "clock-bottom",
    )
    add_via(board, "CLK_25MHZ", FPGA_CLOCK_VIA, "clock-fpga-via")
    add_path(
        board,
        "CLK_25MHZ",
        (FPGA_CLOCK_VIA, (138.0, 105.0), (140.8, 104.6)),
        pcbnew.F_Cu,
        "clock-top",
    )
    rows.append({"Net": "CLK_25MHZ", "Source": "R62.2", "Target": "U1.A2"})

    led_source_via = (150.8, 105.4)
    existing_led_sites = {
        (round(position(item)[0], 3), round(position(item)[1], 3))
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetname() == "LED0"
    }
    if led_source_via not in existing_led_sites:
        raise ValueError("LED0 FPGA escape via is missing")
    led_inner_path = route_inner(
        board,
        "LED0",
        led_source_via,
        LED_VIA,
        pcbnew.In2_Cu,
    )
    add_path(board, "LED0", tuple(led_inner_path), pcbnew.In2_Cu, "led0-inner")
    add_via(board, "LED0", LED_VIA, "led0-via")
    led_target = position(pad(footprints["R73"], "1"))
    add_path(board, "LED0", (LED_VIA, led_target), pcbnew.F_Cu, "led0-top")
    rows.append({"Net": "LED0", "Source": "U1.A14", "Target": "R73.1"})

    led_anode_source = position(pad(footprints["R73"], "2"))
    led_anode_target = position(pad(footprints["D15"], "2"))
    add_path(
        board,
        "LED0_A",
        (
            led_anode_source,
            (161.0, 98.5),
            (161.0, 95.5),
            (157.9375, 95.5),
            led_anode_target,
        ),
        pcbnew.F_Cu,
        "led0-anode",
    )
    rows.append({"Net": "LED0_A", "Source": "R73.2", "Target": "D15.2"})

    board.GetTitleBlock().SetRevision("2.1-minimum-boot-phase1-trial")
    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_clearance(saved, generated_uuids)
    saved.BuildConnectivity()
    unconnected_after = saved.GetConnectivity().GetUnconnectedCount(False)
    if unconnected_before - unconnected_after != 4:
        raise ValueError(
            f"minimum-boot phase 1 closed {unconnected_before - unconnected_after} "
            "ratsnest edges, expected 4"
        )
    saved_footprints = {footprint.GetReference(): footprint for footprint in saved.GetFootprints()}
    checks = (
        ("CLK_25MHZ_RAW", "Y3", "3", {"Y3", "R62"}),
        ("CLK_25MHZ", "R62", "2", {"R62", "U1"}),
        ("LED0", "U1", "A14", {"U1", "R73"}),
        ("LED0_A", "R73", "2", {"R73", "D15"}),
    )
    for net_name, reference, number, expected in checks:
        actual = connected_refs(
            saved,
            pad(saved_footprints[reference], number),
            net_name,
        )
        if not expected <= actual:
            raise ValueError(
                f"{net_name} misses references: " + ", ".join(sorted(expected - actual))
            )
    write_reports(rows, unconnected_before, unconnected_after)
    return len(rows), unconnected_before - unconnected_after


def main() -> None:
    nets, closed = generate()
    print(f"PASS: routed {nets} minimum-boot phase-1 nets; closed {closed} edges")


if __name__ == "__main__":
    main()
