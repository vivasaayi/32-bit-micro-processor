#!/usr/bin/env python3
"""Populate a separate rev-A staging PCB from the KiCad XML netlist."""

from __future__ import annotations

import argparse
import json
import tempfile
import xml.etree.ElementTree as ET
import uuid
from pathlib import Path

import pcbnew

from generate_placement_manifest import (
    OUTPUT as MANIFEST,
    ROOT,
    export_netlist,
    footprint_path,
    parse_components,
    reference_key,
)


BASE_BOARD = ROOT / "aruvix-ecp5.kicad_pcb"
BASE_PROJECT = ROOT / "aruvix-ecp5.kicad_pro"
NETCLASS_ASSIGNMENTS = ROOT / "fabrication" / "provisional-netclass-assignments.json"
OUTPUT = ROOT / "placement" / "aruvix-ecp5-placement-staging.kicad_pcb"
PROJECT_ROOT_UUID = "bc8a17bd-301f-5fb2-8cc5-b795d462405b"

STAGING_LEFT = 215.0
STAGING_TOP = 75.0
STAGING_RIGHT = 490.0
STAGING_GAP = 3.0

# KiCad's REF0038A footprint represents each physically fused copper land by
# its first package-pin number. Keep the schematic's explicit duplicate pins
# while mapping their nets to the corresponding PCB land.
PAD_ALIASES = {
    ("U9", "21"): "20",
    ("U9", "22"): "20",
    ("U9", "24"): "23",
    ("U9", "25"): "23",
    ("U9", "33"): "32",
    ("U9", "35"): "34",
}


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/ecp5-placement/{name}"))


def set_uuid(item: pcbnew.EDA_ITEM, name: str) -> None:
    item.m_Uuid.Clone(pcbnew.KIID(stable_uuid(name)))


def stabilize_footprint_uuids(footprint: pcbnew.FOOTPRINT) -> None:
    reference = footprint.GetReference()
    set_uuid(footprint, f"{reference}/footprint")
    collections = (
        ("field", list(footprint.GetFields())),
        ("graphic", list(footprint.GraphicalItems())),
        ("pad", list(footprint.Pads())),
        ("zone", list(footprint.Zones())),
    )
    for kind, items in collections:
        for index, item in enumerate(items):
            suffix = item.GetNumber() if kind == "pad" else str(index)
            set_uuid(item, f"{reference}/{kind}/{index}/{suffix}")


def load_footprint(identifier: str) -> pcbnew.FOOTPRINT:
    resolved = footprint_path(identifier)
    footprint = pcbnew.FootprintLoad(str(resolved.parent), resolved.stem)
    if footprint is None:
        raise RuntimeError(f"unable to load footprint: {identifier}")
    footprint.SetFPIDAsString(identifier)
    return footprint


def schematic_path(component: ET.Element) -> str:
    sheet = component.find("sheetpath")
    sheet_path = sheet.get("tstamps", "/") if sheet is not None else "/"
    component_uuid = component.findtext("tstamps") or ""
    return f"/{PROJECT_ROOT_UUID}{sheet_path}{component_uuid}"


def tile_footprints(footprints: list[pcbnew.FOOTPRINT]) -> None:
    cursor_x = STAGING_LEFT
    cursor_y = STAGING_TOP
    row_height = 0.0
    for footprint in footprints:
        footprint.SetPosition(point(0, 0))
        bbox = footprint.GetBoundingBox()
        width = max(2.0, pcbnew.ToMM(bbox.GetWidth()))
        height = max(2.0, pcbnew.ToMM(bbox.GetHeight()))
        if cursor_x + width > STAGING_RIGHT:
            cursor_x = STAGING_LEFT
            cursor_y += row_height + STAGING_GAP
            row_height = 0.0

        offset_x = pcbnew.ToMM(bbox.GetX())
        offset_y = pcbnew.ToMM(bbox.GetY())
        footprint.SetPosition(point(cursor_x - offset_x, cursor_y - offset_y))
        cursor_x += width + STAGING_GAP
        row_height = max(row_height, height)


def validate_saved_board(
    output: Path, component_count: int, net_count: int
) -> None:
    board = pcbnew.LoadBoard(str(output))
    footprints = list(board.GetFootprints())
    if len(footprints) != component_count:
        raise ValueError(
            f"saved board has {len(footprints)} footprints, expected {component_count}"
        )
    references = [footprint.GetReference() for footprint in footprints]
    if len(set(references)) != component_count:
        raise ValueError("saved board has duplicate footprint references")
    uuids = [footprint.m_Uuid.AsString() for footprint in footprints]
    if len(set(uuids)) != component_count:
        raise ValueError("saved board has duplicate footprint UUIDs")
    if board.GetNetInfo().GetNetCount() != net_count:
        raise ValueError(
            f"saved board has {board.GetNetInfo().GetNetCount()} nets, "
            f"expected {net_count}"
        )

    u1 = next(footprint for footprint in footprints if footprint.GetReference() == "U1")
    if u1.GetPosition() != point(150.0, 115.0):
        raise ValueError("saved board moved U1 from its provisional datum")
    inside_staging_boundary = [
        footprint.GetReference()
        for footprint in footprints
        if footprint.GetReference() != "U1"
        and pcbnew.ToMM(footprint.GetBoundingBox().GetX()) < STAGING_LEFT
    ]
    if inside_staging_boundary:
        raise ValueError(
            "non-U1 footprints entered the provisional board region: "
            + ", ".join(inside_staging_boundary)
        )


def write_staging_project(output: Path, xml_root: ET.Element) -> None:
    project = json.loads(BASE_PROJECT.read_text(encoding="utf-8"))
    net_settings = project.get("net_settings", {})
    net_settings["netclass_assignments"] = load_provisional_netclass_assignments()
    classes = {
        net_class.get("name", "") for net_class in net_settings.get("classes", [])
    }
    assignments = net_settings.get("netclass_assignments", {})
    net_names = {
        net.get("name", "") for net in xml_root.findall("./nets/net")
    }
    missing_nets = sorted(set(assignments) - net_names)
    if missing_nets:
        raise ValueError(
            "project netclasses reference unknown schematic nets: "
            + ", ".join(missing_nets)
        )
    assigned_classes = {
        class_name
        for value in assignments.values()
        for class_name in (value if isinstance(value, list) else [value])
    }
    missing_classes = sorted(assigned_classes - classes)
    if missing_classes:
        raise ValueError(
            "project netclass assignments reference undeclared classes: "
            + ", ".join(missing_classes)
        )

    project_path = output.with_suffix(".kicad_pro")
    project["meta"]["filename"] = project_path.name
    project_path.write_text(
        json.dumps(project, indent=2, ensure_ascii=True) + "\n",
        encoding="ascii",
    )


def load_provisional_netclass_assignments() -> dict[str, list[str]]:
    source = json.loads(NETCLASS_ASSIGNMENTS.read_text(encoding="ascii"))
    if source.get("schema") != 1:
        raise ValueError("unsupported provisional netclass-assignment schema")
    assignments = source.get("assignments")
    if not isinstance(assignments, dict):
        raise ValueError("provisional netclass assignments must be an object")
    return assignments


def populate_board(netlist: Path, output: Path) -> tuple[int, int, int]:
    rows = parse_components(netlist)
    row_by_ref = {row["Reference"]: row for row in rows}
    xml_root = ET.parse(netlist).getroot()
    component_nodes = {
        component.get("ref", ""): component
        for component in xml_root.findall("./components/comp")
    }

    board = pcbnew.LoadBoard(str(BASE_BOARD))
    existing = list(board.GetFootprints())
    if [footprint.GetReference() for footprint in existing] != ["U1"]:
        raise ValueError("base board must contain exactly the provisional U1 footprint")

    footprints: dict[str, pcbnew.FOOTPRINT] = {"U1": existing[0]}
    staged: list[pcbnew.FOOTPRINT] = []
    ordered_rows = sorted(
        rows,
        key=lambda row: (row["Priority"], reference_key(row["Reference"])),
    )
    for row in ordered_rows:
        reference = row["Reference"]
        component = component_nodes[reference]
        if reference == "U1":
            footprint = footprints[reference]
        else:
            footprint = load_footprint(row["Footprint"])
            board.Add(footprint)
            footprints[reference] = footprint
            staged.append(footprint)

        footprint.SetReference(reference)
        footprint.SetValue(row["Value"])
        footprint.SetPath(pcbnew.KIID_PATH(schematic_path(component)))
        footprint.SetDNP(row["DNP"] == "YES")
        stabilize_footprint_uuids(footprint)

    tile_footprints(staged)

    assigned_nodes = 0
    nets = xml_root.find("nets")
    if nets is None:
        raise ValueError("KiCad XML netlist has no nets section")
    for net_node in nets.findall("net"):
        code = int(net_node.get("code", "-1"))
        name = net_node.get("name", "")
        net = pcbnew.NETINFO_ITEM(board, name, code)
        board.Add(net)
        for node in net_node.findall("node"):
            reference = node.get("ref", "")
            pin = node.get("pin", "")
            footprint = footprints.get(reference)
            if footprint is None:
                raise ValueError(f"net references unknown component: {reference}")
            board_pin = PAD_ALIASES.get((reference, pin), pin)
            matching_pads = [
                pad for pad in footprint.Pads() if pad.GetNumber() == board_pin
            ]
            if not matching_pads:
                raise ValueError(
                    f"{reference} footprint has no pad {pin} (PCB pad {board_pin}) "
                    f"for net {name}"
                )
            for pad in matching_pads:
                pad.SetNet(net)
            assigned_nodes += 1

    board.GetTitleBlock().SetRevision("0.2-placement-staging")
    output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(output), board)
    write_staging_project(output, xml_root)

    if len(footprints) != len(row_by_ref):
        raise ValueError("staging board component count does not match manifest")
    net_count = len(list(nets.findall("net")))
    validate_saved_board(output, len(footprints), net_count)
    return len(footprints), net_count, assigned_nodes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlist", type=Path, help="existing KiCad XML netlist")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    if not MANIFEST.is_file():
        raise SystemExit(
            f"placement manifest not found: {MANIFEST}; run generate_placement_manifest.py"
        )

    if args.netlist:
        component_count, net_count, node_count = populate_board(
            args.netlist, args.output
        )
    else:
        with tempfile.TemporaryDirectory() as directory:
            netlist = Path(directory) / "aruvix-ecp5.xml"
            export_netlist(netlist)
            component_count, net_count, node_count = populate_board(
                netlist, args.output
            )

    print(
        f"PASS: staged {component_count} footprints with {net_count} nets and "
        f"{node_count} net nodes in {args.output}"
    )


if __name__ == "__main__":
    main()
