#!/usr/bin/env python3
"""Generate a TPS25751A exposed-pad thermal-via feasibility trial."""

from __future__ import annotations

import csv
from pathlib import Path

import pcbnew

from generate_bga_escape_trial import write_project
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT


INPUT = ROOT / "layout" / "aruvix-ecp5-reva-working.kicad_pcb"
OUTPUT = ROOT / "routing" / "aruvix-ecp5-pd-thermal-via-trial.kicad_pcb"
CSV_REPORT = ROOT / "routing" / "pd-thermal-via-trial.csv"
REPORT = ROOT / "routing" / "pd-thermal-via-trial.md"

VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
CLEARANCE = 0.15
ARRAYS = {
    "GND": {
        "pad": "39",
        "positions": tuple(
            (x, y)
            for y in (93.25, 94.00, 94.75)
            for x in (110.25, 111.00, 111.75)
        ),
        "zone": ((109.60, 92.60), (112.35, 92.60), (112.35, 95.40), (109.60, 95.40)),
    },
    "PD_INTERNAL_DRAIN": {
        "pad": "40",
        "positions": tuple(
            (x, y)
            for y in (93.25, 94.00, 94.75)
            for x in (113.15, 113.90)
        ),
        "zone": ((112.85, 92.60), (114.20, 92.60), (114.20, 95.40), (112.85, 95.40)),
    },
}


def largest_pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if not matches:
        raise ValueError(f"{footprint.GetReference()} is missing pad {number}")
    return max(matches, key=lambda candidate: candidate.GetSize().x * candidate.GetSize().y)


def pad_box(pad: pcbnew.PAD) -> tuple[float, float, float, float]:
    box = pad.GetBoundingBox()
    return (
        pcbnew.ToMM(box.GetX()),
        pcbnew.ToMM(box.GetY()),
        pcbnew.ToMM(box.GetRight()),
        pcbnew.ToMM(box.GetBottom()),
    )


def add_via(
    board: pcbnew.BOARD,
    net_name: str,
    at: tuple[float, float],
    index: int,
) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet(net_name))
    via.SetLocked(True)
    set_uuid(via, f"pd-thermal/{net_name}/via-{index}")
    board.Add(via)
    return via


def add_zone(board: pcbnew.BOARD, net_name: str, polygon: tuple, index: int) -> None:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(board.FindNet(net_name))
    zone.SetZoneName(f"PD_THERMAL_{net_name}")
    zone.SetLocalClearance(pcbnew.FromMM(CLEARANCE))
    zone.SetAssignedPriority(index + 10)
    zone.SetMinThickness(pcbnew.FromMM(0.10))
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in polygon:
        outline.Append(point(x, y))
    set_uuid(zone, f"pd-thermal/{net_name}/bottom-zone")
    board.Add(zone)


def validate(
    board: pcbnew.BOARD,
    generated_uuids: set[str],
) -> list[dict[str, str]]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u9 = footprints["U9"]
    generated_vias = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA)
        and item.m_Uuid.AsString() in generated_uuids
    ]
    if len(generated_vias) != 15:
        raise ValueError(f"PD thermal trial has {len(generated_vias)} vias, expected 15")

    pads = [
        candidate
        for footprint in board.GetFootprints()
        for candidate in footprint.Pads()
        if candidate.GetNetCode() > 0
    ]
    clearance = pcbnew.FromMM(CLEARANCE)
    rows = []
    for net_name, definition in ARRAYS.items():
        exposed_pad = largest_pad(u9, definition["pad"])
        if exposed_pad.GetNetname() != net_name:
            raise ValueError(
                f"U9 exposed pad {definition['pad']} is {exposed_pad.GetNetname()}, "
                f"expected {net_name}"
            )
        box = pad_box(exposed_pad)
        net_vias = [via for via in generated_vias if via.GetNetname() == net_name]
        if len(net_vias) != len(definition["positions"]):
            raise ValueError(f"{net_name} thermal-via count drifted")
        for via in net_vias:
            at = via.GetPosition()
            x = pcbnew.ToMM(at.x)
            y = pcbnew.ToMM(at.y)
            radius = VIA_DIAMETER / 2
            if not (
                box[0] + radius <= x <= box[2] - radius
                and box[1] + radius <= y <= box[3] - radius
            ):
                raise ValueError(f"{net_name} thermal via is outside exposed pad: {x}/{y}")
            shape = via.GetEffectiveShape(pcbnew.B_Cu)
            for candidate in pads:
                if (
                    candidate.GetNetname() == net_name
                    or not candidate.IsOnLayer(pcbnew.B_Cu)
                ):
                    continue
                if shape.Collide(candidate.GetEffectiveShape(pcbnew.B_Cu), clearance):
                    raise ValueError(
                        f"{net_name} thermal via violates clearance to "
                        f"{candidate.GetParentFootprint().GetReference()} pad "
                        f"{candidate.GetNumber()} ({candidate.GetNetname()})"
                    )
            rows.append(
                {
                    "Net": net_name,
                    "U9 pad": definition["pad"],
                    "X mm": f"{x:.3f}",
                    "Y mm": f"{y:.3f}",
                    "Via mm": f"{VIA_DIAMETER:.2f}/{VIA_DRILL:.2f}",
                    "Inside exposed pad": "YES",
                    "Bottom-pad clearance": "PASS",
                }
            )

    zones = {
        zone.GetZoneName(): zone
        for zone in board.Zones()
        if zone.GetZoneName().startswith("PD_THERMAL_")
    }
    if set(zones) != {"PD_THERMAL_GND", "PD_THERMAL_PD_INTERNAL_DRAIN"}:
        raise ValueError("PD thermal bottom-zone set drifted")
    if zones["PD_THERMAL_GND"].GetNetname() != "GND":
        raise ValueError("PD GND thermal zone net drifted")
    if zones["PD_THERMAL_PD_INTERNAL_DRAIN"].GetNetname() != "PD_INTERNAL_DRAIN":
        raise ValueError("PD DRAIN thermal zone net drifted")
    return rows


def write_reports(rows: list[dict[str, str]]) -> None:
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    REPORT.write_text(
        "\n".join(
            [
                "# TPS25751A exposed-pad thermal-via trial",
                "",
                "Status: generated geometry feasibility trial; not fabrication approved.",
                "",
                "- U9 GND exposed-pad vias: 9",
                "- U9 DRAIN exposed-pad vias: 6",
                f"- Via geometry: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                "- Bottom copper regions: separate GND and PD_INTERNAL_DRAIN",
                f"- Different-net bottom-pad clearance: {CLEARANCE:.2f} mm PASS",
                "",
                "All via lands remain inside their corresponding U9 exposed-pad",
                "boundary. DRAIN stays electrically separate from GND and receives",
                "its own bottom copper region, as required by TI's layout guidance.",
                "",
                "## Blocking review",
                "",
                "- Confirm paste-window and tenting strategy with the assembler.",
                "- Expand and thermally review the bottom DRAIN copper region.",
                "- Complete the PPHV plane and C140/C141/C142 connections.",
                "- Run KiCad DRC and inspect filled copper before promotion.",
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
    for zone_index, (net_name, definition) in enumerate(ARRAYS.items()):
        for via_index, at in enumerate(definition["positions"]):
            add_via(board, net_name, at, via_index)
        add_zone(board, net_name, definition["zone"], zone_index)
    generated_uuids = {
        item.m_Uuid.AsString()
        for item in board.GetTracks()
        if item.m_Uuid.AsString() not in original_uuids
    }
    board.GetTitleBlock().SetRevision("1.8-pd-thermal-via-trial")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    saved = pcbnew.LoadBoard(str(OUTPUT))
    rows = validate(saved, generated_uuids)
    write_reports(rows)
    return len(rows)


def main() -> None:
    count = generate()
    print(f"PASS: generated and validated {count} TPS25751A thermal vias")


if __name__ == "__main__":
    main()
