#!/usr/bin/env python3
"""Audit off-pad PPHV via access around the current TPS25751A capacitors."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pcbnew

from generate_placement_board import point
from generate_placement_manifest import ROOT
from generate_regulator_layout_trial import distance_to_segment


INPUT = ROOT / "routing" / "aruvix-ecp5-pd-thermal-via-trial.kicad_pcb"
CSV_REPORT = ROOT / "placement" / "pd-pphv-via-candidates.csv"
REPORT = ROOT / "placement" / "pd-pphv-escape-feasibility.md"

NET_NAME = "+5V_PROTECTED"
REFERENCES = ("C140", "C141", "C142")
GRID = 0.25
SEARCH_RADIUS = 2.0
TRACK_WIDTH = 0.30
VIA_DIAMETER = 0.45
VIA_DRILL = 0.25
CLEARANCE = 0.15
MIN_CENTER_SPACING = 0.80
THERMAL_REGIONS = (
    (109.60, 92.60, 112.35, 95.40, "GND thermal region"),
    (112.85, 92.60, 114.20, 95.40, "DRAIN thermal region"),
)


def pad(footprint: pcbnew.FOOTPRINT, number: str) -> pcbnew.PAD:
    matches = [candidate for candidate in footprint.Pads() if candidate.GetNumber() == number]
    if len(matches) != 1:
        raise ValueError(
            f"{footprint.GetReference()} pad {number} count is {len(matches)}, expected 1"
        )
    return matches[0]


def pad_position(candidate: pcbnew.PAD) -> tuple[float, float]:
    at = candidate.GetPosition()
    return (pcbnew.ToMM(at.x), pcbnew.ToMM(at.y))


def candidate_via(board: pcbnew.BOARD, at: tuple[float, float]) -> pcbnew.PCB_VIA:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*at))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet(NET_NAME))
    return via


def candidate_track(
    board: pcbnew.BOARD,
    start: tuple[float, float],
    end: tuple[float, float],
) -> pcbnew.PCB_TRACK:
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(TRACK_WIDTH))
    track.SetLayer(pcbnew.B_Cu)
    track.SetNet(board.FindNet(NET_NAME))
    return track


def in_thermal_region(at: tuple[float, float]):
    radius = VIA_DIAMETER / 2 + CLEARANCE
    for left, top, right, bottom, name in THERMAL_REGIONS:
        if (
            left - radius <= at[0] <= right + radius
            and top - radius <= at[1] <= bottom + radius
        ):
            return name
    return None


def grid_values(center: float) -> list[float]:
    first = math.floor((center - SEARCH_RADIUS) / GRID) * GRID
    count = int(math.ceil(SEARCH_RADIUS * 2 / GRID)) + 1
    return [round(first + index * GRID, 3) for index in range(count)]


def footprint_box(footprint: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    box = footprint.GetBoundingBox(False, False)
    return (
        pcbnew.ToMM(box.GetX()),
        pcbnew.ToMM(box.GetY()),
        pcbnew.ToMM(box.GetRight()),
        pcbnew.ToMM(box.GetBottom()),
    )


def inside_component_envelope(
    at: tuple[float, float],
    boxes: list[tuple[float, float, float, float]],
) -> bool:
    margin = VIA_DIAMETER / 2
    return any(
        left - margin <= at[0] <= right + margin
        and top - margin <= at[1] <= bottom + margin
        for left, top, right, bottom in boxes
    )


def legal_candidates(board: pcbnew.BOARD) -> list[dict]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    all_pads = [
        candidate
        for footprint in board.GetFootprints()
        for candidate in footprint.Pads()
        if candidate.GetNetCode() > 0
    ]
    all_vias = [
        item
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetCode() > 0
    ]
    component_boxes = [footprint_box(footprint) for footprint in board.GetFootprints()]
    clearance = pcbnew.FromMM(CLEARANCE)
    rows = []
    seen = set()
    for reference in REFERENCES:
        source_pad = pad(footprints[reference], "1")
        if source_pad.GetNetname() != NET_NAME:
            raise ValueError(f"{reference} pad 1 is not {NET_NAME}")
        source = pad_position(source_pad)
        for x in grid_values(source[0]):
            for y in grid_values(source[1]):
                at = (x, y)
                if at in seen or math.dist(source, at) > SEARCH_RADIUS + 1e-6:
                    continue
                seen.add(at)
                if in_thermal_region(at):
                    continue
                if inside_component_envelope(at, component_boxes):
                    continue
                via = candidate_via(board, at)
                via_shapes = {
                    layer: via.GetEffectiveShape(layer)
                    for layer in (pcbnew.F_Cu, pcbnew.B_Cu)
                }
                collision = False
                nearest_clearance = math.inf
                for other_pad in all_pads:
                    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                        if not other_pad.IsOnLayer(layer):
                            continue
                        shape = other_pad.GetEffectiveShape(layer)
                        if via_shapes[layer].Collide(shape, clearance):
                            collision = True
                            break
                    if collision:
                        break
                    other_at = pad_position(other_pad)
                    nearest_clearance = min(
                        nearest_clearance,
                        math.dist(at, other_at),
                    )
                if collision:
                    continue
                for other_via in all_vias:
                    if via_shapes[pcbnew.B_Cu].Collide(
                        other_via.GetEffectiveShape(pcbnew.B_Cu), clearance
                    ):
                        collision = True
                        break
                    nearest_clearance = min(
                        nearest_clearance,
                        math.dist(at, pad_position(other_via)),
                    )
                if collision:
                    continue

                track = candidate_track(board, source, at)
                track_shape = track.GetEffectiveShape(pcbnew.B_Cu)
                for other_pad in all_pads:
                    if (
                        other_pad.GetNetname() == NET_NAME
                        or not other_pad.IsOnLayer(pcbnew.B_Cu)
                    ):
                        continue
                    if track_shape.Collide(
                        other_pad.GetEffectiveShape(pcbnew.B_Cu), clearance
                    ):
                        collision = True
                        break
                if collision:
                    continue
                for other_via in all_vias:
                    if other_via.GetNetname() == NET_NAME:
                        continue
                    required = (
                        pcbnew.ToMM(other_via.GetWidth(pcbnew.B_Cu)) / 2
                        + TRACK_WIDTH / 2
                        + CLEARANCE
                    )
                    other_at = pad_position(other_via)
                    if distance_to_segment(other_at, source, at) + 1e-6 < required:
                        collision = True
                        break
                if collision:
                    continue
                rows.append(
                    {
                        "Nearest capacitor": reference,
                        "X mm": x,
                        "Y mm": y,
                        "Pad-to-via mm": math.dist(source, at),
                        "Nearest center distance mm": nearest_clearance,
                    }
                )
    return rows


def select_six(rows: list[dict]) -> list[dict]:
    selected = []
    for row in sorted(
        rows,
        key=lambda candidate: (
            -candidate["Nearest center distance mm"],
            candidate["Pad-to-via mm"],
        ),
    ):
        at = (row["X mm"], row["Y mm"])
        if all(
            math.dist(at, (other["X mm"], other["Y mm"]))
            >= MIN_CENTER_SPACING - 1e-6
            for other in selected
        ):
            selected.append(row)
        if len(selected) == 6:
            return selected
    return selected


def write_reports(rows: list[dict], selected: list[dict]) -> None:
    selected_sites = {(row["X mm"], row["Y mm"]) for row in selected}
    output_rows = []
    for row in sorted(rows, key=lambda item: (item["Y mm"], item["X mm"])):
        output_rows.append(
            {
                "Nearest capacitor": row["Nearest capacitor"],
                "X mm": f"{row['X mm']:.3f}",
                "Y mm": f"{row['Y mm']:.3f}",
                "Pad-to-via mm": f"{row['Pad-to-via mm']:.3f}",
                "Nearest center distance mm": f"{row['Nearest center distance mm']:.3f}",
                "Selected": "YES" if (row["X mm"], row["Y mm"]) in selected_sites else "NO",
            }
        )
    CSV_REPORT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_REPORT.open("w", newline="", encoding="ascii") as target:
        writer = csv.DictWriter(target, fieldnames=list(output_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(output_rows)
    status = "PASS" if len(selected) == 6 else "BLOCKED"
    REPORT.write_text(
        "\n".join(
            [
                "# TPS25751A PPHV escape feasibility",
                "",
                f"Result: **{status}**.",
                "",
                f"- Legal off-pad candidates: {len(rows)}",
                f"- Non-overlapping selected candidates: {len(selected)}/6",
                f"- Candidate via: {VIA_DIAMETER:.2f}/{VIA_DRILL:.2f} mm",
                f"- Candidate trace width: {TRACK_WIDTH:.2f} mm",
                f"- Different-net clearance: {CLEARANCE:.2f} mm",
                f"- Minimum selected center spacing: {MIN_CENTER_SPACING:.2f} mm",
                "",
                "The search uses the current C140/C141/C142 placement and excludes",
                "the new U9 GND and PD_INTERNAL_DRAIN thermal regions. Candidates are",
                "off-pad through vias with a direct B.Cu path to a protected-output",
                "capacitor pad and no detected pad/via collision.",
                "",
                "Passing this search only proves local escape-site geometry. TI still",
                "requires a PPHV plane, at least six vias per layer change, close",
                "decoupling, filled-copper inspection, and fabricator review.",
                "",
            ]
        ),
        encoding="ascii",
    )


def main() -> None:
    board = pcbnew.LoadBoard(str(INPUT))
    rows = legal_candidates(board)
    if not rows:
        raise ValueError("PPHV escape search found no legal candidates")
    selected = select_six(rows)
    write_reports(rows, selected)
    print(
        f"{('PASS' if len(selected) == 6 else 'BLOCKED')}: "
        f"selected {len(selected)}/6 PPHV escape vias from {len(rows)} candidates"
    )


if __name__ == "__main__":
    main()
