#!/usr/bin/env python3
"""Generate the canonical rev-A working PCB from validated layout trials."""

from __future__ import annotations

import csv
import json
import math
import re

import pcbnew

from generate_bga_escape_trial import (
    DOGBONE_DRILL,
    DOGBONE_WIDTH,
    U1_LAND_DIAMETER,
    add_track,
    add_via,
    bottom_pad_conflicts,
    write_project,
)
from generate_placement_board import point, set_uuid
from generate_placement_manifest import ROOT
from generate_regulator_layout_trial import (
    apply_regulator_layout,
    validate_regulator_layout,
)
from generate_provisional_placement import (
    BALL_MAP,
    CONTROLLED_PAIR_EGRESS,
    DOGBONE_CLEARANCE,
    DOGBONE_VIA_DIAMETER,
    controlled_pair_sites,
    power_dogbone_sites,
)


INPUT = ROOT / "routing" / "aruvix-ecp5-power-escape-trial.kicad_pcb"
OUTPUT = ROOT / "layout" / "aruvix-ecp5-reva-working.kicad_pcb"
REPORT = ROOT / "layout" / "working-layout-report.md"
CSV_REPORT = ROOT / "layout" / "controlled-pair-egress.csv"
PLANE_REGIONS = ROOT / "layout" / "provisional-plane-regions.json"
PLANE_REPORT = ROOT / "layout" / "plane-region-coverage.csv"
CORRIDOR_REPORT = ROOT / "layout" / "controlled-pair-corridor-audit.csv"
PAIR_ROUTES = ROOT / "routing" / "controlled-pair-local-routes.json"
LOCAL_ROUTE_REPORT = ROOT / "layout" / "controlled-pair-local-routes.csv"
LOCAL_LENGTH_REPORT = ROOT / "layout" / "controlled-pair-local-lengths.csv"
HDMI_LANE_BANK = ROOT / "placement" / "hdmi-lane-bank.json"
HDMI_BANK_REPORT = ROOT / "layout" / "hdmi-lane-bank.csv"
HDMI_ROUTE_PROFILE = ROOT / "routing" / "hdmi-connector-route-profile.json"
HDMI_ROUTE_REPORT = ROOT / "layout" / "hdmi-connector-routes.csv"
HDMI_TRANSITION_REPORT = ROOT / "layout" / "hdmi-transition-vias.csv"
HDMI_LENGTH_BUDGET = ROOT / "layout" / "hdmi-route-length-budget.csv"
HDMI_FPGA_ROUTES = ROOT / "routing" / "hdmi-fpga-side-routes.json"
HDMI_FPGA_ROUTE_REPORT = ROOT / "layout" / "hdmi-fpga-side-routes.csv"
HDMI_FPGA_LENGTH_REPORT = ROOT / "layout" / "hdmi-fpga-side-lengths.csv"
SFP_TX_ROUTE = ROOT / "routing" / "sfp-tx-route.json"
SFP_TX_ROUTE_REPORT = ROOT / "layout" / "sfp-tx-route.csv"
SFP_TX_LENGTH_REPORT = ROOT / "layout" / "sfp-tx-lengths.csv"
DECOUPLING_AUDIT_REPORT = ROOT / "layout" / "fpga-decoupling-via-audit.csv"
P0_DECOUPLING_PROFILE = ROOT / "placement" / "fpga-decoupling-cluster-plan.csv"
P0_VCCAUX_FEED = ROOT / "routing" / "p0-vccaaux-feed-trial.csv"
EXPECTED_INPUT_VIAS = 285
EXPECTED_INPUT_SEGMENTS = 290
CORRIDOR_CLEARANCE = 0.415
CORRIDOR_LIMITS = {
    "N": (None, 101.8),
    "S": (None, 128.2),
    "W": (136.8, None),
    "E": (163.2, None),
}
CORRIDOR_RECOMMENDATIONS = {
    "HDMI_D0": "W",
    "HDMI_D1": "N",
    "HDMI_D2": "W",
    "HDMI_CLK": "W",
    "SFP_TX": "S",
}
DECOUPLING_TARGET_MAX_MM = 2.0
DECOUPLING_REVIEW_MAX_MM = 3.0
P0_DECOUPLING_COUNT = 57
P0_DECOUPLING_TRACK_WIDTH = 0.20
P0_DECOUPLING_VIA_DIAMETER = 0.45
P0_DECOUPLING_VIA_DRILL = 0.20
REGULATOR_LOCAL_TRACK_COUNT = 64
REGULATOR_LOCAL_VIA_COUNT = 21
U1_ENVELOPE_3D_MODEL = (
    "${KICAD10_3DMODEL_DIR}/Package_BGA.3dshapes/"
    "FCPBGA-780_23x23mm_Layout28x28_P0.8mm.step"
)
P0_MODEL_OVERRIDES = {
    "J1": "${KIPRJMOD}/../AruviX_ECP5.3dshapes/SFP_Cage_Envelope_50x14.5x10.4mm.wrl",
    "J5": "${KICAD10_3DMODEL_DIR}/Connector_Card.3dshapes/microSD_HC_Hirose_DM3D-SF.step",
    "J6": "${KICAD10_3DMODEL_DIR}/Connector_USB.3dshapes/USB_A_Molex_67643_Horizontal.step",
    "L1": "${KICAD10_3DMODEL_DIR}/Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step",
    "L2": "${KICAD10_3DMODEL_DIR}/Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step",
    "L3": "${KICAD10_3DMODEL_DIR}/Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step",
    "U9": "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/QFN-38-1EP_4x6mm_P0.4mm_EP2.65x4.65mm.step",
    "Y1": "${KICAD10_3DMODEL_DIR}/Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step",
    "Y3": "${KICAD10_3DMODEL_DIR}/Oscillator.3dshapes/Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm.step",
}


def pair_definitions() -> list[dict]:
    source = json.loads(CONTROLLED_PAIR_EGRESS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported controlled-pair egress schema")
    return source.get("pairs", [])


def plane_definitions() -> dict:
    source = json.loads(PLANE_REGIONS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported provisional plane-region schema")
    return source


def local_route_definitions() -> dict:
    source = json.loads(PAIR_ROUTES.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported controlled-pair local-route schema")
    return source


def hdmi_lane_bank_definition() -> dict:
    source = json.loads(HDMI_LANE_BANK.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported HDMI lane-bank schema")
    return source


def hdmi_route_profile() -> dict:
    source = json.loads(HDMI_ROUTE_PROFILE.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported HDMI connector-route schema")
    return source


def hdmi_fpga_route_definitions() -> dict:
    source = json.loads(HDMI_FPGA_ROUTES.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported HDMI FPGA-side route schema")
    return source


def sfp_tx_route_definition() -> dict:
    source = json.loads(SFP_TX_ROUTE.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported SFP TX route schema")
    return source


def p0_decoupling_profile() -> list[dict[str, str]]:
    with P0_DECOUPLING_PROFILE.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    references = [row["Reference"] for row in rows]
    if len(rows) != P0_DECOUPLING_COUNT or len(set(references)) != len(rows):
        raise ValueError("P0 decoupling profile must contain 57 unique references")
    if {row["Rail"] for row in rows} != {"+1V2", "+2V5", "+3V3"}:
        raise ValueError("P0 decoupling profile rail set drifted")
    return rows


def p0_vccaaux_feed_profile() -> list[dict[str, str]]:
    with P0_VCCAUX_FEED.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    if len(rows) != 80:
        raise ValueError(f"P0 +2V5 feed profile has {len(rows)} segments, expected 80")
    if {row["Layer"] for row in rows} != {"In3.Cu"}:
        raise ValueError("P0 +2V5 feed must remain entirely on L4")
    if {row["Width mm"] for row in rows} != {"0.10"}:
        raise ValueError("P0 +2V5 feed width drifted")
    return rows


def footprint_box(footprint: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    box = footprint.GetBoundingBox(False, False)
    return (
        pcbnew.ToMM(box.GetX()),
        pcbnew.ToMM(box.GetY()),
        pcbnew.ToMM(box.GetRight()),
        pcbnew.ToMM(box.GetBottom()),
    )


def ensure_u1_envelope_model(footprint: pcbnew.FOOTPRINT) -> None:
    models = footprint.Models()
    if any(model.m_Filename == U1_ENVELOPE_3D_MODEL for model in models):
        return
    model = pcbnew.FP_3DMODEL()
    model.m_Filename = U1_ENVELOPE_3D_MODEL
    models.append(model)


def apply_p0_model_overrides(footprints: dict[str, pcbnew.FOOTPRINT]) -> None:
    for reference, filename in P0_MODEL_OVERRIDES.items():
        footprint = footprints[reference]
        models = footprint.Models()
        if len(models) != 1:
            raise ValueError(f"{reference} must have exactly one 3D model slot")
        model = models[0]
        model.m_Filename = filename
        if reference == "U9":
            model.m_Rotation.z = 90.0
        models[0] = model


def apply_p0_decoupling_profile(board: pcbnew.BOARD) -> list[dict[str, str]]:
    rows = p0_decoupling_profile()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    for row in rows:
        reference = row["Reference"]
        footprint = footprints[reference]
        if str(footprint.GetFPID().GetLibItemName()) != "C_0201_0603Metric":
            raise ValueError(f"{reference} must use the P0 0201 footprint")
        position = point(float(row["X mm"]), float(row["Y mm"]))
        footprint.SetPosition(position)
        if footprint.GetLayer() != pcbnew.B_Cu:
            footprint.Flip(position, False)
        footprint.SetOrientationDegrees(float(row["Rotation deg"]))
        footprint.SetLocked(True)

        pads = {pad.GetNumber(): pad for pad in footprint.Pads() if pad.GetNumber()}
        expected_nets = {"1": row["Rail"], "2": "GND"}
        actual_nets = {number: pad.GetNetname() for number, pad in pads.items()}
        if actual_nets != expected_nets:
            raise ValueError(f"{reference} P0 pad nets do not match: {actual_nets}")
        for pad_number, via_x_key, via_y_key in (
            ("1", "Rail via X mm", "Rail via Y mm"),
            ("2", "Ground via X mm", "Ground via Y mm"),
        ):
            pad = pads[pad_number]
            via_position = point(float(row[via_x_key]), float(row[via_y_key]))
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(pad.GetPosition())
            track.SetEnd(via_position)
            track.SetWidth(pcbnew.FromMM(P0_DECOUPLING_TRACK_WIDTH))
            track.SetLayer(pcbnew.B_Cu)
            track.SetNet(pad.GetNet())
            set_uuid(track, f"p0-decoupling/{reference}/pad{pad_number}/track")
            board.Add(track)

            via = pcbnew.PCB_VIA(board)
            via.SetPosition(via_position)
            via.SetWidth(pcbnew.FromMM(P0_DECOUPLING_VIA_DIAMETER))
            via.SetDrill(pcbnew.FromMM(P0_DECOUPLING_VIA_DRILL))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNet(pad.GetNet())
            set_uuid(via, f"p0-decoupling/{reference}/pad{pad_number}/via")
            board.Add(via)
    return rows


def add_p0_vccaaux_feed(board: pcbnew.BOARD) -> list[dict[str, str]]:
    rows = p0_vccaaux_feed_profile()
    net = board.FindNet("+2V5")
    for index, row in enumerate(rows):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(float(row["Start X mm"]), float(row["Start Y mm"])))
        track.SetEnd(point(float(row["End X mm"]), float(row["End Y mm"])))
        track.SetWidth(pcbnew.FromMM(float(row["Width mm"])))
        track.SetLayer(pcbnew.In3_Cu)
        track.SetNet(net)
        set_uuid(track, f"p0-vccaaux/{index:03d}")
        board.Add(track)
    validate_p0_vccaaux_feed(board, rows)
    return rows


def validate_p0_vccaaux_feed(
    board: pcbnew.BOARD, rows: list[dict[str, str]]
) -> None:
    def coordinate(row: dict[str, str], prefix: str) -> tuple[float, float]:
        return (
            round(float(row[f"{prefix} X mm"]), 3),
            round(float(row[f"{prefix} Y mm"]), 3),
        )

    adjacency: dict[tuple[float, float], set[tuple[float, float]]] = {}
    segments = []
    for row in rows:
        start = coordinate(row, "Start")
        end = coordinate(row, "End")
        segments.append((start, end))
        adjacency.setdefault(start, set()).add(end)
        adjacency.setdefault(end, set()).add(start)
    nodes = tuple(adjacency)
    for start, end in segments:
        for node in nodes:
            if node in {start, end}:
                continue
            if distance_to_segment(node, start, end) <= 1e-6:
                adjacency[start].add(node)
                adjacency[end].add(node)
                adjacency[node].update({start, end})
    visited = set()
    pending = [next(iter(adjacency))]
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        pending.extend(adjacency[current] - visited)
    if visited != adjacency.keys():
        raise ValueError("P0 +2V5 feed profile is not one connected tree")

    endpoint_vias = {
        (
            round(pcbnew.ToMM(item.GetPosition().x), 3),
            round(pcbnew.ToMM(item.GetPosition().y), 3),
        )
        for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA)
        and item.GetNetname() == "+2V5"
        and 130.0 < pcbnew.ToMM(item.GetPosition().x) < 160.0
        and 100.0 < pcbnew.ToMM(item.GetPosition().y) < 130.0
    }
    if len(endpoint_vias) != 18 or not endpoint_vias <= adjacency.keys():
        raise ValueError("P0 +2V5 feed does not terminate at all 18 expected vias")

    obstacles = [
        item for item in board.GetTracks()
        if isinstance(item, pcbnew.PCB_VIA) and item.GetNetname() != "+2V5"
    ]
    required_extra = 0.10 + 0.10 / 2
    for row in rows:
        start = coordinate(row, "Start")
        end = coordinate(row, "End")
        for via in obstacles:
            via_position = (
                pcbnew.ToMM(via.GetPosition().x),
                pcbnew.ToMM(via.GetPosition().y),
            )
            required = pcbnew.ToMM(via.GetWidth(pcbnew.In3_Cu)) / 2 + required_extra
            if distance_to_segment(via_position, start, end) + 1e-6 < required:
                raise ValueError(
                    f"P0 +2V5 feed violates clearance to {via.GetNetname()} via"
                )


def validate_p0_model_overrides(footprints: dict[str, pcbnew.FOOTPRINT]) -> None:
    for reference, filename in P0_MODEL_OVERRIDES.items():
        models = footprints[reference].Models()
        if len(models) != 1 or models[0].m_Filename != filename:
            raise ValueError(f"{reference} P0 3D model override did not persist")


def boxes_overlap(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> bool:
    return not (
        first[2] <= second[0]
        or second[2] <= first[0]
        or first[3] <= second[1]
        or second[3] <= first[1]
    )


def validate_hdmi_lane_bank(board: pcbnew.BOARD) -> list[dict[str, str]]:
    definition = hdmi_lane_bank_definition()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    item_references = [item["reference"] for item in definition["items"]]
    if len(item_references) != len(set(item_references)):
        raise ValueError("HDMI lane-bank placement repeats a reference")
    moved = set(item_references)
    for item in definition["items"]:
        footprint = footprints.get(item["reference"])
        if footprint is None:
            raise ValueError(f"HDMI lane-bank reference is missing: {item['reference']}")
        position = footprint.GetPosition()
        actual_position = (
            round(pcbnew.ToMM(position.x), 3),
            round(pcbnew.ToMM(position.y), 3),
        )
        expected_position = tuple(item["position_mm"])
        if actual_position != expected_position:
            raise ValueError(
                f"HDMI lane-bank reference {item['reference']} is at "
                f"{actual_position}, expected {expected_position}"
            )
        if not math.isclose(
            footprint.GetOrientationDegrees() % 360.0,
            item["rotation_deg"] % 360.0,
            abs_tol=1e-6,
        ):
            raise ValueError(f"HDMI lane-bank rotation drifted: {item['reference']}")
        expected_layer = pcbnew.B_Cu if item.get("side", "F") == "B" else pcbnew.F_Cu
        if footprint.GetLayer() != expected_layer:
            raise ValueError(f"HDMI lane-bank side drifted: {item['reference']}")

    for reference in sorted(moved):
        footprint = footprints[reference]
        box = footprint_box(footprint)
        conflicts = [
            other.GetReference()
            for other in footprints.values()
            if other.GetReference() != reference
            and other.GetLayer() == footprint.GetLayer()
            and boxes_overlap(box, footprint_box(other))
        ]
        if conflicts:
            raise ValueError(
                f"HDMI lane-bank item {reference} overlaps: " + ", ".join(conflicts)
            )

    rows = []
    lane_positions = []
    for lane in definition["lane_order"]:
        suffix = lane["pair"].removeprefix("HDMI_")
        fpga_net = f"HDMI_{suffix}_{lane['polarity']}"
        connector_net = f"HDMI_C_{suffix}{lane['polarity']}"
        capacitor = footprints[lane["capacitor"]]
        esd = footprints[lane["esd"]]
        capacitor_pads = {pad.GetNumber(): pad.GetNetname() for pad in capacitor.Pads()}
        esd_pads = {pad.GetNumber(): pad.GetNetname() for pad in esd.Pads()}
        if capacitor_pads != {"1": fpga_net, "2": connector_net}:
            raise ValueError(f"HDMI lane capacitor nets do not match: {lane['capacitor']}")
        if esd_pads != {"1": "GND", "2": connector_net}:
            raise ValueError(f"HDMI lane ESD nets do not match: {lane['esd']}")
        capacitor_signal_pad = next(
            pad for pad in capacitor.Pads() if pad.GetNumber() == "2"
        )
        esd_signal_pad = next(pad for pad in esd.Pads() if pad.GetNumber() == "2")
        capacitor_x = pcbnew.ToMM(capacitor_signal_pad.GetPosition().x)
        esd_x = pcbnew.ToMM(esd_signal_pad.GetPosition().x)
        if not math.isclose(capacitor_x, esd_x, abs_tol=1e-6):
            raise ValueError(f"HDMI lane is not vertically aligned: {lane['lane']}")
        lane_positions.append(capacitor_x)
        rows.append(
            {
                "Lane": str(lane["lane"]),
                "Pair": lane["pair"],
                "Polarity": lane["polarity"],
                "X mm": f"{capacitor_x:.3f}",
                "Capacitor": lane["capacitor"],
                "ESD": lane["esd"],
                "FPGA-side net": fpga_net,
                "Connector-side net": connector_net,
            }
        )
    if lane_positions != sorted(lane_positions):
        raise ValueError("HDMI lane-bank order is not monotonic")
    for first, second, first_lane, second_lane in zip(
        lane_positions,
        lane_positions[1:],
        definition["lane_order"],
        definition["lane_order"][1:],
    ):
        pitch_key = (
            "intra_pair_pitch_mm"
            if first_lane["pair"] == second_lane["pair"]
            else "inter_pair_pitch_mm"
        )
        if not math.isclose(
            second - first, definition[pitch_key], abs_tol=1e-6
        ):
            raise ValueError(f"HDMI lane-bank pitch does not match {pitch_key}")
    return rows


def apply_hdmi_lane_bank(board: pcbnew.BOARD) -> list[dict[str, str]]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    for item in hdmi_lane_bank_definition()["items"]:
        footprint = footprints[item["reference"]]
        footprint.SetPosition(point(*item["position_mm"]))
        desired_layer = pcbnew.B_Cu if item.get("side", "F") == "B" else pcbnew.F_Cu
        if footprint.GetLayer() != desired_layer:
            footprint.Flip(footprint.GetPosition(), False)
        footprint.SetOrientationDegrees(item["rotation_deg"])
        footprint.SetLocked(True)
    return validate_hdmi_lane_bank(board)


def hdmi_connector_route_segments(board: pcbnew.BOARD) -> list[dict]:
    profile = hdmi_route_profile()
    lane_definition = hdmi_lane_bank_definition()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    j4 = footprints["J4"]
    segments = []
    for lane in lane_definition["lane_order"]:
        suffix = lane["pair"].removeprefix("HDMI_")
        net_name = f"HDMI_C_{suffix}{lane['polarity']}"
        connector_pads = [pad for pad in j4.Pads() if pad.GetNetname() == net_name]
        if len(connector_pads) != 1:
            raise ValueError(f"HDMI connector net has {len(connector_pads)} pads: {net_name}")
        esd = footprints[lane["esd"]]
        capacitor = footprints[lane["capacitor"]]
        esd_pad = next(pad for pad in esd.Pads() if pad.GetNumber() == "2")
        capacitor_pad = next(
            pad for pad in capacitor.Pads() if pad.GetNumber() == "2"
        )
        connector_position = connector_pads[0].GetPosition()
        esd_position = esd_pad.GetPosition()
        capacitor_position = capacitor_pad.GetPosition()
        connector_point = (
            pcbnew.ToMM(connector_position.x),
            pcbnew.ToMM(connector_position.y),
        )
        esd_point = (
            pcbnew.ToMM(esd_position.x),
            pcbnew.ToMM(esd_position.y),
        )
        capacitor_point = (
            pcbnew.ToMM(capacitor_position.x),
            pcbnew.ToMM(capacitor_position.y),
        )
        points = [
            connector_point,
            (connector_point[0], profile["connector_exit_y_mm"]),
            (esd_point[0], profile["fan_y_mm"]),
            esd_point,
            capacitor_point,
        ]
        for index, (start, end) in enumerate(zip(points, points[1:])):
            segments.append(
                {
                    "pair": lane["pair"],
                    "polarity": lane["polarity"],
                    "net": net_name,
                    "layer": profile["layer"],
                    "start": start,
                    "end": end,
                    "index": index,
                }
            )
    return segments


def add_hdmi_connector_routes(board: pcbnew.BOARD) -> list[dict[str, str]]:
    profile = hdmi_route_profile()
    rows = []
    for segment in hdmi_connector_route_segments(board):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*segment["start"]))
        track.SetEnd(point(*segment["end"]))
        track.SetWidth(pcbnew.FromMM(profile["width_mm"]))
        track.SetLayer(board.GetLayerID(segment["layer"]))
        track.SetNet(board.FindNet(segment["net"]))
        set_uuid(
            track,
            f"hdmi-connector/{segment['pair']}/{segment['polarity']}/{segment['index']}",
        )
        board.Add(track)
        rows.append(
            {
                "Pair": segment["pair"],
                "Polarity": segment["polarity"],
                "Net": segment["net"],
                "Layer": segment["layer"],
                "Segment": str(segment["index"] + 1),
                "Start X mm": f"{segment['start'][0]:.3f}",
                "Start Y mm": f"{segment['start'][1]:.3f}",
                "End X mm": f"{segment['end'][0]:.3f}",
                "End Y mm": f"{segment['end'][1]:.3f}",
                "Length mm": f"{math.dist(segment['start'], segment['end']):.3f}",
            }
        )
    return rows


def hdmi_transition_definitions(board: pcbnew.BOARD) -> list[dict]:
    profile = hdmi_route_profile()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    definitions = []
    for lane in hdmi_lane_bank_definition()["lane_order"]:
        suffix = lane["pair"].removeprefix("HDMI_")
        net_name = f"HDMI_{suffix}_{lane['polarity']}"
        capacitor = footprints[lane["capacitor"]]
        capacitor_pad = next(
            pad for pad in capacitor.Pads() if pad.GetNumber() == "1"
        )
        start = (
            pcbnew.ToMM(capacitor_pad.GetPosition().x),
            pcbnew.ToMM(capacitor_pad.GetPosition().y),
        )
        definitions.append(
            {
                "pair": lane["pair"],
                "polarity": lane["polarity"],
                "capacitor": lane["capacitor"],
                "net": net_name,
                "layer": profile["layer"],
                "start": start,
                "via": (start[0], profile["transition_via_y_mm"]),
            }
        )
    return definitions


def add_hdmi_transition_vias(board: pcbnew.BOARD) -> list[dict[str, str]]:
    profile = hdmi_route_profile()
    rows = []
    for definition in hdmi_transition_definitions(board):
        net = board.FindNet(definition["net"])
        if net is None:
            raise ValueError(
                f"HDMI transition references unknown net: {definition['net']}"
            )
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*definition["start"]))
        track.SetEnd(point(*definition["via"]))
        track.SetWidth(pcbnew.FromMM(profile["width_mm"]))
        track.SetLayer(board.GetLayerID(definition["layer"]))
        track.SetNet(net)
        set_uuid(
            track,
            f"hdmi-transition/{definition['pair']}/{definition['polarity']}/track",
        )
        board.Add(track)

        via = pcbnew.PCB_VIA(board)
        via.SetPosition(point(*definition["via"]))
        via.SetWidth(pcbnew.FromMM(profile["transition_via_diameter_mm"]))
        via.SetDrill(pcbnew.FromMM(profile["transition_via_drill_mm"]))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(net)
        set_uuid(
            via,
            f"hdmi-transition/{definition['pair']}/{definition['polarity']}/via",
        )
        board.Add(via)
        rows.append(
            {
                "Pair": definition["pair"],
                "Polarity": definition["polarity"],
                "Capacitor": definition["capacitor"],
                "Net": definition["net"],
                "Layer": definition["layer"],
                "Start X mm": f"{definition['start'][0]:.3f}",
                "Start Y mm": f"{definition['start'][1]:.3f}",
                "Via X mm": f"{definition['via'][0]:.3f}",
                "Via Y mm": f"{definition['via'][1]:.3f}",
                "Track length mm": f"{math.dist(definition['start'], definition['via']):.3f}",
                "Via mm": (
                    f"{profile['transition_via_diameter_mm']:.2f}/"
                    f"{profile['transition_via_drill_mm']:.2f}"
                ),
            }
        )
    return rows


def hdmi_fpga_route_elements(board: pcbnew.BOARD) -> tuple[list[dict], list[dict]]:
    definitions = hdmi_fpga_route_definitions()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1_pads = {pad.GetNumber(): pad for pad in footprints["U1"].Pads()}
    local_endpoints = {}
    for route in local_route_definitions()["routes"]:
        if not route["pair"].startswith("HDMI_"):
            continue
        for conductor in route["conductors"]:
            net_name = u1_pads[conductor["ball"]].GetNetname()
            polarity = "N" if net_name.endswith("_N") else "P"
            local_endpoints[(route["pair"], polarity)] = tuple(
                conductor["points_mm"][-1]
            )
    transition_targets = {
        (definition["pair"], definition["polarity"]): definition["via"]
        for definition in hdmi_transition_definitions(board)
    }
    expected_pairs = {lane["pair"] for lane in hdmi_lane_bank_definition()["lane_order"]}
    actual_pairs = {route["pair"] for route in definitions["routes"]}
    if actual_pairs != expected_pairs:
        raise ValueError("HDMI FPGA-side route pair set does not match the lane bank")

    segments = []
    layer_vias = []
    seen_conductors = set()
    for route in definitions["routes"]:
        if len(route["conductors"]) != 2:
            raise ValueError(f"HDMI FPGA route {route['pair']} must have two conductors")
        for conductor in route["conductors"]:
            key = (route["pair"], conductor["polarity"])
            if key in seen_conductors:
                raise ValueError(f"HDMI FPGA route conductor is repeated: {key}")
            seen_conductors.add(key)
            if conductor["net"] != f"{route['pair']}_{conductor['polarity']}":
                raise ValueError(f"HDMI FPGA route net does not match {key}")
            sections = conductor["sections"]
            if not sections:
                raise ValueError(f"HDMI FPGA route has no sections: {key}")
            first_point = tuple(sections[0]["points_mm"][0])
            if first_point != local_endpoints[key]:
                raise ValueError(f"HDMI FPGA route does not start at local endpoint: {key}")
            final_point = tuple(sections[-1]["points_mm"][-1])
            if final_point != transition_targets[key]:
                raise ValueError(f"HDMI FPGA route does not end at transition via: {key}")
            for section_index, section in enumerate(sections):
                layer = board.GetLayerID(section["layer"])
                if layer == pcbnew.UNDEFINED_LAYER:
                    raise ValueError(
                        f"HDMI FPGA route references unknown layer: {section['layer']}"
                    )
                points = [tuple(position) for position in section["points_mm"]]
                if len(points) < 2:
                    raise ValueError(f"HDMI FPGA route section is too short: {key}")
                if section_index:
                    previous = sections[section_index - 1]
                    joint = tuple(previous["points_mm"][-1])
                    if joint != points[0]:
                        raise ValueError(f"HDMI FPGA route sections are not contiguous: {key}")
                    if previous["layer"] == section["layer"]:
                        raise ValueError(f"redundant HDMI FPGA route layer change: {key}")
                    layer_vias.append(
                        {
                            "pair": route["pair"],
                            "polarity": conductor["polarity"],
                            "net": conductor["net"],
                            "position": joint,
                            "index": section_index - 1,
                        }
                    )
                for segment_index, (start, end) in enumerate(zip(points, points[1:])):
                    if start == end:
                        raise ValueError(f"zero-length HDMI FPGA route segment: {key}")
                    segments.append(
                        {
                            "pair": route["pair"],
                            "polarity": conductor["polarity"],
                            "net": conductor["net"],
                            "layer": section["layer"],
                            "start": start,
                            "end": end,
                            "section": section_index,
                            "index": segment_index,
                        }
                    )
    if seen_conductors != set(local_endpoints):
        raise ValueError("HDMI FPGA-side route conductor set is incomplete")
    return segments, layer_vias


def add_hdmi_fpga_routes(board: pcbnew.BOARD) -> list[dict[str, str]]:
    definitions = hdmi_fpga_route_definitions()
    segments, layer_vias = hdmi_fpga_route_elements(board)
    rows = []
    for segment in segments:
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*segment["start"]))
        track.SetEnd(point(*segment["end"]))
        track.SetWidth(pcbnew.FromMM(definitions["width_mm"]))
        track.SetLayer(board.GetLayerID(segment["layer"]))
        track.SetNet(board.FindNet(segment["net"]))
        set_uuid(
            track,
            f"hdmi-fpga/{segment['pair']}/{segment['polarity']}/"
            f"{segment['section']}/{segment['index']}",
        )
        board.Add(track)
        rows.append(
            {
                "Pair": segment["pair"],
                "Polarity": segment["polarity"],
                "Net": segment["net"],
                "Layer": segment["layer"],
                "Section": str(segment["section"] + 1),
                "Segment": str(segment["index"] + 1),
                "Start X mm": f"{segment['start'][0]:.3f}",
                "Start Y mm": f"{segment['start'][1]:.3f}",
                "End X mm": f"{segment['end'][0]:.3f}",
                "End Y mm": f"{segment['end'][1]:.3f}",
                "Length mm": f"{math.dist(segment['start'], segment['end']):.3f}",
            }
        )
    for layer_via in layer_vias:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(point(*layer_via["position"]))
        via.SetWidth(pcbnew.FromMM(definitions["layer_change_via_diameter_mm"]))
        via.SetDrill(pcbnew.FromMM(definitions["layer_change_via_drill_mm"]))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(board.FindNet(layer_via["net"]))
        set_uuid(
            via,
            f"hdmi-fpga/{layer_via['pair']}/{layer_via['polarity']}/"
            f"layer-change/{layer_via['index']}",
        )
        board.Add(via)
    return rows


def sfp_tx_route_elements(board: pcbnew.BOARD) -> tuple[list[dict], list[dict]]:
    definition = sfp_tx_route_definition()
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    u1_pads = {pad.GetNumber(): pad for pad in footprints["U1"].Pads()}
    local_route = next(
        route for route in local_route_definitions()["routes"] if route["pair"] == "SFP_TX"
    )
    local_endpoints = {
        u1_pads[conductor["ball"]].GetNetname(): tuple(conductor["points_mm"][-1])
        for conductor in local_route["conductors"]
    }
    connector_targets = {
        pad.GetNetname(): (
            pcbnew.ToMM(pad.GetPosition().x),
            pcbnew.ToMM(pad.GetPosition().y),
        )
        for pad in footprints["J1"].Pads()
        if pad.GetNetname() in {"SFP_TX_P", "SFP_TX_N"}
    }
    segments = []
    transition_vias = []
    seen = set()
    for conductor in definition["conductors"]:
        net_name = conductor["net"]
        if net_name in seen or net_name not in local_endpoints:
            raise ValueError(f"invalid SFP TX conductor: {net_name}")
        seen.add(net_name)
        if conductor["polarity"] != net_name[-1]:
            raise ValueError(f"SFP TX polarity does not match net: {net_name}")
        sections = conductor["sections"]
        if tuple(sections[0]["points_mm"][0]) != local_endpoints[net_name]:
            raise ValueError(f"SFP TX route does not start at local endpoint: {net_name}")
        if tuple(sections[-1]["points_mm"][-1]) != connector_targets[net_name]:
            raise ValueError(f"SFP TX route does not end at J1 pad: {net_name}")
        for section_index, section in enumerate(sections):
            if board.GetLayerID(section["layer"]) == pcbnew.UNDEFINED_LAYER:
                raise ValueError(f"SFP TX route references unknown layer: {section['layer']}")
            points = [tuple(position) for position in section["points_mm"]]
            if len(points) < 2:
                raise ValueError(f"SFP TX route section is too short: {net_name}")
            if section_index:
                previous = sections[section_index - 1]
                joint = tuple(previous["points_mm"][-1])
                if joint != points[0] or previous["layer"] == section["layer"]:
                    raise ValueError(f"invalid SFP TX layer transition: {net_name}")
                transition_vias.append(
                    {
                        "net": net_name,
                        "polarity": conductor["polarity"],
                        "position": joint,
                        "index": section_index - 1,
                    }
                )
            for segment_index, (start, end) in enumerate(zip(points, points[1:])):
                if start == end:
                    raise ValueError(f"zero-length SFP TX segment: {net_name}")
                segments.append(
                    {
                        "net": net_name,
                        "polarity": conductor["polarity"],
                        "layer": section["layer"],
                        "start": start,
                        "end": end,
                        "section": section_index,
                        "index": segment_index,
                    }
                )
    if seen != {"SFP_TX_P", "SFP_TX_N"}:
        raise ValueError("SFP TX route conductor set is incomplete")
    return segments, transition_vias


def add_sfp_tx_route(board: pcbnew.BOARD) -> list[dict[str, str]]:
    definition = sfp_tx_route_definition()
    segments, transition_vias = sfp_tx_route_elements(board)
    rows = []
    for segment in segments:
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*segment["start"]))
        track.SetEnd(point(*segment["end"]))
        track.SetWidth(pcbnew.FromMM(definition["width_mm"]))
        track.SetLayer(board.GetLayerID(segment["layer"]))
        track.SetNet(board.FindNet(segment["net"]))
        set_uuid(
            track,
            f"sfp-tx/{segment['polarity']}/{segment['section']}/{segment['index']}",
        )
        board.Add(track)
        rows.append(
            {
                "Polarity": segment["polarity"],
                "Net": segment["net"],
                "Layer": segment["layer"],
                "Section": str(segment["section"] + 1),
                "Segment": str(segment["index"] + 1),
                "Start X mm": f"{segment['start'][0]:.3f}",
                "Start Y mm": f"{segment['start'][1]:.3f}",
                "End X mm": f"{segment['end'][0]:.3f}",
                "End Y mm": f"{segment['end'][1]:.3f}",
                "Length mm": f"{math.dist(segment['start'], segment['end']):.3f}",
            }
        )
    for transition in transition_vias:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(point(*transition["position"]))
        via.SetWidth(pcbnew.FromMM(definition["transition_via_diameter_mm"]))
        via.SetDrill(pcbnew.FromMM(definition["transition_via_drill_mm"]))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(board.FindNet(transition["net"]))
        set_uuid(via, f"sfp-tx/{transition['polarity']}/transition-via")
        board.Add(via)
    return rows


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


def add_plane_regions(board: pcbnew.BOARD) -> list[dict[str, str]]:
    definitions = plane_definitions()
    vias = [
        item for item in board.GetTracks() if isinstance(item, pcbnew.PCB_VIA)
    ]
    rows = []
    for definition in definitions["zones"]:
        net = board.FindNet(definition["net"])
        if net is None:
            raise ValueError(f"plane region references unknown net: {definition['net']}")
        layer = board.GetLayerID(definition["layer"])
        if layer == pcbnew.UNDEFINED_LAYER:
            raise ValueError(
                f"plane region references unknown layer: {definition['layer']}"
            )
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(net)
        zone.SetZoneName(definition["name"])
        zone.SetLocalClearance(pcbnew.FromMM(definition["clearance_mm"]))
        zone.SetAssignedPriority(definition["priority"])
        zone.SetMinThickness(pcbnew.FromMM(0.10))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = zone.Outline()
        outline.NewOutline()
        for x_position, y_position in definition["polygon_mm"]:
            outline.Append(point(x_position, y_position))
        set_uuid(zone, f"working-plane/{definition['name']}")
        board.Add(zone)

        matching_vias = [
            via
            for via in vias
            if via.GetNetname() == definition["net"]
            and point_in_polygon(
                (
                    pcbnew.ToMM(via.GetPosition().x),
                    pcbnew.ToMM(via.GetPosition().y),
                ),
                definition["polygon_mm"],
            )
        ]
        expected = definition["expected_vias"]
        if len(matching_vias) != expected:
            raise ValueError(
                f"plane region {definition['name']} covers {len(matching_vias)} "
                f"vias, expected {expected}"
            )
        rows.append(
            {
                "Region": definition["name"],
                "Layer": definition["layer"],
                "Net": definition["net"],
                "Priority": str(definition["priority"]),
                "Clearance mm": f"{definition['clearance_mm']:.2f}",
                "Covered vias": str(len(matching_vias)),
            }
        )
    return rows


def add_local_controlled_routes(
    board: pcbnew.BOARD,
    pads: dict[str, pcbnew.PAD],
    sites: dict[str, tuple[float, float]],
) -> list[dict[str, str]]:
    definitions = local_route_definitions()
    width = definitions["width_mm"]
    pair_names = {pair["name"] for pair in pair_definitions()}
    routed_pairs = {route["pair"] for route in definitions["routes"]}
    if routed_pairs != pair_names:
        raise ValueError("local-route pair set does not match controlled-pair source")

    rows = []
    routed_balls: set[str] = set()
    for route in definitions["routes"]:
        pair_name = route["pair"]
        layer = board.GetLayerID(route["layer"])
        if layer == pcbnew.UNDEFINED_LAYER:
            raise ValueError(f"local route references unknown layer: {route['layer']}")
        if len(route["conductors"]) != 2:
            raise ValueError(f"local route {pair_name} must have two conductors")
        for conductor in route["conductors"]:
            ball = conductor["ball"]
            if ball in routed_balls:
                raise ValueError(f"local-route ball is repeated: {ball}")
            routed_balls.add(ball)
            coordinates = [tuple(position) for position in conductor["points_mm"]]
            if len(coordinates) < 2:
                raise ValueError(f"local route {pair_name}/{ball} is too short")
            if coordinates[0] != sites[ball]:
                raise ValueError(
                    f"local route {pair_name}/{ball} does not start at its pair via"
                )
            net = pads[ball].GetNet()
            for index, (start, end) in enumerate(zip(coordinates, coordinates[1:])):
                track = pcbnew.PCB_TRACK(board)
                track.SetStart(point(*start))
                track.SetEnd(point(*end))
                track.SetWidth(pcbnew.FromMM(width))
                track.SetLayer(layer)
                track.SetNet(net)
                set_uuid(track, f"working-route/{pair_name}/{ball}/{index}")
                board.Add(track)
                rows.append(
                    {
                        "Pair": pair_name,
                        "Ball": ball,
                        "Net": net.GetNetname(),
                        "Layer": route["layer"],
                        "Segment": str(index + 1),
                        "Start X mm": f"{start[0]:.3f}",
                        "Start Y mm": f"{start[1]:.3f}",
                        "End X mm": f"{end[0]:.3f}",
                        "End Y mm": f"{end[1]:.3f}",
                        "Length mm": f"{math.dist(start, end):.3f}",
                    }
                )
    if routed_balls != set(sites):
        raise ValueError("local-route ball set does not match controlled-pair sites")
    return rows


def distance_to_segment(
    position: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    x_position, y_position = position
    x_start, y_start = start
    x_end, y_end = end
    x_delta = x_end - x_start
    y_delta = y_end - y_start
    projection = (
        (x_position - x_start) * x_delta
        + (y_position - y_start) * y_delta
    ) / (x_delta * x_delta + y_delta * y_delta)
    projection = max(0.0, min(1.0, projection))
    nearest = (
        x_start + projection * x_delta,
        y_start + projection * y_delta,
    )
    return math.hypot(x_position - nearest[0], y_position - nearest[1])


def segments_intersect(
    first_start: tuple[float, float],
    first_end: tuple[float, float],
    second_start: tuple[float, float],
    second_end: tuple[float, float],
) -> bool:
    def orientation(
        first: tuple[float, float],
        second: tuple[float, float],
        third: tuple[float, float],
    ) -> float:
        return (second[0] - first[0]) * (third[1] - first[1]) - (
            second[1] - first[1]
        ) * (third[0] - first[0])

    def on_segment(
        first: tuple[float, float],
        second: tuple[float, float],
        position: tuple[float, float],
    ) -> bool:
        return (
            min(first[0], second[0]) - 1e-9
            <= position[0]
            <= max(first[0], second[0]) + 1e-9
            and min(first[1], second[1]) - 1e-9
            <= position[1]
            <= max(first[1], second[1]) + 1e-9
        )

    first_side = orientation(first_start, first_end, second_start)
    second_side = orientation(first_start, first_end, second_end)
    third_side = orientation(second_start, second_end, first_start)
    fourth_side = orientation(second_start, second_end, first_end)
    if first_side * second_side < 0 and third_side * fourth_side < 0:
        return True
    collinear_cases = (
        (first_side, first_start, first_end, second_start),
        (second_side, first_start, first_end, second_end),
        (third_side, second_start, second_end, first_start),
        (fourth_side, second_start, second_end, first_end),
    )
    return any(
        abs(side) <= 1e-9 and on_segment(start, end, position)
        for side, start, end, position in collinear_cases
    )


def segment_distance(
    first_start: tuple[float, float],
    first_end: tuple[float, float],
    second_start: tuple[float, float],
    second_end: tuple[float, float],
) -> float:
    if segments_intersect(first_start, first_end, second_start, second_end):
        return 0.0
    return min(
        distance_to_segment(first_start, second_start, second_end),
        distance_to_segment(first_end, second_start, second_end),
        distance_to_segment(second_start, first_start, first_end),
        distance_to_segment(second_end, first_start, first_end),
    )


def segment_intersects_box(
    start: tuple[float, float],
    end: tuple[float, float],
    box: tuple[float, float, float, float],
) -> bool:
    def inside(position: tuple[float, float]) -> bool:
        return box[0] <= position[0] <= box[2] and box[1] <= position[1] <= box[3]

    if inside(start) or inside(end):
        return True
    corners = [
        (box[0], box[1]),
        (box[2], box[1]),
        (box[2], box[3]),
        (box[0], box[3]),
    ]
    return any(
        segments_intersect(start, end, first, second)
        for first, second in zip(corners, corners[1:] + corners[:1])
    )


def validate_hdmi_connector_route_clearance(board: pcbnew.BOARD) -> None:
    profile = hdmi_route_profile()
    width = profile["width_mm"]
    clearance = profile["clearance_mm"]
    pair_gap = profile["pair_gap_mm"]
    segments = hdmi_connector_route_segments(board)
    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (
                round(pcbnew.ToMM(item.GetStart().x), 3),
                round(pcbnew.ToMM(item.GetStart().y), 3),
            ),
            (
                round(pcbnew.ToMM(item.GetEnd().x), 3),
                round(pcbnew.ToMM(item.GetEnd().y), 3),
            ),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in board.GetTracks()
        if not isinstance(item, pcbnew.PCB_VIA)
    }
    for segment in segments:
        specification = (
            segment["net"],
            segment["layer"],
            tuple(round(value, 3) for value in segment["start"]),
            tuple(round(value, 3) for value in segment["end"]),
            round(width, 3),
        )
        reverse = (
            specification[0],
            specification[1],
            specification[3],
            specification[2],
            specification[4],
        )
        if specification not in saved_tracks and reverse not in saved_tracks:
            raise ValueError(
                f"saved board is missing HDMI route {segment['pair']}/"
                f"{segment['polarity']}/{segment['index']}"
            )

        pad_margin = clearance + width / 2
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if not pad.GetLayerSet().Contains(pcbnew.F_Cu):
                    continue
                if pad.GetNetname() == segment["net"]:
                    continue
                box = pad.GetBoundingBox()
                expanded = (
                    pcbnew.ToMM(box.GetX()) - pad_margin,
                    pcbnew.ToMM(box.GetY()) - pad_margin,
                    pcbnew.ToMM(box.GetRight()) + pad_margin,
                    pcbnew.ToMM(box.GetBottom()) + pad_margin,
                )
                if segment_intersects_box(segment["start"], segment["end"], expanded):
                    raise ValueError(
                        f"HDMI route {segment['net']} conflicts with "
                        f"{footprint.GetReference()}.{pad.GetNumber()} "
                        f"({pad.GetNetname() or 'unconnected'})"
                    )

    for index, first in enumerate(segments):
        for second in segments[index + 1 :]:
            if first["net"] == second["net"]:
                continue
            required = width + (
                pair_gap if first["pair"] == second["pair"] else clearance
            )
            separation = segment_distance(
                first["start"], first["end"], second["start"], second["end"]
            )
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI routes {first['net']} and {second['net']} have only "
                    f"{separation:.3f} mm centerline separation"
                )


def validate_hdmi_transition_clearance(board: pcbnew.BOARD) -> None:
    profile = hdmi_route_profile()
    width = profile["width_mm"]
    clearance = profile["clearance_mm"]
    via_diameter = profile["transition_via_diameter_mm"]
    via_drill = profile["transition_via_drill_mm"]
    definitions = hdmi_transition_definitions(board)
    all_items = list(board.GetTracks())
    vias = [item for item in all_items if isinstance(item, pcbnew.PCB_VIA)]
    tracks = [item for item in all_items if not isinstance(item, pcbnew.PCB_VIA)]
    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (
                round(pcbnew.ToMM(item.GetStart().x), 3),
                round(pcbnew.ToMM(item.GetStart().y), 3),
            ),
            (
                round(pcbnew.ToMM(item.GetEnd().x), 3),
                round(pcbnew.ToMM(item.GetEnd().y), 3),
            ),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in tracks
    }
    saved_vias = {
        (
            item.GetNetname(),
            (
                round(pcbnew.ToMM(item.GetPosition().x), 3),
                round(pcbnew.ToMM(item.GetPosition().y), 3),
            ),
            round(pcbnew.ToMM(item.GetWidth(pcbnew.F_Cu)), 3),
            round(pcbnew.ToMM(item.GetDrillValue()), 3),
        )
        for item in vias
    }

    sites = [definition["via"] for definition in definitions]
    if len(sites) != len(set(sites)):
        raise ValueError("HDMI transition-via sites are not unique")

    for definition in definitions:
        expected_track = (
            definition["net"],
            definition["layer"],
            tuple(round(value, 3) for value in definition["start"]),
            tuple(round(value, 3) for value in definition["via"]),
            round(width, 3),
        )
        reverse_track = (
            expected_track[0],
            expected_track[1],
            expected_track[3],
            expected_track[2],
            expected_track[4],
        )
        if expected_track not in saved_tracks and reverse_track not in saved_tracks:
            raise ValueError(
                f"saved board is missing HDMI transition track "
                f"{definition['pair']}/{definition['polarity']}"
            )
        expected_via = (
            definition["net"],
            tuple(round(value, 3) for value in definition["via"]),
            round(via_diameter, 3),
            round(via_drill, 3),
        )
        if expected_via not in saved_vias:
            raise ValueError(
                f"saved board is missing HDMI transition via "
                f"{definition['pair']}/{definition['polarity']}"
            )

        pad_margin = clearance + width / 2
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if pad.GetNetname() == definition["net"]:
                    continue
                box = pad.GetBoundingBox()
                if pad.GetLayerSet().Contains(pcbnew.F_Cu):
                    expanded = (
                        pcbnew.ToMM(box.GetX()) - pad_margin,
                        pcbnew.ToMM(box.GetY()) - pad_margin,
                        pcbnew.ToMM(box.GetRight()) + pad_margin,
                        pcbnew.ToMM(box.GetBottom()) + pad_margin,
                    )
                    if segment_intersects_box(
                        definition["start"], definition["via"], expanded
                    ):
                        raise ValueError(
                            f"HDMI transition track {definition['net']} conflicts "
                            f"with {footprint.GetReference()}.{pad.GetNumber()} "
                            f"({pad.GetNetname() or 'unconnected'})"
                        )

                if not any(pad.GetLayerSet().Contains(layer) for layer in range(32)):
                    continue
                via_margin = clearance + via_diameter / 2
                expanded = (
                    pcbnew.ToMM(box.GetX()) - via_margin,
                    pcbnew.ToMM(box.GetY()) - via_margin,
                    pcbnew.ToMM(box.GetRight()) + via_margin,
                    pcbnew.ToMM(box.GetBottom()) + via_margin,
                )
                if (
                    expanded[0] <= definition["via"][0] <= expanded[2]
                    and expanded[1] <= definition["via"][1] <= expanded[3]
                ):
                    raise ValueError(
                        f"HDMI transition via {definition['net']} conflicts with "
                        f"{footprint.GetReference()}.{pad.GetNumber()} "
                        f"({pad.GetNetname() or 'unconnected'})"
                    )

        for via in vias:
            position = (
                pcbnew.ToMM(via.GetPosition().x),
                pcbnew.ToMM(via.GetPosition().y),
            )
            if position == definition["via"] and via.GetNetname() == definition["net"]:
                continue
            required = (
                via_diameter / 2
                + pcbnew.ToMM(via.GetWidth(pcbnew.F_Cu)) / 2
                + clearance
            )
            separation = math.dist(definition["via"], position)
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI transition via {definition['net']} has only "
                    f"{separation:.3f} mm center separation to "
                    f"{via.GetNetname() or 'unconnected'} via at "
                    f"{position[0]:.3f},{position[1]:.3f}"
                )

        for track in tracks:
            if track.GetNetname() == definition["net"]:
                continue
            track_start = (
                pcbnew.ToMM(track.GetStart().x),
                pcbnew.ToMM(track.GetStart().y),
            )
            track_end = (
                pcbnew.ToMM(track.GetEnd().x),
                pcbnew.ToMM(track.GetEnd().y),
            )
            if board.GetLayerName(track.GetLayer()) == definition["layer"]:
                required = width / 2 + pcbnew.ToMM(track.GetWidth()) / 2 + clearance
                separation = segment_distance(
                    definition["start"], definition["via"], track_start, track_end
                )
                if separation + 1e-6 < required:
                    raise ValueError(
                        f"HDMI transition track {definition['net']} has only "
                        f"{separation:.3f} mm centerline separation to "
                        f"{track.GetNetname() or 'unconnected'} track"
                    )
            required = via_diameter / 2 + pcbnew.ToMM(track.GetWidth()) / 2 + clearance
            separation = distance_to_segment(
                definition["via"], track_start, track_end
            )
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI transition via {definition['net']} has only "
                    f"{separation:.3f} mm centerline separation to "
                    f"{track.GetNetname() or 'unconnected'} track"
                )


def validate_hdmi_fpga_route_clearance(board: pcbnew.BOARD) -> None:
    definitions = hdmi_fpga_route_definitions()
    width = definitions["width_mm"]
    clearance = definitions["clearance_mm"]
    pair_gap = definitions["pair_gap_mm"]
    via_diameter = definitions["layer_change_via_diameter_mm"]
    via_drill = definitions["layer_change_via_drill_mm"]
    route_segments, layer_vias = hdmi_fpga_route_elements(board)
    all_items = list(board.GetTracks())
    vias = [item for item in all_items if isinstance(item, pcbnew.PCB_VIA)]
    tracks = [item for item in all_items if not isinstance(item, pcbnew.PCB_VIA)]
    net_pairs = {segment["net"]: segment["pair"] for segment in route_segments}
    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (round(pcbnew.ToMM(item.GetStart().x), 3), round(pcbnew.ToMM(item.GetStart().y), 3)),
            (round(pcbnew.ToMM(item.GetEnd().x), 3), round(pcbnew.ToMM(item.GetEnd().y), 3)),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in tracks
    }
    saved_vias = {
        (
            item.GetNetname(),
            (round(pcbnew.ToMM(item.GetPosition().x), 3), round(pcbnew.ToMM(item.GetPosition().y), 3)),
            round(pcbnew.ToMM(item.GetWidth(pcbnew.F_Cu)), 3),
            round(pcbnew.ToMM(item.GetDrillValue()), 3),
        )
        for item in vias
    }

    for segment in route_segments:
        specification = (
            segment["net"],
            segment["layer"],
            tuple(round(value, 3) for value in segment["start"]),
            tuple(round(value, 3) for value in segment["end"]),
            round(width, 3),
        )
        reverse = (specification[0], specification[1], specification[3], specification[2], specification[4])
        if specification not in saved_tracks and reverse not in saved_tracks:
            raise ValueError(
                f"saved board is missing HDMI FPGA route {segment['pair']}/"
                f"{segment['polarity']}/{segment['section']}/{segment['index']}"
            )
        pad_margin = clearance + width / 2
        layer_id = board.GetLayerID(segment["layer"])
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if pad.GetNetname() == segment["net"] or not pad.GetLayerSet().Contains(layer_id):
                    continue
                box = pad.GetBoundingBox()
                expanded = (
                    pcbnew.ToMM(box.GetX()) - pad_margin,
                    pcbnew.ToMM(box.GetY()) - pad_margin,
                    pcbnew.ToMM(box.GetRight()) + pad_margin,
                    pcbnew.ToMM(box.GetBottom()) + pad_margin,
                )
                if segment_intersects_box(segment["start"], segment["end"], expanded):
                    raise ValueError(
                        f"HDMI FPGA route {segment['net']} conflicts with "
                        f"{footprint.GetReference()}.{pad.GetNumber()} "
                        f"({pad.GetNetname() or 'unconnected'})"
                    )
        for via in vias:
            if via.GetNetname() == segment["net"]:
                continue
            position = (pcbnew.ToMM(via.GetPosition().x), pcbnew.ToMM(via.GetPosition().y))
            required = width / 2 + pcbnew.ToMM(via.GetWidth(pcbnew.F_Cu)) / 2 + clearance
            separation = distance_to_segment(position, segment["start"], segment["end"])
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI FPGA route {segment['net']} has only {separation:.3f} mm "
                    f"centerline clearance to {via.GetNetname() or 'unconnected'} via "
                    f"at {position[0]:.3f},{position[1]:.3f}"
                )
        for track in tracks:
            if track.GetNetname() == segment["net"] or track.GetLayer() != layer_id:
                continue
            other_start = (pcbnew.ToMM(track.GetStart().x), pcbnew.ToMM(track.GetStart().y))
            other_end = (pcbnew.ToMM(track.GetEnd().x), pcbnew.ToMM(track.GetEnd().y))
            same_pair = net_pairs.get(track.GetNetname()) == segment["pair"]
            required = width / 2 + pcbnew.ToMM(track.GetWidth()) / 2 + (
                pair_gap if same_pair else clearance
            )
            separation = segment_distance(segment["start"], segment["end"], other_start, other_end)
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI FPGA routes {segment['net']} and "
                    f"{track.GetNetname() or 'unconnected'} have only "
                    f"{separation:.3f} mm centerline separation on {segment['layer']}"
                )

    layer_sites = [via["position"] for via in layer_vias]
    if len(layer_sites) != len(set(layer_sites)):
        raise ValueError("HDMI FPGA layer-change sites are not unique")
    for definition in layer_vias:
        expected = (
            definition["net"],
            tuple(round(value, 3) for value in definition["position"]),
            round(via_diameter, 3),
            round(via_drill, 3),
        )
        if expected not in saved_vias:
            raise ValueError(
                f"saved board is missing HDMI FPGA layer-change via "
                f"{definition['pair']}/{definition['polarity']}"
            )
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if pad.GetNetname() == definition["net"] or not any(
                    pad.GetLayerSet().Contains(layer) for layer in range(32)
                ):
                    continue
                box = pad.GetBoundingBox()
                margin = clearance + via_diameter / 2
                expanded = (
                    pcbnew.ToMM(box.GetX()) - margin,
                    pcbnew.ToMM(box.GetY()) - margin,
                    pcbnew.ToMM(box.GetRight()) + margin,
                    pcbnew.ToMM(box.GetBottom()) + margin,
                )
                if expanded[0] <= definition["position"][0] <= expanded[2] and expanded[1] <= definition["position"][1] <= expanded[3]:
                    raise ValueError(
                        f"HDMI FPGA layer-change via {definition['net']} conflicts "
                        f"with {footprint.GetReference()}.{pad.GetNumber()}"
                    )
        for via in vias:
            position = (
                pcbnew.ToMM(via.GetPosition().x),
                pcbnew.ToMM(via.GetPosition().y),
            )
            if position == definition["position"] and via.GetNetname() == definition["net"]:
                continue
            required = (
                via_diameter / 2
                + pcbnew.ToMM(via.GetWidth(pcbnew.F_Cu)) / 2
                + clearance
            )
            separation = math.dist(definition["position"], position)
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI FPGA layer-change via {definition['net']} has only "
                    f"{separation:.3f} mm center separation to "
                    f"{via.GetNetname() or 'unconnected'} via"
                )
        for track in tracks:
            if track.GetNetname() == definition["net"]:
                continue
            track_start = (
                pcbnew.ToMM(track.GetStart().x),
                pcbnew.ToMM(track.GetStart().y),
            )
            track_end = (
                pcbnew.ToMM(track.GetEnd().x),
                pcbnew.ToMM(track.GetEnd().y),
            )
            required = (
                via_diameter / 2
                + pcbnew.ToMM(track.GetWidth()) / 2
                + clearance
            )
            separation = distance_to_segment(
                definition["position"], track_start, track_end
            )
            if separation + 1e-6 < required:
                raise ValueError(
                    f"HDMI FPGA layer-change via {definition['net']} has only "
                    f"{separation:.3f} mm centerline separation to "
                    f"{track.GetNetname() or 'unconnected'} track on "
                    f"{board.GetLayerName(track.GetLayer())}"
                )

    totals = {}
    for segment in local_route_segments(board):
        if segment["pair"].startswith("HDMI_"):
            polarity = "N" if segment["net"].endswith("_N") else "P"
            totals[(segment["pair"], polarity)] = totals.get((segment["pair"], polarity), 0.0) + math.dist(segment["start"], segment["end"])
    for segment in hdmi_connector_route_segments(board):
        key = (segment["pair"], segment["polarity"])
        totals[key] = totals.get(key, 0.0) + math.dist(segment["start"], segment["end"])
    for transition in hdmi_transition_definitions(board):
        key = (transition["pair"], transition["polarity"])
        totals[key] = totals.get(key, 0.0) + math.dist(transition["start"], transition["via"])
    for segment in route_segments:
        key = (segment["pair"], segment["polarity"])
        totals[key] = totals.get(key, 0.0) + math.dist(segment["start"], segment["end"])
    for pair in sorted({key[0] for key in totals}):
        mismatch = abs(totals[(pair, "N")] - totals[(pair, "P")])
        if mismatch > definitions["maximum_pair_mismatch_mm"] + 1e-6:
            raise ValueError(f"HDMI FPGA route {pair} retains {mismatch:.3f} mm mismatch")


def validate_sfp_tx_route_clearance(board: pcbnew.BOARD) -> None:
    definition = sfp_tx_route_definition()
    width = definition["width_mm"]
    clearance = definition["clearance_mm"]
    segments, transition_vias = sfp_tx_route_elements(board)
    all_items = list(board.GetTracks())
    vias = [item for item in all_items if isinstance(item, pcbnew.PCB_VIA)]
    tracks = [item for item in all_items if not isinstance(item, pcbnew.PCB_VIA)]
    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (round(pcbnew.ToMM(item.GetStart().x), 3), round(pcbnew.ToMM(item.GetStart().y), 3)),
            (round(pcbnew.ToMM(item.GetEnd().x), 3), round(pcbnew.ToMM(item.GetEnd().y), 3)),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in tracks
    }
    for segment in segments:
        expected = (
            segment["net"],
            segment["layer"],
            tuple(round(value, 3) for value in segment["start"]),
            tuple(round(value, 3) for value in segment["end"]),
            round(width, 3),
        )
        reverse = (expected[0], expected[1], expected[3], expected[2], expected[4])
        if expected not in saved_tracks and reverse not in saved_tracks:
            raise ValueError(f"saved board is missing SFP TX route {segment['net']}")
        layer_id = board.GetLayerID(segment["layer"])
        margin = clearance + width / 2
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if pad.GetNetname() == segment["net"] or not pad.GetLayerSet().Contains(layer_id):
                    continue
                box = pad.GetBoundingBox()
                expanded = (
                    pcbnew.ToMM(box.GetX()) - margin,
                    pcbnew.ToMM(box.GetY()) - margin,
                    pcbnew.ToMM(box.GetRight()) + margin,
                    pcbnew.ToMM(box.GetBottom()) + margin,
                )
                if segment_intersects_box(segment["start"], segment["end"], expanded):
                    raise ValueError(
                        f"SFP TX route {segment['net']} conflicts with "
                        f"{footprint.GetReference()}.{pad.GetNumber()}"
                    )
        for via in vias:
            if via.GetNetname() == segment["net"]:
                continue
            position = (pcbnew.ToMM(via.GetPosition().x), pcbnew.ToMM(via.GetPosition().y))
            required = width / 2 + pcbnew.ToMM(via.GetWidth(pcbnew.F_Cu)) / 2 + clearance
            if distance_to_segment(position, segment["start"], segment["end"]) + 1e-6 < required:
                raise ValueError(
                    f"SFP TX route {segment['net']} conflicts with "
                    f"{via.GetNetname() or 'unconnected'} via at "
                    f"{position[0]:.3f},{position[1]:.3f}"
                )
        for track in tracks:
            if track.GetNetname() == segment["net"] or track.GetLayer() != layer_id:
                continue
            other_start = (pcbnew.ToMM(track.GetStart().x), pcbnew.ToMM(track.GetStart().y))
            other_end = (pcbnew.ToMM(track.GetEnd().x), pcbnew.ToMM(track.GetEnd().y))
            required = width / 2 + pcbnew.ToMM(track.GetWidth()) / 2 + (
                definition["pair_gap_mm"]
                if track.GetNetname() in {"SFP_TX_P", "SFP_TX_N"}
                else clearance
            )
            separation = segment_distance(segment["start"], segment["end"], other_start, other_end)
            if separation + 1e-6 < required:
                raise ValueError(
                    f"SFP TX routes {segment['net']} and "
                    f"{track.GetNetname() or 'unconnected'} have only "
                    f"{separation:.3f} mm centerline separation"
                )

    saved_vias = {
        (
            via.GetNetname(),
            (round(pcbnew.ToMM(via.GetPosition().x), 3), round(pcbnew.ToMM(via.GetPosition().y), 3)),
            round(pcbnew.ToMM(via.GetWidth(pcbnew.F_Cu)), 3),
            round(pcbnew.ToMM(via.GetDrillValue()), 3),
        )
        for via in vias
    }
    for route_via in transition_vias:
        expected = (
            route_via["net"],
            tuple(round(value, 3) for value in route_via["position"]),
            round(definition["transition_via_diameter_mm"], 3),
            round(definition["transition_via_drill_mm"], 3),
        )
        if expected not in saved_vias:
            raise ValueError(f"saved board is missing SFP TX via {route_via['net']}")
        via_radius = definition["transition_via_diameter_mm"] / 2
        for footprint in board.GetFootprints():
            for pad in footprint.Pads():
                if pad.GetNetname() == route_via["net"] or not any(
                    pad.GetLayerSet().Contains(layer) for layer in range(32)
                ):
                    continue
                box = pad.GetBoundingBox()
                margin = via_radius + clearance
                if (
                    pcbnew.ToMM(box.GetX()) - margin <= route_via["position"][0] <= pcbnew.ToMM(box.GetRight()) + margin
                    and pcbnew.ToMM(box.GetY()) - margin <= route_via["position"][1] <= pcbnew.ToMM(box.GetBottom()) + margin
                ):
                    raise ValueError(
                        f"SFP TX via {route_via['net']} conflicts with "
                        f"{footprint.GetReference()}.{pad.GetNumber()}"
                    )
        for track in tracks:
            if track.GetNetname() == route_via["net"]:
                continue
            start = (pcbnew.ToMM(track.GetStart().x), pcbnew.ToMM(track.GetStart().y))
            end = (pcbnew.ToMM(track.GetEnd().x), pcbnew.ToMM(track.GetEnd().y))
            required = via_radius + pcbnew.ToMM(track.GetWidth()) / 2 + clearance
            if distance_to_segment(route_via["position"], start, end) + 1e-6 < required:
                raise ValueError(
                    f"SFP TX via {route_via['net']} conflicts with "
                    f"{track.GetNetname() or 'unconnected'} track"
                )

    totals = {"P": 0.0, "N": 0.0}
    for segment in local_route_segments(board):
        if segment["pair"] == "SFP_TX":
            totals[segment["net"][-1]] += math.dist(segment["start"], segment["end"])
    for segment in segments:
        totals[segment["polarity"]] += math.dist(segment["start"], segment["end"])
    mismatch = abs(totals["P"] - totals["N"])
    if mismatch > definition["maximum_pair_mismatch_mm"] + 1e-6:
        raise ValueError(f"SFP TX route retains {mismatch:.3f} mm mismatch")


def local_route_segments(board: pcbnew.BOARD) -> list[dict]:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    pads = {pad.GetNumber(): pad for pad in footprints["U1"].Pads()}
    segments = []
    for route in local_route_definitions()["routes"]:
        for conductor in route["conductors"]:
            ball = conductor["ball"]
            points = [tuple(position) for position in conductor["points_mm"]]
            for start, end in zip(points, points[1:]):
                segments.append(
                    {
                        "pair": route["pair"],
                        "ball": ball,
                        "net": pads[ball].GetNetname(),
                        "layer": route["layer"],
                        "start": start,
                        "end": end,
                        "source": points[0],
                    }
                )
    return segments


def validate_local_route_clearance(board: pcbnew.BOARD) -> None:
    definitions = local_route_definitions()
    width = definitions["width_mm"]
    clearance = definitions["clearance_mm"]
    pair_gap = definitions["pair_gap_mm"]
    via_clearance = width / 2 + DOGBONE_VIA_DIAMETER / 2 + clearance
    segments = local_route_segments(board)
    vias = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA):
            continue
        position = item.GetPosition()
        vias.append(
            (
                pcbnew.ToMM(position.x),
                pcbnew.ToMM(position.y),
                item.GetNetname(),
            )
        )

    saved_tracks = {
        (
            item.GetNetname(),
            board.GetLayerName(item.GetLayer()),
            (
                round(pcbnew.ToMM(item.GetStart().x), 3),
                round(pcbnew.ToMM(item.GetStart().y), 3),
            ),
            (
                round(pcbnew.ToMM(item.GetEnd().x), 3),
                round(pcbnew.ToMM(item.GetEnd().y), 3),
            ),
            round(pcbnew.ToMM(item.GetWidth()), 3),
        )
        for item in board.GetTracks()
        if not isinstance(item, pcbnew.PCB_VIA)
    }
    for segment in segments:
        specification = (
            segment["net"],
            segment["layer"],
            segment["start"],
            segment["end"],
            round(width, 3),
        )
        reverse = (
            segment["net"],
            segment["layer"],
            segment["end"],
            segment["start"],
            round(width, 3),
        )
        if specification not in saved_tracks and reverse not in saved_tracks:
            raise ValueError(
                f"saved board is missing {segment['pair']}/{segment['ball']} segment"
            )
        for x_position, y_position, net_name in vias:
            if net_name == segment["net"] and (
                x_position,
                y_position,
            ) == segment["source"]:
                continue
            separation = distance_to_segment(
                (x_position, y_position), segment["start"], segment["end"]
            )
            if separation + 1e-6 < via_clearance:
                raise ValueError(
                    f"local route {segment['pair']}/{segment['ball']} has only "
                    f"{separation:.3f} mm centerline clearance to "
                    f"{net_name or 'unconnected'} via at "
                    f"{x_position:.3f},{y_position:.3f}"
                )

    for index, first in enumerate(segments):
        for second in segments[index + 1 :]:
            if first["layer"] != second["layer"] or first["net"] == second["net"]:
                continue
            required = width + (
                pair_gap if first["pair"] == second["pair"] else clearance
            )
            separation = segment_distance(
                first["start"], first["end"], second["start"], second["end"]
            )
            if separation + 1e-6 < required:
                raise ValueError(
                    f"local routes {first['pair']}/{first['ball']} and "
                    f"{second['pair']}/{second['ball']} have only "
                    f"{separation:.3f} mm centerline separation"
                )


def controlled_pair_corridor_audit(board: pcbnew.BOARD) -> list[dict[str, str]]:
    vias = []
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA):
            continue
        position = item.GetPosition()
        vias.append(
            (
                pcbnew.ToMM(position.x),
                pcbnew.ToMM(position.y),
                item.GetNetname(),
            )
        )

    rows = []
    for pair in pair_definitions():
        sites = [tuple(site) for site in pair["sites_mm"]]
        for direction, limit in CORRIDOR_LIMITS.items():
            blockers: set[tuple[str, float, float]] = set()
            for start in sites:
                end = (
                    limit[0] if limit[0] is not None else start[0],
                    limit[1] if limit[1] is not None else start[1],
                )
                for x_position, y_position, net_name in vias:
                    if math.isclose(x_position, start[0], abs_tol=1e-6) and math.isclose(
                        y_position, start[1], abs_tol=1e-6
                    ):
                        continue
                    if distance_to_segment(
                        (x_position, y_position), start, end
                    ) < CORRIDOR_CLEARANCE - 1e-6:
                        blockers.add((net_name, x_position, y_position))
            mate_blockers = [
                blocker
                for blocker in blockers
                if (blocker[1], blocker[2]) in sites
            ]
            external_blockers = sorted(blockers - set(mate_blockers))
            rows.append(
                {
                    "Pair": pair["name"],
                    "Direction": direction,
                    "Recommended": (
                        "YES"
                        if CORRIDOR_RECOMMENDATIONS[pair["name"]] == direction
                        else "NO"
                    ),
                    "Mate via interactions": str(len(mate_blockers)),
                    "External blockers": str(len(external_blockers)),
                    "External blocker details": "; ".join(
                        f"{net}@{x_position:.1f},{y_position:.1f}"
                        for net, x_position, y_position in external_blockers
                    ),
                }
            )
    return rows


def decoupling_associations() -> dict[str, dict[str, str]]:
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = list(csv.DictReader(source))
    groups = [
        ("VCC core", "+1V2", "VCC", 3),
        ("VCCAUX", "+2V5", "VCCAUX", 1),
        *[
            (f"VCCIO{bank}", "+3V3", f"VCCIO{bank}", 1)
            for bank in ("0", "1", "2", "3", "4", "6", "7", "8")
        ],
    ]
    associations = {}
    capacitor_index = 13
    for group_name, rail, function, bulk_count in groups:
        for row in ball_rows:
            if row["Function"] != function:
                continue
            associations[f"C{capacitor_index}"] = {
                "Rail": rail,
                "Association": f"U1 {row['Ball']} {group_name}",
                "U1 ball": row["Ball"],
            }
            capacitor_index += 1
        for bulk_index in range(1, bulk_count + 1):
            associations[f"C{capacitor_index}"] = {
                "Rail": rail,
                "Association": f"{group_name} bulk {bulk_index}/{bulk_count}",
                "U1 ball": "",
            }
            capacitor_index += 1
    if capacitor_index != 82 or len(associations) != 69:
        raise ValueError("FPGA decoupling association set does not cover C13-C81")
    return associations


def decoupling_via_audit(board: pcbnew.BOARD) -> list[dict[str, str]]:
    vias_by_net: dict[str, list[tuple[float, float]]] = {}
    for item in board.GetTracks():
        if not isinstance(item, pcbnew.PCB_VIA):
            continue
        position = item.GetPosition()
        vias_by_net.setdefault(item.GetNetname(), []).append(
            (pcbnew.ToMM(position.x), pcbnew.ToMM(position.y))
        )

    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    assigned_power_sites = power_dogbone_sites(footprints)
    associations = decoupling_associations()
    p0_references = {row["Reference"] for row in p0_decoupling_profile()}
    capacitors = sorted(
        (
            footprint
            for footprint in board.GetFootprints()
            if re.fullmatch(r"C(?:1[3-9]|[2-7][0-9]|8[01])", footprint.GetReference())
        ),
        key=lambda footprint: int(footprint.GetReference()[1:]),
    )
    if len(capacitors) != 69:
        raise ValueError(f"expected 69 FPGA decouplers, found {len(capacitors)}")

    rows = []
    for capacitor in capacitors:
        if capacitor.GetLayer() != pcbnew.B_Cu:
            raise ValueError(f"FPGA decoupler is not on B.Cu: {capacitor.GetReference()}")
        pads = [pad for pad in capacitor.Pads() if pad.GetNumber()]
        ground_pads = [pad for pad in pads if pad.GetNetname() == "GND"]
        rail_pads = [pad for pad in pads if pad.GetNetname() != "GND"]
        if len(ground_pads) != 1 or len(rail_pads) != 1:
            raise ValueError(f"invalid FPGA decoupler nets: {capacitor.GetReference()}")
        rail_pad = rail_pads[0]
        ground_pad = ground_pads[0]
        association = associations[capacitor.GetReference()]
        if rail_pad.GetNetname() not in {"+1V2", "+2V5", "+3V3"}:
            raise ValueError(
                f"unexpected FPGA decoupler rail: {capacitor.GetReference()} "
                f"{rail_pad.GetNetname()}"
            )

        def nearest_via(pad: pcbnew.PAD) -> tuple[float, tuple[float, float]]:
            position = (
                pcbnew.ToMM(pad.GetPosition().x),
                pcbnew.ToMM(pad.GetPosition().y),
            )
            candidates = vias_by_net.get(pad.GetNetname(), [])
            if not candidates:
                raise ValueError(f"no via exists for decoupler net {pad.GetNetname()}")
            distance, via_position = min(
                (math.dist(position, candidate), candidate) for candidate in candidates
            )
            return distance, via_position

        if association["Rail"] != rail_pad.GetNetname():
            raise ValueError(
                f"decoupling association rail mismatch: {capacitor.GetReference()}"
            )
        if association["U1 ball"] and capacitor.GetReference() not in p0_references:
            rail_via = assigned_power_sites[association["U1 ball"]]
            rail_pad_position = (
                pcbnew.ToMM(rail_pad.GetPosition().x),
                pcbnew.ToMM(rail_pad.GetPosition().y),
            )
            rail_distance = math.dist(rail_pad_position, rail_via)
        else:
            rail_distance, rail_via = nearest_via(rail_pad)
        ground_distance, ground_via = nearest_via(ground_pad)
        maximum_distance = max(rail_distance, ground_distance)
        disposition = (
            "ROUTE_CANDIDATE"
            if maximum_distance <= DECOUPLING_TARGET_MAX_MM
            else "PLACEMENT_REVIEW"
            if maximum_distance <= DECOUPLING_REVIEW_MAX_MM
            else "REPLACE_REQUIRED"
        )
        rows.append(
            {
                "Reference": capacitor.GetReference(),
                "Value": capacitor.GetValue(),
                "Rail": rail_pad.GetNetname(),
                "Association": association["Association"],
                "U1 ball": association["U1 ball"],
                "Rail pad X mm": f"{pcbnew.ToMM(rail_pad.GetPosition().x):.3f}",
                "Rail pad Y mm": f"{pcbnew.ToMM(rail_pad.GetPosition().y):.3f}",
                "Nearest rail via X mm": f"{rail_via[0]:.3f}",
                "Nearest rail via Y mm": f"{rail_via[1]:.3f}",
                "Rail distance mm": f"{rail_distance:.3f}",
                "Ground pad X mm": f"{pcbnew.ToMM(ground_pad.GetPosition().x):.3f}",
                "Ground pad Y mm": f"{pcbnew.ToMM(ground_pad.GetPosition().y):.3f}",
                "Nearest ground via X mm": f"{ground_via[0]:.3f}",
                "Nearest ground via Y mm": f"{ground_via[1]:.3f}",
                "Ground distance mm": f"{ground_distance:.3f}",
                "Maximum distance mm": f"{maximum_distance:.3f}",
                "Disposition": disposition,
            }
        )
    return rows


def validate_working_layout(
    board: pcbnew.BOARD,
    sites: dict[str, tuple[float, float]],
) -> None:
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    validate_p0_model_overrides(footprints)
    u1 = footprints["U1"]
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    items = list(board.GetTracks())
    vias = [item for item in items if isinstance(item, pcbnew.PCB_VIA)]
    segments = [item for item in items if not isinstance(item, pcbnew.PCB_VIA)]
    local_segment_count = len(local_route_segments(board))
    hdmi_segment_count = len(hdmi_connector_route_segments(board))
    hdmi_transition_count = len(hdmi_transition_definitions(board))
    hdmi_fpga_segments, hdmi_layer_vias = hdmi_fpga_route_elements(board)
    sfp_segments, sfp_transition_vias = sfp_tx_route_elements(board)
    expected_vias = (
        EXPECTED_INPUT_VIAS
        + len(sites)
        + hdmi_transition_count
        + len(hdmi_layer_vias)
        + len(sfp_transition_vias)
        + P0_DECOUPLING_COUNT * 2
        + REGULATOR_LOCAL_VIA_COUNT
    )
    if len(vias) != expected_vias:
        raise ValueError(
            f"working layout has {len(vias)} vias, expected "
            f"{expected_vias}"
        )
    expected_segments = (
        EXPECTED_INPUT_SEGMENTS
        + len(sites)
        + local_segment_count
        + hdmi_segment_count
        + hdmi_transition_count
        + len(hdmi_fpga_segments)
        + len(sfp_segments)
        + P0_DECOUPLING_COUNT * 2
        + len(p0_vccaaux_feed_profile())
        + REGULATOR_LOCAL_TRACK_COUNT
    )
    if len(segments) != expected_segments:
        raise ValueError(
            f"working layout has {len(segments)} segments, expected "
            f"{expected_segments}"
        )
    definitions = plane_definitions()["zones"]
    zones = list(board.Zones())
    if len(zones) != len(definitions):
        raise ValueError(
            f"working layout has {len(zones)} zones, expected {len(definitions)}"
        )
    actual_zones = {
        (
            zone.GetZoneName(),
            board.GetLayerName(zone.GetLayer()),
            zone.GetNetname(),
        )
        for zone in zones
    }
    expected_zones = {
        (definition["name"], definition["layer"], definition["net"])
        for definition in definitions
    }
    if actual_zones != expected_zones:
        raise ValueError("working layout plane-region set does not match its source")
    validate_hdmi_lane_bank(board)
    validate_local_route_clearance(board)
    validate_hdmi_connector_route_clearance(board)
    validate_hdmi_transition_clearance(board)
    validate_hdmi_fpga_route_clearance(board)
    validate_sfp_tx_route_clearance(board)
    decoupling_via_audit(board)
    positions = [
        (
            round(pcbnew.ToMM(via.GetPosition().x), 3),
            round(pcbnew.ToMM(via.GetPosition().y), 3),
        )
        for via in vias
    ]
    if len(positions) != len(set(positions)):
        raise ValueError("working layout has shared via sites")

    for ball, site in sites.items():
        conflicts = bottom_pad_conflicts(board, site)
        if conflicts:
            raise ValueError(
                f"controlled-pair via for {ball} conflicts with bottom pads: "
                + ", ".join(conflicts)
            )
        source = pads[ball]
        distance = math.hypot(
            site[0] - pcbnew.ToMM(source.GetPosition().x),
            site[1] - pcbnew.ToMM(source.GetPosition().y),
        )
        copper_gap = distance - U1_LAND_DIAMETER / 2 - DOGBONE_VIA_DIAMETER / 2
        if copper_gap + 1e-6 < DOGBONE_CLEARANCE:
            raise ValueError(
                f"controlled-pair via for {ball} has only {copper_gap:.3f} mm land clearance"
            )

    for pair in pair_definitions():
        first, second = pair["balls"]
        separation = math.hypot(
            sites[first][0] - sites[second][0],
            sites[first][1] - sites[second][1],
        )
        if not math.isclose(separation, 0.8, abs_tol=1e-6):
            raise ValueError(
                f"controlled pair {pair['name']} via separation is {separation:.3f} mm"
            )


def write_reports(
    rows: list[dict[str, str]],
    plane_rows: list[dict[str, str]],
    corridor_rows: list[dict[str, str]],
    local_route_rows: list[dict[str, str]],
    hdmi_bank_rows: list[dict[str, str]],
    hdmi_route_rows: list[dict[str, str]],
    hdmi_transition_rows: list[dict[str, str]],
    hdmi_fpga_route_rows: list[dict[str, str]],
    sfp_tx_route_rows: list[dict[str, str]],
    decoupling_rows: list[dict[str, str]],
    regulator_placement_rows: list[dict[str, str]],
    regulator_route_rows: list[dict[str, str]],
    regulator_track_count: int,
    regulator_via_count: int,
) -> None:
    fieldnames = [
        "Pair",
        "Ball",
        "Net",
        "Via X mm",
        "Via Y mm",
        "Trace mm",
        "Via mm",
    ]
    with CSV_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    plane_fieldnames = [
        "Region",
        "Layer",
        "Net",
        "Priority",
        "Clearance mm",
        "Covered vias",
    ]
    with PLANE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=plane_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(plane_rows)
    corridor_fieldnames = [
        "Pair",
        "Direction",
        "Recommended",
        "Mate via interactions",
        "External blockers",
        "External blocker details",
    ]
    with CORRIDOR_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=corridor_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(corridor_rows)
    local_route_fieldnames = [
        "Pair",
        "Ball",
        "Net",
        "Layer",
        "Segment",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Length mm",
    ]
    with LOCAL_ROUTE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=local_route_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(local_route_rows)
    conductor_lengths: dict[str, dict[str, float]] = {}
    for row in local_route_rows:
        pair_lengths = conductor_lengths.setdefault(row["Pair"], {})
        pair_lengths[row["Ball"]] = pair_lengths.get(row["Ball"], 0.0) + float(
            row["Length mm"]
        )
    length_rows = []
    for pair_name in sorted(conductor_lengths):
        lengths = conductor_lengths[pair_name]
        ordered = sorted(lengths.items())
        length_rows.append(
            {
                "Pair": pair_name,
                "First ball": ordered[0][0],
                "First length mm": f"{ordered[0][1]:.3f}",
                "Second ball": ordered[1][0],
                "Second length mm": f"{ordered[1][1]:.3f}",
                "Local mismatch mm": f"{abs(ordered[0][1] - ordered[1][1]):.3f}",
            }
        )
    length_fieldnames = [
        "Pair",
        "First ball",
        "First length mm",
        "Second ball",
        "Second length mm",
        "Local mismatch mm",
    ]
    with LOCAL_LENGTH_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=length_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(length_rows)
    hdmi_fieldnames = [
        "Lane",
        "Pair",
        "Polarity",
        "X mm",
        "Capacitor",
        "ESD",
        "FPGA-side net",
        "Connector-side net",
    ]
    with HDMI_BANK_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=hdmi_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(hdmi_bank_rows)
    hdmi_route_fieldnames = [
        "Pair",
        "Polarity",
        "Net",
        "Layer",
        "Segment",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Length mm",
    ]
    with HDMI_ROUTE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=hdmi_route_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(hdmi_route_rows)
    hdmi_transition_fieldnames = [
        "Pair",
        "Polarity",
        "Capacitor",
        "Net",
        "Layer",
        "Start X mm",
        "Start Y mm",
        "Via X mm",
        "Via Y mm",
        "Track length mm",
        "Via mm",
    ]
    with HDMI_TRANSITION_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=hdmi_transition_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(hdmi_transition_rows)
    hdmi_fpga_route_fieldnames = [
        "Pair",
        "Polarity",
        "Net",
        "Layer",
        "Section",
        "Segment",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Length mm",
    ]
    with HDMI_FPGA_ROUTE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=hdmi_fpga_route_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(hdmi_fpga_route_rows)
    sfp_fieldnames = [
        "Polarity",
        "Net",
        "Layer",
        "Section",
        "Segment",
        "Start X mm",
        "Start Y mm",
        "End X mm",
        "End Y mm",
        "Length mm",
    ]
    with SFP_TX_ROUTE_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=sfp_fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sfp_tx_route_rows)
    sfp_local = {"P": 0.0, "N": 0.0}
    for row in local_route_rows:
        if row["Pair"] == "SFP_TX":
            sfp_local[row["Net"][-1]] += float(row["Length mm"])
    sfp_routed = {"P": 0.0, "N": 0.0}
    for row in sfp_tx_route_rows:
        sfp_routed[row["Polarity"]] += float(row["Length mm"])
    sfp_total = {
        polarity: sfp_local[polarity] + sfp_routed[polarity]
        for polarity in ("P", "N")
    }
    sfp_length_rows = [
        {
            "P local mm": f"{sfp_local['P']:.3f}",
            "P routed mm": f"{sfp_routed['P']:.3f}",
            "P total mm": f"{sfp_total['P']:.3f}",
            "N local mm": f"{sfp_local['N']:.3f}",
            "N routed mm": f"{sfp_routed['N']:.3f}",
            "N total mm": f"{sfp_total['N']:.3f}",
            "P minus N mm": f"{sfp_total['P'] - sfp_total['N']:.3f}",
        }
    ]
    with SFP_TX_LENGTH_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(output, fieldnames=list(sfp_length_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(sfp_length_rows)
    decoupling_fieldnames = [
        "Reference",
        "Value",
        "Rail",
        "Association",
        "U1 ball",
        "Rail pad X mm",
        "Rail pad Y mm",
        "Nearest rail via X mm",
        "Nearest rail via Y mm",
        "Rail distance mm",
        "Ground pad X mm",
        "Ground pad Y mm",
        "Nearest ground via X mm",
        "Nearest ground via Y mm",
        "Ground distance mm",
        "Maximum distance mm",
        "Disposition",
    ]
    with DECOUPLING_AUDIT_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=decoupling_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(decoupling_rows)
    local_by_polarity: dict[str, dict[str, float]] = {}
    for row in local_route_rows:
        if not row["Pair"].startswith("HDMI_"):
            continue
        polarity = "N" if row["Net"].endswith("_N") else "P"
        pair_lengths = local_by_polarity.setdefault(row["Pair"], {"N": 0.0, "P": 0.0})
        pair_lengths[polarity] += float(row["Length mm"])
    connector_by_polarity: dict[str, dict[str, float]] = {}
    for row in hdmi_route_rows:
        pair_lengths = connector_by_polarity.setdefault(
            row["Pair"], {"N": 0.0, "P": 0.0}
        )
        pair_lengths[row["Polarity"]] += float(row["Length mm"])
    transition_by_polarity: dict[str, dict[str, float]] = {}
    for row in hdmi_transition_rows:
        pair_lengths = transition_by_polarity.setdefault(
            row["Pair"], {"N": 0.0, "P": 0.0}
        )
        pair_lengths[row["Polarity"]] += float(row["Track length mm"])
    fpga_by_polarity: dict[str, dict[str, float]] = {}
    for row in hdmi_fpga_route_rows:
        pair_lengths = fpga_by_polarity.setdefault(
            row["Pair"], {"N": 0.0, "P": 0.0}
        )
        pair_lengths[row["Polarity"]] += float(row["Length mm"])
    fpga_length_rows = []
    for pair_name in sorted(fpga_by_polarity):
        lengths = fpga_by_polarity[pair_name]
        fpga_length_rows.append(
            {
                "Pair": pair_name,
                "N FPGA-side mm": f"{lengths['N']:.3f}",
                "P FPGA-side mm": f"{lengths['P']:.3f}",
                "N minus P mm": f"{lengths['N'] - lengths['P']:.3f}",
            }
        )
    with HDMI_FPGA_LENGTH_REPORT.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output,
            fieldnames=["Pair", "N FPGA-side mm", "P FPGA-side mm", "N minus P mm"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(fpga_length_rows)
    budget_rows = []
    for pair_name in sorted(connector_by_polarity):
        local = local_by_polarity[pair_name]
        connector = connector_by_polarity[pair_name]
        transition = transition_by_polarity[pair_name]
        fpga = fpga_by_polarity[pair_name]
        negative_total = local["N"] + connector["N"] + transition["N"] + fpga["N"]
        positive_total = local["P"] + connector["P"] + transition["P"] + fpga["P"]
        delta = negative_total - positive_total
        budget_rows.append(
            {
                "Pair": pair_name,
                "N local mm": f"{local['N']:.3f}",
                "N connector mm": f"{connector['N']:.3f}",
                "N transition mm": f"{transition['N']:.3f}",
                "N FPGA-side mm": f"{fpga['N']:.3f}",
                "N subtotal mm": f"{negative_total:.3f}",
                "P local mm": f"{local['P']:.3f}",
                "P connector mm": f"{connector['P']:.3f}",
                "P transition mm": f"{transition['P']:.3f}",
                "P FPGA-side mm": f"{fpga['P']:.3f}",
                "P subtotal mm": f"{positive_total:.3f}",
                "N minus P mm": f"{delta:.3f}",
                "Compensate": (
                    f"P +{delta:.3f} mm" if delta > 0 else f"N +{-delta:.3f} mm"
                ),
            }
        )
    budget_fieldnames = [
        "Pair",
        "N local mm",
        "N connector mm",
        "N transition mm",
        "N FPGA-side mm",
        "N subtotal mm",
        "P local mm",
        "P connector mm",
        "P transition mm",
        "P FPGA-side mm",
        "P subtotal mm",
        "N minus P mm",
        "Compensate",
    ]
    with HDMI_LENGTH_BUDGET.open("w", newline="", encoding="ascii") as output:
        writer = csv.DictWriter(
            output, fieldnames=budget_fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(budget_rows)
    maximum_hdmi_budget_mismatch = max(
        abs(float(row["N minus P mm"])) for row in budget_rows
    )
    maximum_local_mismatch = max(
        float(row["Local mismatch mm"]) for row in length_rows
    )
    routed_feeds = plane_definitions()["routed_feed_required"]
    routed_feed_count = sum(routed_feeds.values())
    hdmi_layer_via_count = sum(
        len(conductor["sections"]) - 1
        for route in hdmi_fpga_route_definitions()["routes"]
        for conductor in route["conductors"]
    )
    sfp_transition_via_count = sum(
        len(conductor["sections"]) - 1
        for conductor in sfp_tx_route_definition()["conductors"]
    )
    decoupling_counts: dict[str, int] = {}
    for row in decoupling_rows:
        decoupling_counts[row["Disposition"]] = (
            decoupling_counts.get(row["Disposition"], 0) + 1
        )
    ground_plane_coverage = {
        row["Region"]: int(row["Covered vias"])
        for row in plane_rows
        if row["Region"] in {"L2_GND", "L5_GND"}
    }
    if set(ground_plane_coverage.values()) != {234}:
        raise ValueError("regulator promotion did not add 15 entries to both GND planes")
    REPORT.write_text(
        "\n".join(
            [
                "# AruviX ECP5 rev-A working-layout report",
                "",
                "Status: **canonical generated working PCB; incomplete routing and not",
                "approved for fabrication**.",
                "",
                "- Footprints: 296",
                "- Nets: 445",
                f"- Through vias: {EXPECTED_INPUT_VIAS + len(rows) + len(hdmi_transition_rows) + hdmi_layer_via_count + sfp_transition_via_count + P0_DECOUPLING_COUNT * 2 + regulator_via_count}",
                f"- Routed copper segments: {EXPECTED_INPUT_SEGMENTS + len(rows) + len(local_route_rows) + len(hdmi_route_rows) + len(hdmi_transition_rows) + len(hdmi_fpga_route_rows) + len(sfp_tx_route_rows) + P0_DECOUPLING_COUNT * 2 + len(p0_vccaaux_feed_profile()) + regulator_track_count}",
                "- Assigned low-speed/configuration dogbones: 56",
                "- Required power/ground dogbones: 229",
                f"- Controlled-pair dogbones: {len(rows)} across {len(pair_definitions())} pairs",
                f"- Controlled-pair local exit segments: {len(local_route_rows)} on L3",
                f"- Maximum uncompensated local pair mismatch: {maximum_local_mismatch:.3f} mm",
                f"- Lane-ordered HDMI support components: {len(hdmi_bank_rows) * 2}",
                f"- Routed HDMI connector-side segments: {len(hdmi_route_rows)} on L1",
                f"- HDMI FPGA-side transition vias: {len(hdmi_transition_rows)}",
                f"- Routed HDMI FPGA-side segments: {len(hdmi_fpga_route_rows)} on L3/L6",
                f"- HDMI L3/L6 layer-change vias: {hdmi_layer_via_count}",
                f"- Maximum routed HDMI pair mismatch: {maximum_hdmi_budget_mismatch:.3f} mm",
                f"- Routed SFP TX segments: {len(sfp_tx_route_rows)} on L3/L1",
                f"- SFP TX transition vias: {sfp_transition_via_count}",
                f"- Routed SFP TX pair mismatch: {abs(sfp_total['P'] - sfp_total['N']):.3f} mm",
                "- Controlled-pair via separation: 0.80 mm",
                "- Shared via sites: 0",
                "- Bottom-pad conflicts: 0",
                f"- Provisional plane regions: {len(plane_rows)}",
                f"- L2/L5 ground-plane coverage: {ground_plane_coverage['L2_GND']} GND entries per layer",
                "- L4 local plane coverage: 104 power entries",
                f"- L4 entries requiring routed feeds: {routed_feed_count}",
                f"- FPGA decouplers meeting {DECOUPLING_TARGET_MAX_MM:.1f} mm via target: {decoupling_counts.get('ROUTE_CANDIDATE', 0)}/69",
                f"- FPGA decouplers within {DECOUPLING_REVIEW_MAX_MM:.1f} mm review limit: {decoupling_counts.get('PLACEMENT_REVIEW', 0)}",
                f"- FPGA decouplers requiring replacement: {decoupling_counts.get('REPLACE_REQUIRED', 0)}",
                f"- +2V5/VCCAUX L4 routed-feed segments: {len(p0_vccaaux_feed_profile())}",
                f"- Placed regulator local-loop components: {len(regulator_placement_rows)}",
                f"- Regulator local route groups: {len(regulator_route_rows)}",
                f"- Regulator local copper segments: {regulator_track_count}",
                f"- Regulator local vias: {regulator_via_count}",
                "",
                "## Current controlled-pair decision",
                "",
                "HDMI D0/D1/D2/clock and SFP TX use adjacent paired through vias because",
                "a symmetric straight F.Cu escape was not available for both members of",
                "each pair. Validated HDMI routing reaches the support bank, and SFP TX",
                "reaches J1 through a single paired transition near the connector.",
                "",
                "## Plane feasibility decision",
                "",
                "L2 and L5 remain uninterrupted GND reference planes. L4 extends the",
                "+3V3 region north/east and the higher-priority +1V2 region south to",
                "cover all 48 matching P0 cluster rail vias. Separate DCU0 VCCA and",
                "VCCAUX islands remain local to the BGA. Board-level regulator feeds",
                "and final plane neck widths remain outstanding.",
                "",
                "The nine interleaved +2V5 entries use the generated L4 tree rather",
                "than a misleading central plane island. The individual DCU0 TX/RX",
                "1.2 V entries still need routed feeds from their filtered supplies.",
                "",
                "## Controlled-pair corridor audit",
                "",
                "HDMI D0, D2, and clock prefer westbound BGA exits. Each has zero",
                "external via blockers; the one reported interaction is the other via",
                "in the same horizontal pair and requires a short synchronized fanout.",
                "HDMI D1 uses the north corridor after relocating the RESET_N dogbone",
                "from its original 142.0,105.4 mm site.",
                "",
                "SFP TX prefers a southbound exit. AE7 GND has only the two SFP via",
                "sites and the two south-corridor sites as legal dogbones. Reserving",
                "the P-side corridor therefore moves its required GND via to",
                "145.2,123.8 mm. Both conductors use a coordinated left dogleg through",
                "the 0.6 mm window between adjacent GND vias under the current",
                "one-via-per-ground and through-via assumptions.",
                "",
                "The local fans intentionally stop before length compensation. HDMI",
                "D0/D2/clock each carry 0.833 mm local skew and SFP TX carries",
                "0.248 mm; downstream pair routing must compensate these values.",
                "",
                "## HDMI support-bank placement",
                "",
                "C125/C124 through C119/C118 and D8/D7 through D2/D1 form eight",
                "monotonic lanes ordered clock, D0, D1, and D2, using 1.55 mm",
                "intra-pair and 2.00 mm inter-pair pitch. The ESD",
                "devices occupy two staggered side-shunt rows nearest J4, with each",
                "signal pad aligned to its lane and each GND pad offset laterally. The",
                "AC-coupling row is nearest U1. F2 moved to the bottom side behind J4",
                "so it no longer blocks the signal lanes or their transition vias.",
                "",
                "J4 now fans into the eight connector-side lanes on F.Cu, passes",
                "through each ESD signal pad without a test-point stub, and terminates",
                "at capacitor pad 2. Each FPGA-side capacitor pad connects to a",
                "dedicated 0.50/0.20 mm through via at y=100.0 mm. The transition",
                "row has no conflicts with pads, existing vias, or routed copper.",
                "Clock remains on L3. D0 and D1 change to L6; D2 uses a short L6",
                "crossover west of the BGA and returns to L3 above the bottom-side",
                "component field. Eight validated 0.50/0.20 mm layer-change vias keep",
                "L2 and L5 as solid ground references. Conductor tuning leaves at most",
                f"{maximum_hdmi_budget_mismatch:.3f} mm routed mismatch.",
                "",
                "## FPGA decoupling feasibility",
                "",
                "P0 promotes all 57 per-ball bypass parts to Lattice's preferred 0201",
                "package and materializes the standard-through-via plane-coupled profile",
                "on B.Cu. Each capacitor has separate 0.55 mm rail and GND stubs into",
                "0.45/0.20 mm ordinary through vias. The regulator input/output and",
                "feed-forward capacitors now use the promoted local-loop placement.",
                "",
                "This closes local pad-to-via geometry only. Assigned ball-dogbone to",
                "rail-via spreading distances remain about 9-29 mm, so the profile is a",
                "learning-board assumption rather than production PDN evidence. L4 covers",
                "all 48 +1V2/+3V3 cluster rail vias. The nine +2V5 cluster vias connect",
                "to all nine interleaved VCCAUX BGA vias through an 80-segment, 0.10 mm",
                "L4 tree that leaves both GND planes untouched. Assembler acceptance of",
                "0201 placement and 0.10/0.10 mm fabrication are required before release.",
                "",
                "## Regulator local loops",
                "",
                "All three TPS62A03A channels use the clearance-audited trial geometry.",
                "SW faces the inductor, high-current copper widens to 0.80 mm after",
                "0.20 mm SOT-563 pin necks, and the feedback networks remain opposite",
                "the switching nodes. Fifteen new ground-return vias enter both solid",
                "ground planes. Board-level +5V_PROTECTED distribution, output-plane",
                "necks, and SEQ_EN/PG routing remain open.",
                "",
                "## Next routing gates",
                "",
                "- Fill and visually inspect the provisional zones in KiCad after each",
                "  routing or placement change.",
                "- Refill and visually audit +1V2/+2V5/+3V3 interaction on L4, then",
                "  confirm the +2V5 tree remains connected and does not isolate zones.",
                "- Run a spreading-inductance/PDN estimate and obtain assembler approval",
                "  for 0201 placement before fabrication release.",
                "- Route regulator input/output distribution and PG/SEQ_EN before",
                "  board-level signal routing.",
                "",
                "Per-ball paired-via geometry is recorded in `controlled-pair-egress.csv`.",
                "Plane coverage is recorded in `plane-region-coverage.csv`.",
                "Straight-ray pair evidence is recorded in",
                "`controlled-pair-corridor-audit.csv`.",
                "Per-segment local escape geometry is recorded in",
                "`controlled-pair-local-routes.csv`.",
                "Local conductor lengths and required compensation are recorded in",
                "`controlled-pair-local-lengths.csv`.",
                "The HDMI lane order is recorded in `hdmi-lane-bank.csv`.",
                "Connector-side HDMI copper is recorded in `hdmi-connector-routes.csv`.",
                "FPGA-side HDMI transition geometry is recorded in",
                "`hdmi-transition-vias.csv`.",
                "FPGA-side HDMI routing and tuning are recorded in",
                "`hdmi-fpga-side-routes.csv` and `hdmi-fpga-side-lengths.csv`.",
                "Combined routed HDMI skew is recorded in",
                "`hdmi-route-length-budget.csv`.",
                "SFP TX routing and combined skew are recorded in",
                "`sfp-tx-route.csv` and `sfp-tx-lengths.csv`.",
                "The FPGA decoupling local-via audit is recorded in",
                "`fpga-decoupling-via-audit.csv`.",
                "Regulator placement and local-loop evidence is recorded in",
                "`../placement/regulator-layout-trial.csv` and",
                "`../routing/regulator-layout-trial.csv`.",
                "",
            ]
        ),
        encoding="ascii",
    )


def generate() -> int:
    board = pcbnew.LoadBoard(str(INPUT))
    hdmi_bank_rows = apply_hdmi_lane_bank(board)
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    apply_p0_model_overrides(footprints)
    u1 = footprints["U1"]
    ensure_u1_envelope_model(u1)
    pads = {pad.GetNumber(): pad for pad in u1.Pads()}
    with BALL_MAP.open(newline="", encoding="ascii") as source:
        ball_rows = {row["Ball"]: row for row in csv.DictReader(source)}
    sites = controlled_pair_sites()
    pair_by_ball = {
        ball: pair["name"]
        for pair in pair_definitions()
        for ball in pair["balls"]
    }
    rows = []
    for ball in sorted(sites):
        pad = pads[ball]
        site = sites[ball]
        endpoint = point(*site)
        add_track(board, ball, pad.GetNet(), pad.GetPosition(), endpoint, DOGBONE_WIDTH)
        add_via(board, ball, pad.GetNet(), endpoint)
        rows.append(
            {
                "Pair": pair_by_ball[ball],
                "Ball": ball,
                "Net": pad.GetNetname(),
                "Via X mm": f"{site[0]:.3f}",
                "Via Y mm": f"{site[1]:.3f}",
                "Trace mm": f"{DOGBONE_WIDTH:.2f}",
                "Via mm": f"{DOGBONE_VIA_DIAMETER:.2f}/{DOGBONE_DRILL:.2f}",
            }
        )
        if ball_rows[ball]["Treatment"] not in {"ACTIVE", "ROUTED"}:
            raise ValueError(f"controlled-pair ball {ball} has unexpected treatment")

    local_route_rows = add_local_controlled_routes(board, pads, sites)
    hdmi_route_rows = add_hdmi_connector_routes(board)
    hdmi_transition_rows = add_hdmi_transition_vias(board)
    hdmi_fpga_route_rows = add_hdmi_fpga_routes(board)
    sfp_tx_route_rows = add_sfp_tx_route(board)
    p0_decoupling_rows = apply_p0_decoupling_profile(board)
    if len(p0_decoupling_rows) != P0_DECOUPLING_COUNT:
        raise ValueError("P0 decoupling profile did not fully materialize")
    p0_vccaaux_rows = add_p0_vccaaux_feed(board)
    regulator_track_start = sum(
        isinstance(item, pcbnew.PCB_TRACK) and not isinstance(item, pcbnew.PCB_VIA)
        for item in board.GetTracks()
    )
    regulator_via_start = sum(
        isinstance(item, pcbnew.PCB_VIA) for item in board.GetTracks()
    )
    regulator_placement_rows, regulator_route_rows = apply_regulator_layout(board)
    regulator_track_count = sum(
        isinstance(item, pcbnew.PCB_TRACK) and not isinstance(item, pcbnew.PCB_VIA)
        for item in board.GetTracks()
    ) - regulator_track_start
    regulator_via_count = sum(
        isinstance(item, pcbnew.PCB_VIA) for item in board.GetTracks()
    ) - regulator_via_start
    if (regulator_track_count, regulator_via_count) != (
        REGULATOR_LOCAL_TRACK_COUNT,
        REGULATOR_LOCAL_VIA_COUNT,
    ):
        raise ValueError(
            "regulator promotion geometry drifted: "
            f"{regulator_track_count} tracks, {regulator_via_count} vias"
        )
    decoupling_rows = decoupling_via_audit(board)
    plane_rows = add_plane_regions(board)
    corridor_rows = controlled_pair_corridor_audit(board)

    board.GetTitleBlock().SetRevision("1.7-regulator-local-loops")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(OUTPUT), board)
    write_project(OUTPUT)
    write_reports(
        sorted(rows, key=lambda row: (row["Pair"], row["Ball"])),
        plane_rows,
        corridor_rows,
        local_route_rows,
        hdmi_bank_rows,
        hdmi_route_rows,
        hdmi_transition_rows,
        hdmi_fpga_route_rows,
        sfp_tx_route_rows,
        decoupling_rows,
        regulator_placement_rows,
        regulator_route_rows,
        regulator_track_count,
        regulator_via_count,
    )
    saved = pcbnew.LoadBoard(str(OUTPUT))
    validate_working_layout(saved, sites)
    validate_regulator_layout(
        saved,
        regulator_placement_rows,
        regulator_route_rows,
    )
    return len(rows)


def main() -> None:
    count = generate()
    print(f"PASS: generated canonical working layout with {count} controlled-pair dogbones")


if __name__ == "__main__":
    main()
