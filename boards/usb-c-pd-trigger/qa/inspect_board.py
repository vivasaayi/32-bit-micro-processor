#!/usr/bin/env python3
"""Emit a UUID-independent semantic manifest for the PD-trigger PCB.

Run this with KiCad's bundled Python interpreter. Cached zone-fill polygons and
KiCad UUIDs are deliberately omitted; the manifest records design intent that
is useful for repeatable QA: fields, placement, pad nets, routes, vias, zones,
layer count, and board dimensions.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pcbnew


QA = Path(__file__).resolve().parent
BOARD_ROOT = QA.parent
KICAD_FOOTPRINTS = Path(
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
)


def mm(value: int) -> float:
    return round(pcbnew.ToMM(value), 6)


def xy(vector: pcbnew.VECTOR2I) -> list[float]:
    return [mm(vector.x), mm(vector.y)]


def footprint_manifest(footprint: pcbnew.FOOTPRINT, *, relative: bool = False) -> dict:
    origin = footprint.GetPosition()
    fpid = footprint.GetFPID()
    nickname = str(fpid.GetLibNickname())
    item_name = str(fpid.GetLibItemName())
    pads = []
    for pad in footprint.Pads():
        position = pad.GetFPRelativePosition() if relative else pad.GetPosition()
        pads.append(
            {
                "number": pad.GetNumber(),
                "position_mm": xy(position),
                "size_mm": [mm(pad.GetSizeX()), mm(pad.GetSizeY())],
                "drill_mm": [mm(pad.GetDrillSizeX()), mm(pad.GetDrillSizeY())],
                "shape": int(pad.GetShape()),
                "net": "" if relative else pad.GetNetname(),
            }
        )
    pads.sort(key=lambda item: (item["number"], item["position_mm"], item["size_mm"]))
    fields = {
        field.GetName(): field.GetText()
        for field in footprint.GetFields()
        if field.GetText()
    }
    return {
        "reference": footprint.GetReference(),
        "value": footprint.GetValue(),
        "fpid": f"{nickname}:{item_name}" if nickname else item_name,
        "position_mm": [0.0, 0.0] if relative else xy(origin),
        "rotation_deg": round(footprint.GetOrientationDegrees(), 6),
        "dnp": bool(footprint.IsDNP()),
        "attributes": int(footprint.GetAttributes()),
        "fields": dict(sorted(fields.items())),
        "pads": pads,
    }


def library_footprint(lib: Path, name: str) -> dict:
    footprint = pcbnew.FootprintLoad(str(lib), name)
    if footprint is None:
        raise RuntimeError(f"Could not load {lib.name}:{name}")
    return footprint_manifest(footprint, relative=True)


def zone_manifest(board: pcbnew.BOARD, zone: pcbnew.ZONE) -> dict:
    outlines: list[list[list[float]]] = []
    polygon = zone.Outline()
    for outline_index in range(polygon.OutlineCount()):
        outline = polygon.COutline(outline_index)
        outlines.append([xy(outline.CPoint(i)) for i in range(outline.PointCount())])
    return {
        "layer": board.GetLayerName(zone.GetLayer()),
        "net": zone.GetNetname(),
        "priority": zone.GetAssignedPriority(),
        "clearance_mm": mm(zone.GetLocalClearance()),
        "outlines_mm": outlines,
    }


def inspect(board_path: Path) -> dict:
    board = pcbnew.LoadBoard(str(board_path))
    footprints = sorted(
        (footprint_manifest(fp) for fp in board.GetFootprints()),
        key=lambda item: item["reference"],
    )

    segments = []
    vias = []
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA):
            vias.append(
                {
                    "net": item.GetNetname(),
                    "position_mm": xy(item.GetPosition()),
                    "diameter_mm": mm(item.GetWidth(item.TopLayer())),
                    "drill_mm": mm(item.GetDrillValue()),
                    "top_layer": board.GetLayerName(item.TopLayer()),
                    "bottom_layer": board.GetLayerName(item.BottomLayer()),
                }
            )
        else:
            start, end = xy(item.GetStart()), xy(item.GetEnd())
            if end < start:
                start, end = end, start
            segments.append(
                {
                    "net": item.GetNetname(),
                    "layer": item.GetLayerName(),
                    "start_mm": start,
                    "end_mm": end,
                    "width_mm": mm(item.GetWidth()),
                }
            )
    segments.sort(key=lambda item: (item["net"], item["layer"], item["start_mm"], item["end_mm"]))
    vias.sort(key=lambda item: (item["net"], item["position_mm"], item["drill_mm"]))

    zones = sorted(
        (zone_manifest(board, zone) for zone in board.Zones()),
        key=lambda item: (item["net"], item["layer"], item["outlines_mm"]),
    )

    edge_points: list[list[float]] = []
    edge_segments = 0
    for drawing in board.GetDrawings():
        if isinstance(drawing, pcbnew.PCB_SHAPE) and drawing.GetLayer() == pcbnew.Edge_Cuts:
            edge_segments += 1
            edge_points.extend((xy(drawing.GetStart()), xy(drawing.GetEnd())))
    if not edge_points:
        raise RuntimeError("PCB has no Edge.Cuts geometry")
    xs = [point[0] for point in edge_points]
    ys = [point[1] for point in edge_points]
    dimensions = {
        "left_mm": min(xs),
        "right_mm": max(xs),
        "top_mm": min(ys),
        "bottom_mm": max(ys),
        "width_mm": round(max(xs) - min(xs), 6),
        "height_mm": round(max(ys) - min(ys), 6),
        "edge_segments": edge_segments,
    }

    nets = sorted(str(name) for name in board.GetNetInfo().NetsByName() if str(name))
    manifest = {
        "board": {
            "title": board.GetTitleBlock().GetTitle(),
            "revision": board.GetTitleBlock().GetRevision(),
            "copper_layers": board.GetCopperLayerCount(),
            "dimensions": dimensions,
            "nets": nets,
            "footprints": footprints,
            "segments": segments,
            "vias": vias,
            "zones": zones,
        },
        "library_footprints": {
            "USB4105": library_footprint(
                KICAD_FOOTPRINTS / "Connector_USB.pretty",
                "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
            ),
            "TPS259470_RPW": library_footprint(
                BOARD_ROOT / "AruviX_PD_Trigger.pretty",
                "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm",
            ),
            "TVS2200_DRV": library_footprint(
                KICAD_FOOTPRINTS / "Package_SON.pretty",
                "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
            ),
        },
    }
    manifest["metrics"] = {
        "footprints": len(footprints),
        "dnp_footprints": sum(1 for fp in footprints if fp["dnp"]),
        "nets": len(nets),
        "track_segments": len(segments),
        "vias": len(vias),
        "zones": len(zones),
    }
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--output", "-o", type=Path)
    args = parser.parse_args()
    data = inspect(args.board.resolve())
    output = json.dumps(data, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
