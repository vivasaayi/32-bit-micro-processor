#!/usr/bin/env python3
"""Route and validate the Prototype-0 Master-SPI boot flash."""

from __future__ import annotations

import csv
import heapq
import math
import sys

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-minimum-boot-phase1-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-minimum-boot-phase2-flash-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "minimum-boot-phase2-flash-trial.csv"
REPORT = ROOT / "routing" / "minimum-boot-phase2-flash-trial.md"

WIDTH = 0.20
CLEARANCE = 0.15
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
ROUTE_GRID = 0.20
ROUTE_BOUNDS = (138.8, 118.5, 176.0, 135.5)

FLASH_VIAS = {
    "FLASH_CS_N": (161.8, 124.0),
    "FLASH_MISO": (161.6, 125.0),
    "FLASH_IO2_WP_N": (161.6, 127.2),
    "FLASH_MOSI": (172.2, 128.0),
    "FLASH_SCK": (172.0, 127.2),
    "FLASH_IO3_HOLD_N": (172.0, 125.0),
}
MCLK_VIA = (173.2, 127.0)
IO3_TRANSITION_VIA = (138.8, 120.6)
CS_PULL_VIA = (172.4, 122.0)
MCLK_PULL_VIA = (165.4, 132.4)

FPGA_ESCAPE_SITES = {
    "FLASH_CS_N": (140.4, 121.4),
    "FLASH_MISO": (140.4, 123.0),
    "FLASH_MOSI": (140.4, 123.8),
    "FLASH_IO2_WP_N": (140.4, 124.6),
    "FLASH_IO3_HOLD_N": (140.4, 120.6),
    "FPGA_MCLK_RAW": (141.2, 123.8),
}

PULL_TARGETS = {
    "FLASH_IO2_WP_N": ("R44", "1"),
    "FLASH_MISO": ("R42", "1"),
    "FLASH_IO3_HOLD_N": ("R43", "1"),
    "FLASH_MOSI": ("R41", "1"),
    "FLASH_CS_N": ("R49", "1"),
}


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
        raise ValueError(f"zero-length flash track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(WIDTH))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(net_name))
    track.SetLocked(True)
    set_uuid(track, f"minimum-boot-phase2-flash/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    net_name: str,
    points: list[tuple[float, float]] | tuple[tuple[float, float], ...],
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
    set_uuid(via, f"minimum-boot-phase2-flash/{name}")
    board.Add(via)
    return via


def route_layer(
    board: pcbnew.BOARD,
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: int,
    name: str,
    bounds: tuple[float, float, float, float] = ROUTE_BOUNDS,
) -> list[tuple[float, float]]:
    obstacles = []
    for footprint in board.GetFootprints():
        for candidate in footprint.Pads():
            if (
                candidate.GetNetCode() > 0
                and candidate.GetNetname() != net_name
                and candidate.IsOnLayer(layer)
            ):
                shape = candidate.GetEffectiveShape(layer)
                obstacles.append((shape, shape.BBox()))
    for item in board.GetTracks():
        if (
            item.GetNetCode() > 0
            and item.GetNetname() != net_name
            and item.IsOnLayer(layer)
        ):
            shape = item.GetEffectiveShape(layer)
            obstacles.append((shape, shape.BBox()))

    clear_cache = {}

    def clear(first: tuple[float, float], second: tuple[float, float]) -> bool:
        if math.dist(first, second) < 1e-6:
            return True
        key = tuple(sorted((first, second)))
        if key in clear_cache:
            return clear_cache[key]
        probe = pcbnew.PCB_TRACK(board)
        probe.SetStart(point(*first))
        probe.SetEnd(point(*second))
        probe.SetWidth(pcbnew.FromMM(WIDTH))
        probe.SetLayer(layer)
        probe.SetNet(board.FindNet(net_name))
        shape = probe.GetEffectiveShape(layer)
        clearance = pcbnew.FromMM(CLEARANCE)
        bounds = shape.BBox().GetInflated(clearance)
        result = not any(
            bounds.Intersects(obstacle_bounds) and shape.Collide(obstacle, clearance)
            for obstacle, obstacle_bounds in obstacles
        )
        clear_cache[key] = result
        return result

    def gateways(endpoint: tuple[float, float]) -> list[tuple[float, float]]:
        center_x = round(endpoint[0] / ROUTE_GRID)
        center_y = round(endpoint[1] / ROUTE_GRID)
        candidates = []
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                candidate = (
                    round((center_x + dx) * ROUTE_GRID, 3),
                    round((center_y + dy) * ROUTE_GRID, 3),
                )
                if not (
                    bounds[0] <= candidate[0] <= bounds[2]
                    and bounds[1] <= candidate[1] <= bounds[3]
                ):
                    continue
                if math.dist(endpoint, candidate) <= 0.45 and clear(endpoint, candidate):
                    candidates.append(candidate)
        candidates.sort(key=lambda candidate: math.dist(endpoint, candidate))
        return candidates[:8]

    starts = gateways(start)
    goals = set(gateways(end))
    if not starts or not goals:
        raise ValueError(
            f"no routing gateway for {net_name}: {start} ({len(starts)}) -> "
            f"{end} ({len(goals)})"
        )
    print(
        f"Routing {net_name} on {pcbnew.LayerName(layer)}: {start} -> {end}",
        flush=True,
    )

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
        return min(math.dist(node, goal) for goal in goals) / ROUTE_GRID

    queue = []
    costs = {}
    parents = {}
    for gateway in starts:
        cost = math.dist(start, gateway) / ROUTE_GRID
        costs[gateway] = cost
        parents[gateway] = None
        heapq.heappush(queue, (cost + heuristic(gateway), cost, gateway))

    goal = None
    while queue:
        _score, cost, current = heapq.heappop(queue)
        if current in goals:
            goal = current
            break
        if cost > costs[current] + 1e-9:
            continue
        for dx, dy, move_cost in directions:
            neighbor = (round(current[0] + dx, 3), round(current[1] + dy, 3))
            if not (
                bounds[0] <= neighbor[0] <= bounds[2]
                and bounds[1] <= neighbor[1] <= bounds[3]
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
    if goal is None:
        raise ValueError(
            f"no {pcbnew.LayerName(layer)} route for {net_name}: {start} -> {end}"
        )

    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parents[node]
    path.reverse()
    if math.dist(start, path[0]) > 1e-6:
        path.insert(0, start)
    if math.dist(path[-1], end) > 1e-6:
        path.append(end)

    simplified = [path[0]]
    previous_direction = None
    for first, second in zip(path, path[1:]):
        delta_x = second[0] - first[0]
        delta_y = second[1] - first[1]
        scale = max(abs(delta_x), abs(delta_y), 1e-9)
        direction = (round(delta_x / scale, 3), round(delta_y / scale, 3))
        if previous_direction is not None and direction != previous_direction:
            simplified.append(first)
        previous_direction = direction
    simplified.append(path[-1])
    add_path(board, net_name, simplified, layer, name)
    return simplified


def local_bounds(
    first: tuple[float, float],
    second: tuple[float, float],
    margin: float = 3.0,
) -> tuple[float, float, float, float]:
    return (
        min(first[0], second[0]) - margin,
        min(first[1], second[1]) - margin,
        max(first[0], second[0]) + margin,
        max(first[1], second[1]) + margin,
    )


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
    expected_vias = len(FLASH_VIAS) + 4
    if len(new_vias) != expected_vias:
        raise ValueError(f"flash trial has {len(new_vias)} vias, expected {expected_vias}")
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
                        f"{pcbnew.LayerName(layer)} to {other.GetNetname()} {describe(other)}"
                    )


def connected_refs(board: pcbnew.BOARD, source: pcbnew.PAD, net_name: str) -> set[str]:
    refs = {
        item.GetParentFootprint().GetReference()
        for item in board.GetConnectivity().GetConnectedItems(source)
        if isinstance(item, pcbnew.PAD) and item.GetNetname() == net_name
    }
    refs.add(source.GetParentFootprint().GetReference())
    return refs


def write_reports(rows: list[dict[str, str]], before: int, after: int) -> None:
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 minimum-boot routing trial: phase 2 flash",
                "",
                "Status: generated Master-SPI flash routing trial; not fabrication approved.",
                "",
                f"- Trace geometry: {WIDTH:.2f} mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                f"- Flash, MCLK, and transition vias: {len(FLASH_VIAS) + 4}",
                f"- Unfilled-zone ratsnest: {before} -> {after}",
                f"- Ratsnest edges closed: {before - after}",
                "- FPGA-to-flash data, chip-select, and clock paths: PASS",
                "- Required SPI signal pulls: PASS",
                "- In4.Cu carries CS and MCLK; In1.Cu remains the solid primary ground plane.",
                "",
                "## Blocking review",
                "",
                "- SPI edge-rate, return-path, and flash-vendor timing review remain required.",
                "- The provisional In4.Cu ground-pour incisions require return-path review.",
                "- Recovery JTAG, PROGRAMN, INITN, DONE, and mode straps remain open.",
                "- Canonical promotion and KiCad DRC remain release gates.",
                "",
            ]
        ),
        encoding="ascii",
    )


def append_pull(net_name: str) -> None:
    board = pcbnew.LoadBoard(str(OUTPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    if net_name == "FLASH_CS_N":
        end = position(pad(footprints["R49"], "1"))
        add_via(board, net_name, CS_PULL_VIA, "flash-cs-pull-via")
        route_layer(
            board,
            net_name,
            FLASH_VIAS[net_name],
            CS_PULL_VIA,
            pcbnew.In4_Cu,
            "flash-cs-pull-inner",
            local_bounds(FLASH_VIAS[net_name], CS_PULL_VIA, 5.0),
        )
        route_layer(
            board,
            net_name,
            CS_PULL_VIA,
            end,
            pcbnew.B_Cu,
            "flash-cs-pull-bottom",
            local_bounds(CS_PULL_VIA, end),
        )
        pcbnew.SaveBoard(str(OUTPUT), board)
        print(f"PASS: appended {net_name} pull route")
        return
    if net_name == "FPGA_MCLK_RAW":
        end = position(pad(footprints["R39"], "1"))
        add_via(board, net_name, MCLK_PULL_VIA, "mclk-pull-via")
        route_layer(
            board,
            net_name,
            MCLK_VIA,
            MCLK_PULL_VIA,
            pcbnew.In4_Cu,
            "mclk-pull-inner",
            local_bounds(MCLK_VIA, MCLK_PULL_VIA, 7.0),
        )
        route_layer(
            board,
            net_name,
            MCLK_PULL_VIA,
            end,
            pcbnew.B_Cu,
            "mclk-pull-bottom",
            local_bounds(MCLK_PULL_VIA, end),
        )
        pcbnew.SaveBoard(str(OUTPUT), board)
        print(f"PASS: appended {net_name} pull route")
        return
    elif net_name in PULL_TARGETS:
        reference, number = PULL_TARGETS[net_name]
        start = FLASH_VIAS[net_name]
        end = position(pad(footprints[reference], number))
        margin = (
            8.0
            if net_name == "FLASH_MISO"
            else 6.0
            if net_name in {"FLASH_IO2_WP_N", "FLASH_MOSI"}
            else 3.0
        )
    else:
        raise ValueError(f"unknown flash pull net: {net_name}")
    route_layer(
        board,
        net_name,
        start,
        end,
        pcbnew.B_Cu,
        f"{net_name.lower()}-pull",
        local_bounds(start, end, margin),
    )
    pcbnew.SaveBoard(str(OUTPUT), board)
    print(f"PASS: appended {net_name} pull route")


def finalize() -> tuple[int, int]:
    source = pcbnew.LoadBoard(str(INPUT))
    source.BuildConnectivity()
    before = source.GetConnectivity().GetUnconnectedCount(False)
    original_uuids = {item.m_Uuid.AsString() for item in source.GetTracks()}
    board = pcbnew.LoadBoard(str(OUTPUT))
    rows = [
        {"Net": "FPGA_MCLK_RAW", "Source": "U1.AE3", "Targets": "R39.1;R40.1"},
        {"Net": "FLASH_SCK", "Source": "R40.2", "Targets": "U5.6"},
        {"Net": "FLASH_CS_N", "Source": "U1.AB2", "Targets": "U5.1;R49.1"},
        {"Net": "FLASH_MISO", "Source": "U1.AD2", "Targets": "U5.2;R42.1"},
        {"Net": "FLASH_MOSI", "Source": "U1.AE2", "Targets": "U5.5;R41.1"},
        {"Net": "FLASH_IO2_WP_N", "Source": "U1.AF2", "Targets": "U5.3;R44.1"},
        {"Net": "FLASH_IO3_HOLD_N", "Source": "U1.AA2", "Targets": "U5.7;R43.1"},
    ]
    board.GetTitleBlock().SetRevision("2.2-minimum-boot-phase2-flash-trial")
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
    after = saved.GetConnectivity().GetUnconnectedCount(False)
    if before - after != 13:
        raise ValueError(f"flash trial closed {before - after} ratsnest edges, expected 13")

    checks = (
        ("FPGA_MCLK_RAW", "U1", "AE3", {"U1", "R39", "R40"}),
        ("FLASH_SCK", "U5", "6", {"U5", "R40"}),
        ("FLASH_CS_N", "U1", "AB2", {"U1", "U5", "R49"}),
        ("FLASH_MISO", "U1", "AD2", {"U1", "U5", "R42"}),
        ("FLASH_MOSI", "U1", "AE2", {"U1", "U5", "R41"}),
        ("FLASH_IO2_WP_N", "U1", "AF2", {"U1", "U5", "R44"}),
        ("FLASH_IO3_HOLD_N", "U1", "AA2", {"U1", "U5", "R43"}),
    )
    saved_footprints = {
        footprint.GetReference(): footprint for footprint in saved.GetFootprints()
    }
    for net_name, reference, number, expected in checks:
        actual = connected_refs(saved, pad(saved_footprints[reference], number), net_name)
        if not expected <= actual:
            raise ValueError(
                f"{net_name} misses references: " + ", ".join(sorted(expected - actual))
            )
    write_reports(rows, before, after)
    return len(rows), before - after


def generate_primary() -> None:
    board = pcbnew.LoadBoard(str(INPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}

    flash_pads = {
        "FLASH_CS_N": pad(footprints["U5"], "1"),
        "FLASH_MISO": pad(footprints["U5"], "2"),
        "FLASH_IO2_WP_N": pad(footprints["U5"], "3"),
        "FLASH_MOSI": pad(footprints["U5"], "5"),
        "FLASH_SCK": pad(footprints["U5"], "6"),
        "FLASH_IO3_HOLD_N": pad(footprints["U5"], "7"),
    }
    for net_name, target in FLASH_VIAS.items():
        add_path(
            board,
            net_name,
            (position(flash_pads[net_name]), target),
            pcbnew.F_Cu,
            f"{net_name.lower()}-top",
        )
        add_via(board, net_name, target, f"{net_name.lower()}-via")
    add_via(board, "FPGA_MCLK_RAW", MCLK_VIA, "mclk-via")
    add_via(
        board,
        "FLASH_IO3_HOLD_N",
        IO3_TRANSITION_VIA,
        "flash-io3-transition-via",
    )

    route_layer(
        board,
        "FLASH_IO3_HOLD_N",
        FPGA_ESCAPE_SITES["FLASH_IO3_HOLD_N"],
        IO3_TRANSITION_VIA,
        pcbnew.B_Cu,
        "flash-io3-escape",
    )
    route_layer(
        board,
        "FLASH_IO3_HOLD_N",
        IO3_TRANSITION_VIA,
        FLASH_VIAS["FLASH_IO3_HOLD_N"],
        pcbnew.F_Cu,
        "flash-io3-main",
    )
    for net_name in ("FLASH_IO2_WP_N", "FLASH_MISO"):
        route_layer(
            board,
            net_name,
            FPGA_ESCAPE_SITES[net_name],
            FLASH_VIAS[net_name],
            pcbnew.B_Cu,
            f"{net_name.lower()}-main",
        )
    route_layer(
        board,
        "FLASH_MOSI",
        FPGA_ESCAPE_SITES["FLASH_MOSI"],
        FLASH_VIAS["FLASH_MOSI"],
        pcbnew.In3_Cu,
        "flash-mosi-main",
    )
    route_layer(
        board,
        "FPGA_MCLK_RAW",
        FPGA_ESCAPE_SITES["FPGA_MCLK_RAW"],
        MCLK_VIA,
        pcbnew.In4_Cu,
        "mclk-main",
    )
    route_layer(
        board,
        "FLASH_CS_N",
        FPGA_ESCAPE_SITES["FLASH_CS_N"],
        FLASH_VIAS["FLASH_CS_N"],
        pcbnew.In4_Cu,
        "flash-cs-main",
    )
    route_layer(
        board,
        "FPGA_MCLK_RAW",
        MCLK_VIA,
        position(pad(footprints["R40"], "1")),
        pcbnew.B_Cu,
        "mclk-r40",
    )
    route_layer(
        board,
        "FLASH_SCK",
        position(pad(footprints["R40"], "2")),
        FLASH_VIAS["FLASH_SCK"],
        pcbnew.B_Cu,
        "flash-sck-main",
    )

    pcbnew.SaveBoard(str(OUTPUT), board)
    print("PASS: generated primary flash routes")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--primary":
        generate_primary()
    elif len(sys.argv) == 3 and sys.argv[1] == "--append-pull":
        append_pull(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "--finalize":
        nets, closed = finalize()
        print(f"PASS: routed {nets} flash nets; closed {closed} edges")
    else:
        raise SystemExit("expected --primary, --append-pull NET, or --finalize")
