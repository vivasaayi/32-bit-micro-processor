#!/usr/bin/env python3
"""Route and validate the Prototype-0 configuration and boot controls."""

from __future__ import annotations

import csv
import heapq
import math
import sys

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-minimum-boot-phase2-flash-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-minimum-boot-phase3-config-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "minimum-boot-phase3-config-trial.csv"
REPORT = ROOT / "routing" / "minimum-boot-phase3-config-trial.md"

WIDTH = 0.20
CLEARANCE = 0.15
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
ROUTE_GRID = 0.20
LOCAL_BOUNDS = (135.0, 105.0, 176.0, 145.0)
HEADER_BOUNDS = (137.5, 114.5, 188.0, 151.0)
SIGNAL_LAYERS = (pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu)
SWITCH_POSITION = (152.0, 139.0)

FPGA_ESCAPE_SITES = {
    "FPGA_PROGRAMN": (142.0, 121.4),
    "FPGA_DONE": (142.0, 122.2),
    "FPGA_CFG2": (142.0, 123.0),
    "FPGA_CFG1": (142.0, 123.8),
    "FPGA_INITN": (141.2, 124.6),
    "FPGA_CFG0": (142.0, 124.6),
}

CONTROL_TARGETS = {
    "FPGA_CFG2": ("R33", "1"),
    "FPGA_CFG1": ("R34", "1"),
    "FPGA_CFG0": ("R35", "1"),
    "FPGA_PROGRAMN": ("R36", "1"),
    "FPGA_INITN": ("R37", "1"),
    "FPGA_DONE": ("R38", "1"),
}

CONTROL_LAYERS = {
    "FPGA_CFG1": (pcbnew.B_Cu,),
    "FPGA_CFG2": (pcbnew.In3_Cu,),
    "FPGA_CFG0": (pcbnew.In2_Cu,),
    "FPGA_INITN": (pcbnew.In2_Cu,),
    "FPGA_PROGRAMN": (pcbnew.In4_Cu,),
    "FPGA_DONE": (pcbnew.In4_Cu,),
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
        raise ValueError(f"zero-length configuration track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(WIDTH))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(net_name))
    track.SetLocked(True)
    set_uuid(track, f"minimum-boot-phase3-config/{name}")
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
    set_uuid(via, f"minimum-boot-phase3-config/{name}")
    board.Add(via)
    return via


def segment_clear(
    board: pcbnew.BOARD,
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: int,
) -> bool:
    probe = pcbnew.PCB_TRACK(board)
    probe.SetStart(point(*start))
    probe.SetEnd(point(*end))
    probe.SetWidth(pcbnew.FromMM(WIDTH))
    probe.SetLayer(layer)
    probe.SetNet(board.FindNet(net_name))
    shape = probe.GetEffectiveShape(layer)
    clearance = pcbnew.FromMM(CLEARANCE)
    for footprint in board.GetFootprints():
        for candidate in footprint.Pads():
            if (
                candidate.GetNetCode() > 0
                and candidate.GetNetname() != net_name
                and candidate.IsOnLayer(layer)
                and shape.Collide(candidate.GetEffectiveShape(layer), clearance)
            ):
                return False
    for item in board.GetTracks():
        if (
            item.GetNetCode() > 0
            and item.GetNetname() != net_name
            and item.IsOnLayer(layer)
            and shape.Collide(item.GetEffectiveShape(layer), clearance)
        ):
            return False
    return True


def via_clear(
    board: pcbnew.BOARD,
    net_name: str,
    at: tuple[float, float],
) -> bool:
    probe = pcbnew.PCB_VIA(board)
    probe.SetPosition(point(*at))
    probe.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    probe.SetDrill(pcbnew.FromMM(VIA_DRILL))
    probe.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    probe.SetNet(board.FindNet(net_name))
    clearance = pcbnew.FromMM(CLEARANCE)
    for layer in (
        pcbnew.F_Cu,
        pcbnew.In1_Cu,
        pcbnew.In2_Cu,
        pcbnew.In3_Cu,
        pcbnew.In4_Cu,
        pcbnew.B_Cu,
    ):
        shape = probe.GetEffectiveShape(layer)
        for footprint in board.GetFootprints():
            for candidate in footprint.Pads():
                if (
                    candidate.GetNetCode() > 0
                    and candidate.GetNetname() != net_name
                    and candidate.IsOnLayer(layer)
                    and shape.Collide(candidate.GetEffectiveShape(layer), clearance)
                ):
                    return False
        for item in board.GetTracks():
            if (
                item.GetNetCode() > 0
                and item.GetNetname() != net_name
                and item.IsOnLayer(layer)
                and shape.Collide(item.GetEffectiveShape(layer), clearance)
            ):
                return False
    return True


def route_layer(
    board: pcbnew.BOARD,
    net_name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: int,
    name: str,
    bounds: tuple[float, float, float, float],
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
        probe_bounds = shape.BBox().GetInflated(clearance)
        result = not any(
            probe_bounds.Intersects(obstacle_bounds)
            and shape.Collide(obstacle, clearance)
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


def transition_candidates(
    board: pcbnew.BOARD,
    net_name: str,
    target: tuple[float, float],
    target_layer: int,
) -> list[tuple[float, float]]:
    candidates = []
    center_x = round(target[0] / ROUTE_GRID)
    center_y = round(target[1] / ROUTE_GRID)
    for dx in range(-12, 13):
        for dy in range(-12, 13):
            candidate = (
                round((center_x + dx) * ROUTE_GRID, 3),
                round((center_y + dy) * ROUTE_GRID, 3),
            )
            distance = math.dist(target, candidate)
            if not 0.65 <= distance <= 2.40:
                continue
            if not via_clear(board, net_name, candidate):
                continue
            if not segment_clear(board, net_name, target, candidate, target_layer):
                continue
            candidates.append(candidate)
    candidates.sort(key=lambda candidate: (math.dist(target, candidate), candidate[1], candidate[0]))
    return candidates


def route_smd_target(
    board: pcbnew.BOARD,
    net_name: str,
    source: tuple[float, float],
    target: tuple[float, float],
    name: str,
    layers: tuple[int, ...] = SIGNAL_LAYERS,
    target_layer: int = pcbnew.F_Cu,
) -> tuple[tuple[float, float], int]:
    candidates = transition_candidates(board, net_name, target, target_layer)
    if not candidates:
        raise ValueError(f"no legal target-via candidates for {name}")
    failures = []
    for layer in layers:
        for candidate in candidates[:8]:
            try:
                route_layer(
                    board,
                    net_name,
                    source,
                    candidate,
                    layer,
                    f"{name}-main",
                    LOCAL_BOUNDS,
                )
            except ValueError as error:
                failures.append(str(error))
                continue
            add_via(board, net_name, candidate, f"{name}-target-via")
            add_path(
                board,
                net_name,
                (candidate, target),
                target_layer,
                f"{name}-target-stub",
            )
            return candidate, layer
    raise ValueError(f"no routed target-via candidate for {name}: {failures[-1]}")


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
    if len(new_vias) != 8:
        raise ValueError(f"configuration trial has {len(new_vias)} vias, expected 8")
    pads = [candidate for footprint in board.GetFootprints() for candidate in footprint.Pads()]
    existing = [
        item
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in generated_uuids and item.GetNetCode() > 0
    ]
    clearance = pcbnew.FromMM(CLEARANCE)
    for item in generated:
        layers = (
            tuple(
                layer
                for layer in (
                    pcbnew.F_Cu,
                    pcbnew.In1_Cu,
                    pcbnew.In2_Cu,
                    pcbnew.In3_Cu,
                    pcbnew.In4_Cu,
                    pcbnew.B_Cu,
                )
                if item.IsOnLayer(layer)
            )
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


def initialize() -> None:
    board = pcbnew.LoadBoard(str(INPUT))
    switch = next(
        footprint for footprint in board.GetFootprints() if footprint.GetReference() == "SW1"
    )
    switch.SetPosition(point(*SWITCH_POSITION))
    board.GetTitleBlock().SetRevision("2.3-minimum-boot-phase3-config-trial")
    pcbnew.SaveBoard(str(OUTPUT), board)
    print("PASS: initialized configuration-control routing trial")


def append_control(net_name: str) -> None:
    if net_name not in CONTROL_TARGETS:
        raise ValueError(f"unknown configuration net: {net_name}")
    board = pcbnew.LoadBoard(str(OUTPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    reference, number = CONTROL_TARGETS[net_name]
    target_pad = pad(footprints[reference], number)
    target = position(target_pad)
    target_layer = pcbnew.B_Cu if target_pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
    transition, layer = route_smd_target(
        board,
        net_name,
        FPGA_ESCAPE_SITES[net_name],
        target,
        net_name.lower(),
        CONTROL_LAYERS[net_name],
        target_layer,
    )
    pcbnew.SaveBoard(str(OUTPUT), board)
    print(
        f"PASS: routed {net_name} to {reference}.{number} through {transition} on "
        f"{pcbnew.LayerName(layer)}"
    )


def append_program_switch() -> None:
    board = pcbnew.LoadBoard(str(OUTPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    switch_pads = [candidate for candidate in footprints["SW1"].Pads() if candidate.GetNumber() == "1"]
    if len(switch_pads) != 2:
        raise ValueError(f"SW1 pad 1 count is {len(switch_pads)}, expected 2")
    target = min((position(candidate) for candidate in switch_pads), key=lambda at: at[0])
    transition, layer = route_smd_target(
        board,
        "FPGA_PROGRAMN",
        FPGA_ESCAPE_SITES["FPGA_PROGRAMN"],
        target,
        "program-switch",
        (pcbnew.In4_Cu,),
    )
    pcbnew.SaveBoard(str(OUTPUT), board)
    print(
        f"PASS: routed PROGRAMN switch through {transition} on {pcbnew.LayerName(layer)}"
    )


def append_program_ground() -> None:
    board = pcbnew.LoadBoard(str(OUTPUT))
    switch = next(
        footprint for footprint in board.GetFootprints() if footprint.GetReference() == "SW1"
    )
    ground_pads = [candidate for candidate in switch.Pads() if candidate.GetNumber() == "2"]
    if len(ground_pads) != 2:
        raise ValueError(f"SW1 pad 2 count is {len(ground_pads)}, expected 2")
    target = min((position(candidate) for candidate in ground_pads), key=lambda at: at[0])
    candidates = transition_candidates(board, "GND", target, pcbnew.F_Cu)
    if not candidates:
        raise ValueError("no legal GND stitching-via candidate for program switch")
    transition = candidates[0]
    add_via(board, "GND", transition, "program-switch-ground-via")
    add_path(board, "GND", (transition, target), pcbnew.F_Cu, "program-switch-ground-stub")
    pcbnew.SaveBoard(str(OUTPUT), board)
    print(f"PASS: grounded PROGRAM switch through {transition}")


def append_program_header() -> None:
    board = pcbnew.LoadBoard(str(OUTPUT))
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    target = position(pad(footprints["J2"], "10"))
    failures = []
    for layer in (pcbnew.In4_Cu, pcbnew.B_Cu, pcbnew.In3_Cu, pcbnew.In2_Cu):
        try:
            route_layer(
                board,
                "FPGA_PROGRAMN",
                FPGA_ESCAPE_SITES["FPGA_PROGRAMN"],
                target,
                layer,
                "program-recovery-header",
                HEADER_BOUNDS,
            )
        except ValueError as error:
            failures.append(str(error))
            continue
        pcbnew.SaveBoard(str(OUTPUT), board)
        print(f"PASS: routed J2.10 PROGRAMN on {pcbnew.LayerName(layer)}")
        return
    raise ValueError(f"no PROGRAMN route to J2.10: {failures[-1]}")


def write_reports(rows: list[dict[str, str]], before: int, after: int, layers: str) -> None:
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    REPORT.write_text(
        "\n".join(
            [
                "# Prototype-0 minimum-boot routing trial: phase 3 configuration",
                "",
                "Status: generated configuration/control routing trial; not fabrication approved.",
                "",
                f"- Trace geometry: {WIDTH:.2f} mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- New target-transition/stitching vias: 8",
                f"- PROGRAM switch moved to: {SWITCH_POSITION[0]:.1f}, {SWITCH_POSITION[1]:.1f} mm",
                f"- Routed signal layers: {layers}",
                f"- Unfilled-zone ratsnest: {before} -> {after}",
                f"- Ratsnest edges closed: {before - after}",
                "- CFG[2:0] straps and PROGRAMN/INITN/DONE pulls: PASS",
                "- PROGRAM pushbutton and recovery-header PROGRAMN: PASS",
                "- Flipped pull-resistor target stubs use physical B.Cu.",
                "- In1.Cu remains the solid primary ground plane.",
                "",
                "## Blocking review",
                "",
                "- Configuration sampling and pull-value review remain required.",
                "- Any In4.Cu use is provisional and requires return-path review.",
                "- In2.Cu configuration routes require HDMI/SFP crosstalk review.",
                "- Recovery JTAG TCK/TMS/TDI/TDO routing remains open for phase 4.",
                "- Canonical promotion and KiCad DRC remain release gates.",
                "",
            ]
        ),
        encoding="ascii",
    )


def finalize() -> tuple[int, int]:
    source = pcbnew.LoadBoard(str(INPUT))
    source.BuildConnectivity()
    before = source.GetConnectivity().GetUnconnectedCount(False)
    original_uuids = {item.m_Uuid.AsString() for item in source.GetTracks()}
    board = pcbnew.LoadBoard(str(OUTPUT))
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
    if before - after != 8:
        raise ValueError(
            f"configuration trial closed {before - after} ratsnest edges, expected 8"
        )

    footprints = {footprint.GetReference(): footprint for footprint in saved.GetFootprints()}
    switch = footprints["SW1"]
    switch_bounds = switch.GetBoundingBox(False)
    collisions = sorted(
        footprint.GetReference()
        for footprint in saved.GetFootprints()
        if footprint.GetReference() != "SW1"
        and switch_bounds.Intersects(footprint.GetBoundingBox(False))
    )
    if collisions:
        raise ValueError("SW1 body/courtyard overlaps: " + ", ".join(collisions))
    checks = (
        ("FPGA_CFG2", "U1", "AD4", {"U1", "R33"}),
        ("FPGA_CFG1", "U1", "AE4", {"U1", "R34"}),
        ("FPGA_CFG0", "U1", "AF4", {"U1", "R35"}),
        ("FPGA_PROGRAMN", "U1", "AB4", {"U1", "R36", "SW1", "J2"}),
        ("FPGA_INITN", "U1", "AF3", {"U1", "R37"}),
        ("FPGA_DONE", "U1", "AC4", {"U1", "R38"}),
    )
    for net_name, reference, number, expected in checks:
        actual = connected_refs(saved, pad(footprints[reference], number), net_name)
        if not expected <= actual:
            raise ValueError(
                f"{net_name} misses references: " + ", ".join(sorted(expected - actual))
            )
    ground_pads = [candidate for candidate in switch.Pads() if candidate.GetNumber() == "2"]
    ground_refs = connected_refs(saved, ground_pads[0], "GND")
    if ground_refs == {"SW1"}:
        raise ValueError("PROGRAM switch GND terminal is not connected to board ground")

    layer_names = sorted(
        {
            pcbnew.LayerName(item.GetLayer())
            for item in saved.GetTracks()
            if item.m_Uuid.AsString() in generated_uuids
            and not isinstance(item, pcbnew.PCB_VIA)
        }
    )
    rows = [
        {"Net": "FPGA_CFG2", "Source": "U1.AD4", "Targets": "R33.1"},
        {"Net": "FPGA_CFG1", "Source": "U1.AE4", "Targets": "R34.1"},
        {"Net": "FPGA_CFG0", "Source": "U1.AF4", "Targets": "R35.1"},
        {
            "Net": "FPGA_PROGRAMN",
            "Source": "U1.AB4",
            "Targets": "R36.1;SW1.1;J2.10",
        },
        {"Net": "FPGA_INITN", "Source": "U1.AF3", "Targets": "R37.1"},
        {"Net": "FPGA_DONE", "Source": "U1.AC4", "Targets": "R38.1"},
    ]
    write_reports(rows, before, after, ";".join(layer_names))
    return len(rows), before - after


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--initialize":
        initialize()
    elif len(sys.argv) == 3 and sys.argv[1] == "--append-control":
        append_control(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "--append-program-switch":
        append_program_switch()
    elif len(sys.argv) == 2 and sys.argv[1] == "--append-program-ground":
        append_program_ground()
    elif len(sys.argv) == 2 and sys.argv[1] == "--append-program-header":
        append_program_header()
    elif len(sys.argv) == 2 and sys.argv[1] == "--finalize":
        nets, closed = finalize()
        print(f"PASS: routed {nets} configuration nets; closed {closed} edges")
    else:
        raise SystemExit(
            "expected --initialize, --append-control NET, --append-program-switch, "
            "--append-program-ground, --append-program-header, or --finalize"
        )
