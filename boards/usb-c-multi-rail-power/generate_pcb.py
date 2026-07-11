#!/usr/bin/env python3
"""Generate the rev-0.1 four-layer PCB from the reviewed schematic contract.

Run this script with KiCad's bundled Python interpreter so the pcbnew module
matches the installed board-file format.  Placement and routing are generated
deterministically; a KiCad project lock prevents overwriting an open board.
"""

from __future__ import annotations

import argparse
import uuid
from pathlib import Path

import pcbnew


HERE = Path(__file__).resolve().parent
KICAD_FP = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
PROJECT = "usb-c-multi-rail-power"
ROOT_UUID = "33444652-f2f1-5a86-ad47-98d3856be511"
DEFAULT_OUT = HERE / f"{PROJECT}.kicad_pcb"

LEFT, RIGHT, TOP, BOTTOM = 100.0, 215.0, 75.0, 170.0


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{PROJECT}/{name}"))


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
parser.add_argument(
    "--force",
    action="store_true",
    help="replace the production board even if a KiCad project lock exists",
)
args = parser.parse_args()
OUT = args.output.expanduser().resolve()

project_lock = HERE / f"~{PROJECT}.kicad_pro.lck"
if OUT == DEFAULT_OUT.resolve() and project_lock.exists() and not args.force:
    raise SystemExit(
        f"Refusing to replace {OUT}: {project_lock.name} exists. "
        "Close KiCad or confirm the lock is stale, then rerun with --force."
    )


board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetFileName(str(OUT))
board.GetTitleBlock().SetTitle("USB-C PD Four-Rail Power Module")
board.GetTitleBlock().SetCompany("AruviX Platform")
board.GetTitleBlock().SetRevision("0.1-layout")

settings = board.GetDesignSettings()
settings.m_TrackMinWidth = mm(0.15)
settings.m_ViasMinSize = mm(0.50)
settings.m_ViasMinDrill = mm(0.25)
settings.m_MinThroughDrill = mm(0.20)
settings.m_ViasMinAnnularWidth = mm(0.10)
settings.m_HoleClearance = mm(0.15)
settings.m_HoleToHoleMin = mm(0.20)
settings.m_MinClearance = mm(0.10)
settings.m_MinResolvedSpokes = 1
settings.m_SolderMaskMinWidth = mm(0.10)
board.GetAllNetClasses()["Default"].SetClearance(mm(0.10))
board.GetAllNetClasses()["Default"].SetTrackWidth(mm(0.20))


footprints: dict[str, pcbnew.FOOTPRINT] = {}


def load(
    lib: str,
    name: str,
    ref: str,
    value: str,
    x: float,
    y: float,
    angle: float = 0,
    *,
    dnp: bool = False,
    board_only: bool = False,
) -> pcbnew.FOOTPRINT:
    lib_path = HERE / "AruviX_Multi_Rail.pretty" if lib == "AruviX_Multi_Rail" else KICAD_FP / f"{lib}.pretty"
    footprint = pcbnew.FootprintLoad(str(lib_path), name)
    if footprint is None:
        raise RuntimeError(f"Unable to load {lib}:{name}")
    footprint.SetFPIDAsString(f"{lib}:{name}")
    footprint.SetReference(ref)
    footprint.SetValue(value)
    footprint.SetPosition(point(x, y))
    footprint.SetOrientationDegrees(angle)
    footprint.SetDNP(dnp)
    if board_only:
        footprint.SetAttributes(
            footprint.GetAttributes()
            | pcbnew.FP_BOARD_ONLY
            | pcbnew.FP_EXCLUDE_FROM_BOM
            | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        )
    else:
        key = ref.lower().replace("#", "flag-")
        footprint.SetPath(
            pcbnew.KIID_PATH(
                f"/{ROOT_UUID}/{stable_uuid(f'component/{key}')}"
            )
        )
    if ref.startswith(("R", "C", "D", "TP")):
        footprint.Reference().SetVisible(False)
    board.Add(footprint)
    footprints[ref] = footprint
    return footprint


def add_passive(
    lib: str,
    name: str,
    ref: str,
    value: str,
    x: float,
    y: float,
    angle: float = 0,
) -> None:
    load(lib, name, ref, value, x, y, angle)


# ---------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------

# USB connector PCB-edge datum is +3.675 mm from the footprint origin.
load(
    "Connector_USB",
    "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
    "J1",
    "USB4105-GF-A-120",
    115.0,
    BOTTOM - 3.675,
)
load(
    "Package_DFN_QFN",
    "Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4",
    "U1",
    "TPS25730AD",
    122.0,
    156.0,
    180,
)

add_passive("Diode_SMD", "D_SMB", "D1", "SMBJ16A", 130.0, 164.0, 180)
add_passive("Diode_SMD", "D_SMA", "D2", "SS34", 138.0, 164.0, 180)
add_passive("Capacitor_SMD", "C_1206_3216Metric", "C1", "4.7uF 25V X7R", 134.0, 158.0)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C2", "330pF 50V C0G", 112.0, 156.0, 90)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C3", "330pF 50V C0G", 115.0, 156.0, 90)
add_passive("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF 6.3V X7R", 113.0, 151.0, 90)
add_passive("Capacitor_SMD", "C_0805_2012Metric", "C6", "4.7uF 4V X7R", 116.0, 151.0, 90)
add_passive("Capacitor_SMD", "C_1210_3225Metric", "C7", "22uF 25V X7R", 108.0, 155.0, 90)
add_passive("Capacitor_SMD", "C_1210_3225Metric", "C8", "22uF 25V X7R", 108.0, 160.0, 90)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C9", "4.7nF 50V C0G", 104.0, 163.0)
for ref, x, y in [
    ("C32", 127.0, 154.5),
    ("C33", 127.0, 157.5),
    ("C34", 119.0, 151.0),
    ("C35", 122.0, 151.0),
]:
    add_passive("Capacitor_SMD", "C_0603_1608Metric", ref, "10nF 25V X7R", x, y, 90)

# PD straps and pull-ups are grouped above the controller and kept outside the
# raw/high-current copper corridor.
pd_resistors = [
    ("R1", "162k 1%", 108.0, 141.0),
    ("R2", "38.3k 1%", 108.0, 144.0),
    ("R3", "140k 1%", 112.0, 141.0),
    ("R4", "60.4k 1%", 112.0, 144.0),
    ("R5", "162k 1%", 116.0, 141.0),
    ("R6", "38.3k 1%", 116.0, 144.0),
    ("R7", "191k 1%", 120.0, 141.0),
    ("R8", "9.53k 1%", 120.0, 144.0),
    ("R9", "10k 1%", 124.0, 141.0),
    ("R10", "10k 1%", 124.0, 144.0),
    ("R11", "3.3k", 128.0, 141.0),
    ("R12", "3.3k", 128.0, 144.0),
    ("R13", "10k", 132.0, 141.0),
    ("R14", "1M", 104.0, 160.0),
    ("R39", "47k", 132.0, 144.0),
    ("R40", "47k", 136.0, 144.0),
]
for ref, value, x, y in pd_resistors:
    add_passive("Resistor_SMD", "R_0603_1608Metric", ref, value, x, y, 90)

load(
    "Connector_PinHeader_2.54mm",
    "PinHeader_2x06_P2.54mm_Vertical",
    "J2",
    "CONTROL / SEQUENCING",
    119.0,
    82.0,
    90,
    dnp=True,
)
load(
    "Connector_PinHeader_2.54mm",
    "PinHeader_1x04_P2.54mm_Vertical",
    "J3",
    "PD DIAGNOSTIC I2C",
    104.0,
    84.0,
    90,
    dnp=True,
)

channels = [
    {
        "key": "1V1", "u": "U2", "y": 88.0, "vout": "VOUT_1V1", "en": "EN_1V1", "pg": "PG_1V1",
        "rt": ("R15", "33.2k 1%"), "enr": "R16", "pgr": "R17", "rfbt": ("R18", "1.00k 1%"),
        "rfbb": "R19", "boot": "R20", "cin": ("C10", "C11"), "cvcc": "C12",
        "cout": [("C13", "100uF 6.3V X5R"), ("C14", "100uF 6.3V X5R"), ("C15", "100uF 6.3V X5R"), ("C16", "100uF 6.3V X5R")],
        "terminal": "J4", "header": "J5", "tpout": "TP6", "tpen": "TP10", "tppg": "TP11",
    },
    {
        "key": "1V8", "u": "U3", "y": 107.0, "vout": "VOUT_1V8", "en": "EN_1V8", "pg": "PG_1V8",
        "rt": ("R21", "22.1k 1%"), "enr": "R22", "pgr": "R23", "rfbt": ("R24", "8.06k 1%"),
        "rfbb": "R25", "boot": "R26", "cin": ("C17", "C18"), "cvcc": "C19",
        "cout": [("C20", "100uF 6.3V X5R"), ("C21", "100uF 6.3V X5R")],
        "terminal": "J6", "header": "J7", "tpout": "TP7", "tpen": "TP12", "tppg": "TP13",
    },
    {
        "key": "3V3", "u": "U4", "y": 126.0, "vout": "VOUT_3V3", "en": "EN_3V3", "pg": "PG_3V3",
        "rt": ("R27", "16.5k 1%"), "enr": "R28", "pgr": "R29", "rfbt": ("R30", "23.2k 1%"),
        "rfbb": "R31", "boot": "R32", "cin": ("C22", "C23"), "cvcc": "C24",
        "cout": [("C25", "47uF 10V X7R"), ("C26", "47uF 10V X7R")],
        "terminal": "J8", "header": "J9", "tpout": "TP8", "tpen": "TP14", "tppg": "TP15",
    },
    {
        "key": "5V0", "u": "U5", "y": 145.0, "vout": "VOUT_5V0", "en": "EN_5V0", "pg": "PG_5V0",
        "rt": ("R33", "13.0k 1%"), "enr": "R34", "pgr": "R35", "rfbt": ("R36", "40.2k 1%"),
        "rfbb": "R37", "boot": "R38", "cin": ("C27", "C28"), "cvcc": "C29",
        "cout": [("C30", "47uF 10V X7R"), ("C31", "47uF 10V X7R")],
        "terminal": "J10", "header": "J11", "tpout": "TP9", "tpen": "TP16", "tppg": "TP17",
    },
]

for channel in channels:
    y = channel["y"]
    load(
        "AruviX_Multi_Rail",
        "Texas_RDH0030A_B0QFN-30_4x6mm",
        channel["u"],
        "TPSM63603",
        165.0,
        y,
    )
    for ref, x in zip(channel["cin"], (157.0, 173.0)):
        add_passive("Capacitor_SMD", "C_1206_3216Metric", ref, "4.7uF 50V X7R", x, y, 90)
    add_passive("Capacitor_SMD", "C_0603_1608Metric", channel["cvcc"], "1uF 6.3V X7R", 166.0, y - 5.0, 90)
    for index, (ref, value) in enumerate(channel["cout"]):
        add_passive("Capacitor_SMD", "C_1210_3225Metric", ref, value, 177.0 + 4.0 * index, y + 4.5, 90)

    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["rt"][0], channel["rt"][1], 155.0, y - 6.0, 180)
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["enr"], "100k", 159.0, y - 6.0)
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["pgr"], "47k", 176.0, y - 6.0, 180)
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["rfbt"][0], channel["rfbt"][1], 169.0, y - 8.5)
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["rfbb"], "10.0k 1%", 173.0, y - 8.5)
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["boot"], "0R BOOT", 171.0, y - 2.0, 270)

    load(
        "TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        channel["terminal"],
        f"{channel['key']} POWER OUT",
        209.0,
        y + 3.0,
        90,
        dnp=True,
    )
    load(
        "Connector_PinHeader_2.54mm",
        "PinHeader_1x04_P2.54mm_Vertical",
        channel["header"],
        f"{channel['key']} BREADBOARD LIGHT LOAD",
        193.0,
        y + 3.0,
        90,
        dnp=True,
    )
    load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", channel["tpout"], channel["vout"], 188.0, y + 13.0)
    load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", channel["tpen"], channel["en"], 146.0, y - 4.0)
    load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", channel["tppg"], channel["pg"], 150.0, y + 4.0)

# PD and connector-side test access.
for ref, value, x, y in [
    ("TP1", "VBUS_RAW", 106.0, 134.0),
    ("TP2", "PD_15V", 112.0, 134.0),
    ("TP3", "CC1", 118.0, 134.0),
    ("TP4", "CC2", 124.0, 134.0),
    ("TP5", "GND", 130.0, 134.0),
    ("TP18", "PD_SINK_EN_N", 136.0, 134.0),
]:
    load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", ref, value, x, y)

for ref, x, y in [
    ("H1", 103.5, 78.5),
    ("H2", 135.0, 78.5),
    ("H3", 211.5, 166.5),
    ("H4", 103.5, 166.5),
]:
    load("MountingHole", "MountingHole_2.5mm", ref, "M2.5", x, y, board_only=True)


# ---------------------------------------------------------------------------
# Net creation and pad assignment
# ---------------------------------------------------------------------------

connections: dict[str, dict[str, str]] = {
    "J1": {
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
        "A4": "VBUS_RAW", "A9": "VBUS_RAW", "B4": "VBUS_RAW", "B9": "VBUS_RAW",
        "A5": "CC1", "B5": "CC2", "SH": "USB_SHIELD",
        "A6": "unconnected-(J1-D+-PadA6)", "B6": "unconnected-(J1-D+-PadB6)",
        "A7": "unconnected-(J1-D--PadA7)", "B7": "unconnected-(J1-D--PadB7)",
        "A8": "unconnected-(J1-SBU1-PadA8)", "B8": "unconnected-(J1-SBU2-PadB8)",
    },
    "U1": {
        "1": "PD_LDO_3V3", "2": "ADCIN1", "3": "ADCIN2", "4": "PD_LDO_1V5", "5": "ADCIN3",
        "6": "CAP_MIS_N", "7": "ADCIN4", "8": "PD_I2C_SDA", "9": "PD_I2C_SCL",
        "10": "unconnected-(U1-DBG_ACC-Pad10)", "11": "GND", "12": "GND",
        "13": "unconnected-(U1-PLUG_FLIP-Pad13)", "14": "GND", "15": "unconnected-(U1-DRAIN-Pad15)",
        "16": "GND", "17": "GND", "18": "PD_FAULT_N", "19": "PD_SINK_EN_N", "20": "PD_15V",
        "23": "VBUS_RAW", "26": "PD_RESERVED26", "27": "PD5VMAX", "28": "CC1", "29": "CC2",
        "30": "unconnected-(U1-DRAIN-Pad30)", "31": "GND", "32": "VBUS_RAW", "34": "GND",
        "36": "GND", "37": "unconnected-(U1-PLUG_EVENT-Pad37)", "38": "GND", "39": "GND",
        "40": "unconnected-(U1-DRAIN_PAD-Pad40)",
    },
    "D1": {"1": "VBUS_RAW", "2": "GND"},
    "D2": {"1": "VBUS_RAW", "2": "GND"},
    "C1": {"1": "VBUS_RAW", "2": "GND"},
    "C2": {"1": "CC1", "2": "GND"},
    "C3": {"1": "CC2", "2": "GND"},
    "C5": {"1": "PD_LDO_3V3", "2": "GND"},
    "C6": {"1": "PD_LDO_1V5", "2": "GND"},
    "C7": {"1": "PD_15V", "2": "GND"},
    "C8": {"1": "PD_15V", "2": "GND"},
    "C9": {"1": "USB_SHIELD", "2": "GND"},
    "R1": {"1": "PD_LDO_3V3", "2": "ADCIN1"}, "R2": {"1": "ADCIN1", "2": "GND"},
    "R3": {"1": "PD_LDO_3V3", "2": "ADCIN2"}, "R4": {"1": "ADCIN2", "2": "GND"},
    "R5": {"1": "PD_LDO_3V3", "2": "ADCIN3"}, "R6": {"1": "ADCIN3", "2": "GND"},
    "R7": {"1": "PD_LDO_3V3", "2": "ADCIN4"}, "R8": {"1": "ADCIN4", "2": "GND"},
    "R9": {"1": "PD_RESERVED26", "2": "GND"}, "R10": {"1": "PD5VMAX", "2": "GND"},
    "R11": {"1": "PD_LDO_3V3", "2": "PD_I2C_SDA"}, "R12": {"1": "PD_LDO_3V3", "2": "PD_I2C_SCL"},
    "R13": {"1": "PD_LDO_3V3", "2": "PD_FAULT_N"}, "R14": {"1": "USB_SHIELD", "2": "GND"},
    "R39": {"1": "PD_LDO_3V3", "2": "CAP_MIS_N"}, "R40": {"1": "PD_LDO_3V3", "2": "PD_SINK_EN_N"},
    "J2": {"1": "PD_LDO_3V3", "2": "GND", "3": "PD_FAULT_N", "4": "CAP_MIS_N", "5": "EN_1V1", "6": "PG_1V1", "7": "EN_1V8", "8": "PG_1V8", "9": "EN_3V3", "10": "PG_3V3", "11": "EN_5V0", "12": "PG_5V0"},
    "J3": {"1": "PD_LDO_3V3", "2": "GND", "3": "PD_I2C_SDA", "4": "PD_I2C_SCL"},
    "TP1": {"1": "VBUS_RAW"}, "TP2": {"1": "PD_15V"}, "TP3": {"1": "CC1"},
    "TP4": {"1": "CC2"}, "TP5": {"1": "GND"}, "TP18": {"1": "PD_SINK_EN_N"},
}

for ref in ("C32", "C33", "C34", "C35"):
    connections[ref] = {"1": "VBUS_RAW", "2": "GND"}

for channel in channels:
    key = channel["key"]
    u = channel["u"]
    vout, en, pg = channel["vout"], channel["en"], channel["pg"]
    connections[u] = {
        "1": f"RT_{key}", "2": en, "3": "PD_15V", "4": "PD_15V",
        "5": "GND", "6": "GND", "7": vout, "8": vout, "9": vout, "10": vout,
        "11": f"unconnected-({u}-SW-Pad11)", "12": vout, "13": vout, "14": vout,
        "15": vout, "16": "GND", "17": "GND", "18": "PD_15V", "19": "PD_15V",
        "20": f"CBOOT_{key}", "21": f"RBOOT_{key}",
        "22": vout if key in {"3V3", "5V0"} else "GND",
        "23": f"VCC_{key}", "24": "GND", "25": f"FB_{key}", "26": pg,
        "27": "GND", "28": "GND", "29": "GND", "30": vout,
    }
    connections[channel["cin"][0]] = {"1": "PD_15V", "2": "GND"}
    connections[channel["cin"][1]] = {"1": "PD_15V", "2": "GND"}
    connections[channel["cvcc"]] = {"1": f"VCC_{key}", "2": "GND"}
    for ref, _value in channel["cout"]:
        connections[ref] = {"1": vout, "2": "GND"}
    connections[channel["rt"][0]] = {"1": f"RT_{key}", "2": "GND"}
    connections[channel["enr"]] = {"1": "PD_LDO_3V3", "2": en}
    connections[channel["pgr"]] = {"1": "PD_LDO_3V3", "2": pg}
    connections[channel["rfbt"][0]] = {"1": vout, "2": f"FB_{key}"}
    connections[channel["rfbb"]] = {"1": f"FB_{key}", "2": "GND"}
    connections[channel["boot"]] = {"1": f"CBOOT_{key}", "2": f"RBOOT_{key}"}
    connections[channel["terminal"]] = {"1": vout, "2": "GND"}
    connections[channel["header"]] = {"1": vout, "2": vout, "3": "GND", "4": "GND"}
    connections[channel["tpout"]] = {"1": vout}
    connections[channel["tpen"]] = {"1": en}
    connections[channel["tppg"]] = {"1": pg}


def board_net_name(logical: str) -> str:
    if logical.startswith("unconnected-("):
        return logical
    return f"/{logical}"


net_keys = sorted({net for pads in connections.values() for net in pads.values()})
nets: dict[str, pcbnew.NETINFO_ITEM] = {}
for key in net_keys:
    item = pcbnew.NETINFO_ITEM(board, board_net_name(key))
    board.Add(item)
    nets[key] = item

for ref, pads in connections.items():
    if ref not in footprints:
        raise KeyError(f"connection map references missing footprint {ref}")
    seen: set[str] = set()
    for pad in footprints[ref].Pads():
        number = pad.GetNumber()
        if number in pads:
            pad.SetNet(nets[pads[number]])
            seen.add(number)
    missing = set(pads) - seen
    if missing:
        raise RuntimeError(f"{ref}: footprint missing mapped pads {sorted(missing)}")


# ---------------------------------------------------------------------------
# Board geometry, zones, and reusable routing helpers
# ---------------------------------------------------------------------------

def edge(a: tuple[float, float], b: tuple[float, float]) -> None:
    shape = pcbnew.PCB_SHAPE(board)
    shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetStart(point(*a))
    shape.SetEnd(point(*b))
    shape.SetWidth(mm(0.05))
    board.Add(shape)


for a, b in [
    ((LEFT, TOP), (RIGHT, TOP)),
    ((RIGHT, TOP), (RIGHT, BOTTOM)),
    ((RIGHT, BOTTOM), (LEFT, BOTTOM)),
    ((LEFT, BOTTOM), (LEFT, TOP)),
]:
    edge(a, b)


def add_zone(
    layer: int,
    net_key: str,
    polygon: list[tuple[float, float]],
    clearance: float = 0.25,
    priority: int = 0,
    *,
    solid: bool = False,
) -> None:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(nets[net_key])
    zone.SetLocalClearance(mm(clearance))
    zone.SetAssignedPriority(priority)
    zone.SetMinThickness(mm(0.10))
    if solid:
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in polygon:
        outline.Append(point(x, y))
    board.Add(zone)


board_outline = [
    (LEFT + 0.3, TOP + 0.3),
    (RIGHT - 0.3, TOP + 0.3),
    (RIGHT - 0.3, BOTTOM - 0.3),
    (LEFT + 0.3, BOTTOM - 0.3),
]
add_zone(pcbnew.F_Cu, "GND", board_outline, 0.25)
add_zone(pcbnew.In1_Cu, "GND", board_outline, 0.20)
add_zone(pcbnew.B_Cu, "GND", board_outline, 0.25)


def pad_xy(ref: str, number: str) -> tuple[float, float]:
    for pad in footprints[ref].Pads():
        if pad.GetNumber() == str(number):
            pos = pad.GetPosition()
            return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    raise KeyError(f"{ref}.{number}")


def track(net_key: str, coords: list[tuple[float, float]], width: float, layer: int = pcbnew.F_Cu) -> None:
    for start, end in zip(coords, coords[1:]):
        segment = pcbnew.PCB_TRACK(board)
        segment.SetLayer(layer)
        segment.SetNet(nets[net_key])
        segment.SetWidth(mm(width))
        segment.SetStart(point(*start))
        segment.SetEnd(point(*end))
        board.Add(segment)


def via(net_key: str, x: float, y: float, size: float = 0.60, drill: float = 0.30) -> tuple[float, float]:
    item = pcbnew.PCB_VIA(board)
    item.SetPosition(point(x, y))
    item.SetWidth(mm(size))
    item.SetDrill(mm(drill))
    item.SetNet(nets[net_key])
    board.Add(item)
    return x, y


def connect_pad(
    net_key: str,
    ref: str,
    number: str,
    coords: list[tuple[float, float]],
    width: float = 0.20,
    layer: int = pcbnew.F_Cu,
) -> None:
    track(net_key, [pad_xy(ref, number), *coords], width, layer)


# Protected 15 V internal-layer spine.  Each converter joins with a local via
# pair at each input capacitor; the controller end uses a larger via field.
track("PD_15V", [(141.0, 82.0), (141.0, 154.0)], 5.0, pcbnew.In2_Cu)

# Each converter gets a compact input island and a broad output island.  The
# zone engine clears SW, feedback, and ground pads while joining every fused
# VIN/VOUT land with solid copper.  A 0.2 mm neck separates adjacent input and
# output islands at the package edge.
for channel in channels:
    y = channel["y"]
    add_zone(
        pcbnew.F_Cu,
        "PD_15V",
        [(154.5, y - 2.1), (174.5, y - 2.1), (174.5, y + 1.1), (154.5, y + 1.1)],
        0.10,
        2,
        solid=True,
    )
    add_zone(
        pcbnew.F_Cu,
        channel["vout"],
        [(162.5, y + 1.3), (211.5, y + 1.3), (211.5, y + 14.5), (162.5, y + 14.5)],
        0.10,
        2,
        solid=True,
    )

    # Two parallel branch vias join the local input island to the 5 mm-wide
    # protected-bus spine on In2.Cu.
    for dy in (-0.45, 0.45):
        branch_via = via("PD_15V", 143.0, y + dy, size=0.70, drill=0.35)
        track("PD_15V", [(154.7, y + dy), branch_via], 1.20)

    # Four tented thermal vias in the two central PGND pads follow TI's EVM
    # pattern.  Fabrication must plug/fill these vias to prevent solder loss.
    for vx in (164.65, 165.35):
        via("GND", vx, y - 0.60, size=0.50, drill=0.25)
        via("GND", vx, y + 0.60, size=0.50, drill=0.25)

    # Kelvin/analog ground pads join the adjacent central ground pad.
    connect_pad("GND", channel["u"], "24", [(165.0, y - 1.925)], 0.25)
    track("GND", [(165.0, y - 1.925), (165.0, y - 0.60)], 0.35)
    key = channel["key"]
    u = channel["u"]

    # RT exits left along the package edge. EN enters B.Cu immediately between
    # RT and VIN, avoiding any crossing in the dense lower-left fanout.
    connect_pad(
        f"RT_{key}", u, "1",
        [(160.0, y - 2.725), (157.0, y - 4.2), (156.0, y - 6.0), pad_xy(channel["rt"][0], "1")],
        0.18,
    )
    en_pin_via = via(channel["en"], 160.5, y - 1.775, size=0.50, drill=0.25)
    connect_pad(channel["en"], u, "2", [en_pin_via], 0.16)
    en_pull_via = via(channel["en"], 160.0, y - 6.0, size=0.50, drill=0.25)
    connect_pad(channel["en"], channel["enr"], "2", [en_pull_via], 0.18)
    track(
        channel["en"],
        [en_pin_via, (160.5, y - 5.5), en_pull_via, (146.0, y - 6.0), pad_xy(channel["tpen"], "1")],
        0.20,
        pcbnew.In2_Cu,
    )

    # PG escapes straight down from pin 26. Pull-up and test-point branches
    # use dedicated B.Cu lanes below and left of the module.
    pg_u_via = via(channel["pg"], 164.0, y - 4.5, size=0.50, drill=0.25)
    connect_pad(channel["pg"], u, "26", [pg_u_via], 0.16)
    pg_pull_via = via(channel["pg"], 175.0, y - 7.5, size=0.50, drill=0.25)
    connect_pad(channel["pg"], channel["pgr"], "2", [pg_pull_via], 0.18)
    track(channel["pg"], [pg_pull_via, (164.0, y - 7.5), pg_u_via], 0.20, pcbnew.B_Cu)
    track(
        channel["pg"],
        [pg_u_via, (153.0, y - 4.5), (153.0, y + 4.0), pad_xy(channel["tppg"], "1")],
        0.20,
        pcbnew.B_Cu,
    )

    # VCC bypass is directly below pin 23. BOOT routes fan to the right, away
    # from VLDOIN and the feedback network.
    connect_pad(
        f"VCC_{key}", u, "23",
        [pad_xy(channel["cvcc"], "1")],
        0.25,
    )
    connect_pad(
        f"CBOOT_{key}", u, "20",
        [(168.5, y - 1.775), (169.5, y - 1.175), pad_xy(channel["boot"], "1")],
        0.18,
    )
    connect_pad(
        f"RBOOT_{key}", u, "21",
        [(168.5, y - 2.725), pad_xy(channel["boot"], "2")],
        0.18,
    )

    # Compact feedback star at pin 25. The Kelvin sense uses In2.Cu well to
    # the right of the protected-bus spine, with the adjacent In1 ground plane
    # providing a continuous reference.
    fb_star = (164.5, y - 6.5)
    connect_pad(f"FB_{key}", u, "25", [fb_star], 0.16)
    track(f"FB_{key}", [fb_star, (167.0, y - 7.0), pad_xy(channel["rfbt"][0], "2")], 0.16)
    track(f"FB_{key}", [pad_xy(channel["rfbt"][0], "2"), pad_xy(channel["rfbb"], "1")], 0.16)

    sense_via = via(channel["vout"], 202.0, y + 8.5, size=0.50, drill=0.25)
    fb_via = via(channel["vout"], 168.0, y - 10.0, size=0.50, drill=0.25)
    connect_pad(channel["vout"], channel["rfbt"][0], "1", [fb_via], 0.18)
    track(channel["vout"], [fb_via, (202.0, y - 10.0), sense_via], 0.18, pcbnew.In2_Cu)

    if key in {"3V3", "5V0"}:
        vldo_via = via(channel["vout"], 167.0, y - 10.0, size=0.50, drill=0.25)
        connect_pad(channel["vout"], u, "22", [(167.5, y - 4.0), (167.5, y - 7.0), vldo_via], 0.20)
        track(channel["vout"], [vldo_via, fb_via], 0.25, pcbnew.In2_Cu)

    # Pull-up resistor high sides join a shared 3.3 V logic trunk on B.Cu.
    en_pullup_via = via("PD_LDO_3V3", 158.0, y - 7.5, size=0.50, drill=0.25)
    connect_pad("PD_LDO_3V3", channel["enr"], "1", [en_pullup_via], 0.20)
    pg_pullup_via = via("PD_LDO_3V3", 177.0, y - 7.5, size=0.50, drill=0.25)
    connect_pad("PD_LDO_3V3", channel["pgr"], "1", [pg_pullup_via], 0.20)
    track(
        "PD_LDO_3V3",
        [en_pullup_via, (158.0, y - 11.0), (180.0, y - 11.0), (180.0, y - 7.5)],
        0.35,
        pcbnew.B_Cu,
    )
    track("PD_LDO_3V3", [pg_pullup_via, (180.0, y - 7.5)], 0.35, pcbnew.B_Cu)

# Shared logic supply trunk for rail EN and PG pull-ups.
track("PD_LDO_3V3", [(180.0, 80.5), (180.0, 137.5)], 0.45, pcbnew.B_Cu)


def silk(value: str, x: float, y: float, size: float = 1.0, angle: float = 0) -> None:
    item = pcbnew.PCB_TEXT(board)
    item.SetText(value)
    item.SetLayer(pcbnew.F_SilkS)
    item.SetPosition(point(x, y))
    item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    item.SetTextThickness(mm(0.15))
    item.SetTextAngleDegrees(angle)
    board.Add(item)


silk("ARUVIX USB-C PD FOUR-RAIL POWER", 158.0, 77.5, 1.2)
silk("15V / 3A PD REQUIRED - NO LOW-VOLTAGE FALLBACK", 159.0, 80.0, 0.85)
silk("BREADBOARD HEADERS: LIGHT LOAD <= 0.5A", 177.0, 168.0, 0.80)
silk("USB-C INPUT", 115.0, 168.0, 0.80)
for channel in channels:
    silk(f"{channel['key'][0]}.{channel['key'][2]}V / 3A", 183.0, channel["y"] - 7.0, 0.85)
silk("NOT FOR FABRICATION", 107.0, 122.0, 1.0, 90)


pcbnew.SaveBoard(str(OUT), board)
print(f"Generated {OUT} with {len(footprints)} footprints and {len(net_keys)} nets")
