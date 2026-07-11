#!/usr/bin/env python3
"""Generate a rev-0.1 placement/plane foundation for routing experiments.

The reviewed, routed production PCB is a controlled source artifact and is not
reconstructed by this script.  Replacing it therefore requires both an explicit
production output path and --force.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

import pcbnew

from generate_design import ROOT_UUID, stable_uuid
from qualified_parts import qualified_fields


HERE = Path(__file__).resolve().parent
KICAD_FP = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
PROJECT = "usb-c-pd-trigger"
PRODUCTION_OUT = HERE / f"{PROJECT}.kicad_pcb"

LEFT, RIGHT, TOP, BOTTOM = 100.0, 205.0, 70.0, 145.0


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--output", type=Path, required=True,
    help="write the generated placement/plane foundation to this explicit path",
)
parser.add_argument(
    "--force",
    action="store_true",
    help="explicitly authorize replacing the reviewed production PCB",
)
parser.add_argument(
    "--prototype-channel-routing",
    action="store_true",
    help="enable the experimental deterministic signal router (not for production)",
)
args = parser.parse_args()
OUT = args.output.expanduser().resolve()
project_lock = HERE / f"~{PROJECT}.kicad_pro.lck"
if OUT == PRODUCTION_OUT.resolve() and not args.force:
    raise SystemExit(
        f"Refusing to replace reviewed production board {OUT}. "
        "Use a scratch --output path, or add --force only after preserving the routed board."
    )
if OUT == PRODUCTION_OUT.resolve() and project_lock.exists():
    raise SystemExit(
        f"Refusing to replace {OUT}: {project_lock.name} exists. Close KiCad first."
    )


board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
board.SetFileName(str(OUT))
board.GetTitleBlock().SetTitle("Selectable USB-C PD Trigger")
board.GetTitleBlock().SetCompany("AruviX Platform")
board.GetTitleBlock().SetRevision("0.1-layout")
settings = board.GetDesignSettings()
settings.m_TrackMinWidth = mm(0.15)
settings.m_ViasMinSize = mm(0.45)
settings.m_ViasMinDrill = mm(0.20)
settings.m_MinThroughDrill = mm(0.20)
settings.m_ViasMinAnnularWidth = mm(0.10)
settings.m_HoleClearance = mm(0.15)
settings.m_HoleToHoleMin = mm(0.20)
settings.m_MinClearance = mm(0.10)
settings.m_MinResolvedSpokes = 1
settings.m_SolderMaskMinWidth = mm(0.10)
board.GetAllNetClasses()["Default"].SetClearance(mm(0.10))
board.GetAllNetClasses()["Default"].SetTrackWidth(mm(0.20))


FOOTPRINT_FIELDS: dict[str, dict[str, str]] = {
    "J1": {
        "Datasheet": "https://gct.co/files/drawings/usb4105.pdf",
        "Description": "USB Type-C USB2.0 receptacle",
    },
    "J2": {
        "Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
        "Description": "SMT panel-selector harness connector",
    },
    "J3": {"Description": "Optional selector breadboard header"},
    "J4": {
        "Datasheet": "https://www.molex.com/en-us/products/part-detail/436500210",
        "Description": "Tape-and-reel Micro-Fit 3.0 full-load output",
        "Warning": "USE 18-20 AWG HARNESS FOR 3A LOAD TESTS",
    },
    "J5": {"Description": "Optional duplicated light-load header"},
    "J6": {"Description": "Optional status header"},
    "U1": {
        "Datasheet": "https://www.hynetek.com/uploadfiles/site/219/news/24322c00-2276-4d74-98db-c74432318210.pdf",
        "Description": "Autonomous USB PD sink controller",
    },
    "U2": {
        "Datasheet": "https://www.ti.com/lit/ds/symlink/tps25947.pdf",
        "Description": "Reverse-blocking active-current-limit eFuse",
    },
    "Q1": {
        "Datasheet": "https://www.diodes.com/datasheet/download/DMP4015SSS.pdf",
        "Description": "40 V P-channel contract switch",
    },
    "D1": {
        "Datasheet": "https://www.ti.com/lit/ds/symlink/tvs2200.pdf",
        "Description": "22 V flat-clamp VBUS surge protector",
    },
    "D2": {"Description": "Negative VBUS transient clamp"},
    "D3": {"Description": "10 V PMOS gate-source clamp"},
    "D5": {"Description": "Negative output transient clamp"},
    "R23": {"BuildOption": "DNP default; evaluate EMC/ESD before populating"},
}
for index in range(1, 11):
    FOOTPRINT_FIELDS[f"TP{index}"] = {"Description": "Electrical test point"}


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
    lib_path = HERE / "AruviX_PD_Trigger.pretty" if lib == "AruviX_PD_Trigger" else KICAD_FP / f"{lib}.pretty"
    # Preserve the locked RPW land-pattern UUIDs so KiCad can prove the board
    # copy is byte-for-byte derived from the qualified project library.
    preserve_library_uuids = lib == "AruviX_PD_Trigger" and name.startswith("Texas_RPW0010A")
    footprint = pcbnew.FootprintLoad(str(lib_path), name, preserve_library_uuids)
    if footprint is None:
        raise RuntimeError(f"Unable to load {lib}:{name}")
    footprint.SetFPIDAsString(f"{lib}:{name}")
    footprint.SetReference(ref)
    footprint.SetValue(value)
    resolved_fields = qualified_fields(ref, value)
    resolved_fields.update(FOOTPRINT_FIELDS.get(ref, {}))
    for field_name, field_value in resolved_fields.items():
        footprint.SetField(field_name, field_value)
        field = footprint.GetField(field_name)
        field.SetLayer(pcbnew.F_Fab)
        field.SetVisible(False)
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
            pcbnew.KIID_PATH(f"/{ROOT_UUID}/{stable_uuid(f'component/{key}')}")
        )
    footprint.Reference().SetLayer(pcbnew.F_Fab)
    footprint.Reference().SetVisible(True)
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
    *,
    dnp: bool = False,
    exclude_from_assembly: bool = False,
) -> None:
    footprint = load(lib, name, ref, value, x, y, angle, dnp=dnp)
    if exclude_from_assembly:
        footprint.SetAttributes(
            footprint.GetAttributes()
            | pcbnew.FP_EXCLUDE_FROM_BOM
            | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        )


# ---------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------

# The USB4105 footprint origin is 3.675 mm inside its PCB-edge datum.
load(
    "Connector_USB",
    "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
    "J1", "USB4105-GF-A-120", 116.0, BOTTOM - 3.675,
)
load(
    "Package_DFN_QFN",
    "QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm_ThermalVias",
    "U1", "HUSB238A-BB001", 121.0, 129.0, 90,
)
load(
    "Package_SON", "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
    "D1", "TVS2200", 126.0, 137.0,
)
add_passive("Diode_SMD", "D_SMA", "D2", "B340A", 132.0, 138.0, 180)
add_passive("Capacitor_SMD", "C_1206_3216Metric", "C1", "2.2uF 50V X7R", 123.0, 134.0, 90)

load("Package_SO", "SO-8_3.9x4.9mm_P1.27mm", "Q1", "DMP4015SSS-13", 145.0, 135.0)
load(
    "AruviX_PD_Trigger", "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm",
    "U2", "TPS259470A", 160.0, 134.0,
)

# Controller straps, bypass, and status components are kept near U1 but out of
# the connector/CC fanout corridor.
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 10V X7R", 117.0, 123.0, 90)
for ref, value, x, y in (
    ("R1", "900k 1%", 125.0, 123.0),
    ("R2", "900k 1%", 128.0, 123.0),
    ("R3", "21.0k 1%", 131.0, 123.0),
    ("R4", "2.2k", 134.0, 123.0),
):
    add_passive("Resistor_SMD", "R_0603_1608Metric", ref, value, x, y, 90)
add_passive("LED_SMD", "LED_0603_1608Metric", "D4", "PD FAULT RED", 137.0, 123.0, 270)

add_passive("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 138.0, 128.0)
add_passive("Resistor_SMD", "R_0603_1608Metric", "R6", "100k", 141.0, 128.0)
add_passive("Diode_SMD", "D_SOD-123F", "D3", "BZT52H-C10", 132.0, 128.0, 180)

# eFuse timing, input/output decoupling and dividers.
add_passive("Capacitor_SMD", "C_0805_2012Metric", "C5", "1uF 50V X7R", 153.0, 139.0)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C3", "330pF 50V C0G", 156.0, 128.0, 90)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C4", "2.2nF 50V C0G", 159.0, 128.0, 90)
add_passive("Resistor_SMD", "R_0603_1608Metric", "R17", "976R 1%", 162.0, 128.0, 90)
add_passive("Capacitor_SMD", "C_1210_3225Metric", "C6", "10uF 50V X7R", 168.0, 138.0, 90)
add_passive("Diode_SMD", "D_SOD-123F", "D5", "PMEG4010EH", 174.0, 138.0, 180)

for ref, value, x, y in (
    ("R12", "470k 1%", 151.0, 119.0),
    ("R14", "1.74M 1%", 157.0, 119.0),
    ("R15", "100k 1%", 160.0, 119.0),
    ("R16", "47k", 163.0, 119.0),
    ("R18", "187k 1%", 168.0, 119.0),
    ("R19", "33.0k 1%", 171.0, 119.0),
    ("R20", "4.7k", 176.0, 119.0),
    ("R21", "10k", 181.0, 119.0),
):
    add_passive(
        "AruviX_PD_Trigger", "R_0603_1608Metric_NoSilk", ref, value, x, y, 90,
        dnp=ref in {"R16", "R21"},
        exclude_from_assembly=False,
    )
add_passive("LED_SMD", "LED_0603_1608Metric", "D6", "OUTPUT GREEN", 176.0, 113.0, 270)
add_passive(
    "LED_SMD", "LED_0603_1608Metric", "D7", "EFUSE FAULT RED",
    181.0, 113.0, 270, dnp=True,
)

# Shield impedance network.
add_passive("Resistor_SMD", "R_0603_1608Metric", "R22", "1M", 106.0, 132.0, 90)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C8", "4.7nF 50V C0G", 109.0, 132.0, 90)
add_passive("Resistor_SMD", "R_0603_1608Metric", "R23", "0R SHIELD LINK", 112.0, 132.0, 90, dnp=True)

# Production harness plus optional 2.54 mm development selector.
load(
    "Connector_JST", "JST_SH_SM12B-SRSS-TB_1x12-1MP_P1.00mm_Horizontal",
    "J2", "DP5T SELECTOR HARNESS", 115.0, 74.0,
)
load(
    "Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Vertical",
    "J3", "DP5T SELECTOR DEV", 139.0, 84.0, dnp=True,
)
for ref, value, x in (
    ("R7", "0R 1%", 113.0),
    ("R8", "3.00k 1%", 118.0),
    ("R9", "6.04k 1%", 123.0),
    ("R10", "11.0k 1%", 128.0),
    ("R11", "19.1k 1%", 133.0),
):
    add_passive("Resistor_SMD", "R_0603_1608Metric", ref, value, x, 95.0, 90)

# The Micro-Fit output is tape-and-reel SMT and populated in the core build.
load(
    "Connector_Molex", "Molex_Micro-Fit_3.0_43650-0210_1x02-1MP_P3.00mm_Horizontal_PnP",
    "J4", "FULL LOAD SMT POWER OUT", 199.7, 129.0, 270,
)
# Hobby headers remain DNP in the core-SMT build.
load(
    "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
    "J5", "BREADBOARD LIGHT LOAD <=0.5A", 195.0, 113.0, 90, dnp=True,
)
load(
    "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
    "J6", "STATUS / MEASURE", 195.0, 98.0, 90, dnp=True,
)

for ref, net, x, y in (
    ("TP1", "VBUS_RAW", 151.0, 74.0),
    ("TP2", "PD_VBUS", 157.0, 74.0),
    ("TP3", "VOUT", 163.0, 74.0),
    ("TP4", "VOUT_SENSE", 169.0, 74.0),
    ("TP5", "CC1", 115.0, 119.0),
    ("TP6", "CC2", 120.0, 119.0),
    ("TP7", "GND", 181.0, 74.0),
    ("TP8", "SNK_VSET", 145.0, 74.0),
    ("TP9", "HUSB_EN_N", 175.0, 74.0),
    ("TP10", "PMOS_GATE", 187.0, 74.0),
):
    if net in {"CC1", "CC2"}:
        load("AruviX_PD_Trigger", "CC_TestPoint_D0.6mm", ref, net, x, y, dnp=True)
    else:
        load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", ref, net, x, y, dnp=True)

for ref, x, y in (("H1", 104.0, 74.0), ("H2", 201.0, 74.0), ("H3", 201.0, 141.0)):
    load("MountingHole", "MountingHole_2.5mm", ref, "M2.5", x, y, board_only=True)


# ---------------------------------------------------------------------------
# Net and pad contract copied from the generated schematic netlist
# ---------------------------------------------------------------------------

connections: dict[str, dict[str, str]] = {
    "J1": {
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
        "A4": "VBUS_RAW", "A9": "VBUS_RAW", "B4": "VBUS_RAW", "B9": "VBUS_RAW",
        "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
        "A7": "USB_DM", "B7": "USB_DM", "A8": "J1_SBU1_NC", "B8": "J1_SBU2_NC",
        "SH": "USB_SHIELD",
    },
    "U1": {
        "1": "USB_DP", "2": "USB_DM", "3": "CC1", "4": "CC2", "5": "HUSB_VDD",
        "6": "DEBUG_N", "7": "EN_HVDCP", "8": "U1_ADDR_NC", "9": "SNK_VSET",
        "10": "SNK_ISET", "11": "U1_INT_NC", "12": "HUSB_EN_N", "13": "PD_FAULT",
        "14": "GND", "15": "HUSB_GATE", "16": "VBUS_RAW", "17": "GND",
    },
    "U2": {
        "1": "EN_UVLO", "2": "EFUSE_OVLO", "3": "U2_AUXOFF_NC", "4": "EFUSE_FLT_N",
        "5": "PD_VBUS", "6": "VOUT", "7": "EFUSE_DVDT", "8": "GND",
        "9": "EFUSE_ILM", "10": "EFUSE_ITIMER",
    },
    "Q1": {
        "1": "VBUS_RAW", "2": "VBUS_RAW", "3": "VBUS_RAW", "4": "PMOS_GATE",
        "5": "PD_VBUS", "6": "PD_VBUS", "7": "PD_VBUS", "8": "PD_VBUS",
    },
    "D1": {"1": "GND", "2": "GND", "3": "GND", "4": "VBUS_RAW", "5": "VBUS_RAW", "6": "VBUS_RAW", "7": "GND"},
    "D2": {"1": "VBUS_RAW", "2": "GND"},
    "D3": {"1": "VBUS_RAW", "2": "PMOS_GATE"},
    "D4": {"1": "GND", "2": "PD_FAULT_LED_A"},
    "D5": {"1": "VOUT", "2": "GND"},
    "D6": {"1": "GND", "2": "VOUT_LED_A"},
    "D7": {"1": "EFUSE_FLT_N", "2": "EFUSE_LED_A"},
    "C1": {"1": "VBUS_RAW", "2": "GND"}, "C2": {"1": "HUSB_VDD", "2": "GND"},
    "C3": {"1": "EFUSE_DVDT", "2": "GND"}, "C4": {"1": "EFUSE_ITIMER", "2": "GND"},
    "C5": {"1": "PD_VBUS", "2": "GND"}, "C6": {"1": "VOUT", "2": "GND"},
    "C8": {"1": "USB_SHIELD", "2": "GND"},
    "R1": {"1": "DEBUG_N", "2": "GND"}, "R2": {"1": "EN_HVDCP", "2": "GND"},
    "R3": {"1": "SNK_ISET", "2": "GND"}, "R4": {"1": "PD_FAULT", "2": "PD_FAULT_LED_A"},
    "R5": {"1": "HUSB_GATE", "2": "PMOS_GATE"}, "R6": {"1": "VBUS_RAW", "2": "PMOS_GATE"},
    "R7": {"1": "VSET_5", "2": "GND"}, "R8": {"1": "VSET_9", "2": "GND"},
    "R9": {"1": "VSET_12", "2": "GND"}, "R10": {"1": "VSET_15", "2": "GND"},
    "R11": {"1": "VSET_20", "2": "GND"}, "R12": {"1": "PD_VBUS", "2": "EN_UVLO"},
    "R14": {"1": "PD_VBUS", "2": "EFUSE_OVLO"},
    "R15": {"1": "EFUSE_OVLO", "2": "GND"}, "R16": {"1": "VOUT", "2": "EFUSE_FLT_N"},
    "R17": {"1": "EFUSE_ILM", "2": "GND"}, "R18": {"1": "VOUT", "2": "VOUT_SENSE"},
    "R19": {"1": "VOUT_SENSE", "2": "GND"}, "R20": {"1": "VOUT", "2": "VOUT_LED_A"},
    "R21": {"1": "VOUT", "2": "EFUSE_LED_A"}, "R22": {"1": "USB_SHIELD", "2": "GND"},
    "R23": {"1": "USB_SHIELD", "2": "GND"},
    "J2": {str(pin): net for pin, net in enumerate((
        "SNK_VSET", "HUSB_EN_N", "VSET_5", "GND", "VSET_9", "GND",
        "VSET_12", "GND", "VSET_15", "GND", "VSET_20", "GND"), 1)},
    "J3": {str(pin): net for pin, net in enumerate((
        "SNK_VSET", "HUSB_EN_N", "VSET_5", "GND", "VSET_9", "GND",
        "VSET_12", "GND", "VSET_15", "GND", "VSET_20", "GND"), 1)},
    "J4": {"1": "VOUT", "2": "GND"},
    "J5": {"1": "VOUT", "2": "VOUT", "3": "GND", "4": "GND"},
    "J6": {"1": "VOUT_SENSE", "2": "PD_FAULT", "3": "EFUSE_FLT_N", "4": "GND"},
    "TP1": {"1": "VBUS_RAW"}, "TP2": {"1": "PD_VBUS"}, "TP3": {"1": "VOUT"},
    "TP4": {"1": "VOUT_SENSE"}, "TP5": {"1": "CC1"}, "TP6": {"1": "CC2"},
    "TP7": {"1": "GND"}, "TP8": {"1": "SNK_VSET"}, "TP9": {"1": "HUSB_EN_N"},
    "TP10": {"1": "PMOS_GATE"},
}

NET_NAME_OVERRIDES = {
    "J1_SBU1_NC": "unconnected-(J1-SBU1-PadA8)",
    "J1_SBU2_NC": "unconnected-(J1-SBU2-PadB8)",
    "U1_ADDR_NC": "unconnected-(U1-ADDR{slash}ORIENT-Pad8)",
    "U1_INT_NC": "unconnected-(U1-INT_N-Pad11)",
    "U2_AUXOFF_NC": "unconnected-(U2-AUXOFF-Pad3)",
}


def board_net_name(key: str) -> str:
    return NET_NAME_OVERRIDES.get(key, f"/{key}")


net_keys = sorted({net for pads in connections.values() for net in pads.values()})
nets: dict[str, pcbnew.NETINFO_ITEM] = {}
for key in net_keys:
    item = pcbnew.NETINFO_ITEM(board, board_net_name(key))
    board.Add(item)
    nets[key] = item

for ref, pads in connections.items():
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
# Board geometry, zones, and routing helpers
# ---------------------------------------------------------------------------


def edge(a: tuple[float, float], b: tuple[float, float]) -> None:
    shape = pcbnew.PCB_SHAPE(board)
    shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetStart(point(*a))
    shape.SetEnd(point(*b))
    shape.SetWidth(mm(0.05))
    board.Add(shape)


for a, b in (
    ((LEFT, TOP), (RIGHT, TOP)),
    ((RIGHT, TOP), (RIGHT, BOTTOM)),
    ((RIGHT, BOTTOM), (LEFT, BOTTOM)),
    ((LEFT, BOTTOM), (LEFT, TOP)),
):
    edge(a, b)


def add_zone(
    layer: int,
    net_key: str,
    polygon: list[tuple[float, float]],
    clearance: float = 0.20,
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
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if solid:
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in polygon:
        outline.Append(point(x, y))
    board.Add(zone)


def pad_xy(ref: str, number: str) -> tuple[float, float]:
    for pad in footprints[ref].Pads():
        if pad.GetNumber() == str(number):
            position = pad.GetPosition()
            return pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)
    raise KeyError(f"{ref}.{number}")


def track(
    net_key: str,
    coords: list[tuple[float, float]],
    width: float,
    layer: int = pcbnew.F_Cu,
) -> None:
    for start, end in zip(coords, coords[1:]):
        if abs(start[0] - end[0]) < 1e-6 and abs(start[1] - end[1]) < 1e-6:
            continue
        segment = pcbnew.PCB_TRACK(board)
        segment.SetLayer(layer)
        segment.SetNet(nets[net_key])
        segment.SetWidth(mm(width))
        segment.SetStart(point(*start))
        segment.SetEnd(point(*end))
        board.Add(segment)


def via(
    net_key: str,
    x: float,
    y: float,
    size: float = 0.60,
    drill: float = 0.30,
) -> tuple[float, float]:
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


board_outline = [
    (LEFT + 0.3, TOP + 0.3),
    (RIGHT - 0.3, TOP + 0.3),
    (RIGHT - 0.3, BOTTOM - 0.3),
    (LEFT + 0.3, BOTTOM - 0.3),
]
add_zone(pcbnew.F_Cu, "GND", board_outline, 0.22)
add_zone(pcbnew.In1_Cu, "GND", board_outline, 0.18, solid=True)
add_zone(pcbnew.B_Cu, "GND", board_outline, 0.22)

# The three energy-bearing rails use dedicated top-layer islands.  Their
# polygons overlap only component bodies; the zone engine keeps the required
# clearance to gate, control, and measurement pads while joining duplicate
# power lands with solid copper.
add_zone(
    pcbnew.F_Cu, "VBUS_RAW",
    [(110.0, 126.0), (143.7, 126.0), (143.7, 142.8), (110.0, 142.8)],
    0.15, 6, solid=True,
)
add_zone(
    pcbnew.F_Cu, "PD_VBUS",
    [(146.2, 126.0), (161.5, 126.0), (164.0, 130.0), (164.0, 142.0), (146.2, 142.0)],
    0.15, 6, solid=True,
)
add_zone(
    pcbnew.F_Cu, "VOUT",
    [(162.5, 108.0), (202.0, 108.0), (202.0, 139.5), (162.5, 139.5)],
    0.15, 5, solid=True,
)

# Reinforce each high-current island with a second copper path on In2.  Arrays
# of 0.35 mm transfer vias share current and reduce the effect of any single
# via defect.
add_zone(
    pcbnew.In2_Cu, "VBUS_RAW",
    [(111.0, 126.0), (143.3, 126.0), (143.3, 142.0), (111.0, 142.0)],
    0.15, 5, solid=True,
)
add_zone(
    pcbnew.In2_Cu, "PD_VBUS",
    [(146.6, 129.0), (163.0, 129.0), (163.0, 141.0), (146.6, 141.0)],
    0.15, 5, solid=True,
)
add_zone(
    pcbnew.In2_Cu, "VOUT",
    [(164.0, 110.0), (201.0, 110.0), (201.0, 138.5), (164.0, 138.5)],
    0.15, 4, solid=True,
)
for net_key, coordinates in {
    "VBUS_RAW": (
        (118.0, 131.0), (130.0, 131.0), (140.0, 131.0),
        (120.0, 135.0), (122.0, 135.0), (139.0, 136.5), (141.0, 136.5),
    ),
    "PD_VBUS": (
        (150.0, 130.0), (154.0, 130.0), (158.0, 130.0),
        (148.0, 136.5), (150.0, 136.5), (157.0, 136.5), (159.0, 136.5),
    ),
    "VOUT": (
        (166.0, 112.0), (172.0, 112.0), (180.0, 112.0), (190.0, 112.0),
        (198.0, 112.0), (166.0, 124.0), (180.0, 124.0), (195.0, 124.0),
        (164.3, 135.9), (166.0, 136.0), (184.0, 134.0), (190.0, 134.0),
    ),
}.items():
    for x, y in coordinates:
        via(net_key, x, y, size=0.70, drill=0.35)

# The four receptacle VBUS contacts connect directly to the solid raw-VBUS
# island. Explicit tracks here would have to cross the CC/data fanout or shell.

# Parallel P-MOSF source and drain lands are joined locally with wide copper.
for number in ("1", "2", "3"):
    connect_pad("VBUS_RAW", "Q1", number, [(142.2, pad_xy("Q1", number)[1])], 0.70)
for number in ("5", "6", "7", "8"):
    connect_pad("PD_VBUS", "Q1", number, [(147.8, pad_xy("Q1", number)[1])], 0.70)

# The RPW package has extremely short unavoidable power necks; widen them as
# far as its 0.45 mm pitch permits, then hand off to the solid islands.
connect_pad("PD_VBUS", "U2", "5", [(157.7, pad_xy("U2", "5")[1])], 0.15)
connect_pad("VOUT", "U2", "6", [(pad_xy("U2", "6")[0], 135.9)], 0.25)

# TVS2200 is routed as a short star to the connector-side rail and ground
# plane.  Multiple parallel pins and the exposed pad all participate.
for number in ("4", "5", "6"):
    connect_pad("VBUS_RAW", "D1", number, [(128.0, 137.0)], 0.35)
for number in ("1", "2", "3", "7"):
    connect_pad("GND", "D1", number, [(124.0, 137.0)], 0.35)
via("GND", 124.0, 137.0, size=0.70, drill=0.35)

# Shield current stays separate from circuit ground until the explicit
# R22/C8/R23 network. A local back-copper island joins all four shell stakes;
# one top-layer spur reaches the impedance network without crossing VBUS.
add_zone(
    pcbnew.B_Cu, "USB_SHIELD",
    [(110.7, 132.5), (121.3, 132.5), (121.3, 144.4), (110.7, 144.4)],
    0.15, 8, solid=True,
)
shell_pad_points = []
for pad in footprints["J1"].Pads():
    if pad.GetNumber() == "SH":
        pos = pad.GetPosition()
        shell_pad_points.append((pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)))
if shell_pad_points:
    shell_pad_points.sort()
    shield_anchor = shell_pad_points[0]
    track("USB_SHIELD", [shield_anchor, (104.0, shield_anchor[1]), (104.0, 132.0), pad_xy("R22", "1")], 0.45)
    track("USB_SHIELD", [pad_xy("R22", "1"), pad_xy("C8", "1"), pad_xy("R23", "1")], 0.35)

# Ground-return stitching around the connector and both power switches.  These
# complement the direct thermal vias embedded in the QFN footprints.
for x, y in (
    (108.0, 137.0), (108.0, 140.0), (111.0, 133.0), (115.0, 133.0),
    (128.0, 132.0), (136.0, 132.0), (151.0, 132.0), (166.0, 132.0),
    (171.0, 135.0), (185.0, 137.0), (194.0, 137.0),
):
    via("GND", x, y, size=0.60, drill=0.30)

# SMD-only ground contacts receive explicit short escapes to the uninterrupted
# In1 ground plane. This prevents a surrounding power pour from marooning a
# top-layer ground pad and gives the USB connector a low-inductance return.
for ref, number, gx, gy in (
    ("J1", "A1", 112.8, 136.5),
    ("J1", "A12", 119.2, 136.5),
    ("J2", "4", 112.5, 73.0),
    ("J2", "6", 114.5, 73.0),
    ("J2", "8", 116.5, 73.0),
    ("J2", "10", 118.5, 73.0),
    ("J2", "12", 120.5, 73.0),
    ("U1", "14", 118.65, 128.75),
):
    connect_pad("GND", ref, number, [(gx, gy)], 0.15)
    via("GND", gx, gy, size=0.50, drill=0.25)

# Pin 8 sits between two fine-pitch control pads and the central OUT land.
# Jog right before turning upward so its ground via clears both by >=0.10 mm.
track("GND", [pad_xy("U2", "8"), (161.55, 133.70), (161.55, 132.90)], 0.15)
via("GND", 161.55, 132.90, size=0.50, drill=0.25)


# ---------------------------------------------------------------------------
# Deterministic three-layer channel router for control and selector nets
# ---------------------------------------------------------------------------

# A horizontal trunk for each net lives on B.Cu and each branch travels on
# In2.Cu. Each SMD endpoint reaches a staggered F.Cu escape via; a short B.Cu
# jog then reaches a reserved branch column. Keeping jog, branch, and trunk on
# three distinct routing layers prevents crossings between unlike nets.
excluded_from_channel_router = {
    "GND", "VBUS_RAW", "PD_VBUS", "VOUT", "USB_SHIELD",
    "J1_SBU1_NC", "J1_SBU2_NC", "U1_ADDR_NC", "U1_INT_NC", "U2_AUXOFF_NC",
}
channel_nets = (
    [key for key in net_keys if key not in excluded_from_channel_router]
    if args.prototype_channel_routing
    else []
)

# Keep the four connector communication nets below the logic bundle so their
# paths are short and do not acquire selector stubs.
preferred_lane = {
    "CC1": 114.20,
    "CC2": 114.65,
    "USB_DM": 115.10,
    "USB_DP": 115.55,
}
remaining = [key for key in channel_nets if key not in preferred_lane]
for index, key in enumerate(remaining):
    preferred_lane[key] = 98.00 + index * 0.45

net_pads: dict[str, list[tuple[str, str, pcbnew.PAD]]] = defaultdict(list)
for ref, pad_map in connections.items():
    for pad in footprints[ref].Pads():
        number = pad.GetNumber()
        if number in pad_map:
            net_pads[pad_map[number]].append((ref, number, pad))

branch_reservations: list[tuple[float, float, float]] = []


def reserve_branch_x(candidate: float, y1: float, y2: float) -> float:
    low, high = sorted((y1, y2))
    value = candidate
    direction = 1.0
    step = 0
    for _attempt in range(220):
        conflict = False
        for used_x, used_low, used_high in branch_reservations:
            if abs(value - used_x) < 0.62 and max(low, used_low) < min(high, used_high) - 0.20:
                conflict = True
                step += 1
                direction *= -1.0
                value = candidate + direction * ((step + 1) // 2) * 0.68
                if value < LEFT + 1.0 or value > RIGHT - 1.0:
                    value = LEFT + 1.0 + (step * 0.83) % (RIGHT - LEFT - 2.0)
                break
        if not conflict:
            branch_reservations.append((value, low, high))
            return value
    raise RuntimeError(f"unable to reserve branch near x={candidate:.3f}")


endpoint_serial = 0
for net_index, net_key in enumerate(channel_nets):
    lane_y = preferred_lane[net_key]
    endpoints: list[tuple[float, float]] = []
    for pad_index, (ref, number, pad) in enumerate(net_pads[net_key]):
        pad_pos = pad.GetPosition()
        px, py = pcbnew.ToMM(pad_pos.x), pcbnew.ToMM(pad_pos.y)
        fp_pos = footprints[ref].GetPosition()
        fx, fy = pcbnew.ToMM(fp_pos.x), pcbnew.ToMM(fp_pos.y)
        dx, dy = px - fx, py - fy
        length = max((dx * dx + dy * dy) ** 0.5, 0.001)
        if length < 0.20:
            dx, dy, length = (1.0 if pad_index % 2 == 0 else -1.0), 0.0, 1.0

        # Fine-pitch rows need alternating escape depth because pad pitch can
        # be smaller than one via plus the required manufacturing clearance.
        stagger = 0.46 if (pad_index + net_index) % 2 else 0.0
        escape_distance = (0.78 + stagger) if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else 0.0
        ex = px + dx / length * escape_distance
        ey = py + dy / length * escape_distance

        # Distinct jog coordinates prevent same-row USB/JST/QFN fanouts from
        # lying on top of one another on B.Cu.
        endpoint_serial += 1
        jog_nudge = ((endpoint_serial % 7) - 3) * 0.055
        if abs(dx) >= abs(dy):
            ey += jog_nudge
        else:
            ex += jog_nudge

        branch_x = reserve_branch_x(ex, ey, lane_y)
        branch_x = min(max(branch_x, LEFT + 1.2), RIGHT - 1.2)

        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            track(net_key, [(px, py), (ex, ey)], 0.15, pcbnew.F_Cu)
            via(net_key, ex, ey, size=0.45, drill=0.20)
        else:
            ex, ey = px, py

        if abs(branch_x - ex) > 1e-6:
            track(net_key, [(ex, ey), (branch_x, ey)], 0.15, pcbnew.B_Cu)
            via(net_key, branch_x, ey, size=0.45, drill=0.20)
        track(net_key, [(branch_x, ey), (branch_x, lane_y)], 0.15, pcbnew.In2_Cu)
        via(net_key, branch_x, lane_y, size=0.45, drill=0.20)
        endpoints.append((branch_x, lane_y))

    endpoints.sort()
    if len(endpoints) >= 2:
        track(net_key, endpoints, 0.15, pcbnew.B_Cu)


# Local F.Cu-to-In1 escapes for critical ground pads.  The global zones also
# connect every ground pad, but these vias make return-current intent explicit
# and prevent isolated top-pour slivers from becoming functional dependencies.
ground_escape_refs = {
    "C1": "2", "C2": "2", "C3": "2", "C4": "2", "C5": "2", "C6": "2", "C8": "2",
    "D2": "2", "D4": "1", "D5": "2", "D6": "1",
    "R1": "2", "R2": "2", "R3": "2", "R7": "2", "R8": "2", "R9": "2",
    "R10": "2", "R11": "2", "R15": "2", "R17": "2", "R19": "2",
    "R22": "2", "R23": "2",
}
for index, (ref, number) in enumerate(ground_escape_refs.items()):
    px, py = pad_xy(ref, number)
    offset = 0.62 if index % 2 == 0 else -0.62
    gx = min(max(px + offset, LEFT + 1.0), RIGHT - 1.0)
    gy = py
    connect_pad("GND", ref, number, [(gx, gy)], 0.25)
    via("GND", gx, gy, size=0.55, drill=0.28)


def silk(
    value: str,
    x: float,
    y: float,
    size: float = 1.0,
    angle: float = 0,
    layer: int = pcbnew.F_SilkS,
) -> None:
    item = pcbnew.PCB_TEXT(board)
    item.SetText(value)
    item.SetLayer(layer)
    item.SetMirrored(layer == pcbnew.B_SilkS)
    item.SetPosition(point(x, y))
    item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    item.SetTextThickness(mm(0.15))
    item.SetTextAngleDegrees(angle)
    board.Add(item)


silk("ARUVIX USB-C PD TRIGGER", 170.0, 81.0, 1.1)
silk("5  9  12  15  20 V", 123.0, 91.0, 0.80)
silk("SELECTOR HARNESS", 115.0, 79.0, 0.80)
silk("USB-C INPUT", 105.5, 143.5, 0.80)
silk("3A LOAD", 190.0, 128.0, 0.80, 90)
silk("BREADBOARD <=0.5A", 192.0, 113.0, 0.80, 90)
silk("MEASURE VOUT BEFORE LOAD", 178.0, 142.5, 0.80, layer=pcbnew.B_SilkS)
silk("PROTOTYPE - NOT CERTIFIED", 165.0, 144.0, 0.80, layer=pcbnew.B_SilkS)


pcbnew.SaveBoard(str(OUT), board)
print(f"Generated {OUT} with {len(footprints)} footprints and {len(net_keys)} nets")
