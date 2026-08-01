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

from qualified_parts import qualified_fields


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
settings.m_ViasMinSize = mm(0.45)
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

# Schematic metadata copied into the board so KiCad's parity checker, BOM and
# assembly outputs all describe the same build.  These fields are hidden on
# copper/silkscreen but remain available to fabrication tooling.
FOOTPRINT_FIELDS: dict[str, dict[str, str]] = {
    "J1": {
        "Manufacturer": "GCT",
        "MPN": "USB4105-GF-A-120",
        "Datasheet": "https://gct.co/files/drawings/usb4105.pdf",
        "Description": "USB Type-C power-only receptacle",
    },
    "U1": {
        "Manufacturer": "Texas Instruments",
        "MPN": "TPS25730ADREFR",
        "Datasheet": "https://www.ti.com/lit/ds/symlink/tps25730a.pdf",
        "Description": "PD3.2 sink controller with integrated protected 5 A path",
    },
    "D1": {
        "Manufacturer": "Texas Instruments",
        "MPN": "TVS2200DRVR",
        "Datasheet": "https://www.ti.com/lit/ds/symlink/tvs2200.pdf",
        "Description": "22 V flat-clamp VBUS surge and IEC ESD protector",
    },
    "D2": {"Description": "Negative VBUS surge clamp"},
    "C7": {
        "Manufacturer": "Panasonic",
        "MPN": "25SVPF47M",
    },
    "J2": {
        "AssemblyVariant": "DNP_CORE_SMT",
        "Description": "Optional control header",
    },
    "J3": {
        "AssemblyVariant": "DNP_CORE_SMT",
        "Description": "Optional PD diagnostic header",
    },
}
for ref in ("C10", "C11", "C17", "C18", "C22", "C23", "C27", "C28"):
    FOOTPRINT_FIELDS[ref] = {
        "Manufacturer": "Murata",
        "MPN": "GRM31CR71H475KA12L",
    }
for ref in ("C13", "C14", "C15", "C16", "C20", "C21"):
    FOOTPRINT_FIELDS[ref] = {
        "Manufacturer": "Murata",
        "MPN": "GRM32ER60J107ME20L",
        "Qualification": "Verify exact DC-bias curve at rail voltage",
    }
for ref in ("C25", "C26", "C30", "C31"):
    FOOTPRINT_FIELDS[ref] = {
        "Manufacturer": "Murata",
        "MPN": "GRM32ER71A476ME15L",
        "Qualification": "TI application-circuit capacitor; verify lot availability",
    }
for ref in ("C32", "C33", "C34", "C35"):
    FOOTPRINT_FIELDS[ref] = {"Placement": "At U1 VBUS/VBUS_IN pin group"}
for ref in ("U2", "U3", "U4", "U5"):
    FOOTPRINT_FIELDS[ref] = {
        "Manufacturer": "Texas Instruments",
        "MPN": "TPSM63603RDHR",
        "Datasheet": "https://www.ti.com/lit/ds/symlink/tpsm63603.pdf",
        "Description": "36 V input 3 A integrated-inductor synchronous buck module",
    }
for ref in ("R20", "R26", "R32", "R38"):
    FOOTPRINT_FIELDS[ref] = {
        "BuildOption": "Populate for efficiency; DNP for slower edge/EMI",
    }
for ref in ("J4", "J6", "J8", "J10"):
    FOOTPRINT_FIELDS[ref] = {
        "AssemblyVariant": "DNP_CORE_SMT",
        "MPN": "1715721",
        "Description": "Optional 5.08 mm full-load terminal",
    }
for ref in ("J5", "J7", "J9", "J11"):
    FOOTPRINT_FIELDS[ref] = {
        "AssemblyVariant": "DNP_CORE_SMT",
        "Warning": "Breadboard use <=0.5A",
        "Description": "Optional duplicated light-load header",
    }
for index in range(1, 19):
    FOOTPRINT_FIELDS[f"TP{index}"] = {"Description": "Electrical test point"}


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
            pcbnew.KIID_PATH(
                f"/{ROOT_UUID}/{stable_uuid(f'component/{key}')}"
            )
        )
    # Keep every designator in the fabrication/assembly drawing without
    # crowding component lands on the production silkscreen.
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

load(
    "Package_SON",
    "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
    "D1",
    "TVS2200",
    125.0,
    164.0,
)
add_passive("Diode_SMD", "D_SMA", "D2", "SS34", 138.0, 164.0, 180)
add_passive("Capacitor_SMD", "C_1206_3216Metric", "C1", "4.7uF 25V X7R", 147.0, 158.0)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C2", "330pF 50V C0G", 112.0, 156.0, 90)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C3", "330pF 50V C0G", 115.0, 156.0, 90)
add_passive("Capacitor_SMD", "C_1206_3216Metric", "C5", "10uF 25V X7R", 132.0, 159.0)
add_passive("Capacitor_SMD", "C_1206_3216Metric", "C6", "10uF 25V X7R", 132.0, 153.0)
add_passive(
    "Capacitor_SMD",
    "CP_Elec_6.3x5.9",
    "C7",
    "47uF 25V POLYMER",
    108.0,
    151.5,
    180,
)
add_passive("Capacitor_SMD", "C_0603_1608Metric", "C9", "4.7nF 50V C0G", 104.0, 163.0)
for ref, x, y in [
    ("C32", 119.0, 150.5),
    ("C33", 122.0, 150.5),
]:
    add_passive("Capacitor_SMD", "C_0603_1608Metric", ref, "10nF 25V X7R", x, y, 90)
for ref, x in [("C34", 122.5), ("C35", 125.5)]:
    add_passive("Capacitor_SMD", "C_0603_1608Metric", ref, "10nF 25V X7R", x, 160.0, 270)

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
    angle = 270 if ref in {"R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"} else 90
    add_passive("Resistor_SMD", "R_0603_1608Metric", ref, value, x, y, angle)

load(
    "Connector_PinHeader_2.54mm",
    "PinHeader_2x06_P2.54mm_Vertical",
    "J2",
    "CONTROL / SEQUENCING",
    128.0,
    112.0,
    0,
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
    add_passive("Resistor_SMD", "R_0603_1608Metric", channel["boot"], "0R BOOT", 171.0, y - 2.0, 90)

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
    ("TP5", "GND", 130.0, 134.0),
    ("TP18", "PD_SINK_EN_N", 136.0, 134.0),
]:
    load("TestPoint", "TestPoint_Plated_Hole_D2.0mm", ref, value, x, y)

# USB-PD CC probes are tiny local SMD pads, not long through-hole stubs.
for ref, value, x, y in [
    ("TP3", "CC1", 110.5, 158.5),
    ("TP4", "CC2", 116.5, 161.5),
]:
    load("AruviX_Multi_Rail", "CC_TestPoint_D0.6mm", ref, value, x, y)

for ref, x, y in [
    ("H1", 103.5, 78.5),
    ("H2", 211.5, 78.5),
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
    "D1": {
        "1": "GND", "2": "GND", "3": "GND", "7": "GND",
        "4": "VBUS_RAW", "5": "VBUS_RAW", "6": "VBUS_RAW",
    },
    "D2": {"1": "VBUS_RAW", "2": "GND"},
    "C1": {"1": "VBUS_RAW", "2": "GND"},
    "C2": {"1": "CC1", "2": "GND"},
    "C3": {"1": "CC2", "2": "GND"},
    "C5": {"1": "PD_LDO_3V3", "2": "GND"},
    "C6": {"1": "PD_LDO_1V5", "2": "GND"},
    "C7": {"1": "PD_15V", "2": "GND"},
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


# Protected 15 V internal-layer spine.  Start at the first converter branch
# rather than extending a decorative open stub above it.
first_branch_y = channels[0]["y"] - 0.45
track("PD_15V", [(141.0, first_branch_y), (141.0, 154.0)], 5.0, pcbnew.In2_Cu)
track("PD_15V", [(141.0, first_branch_y), (143.0, first_branch_y)], 1.20, pcbnew.In2_Cu)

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

    # The module ground lands intentionally split the input zone into left and
    # right lobes.  A via placed in the verified right-lobe fill joins it to
    # the protected spine on In2 without crossing the EN via or thermal vias.
    right_input_via = via("PD_15V", 169.0, y, size=0.70, drill=0.35)
    track(
        "PD_15V",
        [
            (143.0, y + 0.45), (148.0, y + 2.0), (159.5, y + 2.0),
            (159.5, y + 3.5), (170.5, y + 3.5), right_input_via,
        ],
        0.60,
        pcbnew.In2_Cu,
    )

    # Four tented thermal vias in the two central PGND pads follow TI's EVM
    # pattern.  Fabrication must plug/fill these vias to prevent solder loss.
    for vx in (164.65, 165.35):
        via("GND", vx, y - 0.60, size=0.50, drill=0.25)
        via("GND", vx, y + 0.60, size=0.50, drill=0.25)

    # Every top-only ground land gets an explicit short escape to the solid
    # In1 ground plane.  This avoids depending on narrow or isolated remnants
    # of the F.Cu power zones around the module and its capacitors.
    for ref, dx in zip(channel["cin"], (-0.20, 0.20)):
        ground_via = via("GND", pad_xy(ref, "2")[0] + dx, y - 3.35)
        connect_pad("GND", ref, "2", [ground_via], 0.45)

    left_ground_via = via("GND", 161.45, y + 1.85)
    connect_pad("GND", channel["u"], "5", [(162.15, y + 0.475), left_ground_via], 0.30)
    connect_pad("GND", channel["u"], "6", [(162.15, y + 1.125), left_ground_via], 0.30)

    right_ground_via = via("GND", 168.45, y + 0.80)
    connect_pad("GND", channel["u"], "17", [(167.70, y + 0.475), right_ground_via], 0.30)
    connect_pad("GND", channel["u"], "16", [(167.70, y + 1.125), right_ground_via], 0.30)

    for ref, _value in channel["cout"]:
        cap_x, cap_y = pad_xy(ref, "2")
        ground_via = via("GND", cap_x, y + 1.85)
        connect_pad("GND", ref, "2", [ground_via], 0.50)

    vcc_ground_via = via("GND", 169.00, y - 5.80)
    connect_pad("GND", channel["cvcc"], "2", [vcc_ground_via], 0.30)

    feedback_ground_via = via("GND", 174.85, y - 8.50)
    connect_pad("GND", channel["rfbb"], "2", [feedback_ground_via], 0.25)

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
        [(165.5, y - 3.7), pad_xy(channel["cvcc"], "1")],
        0.16,
    )
    connect_pad(
        f"CBOOT_{key}", u, "20",
        [(169.0, y - 1.775), pad_xy(channel["boot"], "1")],
        0.18,
    )
    connect_pad(
        f"RBOOT_{key}", u, "21",
        [(169.0, y - 2.725), pad_xy(channel["boot"], "2")],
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
        vldo_via = via(channel["vout"], 167.50, y - 3.80, size=0.50, drill=0.25)
        connect_pad(channel["vout"], u, "22", [(166.0, y - 3.50), vldo_via], 0.15)
        track(channel["vout"], [vldo_via, fb_via], 0.25, pcbnew.In2_Cu)
    else:
        vldo_ground_via = via("GND", 167.50, y - 3.80, size=0.50, drill=0.25)
        connect_pad("GND", u, "22", [(166.0, y - 3.50), vldo_ground_via], 0.15)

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


# ---------------------------------------------------------------------------
# USB-C / PD controller power, grounding, and CC routing
# ---------------------------------------------------------------------------

# The unprotected connector-side VBUS current is carried on a broad B.Cu
# island.  The continuous In1 ground plane remains directly beneath it, while
# multiple vias at the connector, controller and protection parts share the
# current and keep any single via from becoming a fuse.
add_zone(
    pcbnew.B_Cu,
    "VBUS_RAW",
    [(109.7, 150.0), (150.0, 150.0), (150.0, 166.0), (109.7, 166.0)],
    0.15,
    5,
    solid=True,
)

for pad_number, escape_points in [
    ("A4", [(112.6, 160.6), (112.6, 159.6)]),
    ("A9", [(117.4, 160.6)]),
]:
    pad_x, pad_y = pad_xy("J1", pad_number)
    neck = (pad_x, 161.65)
    track("VBUS_RAW", [(pad_x, pad_y), neck], 0.25)
    for escape in escape_points:
        raw_via = via("VBUS_RAW", *escape, size=0.70, drill=0.35)
        track("VBUS_RAW", [neck, raw_via], 0.55)

raw23_neck = (118.45, pad_xy("U1", "23")[1])
connect_pad("VBUS_RAW", "U1", "23", [raw23_neck], 0.16)
for escape in [(117.55, 156.25), (117.55, 157.10)]:
    raw_via = via("VBUS_RAW", *escape, size=0.70, drill=0.35)
    track("VBUS_RAW", [raw23_neck, raw_via], 0.40)

raw32_neck = (pad_xy("U1", "32")[0], 158.55)
connect_pad("VBUS_RAW", "U1", "32", [raw32_neck], 0.15)
for escape in [(122.0, 159.35), (123.1, 159.35)]:
    raw_via = via("VBUS_RAW", *escape, size=0.70, drill=0.35)
    track("VBUS_RAW", [raw32_neck, raw_via], 0.40)

raw_escape_locations = {
    "C1": (145.5, 159.4),
    "C32": (119.0, 152.1),
    "C33": (122.0, 152.1),
    # Centered between the two adjacent raw-VBUS transfer vias while retaining
    # the board's 0.20 mm finished-hole web requirement.
    "C34": (122.55, 159.3),
    "C35": (125.5, 159.3),
    "D2": (139.0, 162.4),
}
for ref, escape in raw_escape_locations.items():
    raw_via = via("VBUS_RAW", *escape, size=0.65, drill=0.30)
    connect_pad("VBUS_RAW", ref, "1", [raw_via], 0.55)

# The TVS2200 uses three parallel VBUS pins and three ground pins plus its
# exposed ground pad.  Star-routing each side into a nearby transfer via keeps
# the surge-current loop short without relying on the surrounding zone fill.
d1_raw_via = via("VBUS_RAW", 127.0, 164.0, size=0.70, drill=0.35)
for pad_number in ("4", "5", "6"):
    connect_pad("VBUS_RAW", "D1", pad_number, [d1_raw_via], 0.35)
d1_ground_via = via("GND", 123.0, 164.0, size=0.70, drill=0.35)
for pad_number in ("1", "2", "3", "7"):
    connect_pad("GND", "D1", pad_number, [d1_ground_via], 0.35)

# TP1 is deliberately a narrow instrumentation branch; it is not part of the
# 3 A current path.
track(
    "VBUS_RAW",
    [pad_xy("TP1", "1"), (101.5, 148.0), (101.5, 156.0), (109.8, 156.0)],
    0.40,
    pcbnew.B_Cu,
)

# The negotiated 15 V output gets a compact top-layer reservoir island and a
# four-via transfer into the protected 5 mm In2 spine.
add_zone(
    pcbnew.F_Cu,
    "PD_15V",
    [
        (105.3, 149.0), (113.0, 149.0), (113.0, 152.0),
        (120.0, 152.0), (120.0, 162.1), (105.3, 162.1),
    ],
    0.10,
    5,
    solid=True,
)
for vx in (110.0, 111.0):
    for vy in (150.0, 151.0):
        via("PD_15V", vx, vy, size=0.70, drill=0.35)
track("PD_15V", [(110.5, 150.5), (141.0, 150.5)], 2.0, pcbnew.In2_Cu)
track("PD_15V", [pad_xy("TP2", "1"), (112.0, 148.2), (110.5, 150.0)], 0.40, pcbnew.In2_Cu)

# RESERVED26's top-layer escape makes a notch in the controller-side 15 V
# island.  A verified in-fill via connects the right lobe directly to the end
# of the protected In2 spine along an obstacle-checked 0.8 mm path.
pd15_right_lobe = via("PD_15V", 117.5, 155.0, size=0.70, drill=0.35)
track(
    "PD_15V",
    [
        pd15_right_lobe, (119.5, 155.0), (120.0, 154.0),
        (123.75, 154.0), (125.25, 155.5), (139.5, 155.5),
        (141.0, 154.0),
    ],
    0.80,
    pcbnew.In2_Cu,
)

# Local controller logic supply copper joins every hardware-configuration
# pull-up.  A single via is the star point for the controller, diagnostic
# headers, and the converter pull-up trunk.
add_zone(
    pcbnew.F_Cu,
    "PD_LDO_3V3",
    [(106.5, 139.0), (137.2, 139.0), (137.2, 146.2), (106.5, 146.2)],
    0.10,
    4,
    solid=True,
)
pd_logic_star = via("PD_LDO_3V3", 136.5, 145.5, size=0.60, drill=0.30)

connect_pad(
    "PD_LDO_3V3", "U1", "1",
    [(125.7, 157.0), (126.5, 158.2), pad_xy("C5", "1")],
    0.20,
)
pd_controller_via = via("PD_LDO_3V3", 131.0, 160.5)
connect_pad("PD_LDO_3V3", "C5", "1", [pd_controller_via], 0.30)
track("PD_LDO_3V3", [pd_controller_via, (133.0, 160.5), (133.0, 148.0), pd_logic_star], 0.30, pcbnew.B_Cu)
track(
    "PD_LDO_3V3",
    [pd_logic_star, (142.5, 151.5), (180.0, 151.5), (180.0, 137.5)],
    0.45,
    pcbnew.B_Cu,
)

# Short, explicit ground escapes for the PD controller and every local bypass
# or protection component.  All terminate in the unbroken In1 ground plane.
for ref, pad_number, escape, width in [
    ("C2", "2", (112.0, 154.1), 0.30),
    ("C3", "2", (115.0, 154.1), 0.30),
    ("C5", "2", (134.0, 159.0), 0.45),
    ("C6", "2", (134.0, 153.0), 0.40),
    ("C7", "2", (104.2, 151.5), 0.55),
    ("C9", "2", (106.0, 161.2), 0.25),
    ("C1", "2", (149.0, 156.4), 0.55),
    ("C32", "2", (119.0, 148.8), 0.25),
    ("C33", "2", (122.0, 148.8), 0.25),
    ("C34", "2", (122.5, 161.5), 0.25),
    ("C35", "2", (125.5, 161.5), 0.25),
    ("D2", "2", (136.0, 166.0), 0.65),
    ("R14", "2", (102.5, 159.2), 0.25),
]:
    ground_via = via("GND", *escape, size=0.60, drill=0.30)
    connect_pad("GND", ref, pad_number, [ground_via], width)

# Ground pins beside the exposed pad are joined locally; the two left-hand
# pairs use dedicated vias because intervening signal pins prevent a safe
# copper pour connection.
u1_ground_11_12 = via("GND", 122.7, 152.8, size=0.50, drill=0.25)
connect_pad("GND", "U1", "11", [(122.8, 153.25), u1_ground_11_12], 0.15)
connect_pad("GND", "U1", "12", [(122.4, 153.25), u1_ground_11_12], 0.15)
u1_ground_14 = via("GND", 121.6, 152.7, size=0.50, drill=0.25)
connect_pad("GND", "U1", "14", [u1_ground_14], 0.15)

connect_pad("GND", "U1", "31", [(121.9, 157.0)], 0.15)

u1_left_ground = via("GND", 120.6, 152.8, size=0.50, drill=0.25)
connect_pad("GND", "U1", "16", [(120.8, 153.2), u1_left_ground], 0.20)
connect_pad("GND", "U1", "17", [(120.4, 153.2), u1_left_ground], 0.20)

# Both CC pins neck straight out of the fine-pitch package before changing to
# B.Cu.  This prevents either trace from sweeping across the adjacent strap or
# VBUS pad while the F.Cu connector-to-shunt branches remain very short.
cc1_a = via("CC1", 110.8, 157.7, size=0.50, drill=0.25)
cc1_b = via("CC1", 119.0, 159.4, size=0.50, drill=0.25)
connect_pad("CC1", "C2", "1", [cc1_a], 0.20)
connect_pad("CC1", "U1", "28", [(120.4, 159.4), cc1_b], 0.15)
cc1_connector_via = via("CC1", 114.0, 159.0, size=0.50, drill=0.25)
track("CC1", [pad_xy("J1", "A5"), (113.75, 159.0), cc1_connector_via], 0.20)
track("CC1", [pad_xy("TP3", "1"), cc1_a], 0.20)
track("CC1", [cc1_a, cc1_connector_via], 0.20, pcbnew.B_Cu)
# Carry the package-side branch around (rather than through) the RESERVED26
# via.  The small B.Cu dogleg also leaves the PD5VMAX escape unobstructed.
track(
    "CC1",
    [cc1_b, (118.8, 159.8), (116.6, 159.8), (115.6, 159.8), cc1_connector_via],
    0.20,
    pcbnew.B_Cu,
)

cc2_a = via("CC2", 114.2, 160.2, size=0.50, drill=0.25)
cc2_b = via("CC2", 120.0, 160.0, size=0.50, drill=0.25)
connect_pad("CC2", "C3", "1", [cc2_a], 0.20)
track("CC2", [cc2_a, (114.2, 161.5), (120.2, 161.5), (120.2, 160.1), cc2_b], 0.20, pcbnew.B_Cu)
connect_pad("CC2", "U1", "29", [(120.8, 160.0), cc2_b], 0.15)
cc2_connector_via = via("CC2", 116.0, 161.0, size=0.50, drill=0.25)
track("CC2", [pad_xy("J1", "B5"), (116.75, 161.0), cc2_connector_via], 0.20)
track("CC2", [pad_xy("TP4", "1"), cc2_connector_via], 0.20)
track("CC2", [cc2_a, cc2_connector_via], 0.20, pcbnew.B_Cu)

# Chassis/shield return is intentionally distinct from circuit ground and is
# joined to it only by the parallel 1 Mohm / 4.7 nF network.
track("USB_SHIELD", [pad_xy("R14", "1"), pad_xy("C9", "1")], 0.35)
track("USB_SHIELD", [pad_xy("C9", "1"), (101.5, 163.0), (101.5, 164.3), (110.68, 164.3)], 0.50)
shell_points = [(110.68, 163.22), (110.68, 167.40), (119.32, 167.40), (119.32, 163.22)]
track("USB_SHIELD", shell_points, 0.60)


# ---------------------------------------------------------------------------
# PD configuration straps and low-speed control routing
# ---------------------------------------------------------------------------

# Bottom ends of the four ADC divider legs share a quiet local ground bus.
strap_ground_y = 147.0
for ref in ("R2", "R4", "R6", "R8"):
    pad_x, _pad_y = pad_xy(ref, "2")
    connect_pad("GND", ref, "2", [(pad_x, strap_ground_y)], 0.20)
track("GND", [(108.0, strap_ground_y), (121.5, strap_ground_y)], 0.35)
via("GND", 108.0, strap_ground_y)
via("GND", 121.5, strap_ground_y)

# RESERVED26 and PD5VMAX ground in the opposite direction so their traces do
# not cross the strap nodes on the other resistor pads.
for ref, x_escape in [("R9", 123.0), ("R10", 126.5)]:
    pad_pos = pad_xy(ref, "2")
    ground_via = via("GND", x_escape, 137.4)
    track("GND", [pad_pos, (x_escape, pad_pos[1]), ground_via], 0.20)

# The connector ground fingers receive their own vias after a narrow neck-down
# between the neighboring VBUS lands.
for pad_number, ground_via_xy in [("A1", (110.0, 159.5)), ("A12", (121.0, 162.0))]:
    pad_x, pad_y = pad_xy("J1", pad_number)
    neck = (pad_x, 160.0)
    connect_pad("GND", "J1", pad_number, [neck], 0.22)
    ground_via = via("GND", *ground_via_xy, size=0.55, drill=0.25)
    track("GND", [neck, ground_via], 0.25)

u1_ground_38 = via("GND", 124.4, 159.0, size=0.50, drill=0.25)
connect_pad("GND", "U1", "38", [(124.4, 158.5), u1_ground_38], 0.15)

# The 1.5 V LDO bypass is placed beside pin 4 and connected without a via.
connect_pad(
    "PD_LDO_1V5", "U1", "4",
    [(125.7, pad_xy("U1", "4")[1]), (129.5, 155.8), pad_xy("C6", "1")],
    0.20,
)

# Divider midpoints are short on F.Cu. ADCIN1-3 then use ordered B.Cu fanouts;
# ADCIN4 takes the open right-side F.Cu corridor directly to pin 7.
for upper_ref, lower_ref, x in [
    ("R1", "R2", 108.0),
    ("R3", "R4", 112.0),
    ("R5", "R6", 116.0),
    ("R7", "R8", 120.0),
]:
    track(connections[upper_ref]["2"], [pad_xy(upper_ref, "2"), pad_xy(lower_ref, "1")], 0.15)

adc_routes = [
    ("ADCIN1", (107.2, 142.5), "2", (127.0, 156.8), (127.0, 150.0)),
    ("ADCIN2", (110.8, 142.5), "3", (129.0, 156.4), (129.0, 149.0)),
]
for net_key, source_xy, pin, destination_xy, corridor_xy in adc_routes:
    source_via = via(net_key, *source_xy, size=0.50, drill=0.25)
    divider_x = {"ADCIN1": 108.0, "ADCIN2": 112.0, "ADCIN3": 116.0}[net_key]
    track(net_key, [(divider_x, 142.5), source_via], 0.15)
    pin_x, pin_y = pad_xy("U1", pin)
    destination_via = via(net_key, *destination_xy, size=0.50, drill=0.25)
    connect_pad(net_key, "U1", pin, [(125.7, pin_y), destination_via], 0.15)
    track(net_key, [source_via, corridor_xy, destination_via], 0.16, pcbnew.B_Cu)

adc3_source = via("ADCIN3", 114.5, 142.5, size=0.50, drill=0.25)
track("ADCIN3", [(116.0, 142.5), adc3_source], 0.15)
adc3_outer = via("ADCIN3", 131.0, 154.5, size=0.50, drill=0.25)
track("ADCIN3", [adc3_source, (131.0, 148.0), adc3_outer], 0.16, pcbnew.B_Cu)
adc3_inner = via("ADCIN3", 126.5, 154.6, size=0.50, drill=0.25)
track("ADCIN3", [adc3_outer, adc3_inner], 0.16, pcbnew.In2_Cu)
connect_pad("ADCIN3", "U1", "5", [(125.7, pad_xy("U1", "5")[1]), adc3_inner], 0.15)

track(
    "ADCIN4",
    [
        (120.0, 142.5), (124.7, 147.0), (124.7, 152.8),
        (124.4, 153.2), pad_xy("U1", "7"),
    ],
    0.15,
)

# The final two static controller straps fan left in strict bottom-pad order.
# Their long routes are added after the remaining safety/control tunnels, so
# every existing via and trace can be treated as an obstacle.
reserved_local = (116.0, 159.0)
connect_pad("PD_RESERVED26", "U1", "26", [(119.6, 158.45), reserved_local], 0.15)
reserved_upper = (124.8, 141.8)
connect_pad("PD_RESERVED26", "R9", "1", [reserved_upper], 0.18)

five_max_local = via("PD5VMAX", 120.0, 159.0, size=0.45, drill=0.20)
connect_pad("PD5VMAX", "U1", "27", [(120.0, 158.55), five_max_local], 0.15)
five_max_upper = via("PD5VMAX", 124.8, 144.8, size=0.50, drill=0.25)
connect_pad("PD5VMAX", "R10", "1", [five_max_upper], 0.18)

# Each header pad first escapes away from its paired column and then follows a
# dedicated corridor to the already-routed test point.  Ordered corridors avoid
# every intervening PTH pad and preserve separation through the whole bundle.
en_corridors = [
    ("EN_1V1", "5", "TP10", 115.80, 138.0),
    ("EN_1V8", "7", "TP12", 118.35, 140.0),
    ("EN_3V3", "9", "TP14", 120.89, 142.0),
    ("EN_5V0", "11", "TP16", 128.00, 144.0),
]
for net_key, pad_number, testpoint_ref, escape_y, corridor_x in en_corridors:
    source = pad_xy("J2", pad_number)
    destination = pad_xy(testpoint_ref, "1")
    track(
        net_key,
        [source, (125.0, source[1]), (125.0, escape_y), (corridor_x, escape_y), (corridor_x, destination[1]), destination],
        0.20,
    )

pg_routes = [
    ("PG_1V1", "6", "TP11"),
    ("PG_1V8", "8", "TP13"),
    ("PG_3V3", "10", "TP15"),
    ("PG_5V0", "12", "TP17"),
]
for net_key, pad_number, testpoint_ref in pg_routes:
    source = pad_xy("J2", pad_number)
    destination = pad_xy(testpoint_ref, "1")
    if net_key == "PG_5V0":
        track(net_key, [source, (133.0, 126.0), (133.0, 136.5), destination], 0.20, pcbnew.B_Cu)
    else:
        track(net_key, [source, destination], 0.20, pcbnew.B_Cu)

# Header logic supply and I2C reach the diagnostic connector on In2 without
# interrupting the ground reference plane or crossing the protected 15 V spine.
track(
    "PD_LDO_3V3",
    [pad_xy("J2", "1"), (124.0, 112.0), (124.0, 145.5), pd_logic_star],
    0.25,
    pcbnew.In2_Cu,
)
track(
    "PD_LDO_3V3",
    [pad_xy("J3", "1"), (102.0, 82.0), (120.0, 82.0), (125.0, 100.0), pad_xy("J2", "1")],
    0.25,
    pcbnew.In2_Cu,
)

i2c_upper_vias = {
    "PD_I2C_SDA": via("PD_I2C_SDA", 129.0, 139.5, size=0.50, drill=0.25),
    "PD_I2C_SCL": via("PD_I2C_SCL", 129.5, 142.8, size=0.50, drill=0.25),
}
connect_pad("PD_I2C_SDA", "R11", "2", [i2c_upper_vias["PD_I2C_SDA"]], 0.18)
connect_pad("PD_I2C_SCL", "R12", "2", [i2c_upper_vias["PD_I2C_SCL"]], 0.18)
track(
    "PD_I2C_SDA",
    [
        pad_xy("J3", "3"), (109.08, 87.0), (114.0, 87.0),
        (114.0, 139.5), i2c_upper_vias["PD_I2C_SDA"],
    ],
    0.18,
    pcbnew.B_Cu,
)
track(
    "PD_I2C_SCL",
    [
        pad_xy("J3", "4"), (111.62, 85.5), (117.0, 85.5),
        (117.0, 136.0), (132.0, 136.0), (132.0, 142.8),
        i2c_upper_vias["PD_I2C_SCL"],
    ],
    0.18,
    pcbnew.B_Cu,
)

# The dense controller-side I2C fanout crosses the protected-bus trace with
# short B.Cu bridges at its right edge.  A second pair of bridges crosses the
# CAP_MIS header lane; In1 remains an uninterrupted ground reference.
sda_local = via("PD_I2C_SDA", 124.0, 152.0, size=0.50, drill=0.25)
connect_pad("PD_I2C_SDA", "U1", "8", [sda_local], 0.15)
scl_local = via("PD_I2C_SCL", 123.0, 152.2, size=0.50, drill=0.25)
connect_pad("PD_I2C_SCL", "U1", "9", [(123.6, 153.3), scl_local], 0.15)

sda_bus_low = via("PD_I2C_SDA", 136.0, 152.0, size=0.50, drill=0.25)
sda_bus_high = via("PD_I2C_SDA", 136.0, 148.5, size=0.50, drill=0.25)
track("PD_I2C_SDA", [sda_local, (126.0, 152.0), sda_bus_low], 0.18, pcbnew.In2_Cu)
track("PD_I2C_SDA", [sda_bus_low, sda_bus_high], 0.18, pcbnew.B_Cu)
sda_power_bridge_low = (138.0, 148.2)
sda_power_bridge_high = via("PD_I2C_SDA", 138.0, 143.5, size=0.50, drill=0.25)
track(
    "PD_I2C_SDA",
    [sda_bus_high, (136.0, 147.5), (138.0, 147.5), sda_power_bridge_low],
    0.18,
    pcbnew.F_Cu,
)
track("PD_I2C_SDA", [sda_power_bridge_low, sda_power_bridge_high], 0.18, pcbnew.F_Cu)
sda_lane_left = (127.0, 131.0)
sda_tp_right = via("PD_I2C_SDA", 137.8, 132.0, size=0.50, drill=0.25)
sda_tp_left = via("PD_I2C_SDA", 131.5, 132.0, size=0.50, drill=0.25)
track("PD_I2C_SDA", [sda_power_bridge_high, sda_tp_right], 0.18, pcbnew.In2_Cu)
track("PD_I2C_SDA", [sda_tp_right, sda_tp_left], 0.18, pcbnew.F_Cu)
track("PD_I2C_SDA", [sda_tp_left, sda_lane_left], 0.18, pcbnew.In2_Cu)
track("PD_I2C_SDA", [sda_lane_left, i2c_upper_vias["PD_I2C_SDA"]], 0.18, pcbnew.In2_Cu)

scl_bus_low = via("PD_I2C_SCL", 137.0, 153.8, size=0.50, drill=0.25)
scl_bus_high = via("PD_I2C_SCL", 137.0, 148.5, size=0.50, drill=0.25)
scl_turn = via("PD_I2C_SCL", 125.0, 153.8, size=0.50, drill=0.25)
track("PD_I2C_SCL", [scl_local, (123.0, 151.0), (125.0, 151.0), scl_turn], 0.18, pcbnew.B_Cu)
track("PD_I2C_SCL", [scl_turn, scl_bus_low], 0.18, pcbnew.In2_Cu)
track("PD_I2C_SCL", [scl_bus_low, scl_bus_high], 0.18, pcbnew.B_Cu)
scl_lane_left = via("PD_I2C_SCL", 132.5, 144.0, size=0.50, drill=0.25)
scl_lane_right = via("PD_I2C_SCL", 137.0, 144.0, size=0.50, drill=0.25)
track("PD_I2C_SCL", [scl_bus_high, scl_lane_right], 0.18, pcbnew.In2_Cu)
track("PD_I2C_SCL", [scl_lane_right, scl_lane_left], 0.18, pcbnew.B_Cu)
track("PD_I2C_SCL", [scl_lane_left, i2c_upper_vias["PD_I2C_SCL"]], 0.18, pcbnew.In2_Cu)

# The control-header fault pins use ordered In2 lanes from the header to their
# pull-up resistors. Controller fanout is added on B.Cu below.
fault_upper_via = via("PD_FAULT_N", 132.8, 139.7, size=0.50, drill=0.25)
capmis_upper_via = via("CAP_MIS_N", 133.2, 142.7, size=0.50, drill=0.25)
connect_pad("PD_FAULT_N", "R13", "2", [fault_upper_via], 0.18)
connect_pad("CAP_MIS_N", "R39", "2", [capmis_upper_via], 0.18)
track(
    "PD_FAULT_N",
    [
        pad_xy("J2", "3"), (123.5, 114.54), (123.5, 136.5),
        (132.8, 136.5), fault_upper_via,
    ],
    0.18,
    pcbnew.F_Cu,
)

# Controller-side FAULT_N uses a left-edge In2 tunnel and a short B.Cu bridge
# across the logic-supply lane.  Its right-side vertical corridor stays clear
# of the I2C routes and the two plated test points at y=134 mm.
fault_local = via("PD_FAULT_N", 116.0, 153.0, size=0.50, drill=0.25)
connect_pad(
    "PD_FAULT_N", "U1", "18",
    [(120.0, 153.2), (119.6, 153.0), fault_local],
    0.15,
)
fault_bridge_left = via("PD_FAULT_N", 122.0, 126.0, size=0.50, drill=0.25)
fault_bridge_right = via("PD_FAULT_N", 126.0, 126.0, size=0.50, drill=0.25)
track(
    "PD_FAULT_N",
    [
        fault_local, (116.0, 155.0),
        (100.8, 155.0), (100.8, 126.0), fault_bridge_left,
    ],
    0.18,
    pcbnew.In2_Cu,
)
track("PD_FAULT_N", [fault_bridge_left, fault_bridge_right], 0.18, pcbnew.B_Cu)
track(
    "PD_FAULT_N",
    [fault_bridge_right, (132.5, 126.0), (132.5, 139.7), fault_upper_via],
    0.18,
    pcbnew.In2_Cu,
)
track(
    "CAP_MIS_N",
    [pad_xy("J2", "4"), (134.0, 114.54), (134.0, 142.7), capmis_upper_via],
    0.18,
    pcbnew.In2_Cu,
)

# CAP_MIS_N exits the right side of the controller, passes below the ADC vias
# on In2, then reaches its pull-up/header node on B.Cu without crossing the
# protected-bus or logic-supply copper.
capmis_local = via("CAP_MIS_N", 128.0, 153.0, size=0.50, drill=0.25)
connect_pad(
    "CAP_MIS_N", "U1", "6",
    [(125.7, 155.0), (125.7, 153.0), capmis_local],
    0.15,
)
capmis_escape = via("CAP_MIS_N", 128.0, 160.0, size=0.50, drill=0.25)
track("CAP_MIS_N", [capmis_local, capmis_escape], 0.18, pcbnew.B_Cu)
capmis_low = via("CAP_MIS_N", 102.2, 158.5, size=0.50, drill=0.25)
capmis_high = via("CAP_MIS_N", 102.2, 153.5, size=0.50, drill=0.25)
track(
    "CAP_MIS_N",
    [
        capmis_escape, (128.0, 158.5), (108.0, 158.5),
        (108.0, 160.0), (104.5, 160.0), (104.5, 162.0),
        (100.8, 162.0), (100.8, 158.5), capmis_low,
    ],
    0.18,
    pcbnew.In2_Cu,
)
track("CAP_MIS_N", [capmis_low, capmis_high], 0.18, pcbnew.F_Cu)
capmis_bridge_left = via("CAP_MIS_N", 122.0, 129.5, size=0.50, drill=0.25)
capmis_bridge_right = via("CAP_MIS_N", 126.0, 129.5, size=0.50, drill=0.25)
track(
    "CAP_MIS_N",
    [capmis_high, (102.2, 129.5), capmis_bridge_left],
    0.18,
    pcbnew.In2_Cu,
)
track("CAP_MIS_N", [capmis_bridge_left, capmis_bridge_right], 0.18, pcbnew.B_Cu)
capmis_fault_left = via("CAP_MIS_N", 131.5, 129.5, size=0.50, drill=0.25)
capmis_fault_right = via("CAP_MIS_N", 133.5, 129.5, size=0.50, drill=0.25)
track("CAP_MIS_N", [capmis_bridge_right, capmis_fault_left], 0.18, pcbnew.In2_Cu)
track("CAP_MIS_N", [capmis_fault_left, capmis_fault_right], 0.18, pcbnew.F_Cu)
# Join the already-routed header lane at x=134 mm; that lane terminates at the
# pull-up resistor via, so no additional controller-side crossing is needed.
track("CAP_MIS_N", [capmis_fault_right, (134.0, 129.5)], 0.18, pcbnew.In2_Cu)

# SINK_EN has a dedicated through-hole probe; the upward escape stays clear of
# the adjacent pull-up pad.
track("PD_SINK_EN_N", [pad_xy("R40", "2"), pad_xy("TP18", "1")], 0.20)

# Controller-side SINK_EN uses the same left-edge routing discipline as FAULT,
# but changes layer at each crossing so the two safety signals never share a
# copper corridor.  The route terminates at its existing plated test point.
sink_local = via("PD_SINK_EN_N", 116.5, 154.0, size=0.50, drill=0.25)
connect_pad("PD_SINK_EN_N", "U1", "19", [sink_local], 0.15)
sink_below_fault = via("PD_SINK_EN_N", 116.5, 156.5, size=0.50, drill=0.25)
track("PD_SINK_EN_N", [sink_local, sink_below_fault], 0.18, pcbnew.B_Cu)
sink_low = via("PD_SINK_EN_N", 103.6, 157.5, size=0.50, drill=0.25)
sink_high = via("PD_SINK_EN_N", 103.6, 154.0, size=0.50, drill=0.25)
track("PD_SINK_EN_N", [sink_below_fault, sink_low], 0.18, pcbnew.In2_Cu)
track("PD_SINK_EN_N", [sink_low, sink_high], 0.18, pcbnew.F_Cu)
sink_cap_low = via("PD_SINK_EN_N", 103.6, 131.0, size=0.50, drill=0.25)
sink_cap_high = via("PD_SINK_EN_N", 103.6, 128.0, size=0.50, drill=0.25)
track("PD_SINK_EN_N", [sink_high, sink_cap_low], 0.18, pcbnew.In2_Cu)
track("PD_SINK_EN_N", [sink_cap_low, sink_cap_high], 0.18, pcbnew.F_Cu)
sink_bridge_left = via("PD_SINK_EN_N", 122.0, 127.5, size=0.50, drill=0.25)
sink_bridge_right = via("PD_SINK_EN_N", 126.0, 127.5, size=0.50, drill=0.25)
track(
    "PD_SINK_EN_N",
    [sink_cap_high, (103.6, 127.5), sink_bridge_left],
    0.18,
    pcbnew.In2_Cu,
)
track("PD_SINK_EN_N", [sink_bridge_left, sink_bridge_right], 0.18, pcbnew.B_Cu)
sink_fault_left = via("PD_SINK_EN_N", 131.5, 127.5, size=0.50, drill=0.25)
sink_fault_right = via("PD_SINK_EN_N", 135.0, 127.5, size=0.50, drill=0.25)
track("PD_SINK_EN_N", [sink_bridge_right, sink_fault_left], 0.18, pcbnew.In2_Cu)
track("PD_SINK_EN_N", [sink_fault_left, sink_fault_right], 0.18, pcbnew.F_Cu)
track("PD_SINK_EN_N", [sink_fault_right, pad_xy("TP18", "1")], 0.18, pcbnew.In2_Cu)

# Obstacle-checked static-strap route.  It makes a single notch out of the
# controller-side 15 V zone, stays outside both power zones, and approaches R9
# above the ADC source bundle without cutting the raw-VBUS plane.
track(
    "PD_RESERVED26",
    [
        reserved_local, (116.0, 153.75), (110.0, 147.75),
        (107.75, 147.75), (106.25, 146.25), (106.25, 139.0),
        (106.5, 138.75), (120.75, 138.75), (123.75, 141.75),
        (124.5, 141.75), reserved_upper,
    ],
    0.18,
    pcbnew.F_Cu,
)

# PD5VMAX leaves its fine-pitch via on B.Cu, exits the raw-VBUS region through
# a single clearance notch, and reaches R10 above the ADC source fanout.
track(
    "PD5VMAX",
    [
        five_max_local, (119.3, 158.5), (119.3, 155.8),
        (118.5, 155.3), (118.2, 153.5), (118.0, 150.0),
        (117.0, 148.0), (106.5, 148.0), (105.8, 147.3),
        (105.8, 143.2), (106.5, 142.75),
        (106.5, 142.25), (106.75, 142.0), (122.0, 142.0),
        five_max_upper,
    ],
    0.18,
    pcbnew.B_Cu,
)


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


silk("ARUVIX USB-C PD FOUR-RAIL POWER", 158.0, 77.5, 1.2)
silk(
    "15V / 3A PD REQUIRED - NO LOW-VOLTAGE FALLBACK",
    159.0,
    80.0,
    0.85,
    layer=pcbnew.B_SilkS,
)
silk("BREADBOARD HEADERS: LIGHT LOAD <= 0.5A", 177.0, 168.0, 0.80)
silk("USB-C INPUT", 128.0, 168.5, 0.80)
for channel in channels:
    silk(f"{channel['key'][0]}.{channel['key'][2]}V / 3A", 183.0, channel["y"] - 7.0, 0.85)
silk("NOT FOR FABRICATION", 107.0, 122.0, 1.0, 90)


pcbnew.SaveBoard(str(OUT), board)
print(f"Generated {OUT} with {len(footprints)} footprints and {len(net_keys)} nets")
