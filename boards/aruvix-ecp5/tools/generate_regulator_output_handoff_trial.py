#!/usr/bin/env python3
"""Generate provisional regulator-output handoffs to the FPGA rail distribution."""

from __future__ import annotations

import csv
import math

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-regulator-sequencing-trial.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-regulator-output-handoff-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "regulator-output-handoff-trial.csv"
REPORT = ROOT / "routing" / "regulator-output-handoff-trial.md"
PROFILE = ROOT / "placement" / "fpga-decoupling-cluster-plan.csv"

WIDTH = 1.00
CLEARANCE = 0.20
VIA_DIAMETER = 0.80
VIA_DRILL = 0.40
V1V2_CORRIDOR = (
    (153.0, 111.5),
    (186.0, 111.5),
    (186.0, 121.5),
    (164.0, 121.5),
    (164.0, 131.0),
    (156.0, 131.0),
    (156.0, 121.5),
    (153.0, 121.5),
)
RAILS = (
    {
        "net": "+3V3",
        "inductor": "L1",
        "y": 103.0,
        "path": ((184.8, 103.0), (182.3, 106.1), (171.5, 106.1)),
        "layer": pcbnew.In3_Cu,
        "materialize_path": True,
        "handoff_width": 1.00,
        "secondary": (),
        "neck": ((171.5, 106.1), (170.6, 106.1)),
        "transition_via": False,
        "target_via": False,
        "target": "L4_3V3_MAIN",
    },
    {
        "net": "+1V2",
        "inductor": "L2",
        "y": 113.0,
        "path": ((184.8, 113.0), (159.6, 129.4)),
        "layer": pcbnew.In2_Cu,
        "materialize_path": False,
        "handoff_width": 2.40,
        "secondary": (),
        "neck": (),
        "transition_via": False,
        "target_via": True,
        "target": "L3_1V2_REGULATOR_CORRIDOR / L4_1V2_CORE",
    },
    {
        "net": "+2V5",
        "inductor": "L3",
        "y": 123.0,
        "path": (
            (184.8, 123.0),
            (182.8, 126.0),
            (155.6, 126.0),
        ),
        "layer": pcbnew.In3_Cu,
        "materialize_path": True,
        "handoff_width": 1.00,
        "secondary": (),
        "neck": (
            (155.6, 126.0),
            (155.6, 122.8),
            (155.0, 121.6),
            (154.8, 119.8),
        ),
        "transition_via": False,
        "target_via": False,
        "target": "P0_VCCAUX_TREE",
    },
)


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
    width: float,
    name: str,
) -> pcbnew.PCB_TRACK:
    if math.dist(start, end) < 1e-6:
        raise ValueError(f"zero-length output-handoff track: {name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width))
    track.SetLayer(layer)
    track.SetNet(board.FindNet(net_name))
    track.SetLocked(True)
    set_uuid(track, f"regulator-output-handoff/{name}")
    board.Add(track)
    return track


def add_path(
    board: pcbnew.BOARD,
    net_name: str,
    points: tuple[tuple[float, float], ...],
    layer: int,
    width: float,
    name: str,
) -> None:
    for index, (start, end) in enumerate(zip(points, points[1:])):
        add_track(board, net_name, start, end, layer, width, f"{name}/{index}")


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
    set_uuid(via, f"regulator-output-handoff/{name}")
    board.Add(via)
    return via


def add_zone(
    board: pcbnew.BOARD,
    net_name: str,
    layer: int,
    polygon: tuple[tuple[float, float], ...],
    name: str,
    priority: int,
) -> pcbnew.ZONE:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(board.FindNet(net_name))
    zone.SetZoneName(name)
    zone.SetLocalClearance(pcbnew.FromMM(CLEARANCE))
    zone.SetAssignedPriority(priority)
    zone.SetMinThickness(pcbnew.FromMM(0.10))
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in polygon:
        outline.Append(point(x, y))
    set_uuid(zone, f"regulator-output-handoff/{name}")
    board.Add(zone)
    return zone


def describe_track(track: pcbnew.PCB_TRACK) -> str:
    if isinstance(track, pcbnew.PCB_VIA):
        return f"via at {position(track)}"
    start = track.GetStart()
    end = track.GetEnd()
    return (
        f"track {(pcbnew.ToMM(start.x), pcbnew.ToMM(start.y))} -> "
        f"{(pcbnew.ToMM(end.x), pcbnew.ToMM(end.y))}"
    )


def validate_clearance(board: pcbnew.BOARD, generated_uuids: set[str]) -> None:
    generated = [
        item for item in board.GetTracks() if item.m_Uuid.AsString() in generated_uuids
    ]
    new_tracks = [item for item in generated if not isinstance(item, pcbnew.PCB_VIA)]
    new_vias = [item for item in generated if isinstance(item, pcbnew.PCB_VIA)]
    if len(new_vias) != 10:
        raise ValueError(f"output-handoff trial has {len(new_vias)} vias, expected 10")
    pads = [candidate for footprint in board.GetFootprints() for candidate in footprint.Pads()]
    existing = [
        item
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in generated_uuids and item.GetNetCode() > 0
    ]
    clearance = pcbnew.FromMM(CLEARANCE)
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
                    f"{track.GetNetname()} output track violates clearance to "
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
                raise ValueError(
                    f"{track.GetNetname()} output {describe_track(track)} violates "
                    f"clearance to {other.GetNetname()} {describe_track(other)}"
                )
    for via in new_vias:
        for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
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
                        f"{via.GetNetname()} output via at {position(via)} violates "
                        f"clearance on {pcbnew.LayerName(layer)} to "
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
                    raise ValueError(
                        f"{via.GetNetname()} output via at {position(via)} violates "
                        f"clearance on {pcbnew.LayerName(layer)} to "
                        f"{other.GetNetname()} {describe_track(other)}"
                    )


def reference_caps() -> dict[str, set[str]]:
    with PROFILE.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    result: dict[str, set[str]] = {}
    for row in rows:
        result.setdefault(row["Rail"], set()).add(row["Reference"])
    return result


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
                "# Prototype-0 regulator output-handoff trial",
                "",
                "Status: generated load-current routing trial; not fabrication approved.",
                "",
                f"- +3V3/+2V5 routed handoff width: {WIDTH:.2f} mm",
                "- +1V2 modeled effective corridor width: 2.40 mm",
                "- Plane/tree entry neck width: 0.20 mm",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- Parallel output vias per regulator: 3",
                "- +1V2 corridor target vias: 1",
                "- +1V2 direct corridor: In2.Cu, 33.0 x 19.5 mm L-shaped outline",
                f"- Unfilled-zone ratsnest: {unconnected_before} -> {unconnected_after}",
                f"- Ratsnest edges closed: {unconnected_before - unconnected_after}",
                "- End-to-end rails: +3V3, +1V2, +2V5 PASS",
                "- FPGA decoupling references: +3V3 24/24, +1V2 24/24, +2V5 9/9",
                "",
                "Each post-inductor output node now has a dedicated three-via load",
                "handoff. The routes do not use the existing 0.20 mm feedback-sense",
                "traces as board-current paths.",
                "",
                "## Blocking review",
                "",
                "- The 1.00/0.20 mm geometry is not a current-density proof.",
                "- Filled connectivity passes; return paths still need PDN review.",
                "- Via-in-track assembly, thermal, transient, and PDN review remain open.",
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
    add_zone(
        board,
        "+1V2",
        pcbnew.In2_Cu,
        V1V2_CORRIDOR,
        "L3_1V2_REGULATOR_CORRIDOR",
        2,
    )

    for rail in RAILS:
        net_name = rail["net"]
        source_pad = pad(footprints[rail["inductor"]], "1")
        if source_pad.GetNetname() != net_name:
            raise ValueError(f"{rail['inductor']} pad 1 is not on {net_name}")
        y = rail["y"]
        via_sites = ((184.2, y), (184.8, y), (185.4, y))
        add_path(
            board,
            net_name,
            ((183.185, y), (185.4, y)),
            pcbnew.F_Cu,
            WIDTH,
            f"{net_name}-top-array",
        )
        for index, at in enumerate(via_sites):
            add_via(board, net_name, at, f"{net_name}-output-{index}")
        add_path(
            board,
            net_name,
            ((184.2, y), (185.4, y)),
            rail["layer"],
            WIDTH,
            f"{net_name}-inner-array",
        )
        if rail["materialize_path"]:
            add_path(
                board,
                net_name,
                rail["path"],
                rail["layer"],
                rail["handoff_width"],
                f"{net_name}-handoff",
            )
        if rail["transition_via"]:
            add_via(
                board,
                net_name,
                rail["path"][-1],
                f"{net_name}-layer-transition",
            )
        if rail["secondary"]:
            add_path(
                board,
                net_name,
                rail["secondary"],
                pcbnew.In3_Cu,
                WIDTH,
                f"{net_name}-plane-entry",
            )
        if rail["neck"]:
            add_path(
                board,
                net_name,
                rail["neck"],
                pcbnew.In3_Cu,
                0.20,
                f"{net_name}-plane-neck",
            )
        if rail["target_via"]:
            target_at = (
                rail["neck"][-1]
                if rail["neck"]
                else rail["secondary"][-1]
                if rail["secondary"]
                else rail["path"][-1]
            )
            add_via(
                board,
                net_name,
                target_at,
                f"{net_name}-plane-target",
            )
            add_path(
                board,
                net_name,
                (target_at, (target_at[0], target_at[1] + 0.40)),
                rail["layer"],
                0.20,
                f"{net_name}-plane-target-anchor",
            )
        local_length = 2.215 + 1.2
        handoff_length = sum(
            math.dist(start, end) for start, end in zip(rail["path"], rail["path"][1:])
        ) + sum(
            math.dist(start, end)
            for start, end in zip(rail["secondary"], rail["secondary"][1:])
        )
        neck_length = sum(
            math.dist(start, end)
            for start, end in zip(rail["neck"], rail["neck"][1:])
        )
        route_points = rail["path"] + rail["secondary"][1:] + rail["neck"][1:]
        rows.append(
            {
                "Rail": net_name,
                "Source": f"{rail['inductor']} pad 1",
                "Target": rail["target"],
                "Layer": (
                    f"F.Cu / {pcbnew.LayerName(rail['layer'])}"
                    + (" / In3.Cu" if rail["secondary"] else "")
                ),
                "Width mm": f"{rail['handoff_width']:.2f}",
                "Vias": "3",
                "Series vias": str(
                    int(rail["transition_via"]) + int(rail["target_via"])
                ),
                "Local length mm": f"{local_length:.3f}",
                "Handoff length mm": f"{handoff_length:.3f}",
                "Handoff width mm": f"{rail['handoff_width']:.2f}",
                "Neck length mm": f"{neck_length:.3f}",
                "Total length mm": f"{local_length + handoff_length + neck_length:.3f}",
                "Points mm": " -> ".join(f"{x:.3f}/{y:.3f}" for x, y in route_points),
            }
        )

    board.GetTitleBlock().SetRevision("2.0-regulator-output-handoff-trial")
    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_clearance(saved, generated_uuids)
    filler = pcbnew.ZONE_FILLER(saved)
    filler.Fill(saved.Zones())
    pcbnew.SaveBoard(str(OUTPUT), saved)
    corridor_zones = [
        zone
        for zone in saved.Zones()
        if zone.GetZoneName() == "L3_1V2_REGULATOR_CORRIDOR"
        and zone.GetNetname() == "+1V2"
        and zone.GetLayer() == pcbnew.In2_Cu
    ]
    if len(corridor_zones) != 1:
        raise ValueError("+1V2 regulator corridor zone is missing or duplicated")
    saved.BuildConnectivity()
    unconnected_after = saved.GetConnectivity().GetUnconnectedCount(False)
    if unconnected_after >= unconnected_before:
        raise ValueError("output-handoff trial did not reduce the ratsnest")

    saved_footprints = {footprint.GetReference(): footprint for footprint in saved.GetFootprints()}
    cap_refs = reference_caps()
    for rail in RAILS:
        net_name = rail["net"]
        source = pad(saved_footprints[rail["inductor"]], "1")
        connected_refs = {
            item.GetParentFootprint().GetReference()
            for item in saved.GetConnectivity().GetConnectedItems(source)
            if isinstance(item, pcbnew.PAD) and item.GetNetname() == net_name
        }
        connected_refs.add(rail["inductor"])
        expected = cap_refs[net_name]
        if not expected <= connected_refs:
            raise ValueError(
                f"{net_name} output misses FPGA decoupling references: "
                + ", ".join(sorted(expected - connected_refs))
            )
    write_reports(rows, unconnected_before, unconnected_after)
    return len(rows), unconnected_before - unconnected_after


def main() -> None:
    rails, closed = generate()
    print(f"PASS: generated {rails} output-rail handoffs; closed {closed} ratsnest edges")


if __name__ == "__main__":
    main()
