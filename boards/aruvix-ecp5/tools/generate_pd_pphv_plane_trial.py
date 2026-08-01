#!/usr/bin/env python3
"""Generate a local TPS25751A PPHV plane and capacitor trial."""

from __future__ import annotations

import csv
from pathlib import Path

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "routing" / "aruvix-ecp5-pd-thermal-via-trial.kicad_pcb"
ESCAPE_CANDIDATES = ROOT / "placement" / "pd-pphv-via-candidates.csv"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-pd-pphv-plane-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "pd-pphv-plane-trial.csv"
REPORT = ROOT / "routing" / "pd-pphv-plane-trial.md"

NET_NAME = "+5V_PROTECTED"
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
CLEARANCE = 0.15
HANDOFF_VIAS = (
    (118.4, 93.8),
    (119.2, 93.8),
    (118.4, 94.6),
    (119.2, 94.6),
    (118.4, 95.4),
    (119.2, 95.4),
)
BOTTOM_ZONES = {
    "C142": ((105.85, 88.55), (108.45, 88.55), (108.45, 90.45), (105.85, 90.45)),
    "C141": ((110.05, 88.75), (112.20, 88.75), (112.20, 91.55), (110.05, 91.55)),
    "C140": ((110.00, 96.45), (112.20, 96.45), (112.20, 98.90), (110.00, 98.90)),
}
L4_ZONE = ((105.75, 88.45), (120.00, 88.45), (120.00, 99.00), (105.75, 99.00))
TOP_ZONE = ((114.55, 93.55), (119.65, 93.55), (119.65, 95.85), (114.55, 95.85))


def pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if len(matches) != 1:
        raise ValueError(
            f"{footprint.GetReference()} pad {number} count is {len(matches)}, expected 1"
        )
    return matches[0]


def selected_sites() -> list[dict[str, str]]:
    with ESCAPE_CANDIDATES.open(newline="", encoding="ascii") as source:
        rows = [row for row in csv.DictReader(source) if row["Selected"] == "YES"]
    if len(rows) != 6:
        raise ValueError(f"PPHV profile selects {len(rows)} vias, expected 6")
    return rows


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
    set_uuid(via, f"pd-pphv-plane/{name}")
    board.Add(via)
    return via


def add_zone(
    board: pcbnew.BOARD,
    net_name: str,
    layer: int,
    polygon: tuple,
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
    set_uuid(zone, f"pd-pphv-plane/{name}")
    board.Add(zone)
    return zone


def generated_vias(board: pcbnew.BOARD, uuids: set[str]) -> list[pcbnew.PCB_VIA]:
    return [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.m_Uuid.AsString() in uuids
    ]


def validate_via_clearance(board: pcbnew.BOARD, vias: list[pcbnew.PCB_VIA]) -> None:
    pads = [
        candidate
        for footprint in board.GetFootprints()
        for candidate in footprint.Pads()
        if candidate.GetNetCode() > 0
    ]
    existing_vias = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item not in vias
    ]
    clearance = pcbnew.FromMM(CLEARANCE)
    for via in vias:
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
                        f"PPHV via violates clearance to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )
            for other in existing_vias:
                if other.GetNetname() == NET_NAME or not other.IsOnLayer(layer):
                    continue
                if shape.Collide(other.GetEffectiveShape(layer), clearance):
                    raise ValueError(
                        f"PPHV via violates clearance to {other.GetNetname()} via"
                    )


def validate(
    board: pcbnew.BOARD,
    generated_uuids: set[str],
) -> set[str]:
    vias = generated_vias(board, generated_uuids)
    if len(vias) != 12:
        raise ValueError(f"PPHV plane trial has {len(vias)} generated vias, expected 12")
    validate_via_clearance(board, vias)

    expected_zones = {
        "PD_PPHV_BOTTOM_C140",
        "PD_PPHV_BOTTOM_C141",
        "PD_PPHV_BOTTOM_C142",
        "PD_PPHV_L4_LOCAL",
        "PD_PPHV_TOP_HANDOFF",
    }
    actual_zones = {
        zone.GetZoneName()
        for zone in board.Zones()
        if zone.GetZoneName().startswith("PD_PPHV_")
    }
    if actual_zones != expected_zones:
        raise ValueError(f"PPHV plane zone set drifted: {sorted(actual_zones)}")

    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u9_pad = pad(footprints["U9"], "20")
    if u9_pad.GetNetname() != NET_NAME:
        raise ValueError("U9 pad 20 is not the PPHV/protected-output net")
    board.BuildConnectivity()
    connected = board.GetConnectivity().GetConnectedItems(u9_pad)
    connected_refs = {
        candidate.GetParentFootprint().GetReference()
        for candidate in connected
        if isinstance(candidate, pcbnew.PAD) and candidate.GetNetname() == NET_NAME
    }
    connected_refs.add("U9")
    required = {"U9", "C140", "C141", "C142"}
    if not required <= connected_refs:
        raise ValueError(
            "filled PPHV plane does not connect required pads: "
            + ", ".join(sorted(required - connected_refs))
        )
    return connected_refs


def write_reports(rows: list[dict[str, str]], connected_refs: set[str]) -> None:
    output_rows = []
    for row in rows:
        output_rows.append(
            {
                "Role": "Capacitor escape",
                "Reference": row["Nearest capacitor"],
                "X mm": row["X mm"],
                "Y mm": row["Y mm"],
                "Via mm": f"{VIA_DIAMETER:.2f}/{VIA_DRILL:.2f}",
            }
        )
    for x, y in HANDOFF_VIAS:
        output_rows.append(
            {
                "Role": "U9 PPHV handoff",
                "Reference": "U9",
                "X mm": f"{x:.3f}",
                "Y mm": f"{y:.3f}",
                "Via mm": f"{VIA_DIAMETER:.2f}/{VIA_DRILL:.2f}",
            }
        )
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(output_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(output_rows)
    REPORT.write_text(
        "\n".join(
            [
                "# TPS25751A local PPHV-plane trial",
                "",
                "Status: generated and filled connectivity trial; not fabrication approved.",
                "",
                "- Bottom capacitor escape vias: 6",
                "- U9 PPHV handoff vias: 6",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- Bottom capacitor copper islands: 3",
                "- Local L4 PPHV region: 1",
                "- Top U9 handoff region: 1",
                "- Required connected references: U9, C140, C141, C142 PASS",
                f"- Total connected protected-output references: {len(connected_refs)}",
                "",
                "The trial joins U9 pad 20 and the three protected-output capacitors",
                "through filled copper regions and six vias at each PPHV layer change.",
                "The existing GND and PD_INTERNAL_DRAIN thermal regions remain separate.",
                "",
                "## Blocking review",
                "",
                "- Compare all copper shapes visually against TI Figures 9-17 through 9-22.",
                "- Confirm that the local L4 plane can join the board-level trunk without a bottleneck.",
                "- Obtain fabricator/assembler approval for via tenting and paste windows.",
                "- Run KiCad DRC and thermal/current-density review before promotion.",
                "",
                "Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> int:
    board = pcbnew.LoadBoard(str(INPUT))
    original_uuids = {item.m_Uuid.AsString() for item in board.GetTracks()}
    rows = selected_sites()
    for index, row in enumerate(rows):
        add_via(
            board,
            (float(row["X mm"]), float(row["Y mm"])),
            f"capacitor-{index}",
        )
    for index, at in enumerate(HANDOFF_VIAS):
        add_via(board, at, f"handoff-{index}")

    for index, (reference, polygon) in enumerate(BOTTOM_ZONES.items()):
        add_zone(
            board,
            NET_NAME,
            pcbnew.B_Cu,
            polygon,
            f"PD_PPHV_BOTTOM_{reference}",
            20 + index,
        )
    add_zone(board, NET_NAME, pcbnew.In3_Cu, L4_ZONE, "PD_PPHV_L4_LOCAL", 20)
    add_zone(board, NET_NAME, pcbnew.F_Cu, TOP_ZONE, "PD_PPHV_TOP_HANDOFF", 20)

    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.GetTitleBlock().SetRevision("1.8-pd-pphv-plane-trial")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    connected_refs = validate(saved, generated_uuids)
    write_reports(rows, connected_refs)
    return len(connected_refs)


def main() -> None:
    count = generate()
    print(f"PASS: generated local PPHV plane; connected {count} protected-output references")


if __name__ == "__main__":
    main()
