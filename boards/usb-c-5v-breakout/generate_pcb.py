#!/usr/bin/env python3
"""Generate the initial placed KiCad PCB for the USB-C 5 V breakout.

The script keeps placement and board geometry reproducible while routing is
reviewed in KiCad. Run it with KiCad's bundled Python 3.9 and pcbnew module.
"""

import argparse
from pathlib import Path

import pcbnew


HERE = Path(__file__).resolve().parent
KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
DEFAULT_OUT = HERE / "usb-c-5v-breakout.kicad_pcb"
SHEET_UUID = "6a8a3111-7dd3-46ff-9738-6cf42e5df95b"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--output",
    type=Path,
    default=DEFAULT_OUT,
    help="PCB path to write (default: the production board in this directory)",
)
parser.add_argument(
    "--force",
    action="store_true",
    help="allow replacing the production PCB while a KiCad project lock exists",
)
args = parser.parse_args()
OUT = args.output.expanduser().resolve()

project_lock = HERE / "~usb-c-5v-breakout.kicad_pro.lck"
if OUT == DEFAULT_OUT.resolve() and project_lock.exists() and not args.force:
    raise SystemExit(
        f"Refusing to replace {OUT}: {project_lock.name} exists. "
        "Close KiCad or confirm the lock is stale, then rerun with --force."
    )


def mm(value: float) -> int:
    return pcbnew.FromMM(value)


def point(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetFileName(str(OUT))
board.GetTitleBlock().SetTitle("USB-C 5 V Breakout with Advertised-Current Detection")
board.GetTitleBlock().SetCompany("AruviX Platform")
board.GetTitleBlock().SetRevision("0.1-placement")
settings = board.GetDesignSettings()
settings.m_TrackMinWidth = mm(0.10)
settings.m_ViasMinSize = mm(0.45)
settings.m_ViasMinDrill = mm(0.20)
settings.m_MinThroughDrill = mm(0.20)
settings.m_ViasMinAnnularWidth = mm(0.10)
settings.m_HoleClearance = mm(0.15)
settings.m_HoleToHoleMin = mm(0.15)
settings.m_MinClearance = mm(0.10)
settings.m_MinResolvedSpokes = 1
settings.m_SolderMaskMinWidth = mm(0.10)
board.GetAllNetClasses()["Default"].SetClearance(mm(0.10))
board.GetAllNetClasses()["Default"].SetTrackWidth(mm(0.20))


symbol_ids = {
    "J1": "00000000-0000-0000-0000-00005f000001",
    "U1": "00000000-0000-0000-0000-00005f000002",
    "R1": "00000000-0000-0000-0000-00005f000003",
    "D1": "00000000-0000-0000-0000-00005f000004",
    "C1": "00000000-0000-0000-0000-00005f000005",
    "D5": "00000000-0000-0000-0000-00005f000006",
    "C2": "00000000-0000-0000-0000-00005f000007",
    "R2": "00000000-0000-0000-0000-00005f000008",
    "R3": "00000000-0000-0000-0000-00005f000009",
    "R4": "00000000-0000-0000-0000-00005f00000a",
    "D2": "00000000-0000-0000-0000-00005f00000b",
    "R5": "00000000-0000-0000-0000-00005f00000c",
    "D3": "00000000-0000-0000-0000-00005f00000d",
    "U2": "00000000-0000-0000-0000-00005f00000e",
    "R6": "00000000-0000-0000-0000-00005f00000f",
    "R7": "00000000-0000-0000-0000-00005f000010",
    "R8": "00000000-0000-0000-0000-00005f000011",
    "R9": "00000000-0000-0000-0000-00005f000012",
    "R10": "00000000-0000-0000-0000-00005f000013",
    "C3": "00000000-0000-0000-0000-00005f000014",
    "C4": "00000000-0000-0000-0000-00005f000015",
    "C5": "00000000-0000-0000-0000-00005f000016",
    "R11": "00000000-0000-0000-0000-00005f000017",
    "R12": "00000000-0000-0000-0000-00005f000018",
    "D4": "00000000-0000-0000-0000-00005f000019",
    "J2": "00000000-0000-0000-0000-00005f00001a",
    "J3": "00000000-0000-0000-0000-00005f00001b",
    "J4": "00000000-0000-0000-0000-00005f00001c",
    "R13": "00000000-0000-0000-0000-00005f00001d",
    "TP1": "00000000-0000-0000-0000-00005f00001e",
    "TP2": "00000000-0000-0000-0000-00005f00001f",
    "TP3": "00000000-0000-0000-0000-00005f000020",
    "TP4": "00000000-0000-0000-0000-00005f000021",
    "TP5": "00000000-0000-0000-0000-00005f000022",
}


def load(lib: str, name: str, ref: str, value: str, x: float, y: float, angle: float = 0):
    if lib == "AruviX_USB_C_5V":
        lib_path = HERE / "AruviX_USB_C_5V.pretty"
    else:
        lib_path = KICAD / f"{lib}.pretty"
    footprint = pcbnew.FootprintLoad(str(lib_path), name)
    if footprint is None:
        raise RuntimeError(f"Unable to load {lib}:{name}")
    # FootprintLoad() does not retain the library nickname.  Restore it so
    # KiCad's schematic-parity DRC can compare the board to the schematic.
    footprint.SetFPIDAsString(f"{lib}:{name}")
    footprint.SetReference(ref)
    footprint.SetValue(value)
    footprint.SetPosition(point(x, y))
    footprint.SetOrientationDegrees(angle)
    if ref != "U2":
        footprint.Reference().SetVisible(False)
    if ref == "U2":
        for item in footprint.GraphicalItems():
            if item.GetLayer() == pcbnew.F_SilkS:
                item.SetLayer(pcbnew.F_Fab)
    if ref in symbol_ids:
        footprint.SetPath(pcbnew.KIID_PATH(f"/{SHEET_UUID}/{symbol_ids[ref]}"))
    board.Add(footprint)
    return footprint


footprints = {}


def add(lib, name, ref, value, x, y, angle=0):
    footprints[ref] = load(lib, name, ref, value, x, y, angle)


# Connector edge is at Y=135 mm: the USB4105 footprint's PCB-edge datum is
# +3.675 mm from its origin.
add("Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "J1", "USB4105-GF-A-120", 110, 131.325)
add("Package_DFN_QFN", "Texas_X2QFN-12_1.6x1.6mm_P0.4mm", "U1", "TUSB320LAI", 110.5, 119.0, 90)
add("AruviX_USB_C_5V", "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm", "U2", "TPS259470A", 130, 123)

add("Diode_SMD", "D_SOD-123F", "D1", "BAT54H,115", 119, 123)
add("Diode_SMD", "D_SMA", "D5", "SMAJ5.0CA", 118.5, 130, 270)
add("Capacitor_SMD", "C_1206_3216Metric", "C1", "4.7uF 50V X7R", 123, 130)
add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 10V X7R", 105.5, 119.6, 180)
add("Resistor_SMD", "R_0603_1608Metric", "R1", "900k 1%", 119, 120)

for ref, value, x, y in [
    ("R2", "47k", 103, 108),
    ("R3", "47k", 105, 108),
    ("R4", "3.3k", 107, 107),
    ("R5", "3.3k", 109, 107),
]:
    add("Resistor_SMD", "R_0603_1608Metric", ref, value, x, y, 90)
add("LED_SMD", "LED_0603_1608Metric", "D2", "OUT1 AMBER", 107, 103.2, 270)
add("LED_SMD", "LED_0603_1608Metric", "D3", "OUT2 AMBER", 109, 103.2, 270)

for ref, value, x, y in [
    ("R6", "215k 1%", 122, 120),
    ("R7", "100k 1%", 122, 117),
    ("R8", "374k 1%", 125, 120),
    ("R9", "100k 1%", 125, 117),
    ("R10", "976R 1% (3.4A nominal)", 135, 129),
    ("R11", "47k", 138, 117),
    ("R12", "3.3k", 141, 117),
    ("R13", "0R SHIELD LINK", 102.5, 125),
]:
    add("Resistor_SMD", "R_0603_1608Metric", ref, value, x, y, 90)
footprints["R12"].SetOrientationDegrees(270)
footprints["R10"].SetPosition(point(136, 128))
footprints["R10"].SetOrientationDegrees(0)

add("Capacitor_SMD", "C_0603_1608Metric", "C3", "330pF 50V C0G dVdt", 133, 120.8)
add("Capacitor_SMD", "C_0603_1608Metric", "C4", "2.2nF 50V C0G ITIMER", 133, 126.5)
add("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF 10V X7R", 136, 124, 90)
add("LED_SMD", "LED_0603_1608Metric", "D4", "FAULT RED", 141, 121, 90)

add("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J2", "POWER OUT", 149, 116, 90)
add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J3", "BREADBOARD OUT (LIGHT LOAD)", 149, 125, 90)
add("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "J4", "STATUS", 108, 90, 90)

for ref, value, x, y in [
    ("TP1", "VBUS_RAW", 121, 90),
    ("TP2", "VOUT_5V", 128, 90),
    ("TP3", "CC1", 135, 90),
    ("TP4", "CC2", 142, 90),
    ("TP5", "GND", 149, 94),
]:
    add("TestPoint", "TestPoint_Plated_Hole_D2.0mm", ref, value, x, y)

for ref, x, y in [("H1", 102.5, 87.5), ("H2", 152.5, 87.5), ("H3", 152.5, 132.5)]:
    add("MountingHole", "MountingHole_2.5mm", ref, "M2.5", x, y)
    footprints[ref].SetAttributes(
        footprints[ref].GetAttributes()
        | pcbnew.FP_BOARD_ONLY
        | pcbnew.FP_EXCLUDE_FROM_BOM
        | pcbnew.FP_EXCLUDE_FROM_POS_FILES
    )


# Match the source schematic fields used by KiCad's parity checker.  The
# production BOM still qualifies exact orderable MPNs separately.
datasheets = {
    "J1": "https://gct.co/files/drawings/usb4105.pdf",
    "U1": "https://www.ti.com/lit/ds/symlink/tusb320lai.pdf",
    "U2": "https://www.ti.com/lit/ds/symlink/tps25947.pdf",
    "TP1": "~",
    "TP2": "~",
    "TP3": "~",
    "TP4": "~",
    "TP5": "~",
}
for ref, datasheet in datasheets.items():
    if footprints[ref].HasField("Datasheet"):
        footprints[ref].GetField("Datasheet").SetText(datasheet)
if footprints["U2"].HasField("Description"):
    footprints["U2"].GetField("Description").SetText(
        "TI TPS25947 RPW0010A 10-pin VQFN-HR land pattern"
    )


# Logical route names map to the exact net names exported by the schematic.
# Keeping the route keys short makes the layout code readable while preserving
# a zero-warning schematic-to-PCB integration check.
net_names = {
    "GND": "/GND",
    "VBUS_RAW": "/VBUS_RAW",
    "VDD_5V": "/VDD_5V",
    "VOUT_5V": "/VOUT_5V",
    "CC1": "/CC1",
    "CC2": "/CC2",
    "OUT1": "/OUT1",
    "OUT2": "/OUT2",
    "VBUS_DET": "Net-(U1-VBUS_DET)",
    "EN_UVLO": "/EN_UVLO",
    "OVLO": "/OVLO",
    "EFUSE_FLT_N": "/EFUSE_FLT_N",
    "LED_OUT1_A": "Net-(D2-A)",
    "LED_OUT2_A": "Net-(D3-A)",
    "LED_FAULT_A": "Net-(D4-A)",
    "SHIELD": "Net-(J1-SHIELD)",
    "ILM": "Net-(U2-ILM)",
    "ITIMER": "Net-(U2-ITIMER)",
    "DVDT": "Net-(U2-dVdt)",
    "J1_DPA6_NC": "unconnected-(J1-D+-PadA6)",
    "J1_DPB6_NC": "unconnected-(J1-D+-PadB6)",
    "J1_DMA7_NC": "unconnected-(J1-D--PadA7)",
    "J1_DMB7_NC": "unconnected-(J1-D--PadB7)",
    "J1_SBU1_NC": "unconnected-(J1-SBU1-PadA8)",
    "J1_SBU2_NC": "unconnected-(J1-SBU2-PadB8)",
    "U1_ADDR_NC": "unconnected-(U1-ADDR-Pad5)",
    "U1_ID_NC": "unconnected-(U1-ID-Pad9)",
    "U1_OUT3_NC": "unconnected-(U1-~{INT}{slash}OUT3-Pad6)",
    "U2_AUXOFF_NC": "unconnected-(U2-AUXOFF-Pad3)",
}
nets = {}
for key, name in net_names.items():
    net = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net)
    nets[key] = net


connections = {
    "J1": {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS_RAW", "A9": "VBUS_RAW", "B4": "VBUS_RAW", "B9": "VBUS_RAW", "A5": "CC1", "B5": "CC2", "A6": "J1_DPA6_NC", "B6": "J1_DPB6_NC", "A7": "J1_DMA7_NC", "B7": "J1_DMB7_NC", "A8": "J1_SBU1_NC", "B8": "J1_SBU2_NC", "SH": "SHIELD"},
    "U1": {"1": "CC1", "2": "CC2", "3": "GND", "4": "VBUS_DET", "5": "U1_ADDR_NC", "6": "U1_OUT3_NC", "7": "OUT1", "8": "OUT2", "9": "U1_ID_NC", "10": "GND", "11": "GND", "12": "VDD_5V"},
    "U2": {"1": "EN_UVLO", "2": "OVLO", "3": "U2_AUXOFF_NC", "4": "EFUSE_FLT_N", "5": "VBUS_RAW", "6": "VOUT_5V", "7": "DVDT", "8": "GND", "9": "ILM", "10": "ITIMER"},
    "C1": {"1": "VBUS_RAW", "2": "GND"}, "C2": {"1": "VDD_5V", "2": "GND"},
    "C3": {"1": "DVDT", "2": "GND"}, "C4": {"1": "ITIMER", "2": "GND"},
    "C5": {"1": "VOUT_5V", "2": "GND"},
    "D1": {"1": "VDD_5V", "2": "VBUS_RAW"}, "D2": {"1": "OUT1", "2": "LED_OUT1_A"},
    "D3": {"1": "OUT2", "2": "LED_OUT2_A"}, "D4": {"1": "EFUSE_FLT_N", "2": "LED_FAULT_A"},
    "D5": {"1": "VBUS_RAW", "2": "GND"},
    "R1": {"1": "VBUS_RAW", "2": "VBUS_DET"}, "R2": {"1": "VDD_5V", "2": "OUT1"},
    "R3": {"1": "VDD_5V", "2": "OUT2"}, "R4": {"1": "VDD_5V", "2": "LED_OUT1_A"},
    "R5": {"1": "VDD_5V", "2": "LED_OUT2_A"}, "R6": {"1": "VBUS_RAW", "2": "EN_UVLO"},
    "R7": {"1": "EN_UVLO", "2": "GND"}, "R8": {"1": "VBUS_RAW", "2": "OVLO"},
    "R9": {"1": "OVLO", "2": "GND"}, "R10": {"1": "ILM", "2": "GND"},
    "R11": {"1": "VDD_5V", "2": "EFUSE_FLT_N"}, "R12": {"1": "VDD_5V", "2": "LED_FAULT_A"},
    "R13": {"1": "SHIELD", "2": "GND"},
    "J2": {"1": "VOUT_5V", "2": "GND"}, "J3": {"1": "VOUT_5V", "2": "GND"},
    "J4": {"1": "VDD_5V", "2": "OUT1", "3": "OUT2", "4": "GND"},
    "TP1": {"1": "VBUS_RAW"}, "TP2": {"1": "VOUT_5V"}, "TP3": {"1": "CC1"},
    "TP4": {"1": "CC2"}, "TP5": {"1": "GND"},
}

for ref, pads in connections.items():
    for pad in footprints[ref].Pads():
        number = pad.GetNumber()
        if number in pads:
            pad.SetNet(nets[pads[number]])


def edge(a, b):
    shape = pcbnew.PCB_SHAPE(board)
    shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetStart(point(*a))
    shape.SetEnd(point(*b))
    shape.SetWidth(mm(0.05))
    board.Add(shape)


for a, b in [((100, 85), (155, 85)), ((155, 85), (155, 135)), ((155, 135), (100, 135)), ((100, 135), (100, 85))]:
    edge(a, b)


def add_zone(layer):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(nets["GND"])
    zone.SetLocalClearance(mm(0.25))
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in [(100.3, 85.3), (154.7, 85.3), (154.7, 134.7), (100.3, 134.7)]:
        outline.Append(point(x, y))
    board.Add(zone)


# Full ground planes provide a low-impedance return on both copper layers.
# KiCad CLI fills them after generation, before DRC and fabrication export.
add_zone(pcbnew.F_Cu)
add_zone(pcbnew.B_Cu)


def track(net_name, coords, width, layer=pcbnew.F_Cu):
    for start, end in zip(coords, coords[1:]):
        segment = pcbnew.PCB_TRACK(board)
        segment.SetLayer(layer)
        segment.SetNet(nets[net_name])
        segment.SetWidth(mm(width))
        segment.SetStart(point(*start))
        segment.SetEnd(point(*end))
        board.Add(segment)


def via(net_name, x, y, size=0.60, drill=0.30):
    item = pcbnew.PCB_VIA(board)
    item.SetPosition(point(x, y))
    item.SetWidth(mm(size))
    item.SetDrill(mm(drill))
    item.SetNet(nets[net_name])
    board.Add(item)
    return (x, y)


def signal_via(net_name, x, y):
    return via(net_name, x, y, size=0.45, drill=0.20)


def pad_xy(ref, number):
    for pad in footprints[ref].Pads():
        if pad.GetNumber() == number:
            pos = pad.GetPosition()
            return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    raise KeyError(f"{ref}.{number}")


def connect_pad(net_name, ref, number, coords, width=0.25, layer=pcbnew.F_Cu):
    track(net_name, [pad_xy(ref, number), *coords], width, layer)


# Initial high-current buses. USB-C contact escape tracks neck down to 0.40 mm;
# the protected power corridor widens after it clears the fine-pitch contacts.
vbus_left = pad_xy("J1", "A4")
vbus_right = pad_xy("J1", "A9")
u2_in = pad_xy("U2", "5")
u2_out = pad_xy("U2", "6")
c5_out = pad_xy("C5", "1")
j2_out = pad_xy("J2", "1")
j3_out = pad_xy("J3", "1")

track("VBUS_RAW", [vbus_left, (vbus_left[0], 124.5)], 0.40)
track("VBUS_RAW", [vbus_right, (vbus_right[0], 124.5)], 0.40)
track("VBUS_RAW", [(vbus_left[0], 124.5), (115.0, 124.5)], 1.00)
track("VBUS_RAW", [(vbus_right[0], 124.5), (115.0, 124.5)], 1.00)
track("VBUS_RAW", [(115.0, 124.5), (126.0, 124.5)], 1.00)
track("VBUS_RAW", [(126.0, 124.5), (128.0, 124.5)], 0.50)
track("VBUS_RAW", [(128.0, 124.5), (u2_in[0], 124.5), u2_in], 0.25)

track("VOUT_5V", [u2_out, (u2_out[0], 124.8)], 0.25)
track("VOUT_5V", [(u2_out[0], 124.8), (131.2, 124.8)], 0.25)
track("VOUT_5V", [(131.2, 124.8), (132.8, 124.8)], 0.80)
track("VOUT_5V", [(132.8, 124.8), (133.5, 125.0), c5_out], 0.80)
track("VOUT_5V", [c5_out, (145.0, c5_out[1]), (145.0, j2_out[1]), j2_out], 1.50)
track("VOUT_5V", [(145.0, c5_out[1]), (145.0, j3_out[1]), j3_out], 1.00)

# Raw VBUS support components and measurement point.
for ref, number in [("C1", "1"), ("D1", "2"), ("R6", "1"), ("R8", "1")]:
    px, py = pad_xy(ref, number)
    connect_pad("VBUS_RAW", ref, number, [(px, 124.5)], 0.40)
d5_raw = pad_xy("D5", "1")
connect_pad("VBUS_RAW", "D5", "1", [(d5_raw[0], 124.5)], 0.80)
r1_raw = pad_xy("R1", "1")
connect_pad("VBUS_RAW", "R1", "1", [(r1_raw[0], 121.0), (120.4, 121.0), pad_xy("D1", "2")], 0.20)
tp1 = pad_xy("TP1", "1")
connect_pad("VBUS_RAW", "TP1", "1", [(123.5, tp1[1]), (123.5, 124.5)], 0.30)

# Protected-output measurement point uses the rear layer to avoid the input
# divider network, then joins the front power bus through a single via.
vout_tp_via = via("VOUT_5V", 143.5, 125.0)
track("VOUT_5V", [vout_tp_via, (145.0, 125.0)], 0.40)
tp2 = pad_xy("TP2", "1")
connect_pad("VOUT_5V", "TP2", "1", [(tp2[0], 111.0), (143.5, 111.0), vout_tp_via], 0.35, pcbnew.B_Cu)

# The controller supply is distributed on B.Cu. Short front-layer escapes keep
# all assembly pads accessible while the long spine stays out of the power path.
vdd_source_via = signal_via("VDD_5V", 116.2, 123.0)
connect_pad("VDD_5V", "D1", "1", [vdd_source_via], 0.30)
vdd_u1_via = signal_via("VDD_5V", 108.8, 119.6)
connect_pad("VDD_5V", "U1", "12", [vdd_u1_via], 0.20)
connect_pad("VDD_5V", "C2", "1", [vdd_u1_via], 0.25)
vdd_left_via = signal_via("VDD_5V", 100.9, 110.0)
for ref, route in [
    ("R2", [(103.0, 110.0), vdd_left_via]),
    ("R3", [(105.0, 110.0), vdd_left_via]),
    ("R4", [(107.0, 110.0), vdd_left_via]),
    ("R5", [(109.0, 110.0), vdd_left_via]),
]:
    connect_pad("VDD_5V", ref, "1", route, 0.25)
vdd_fault_via = signal_via("VDD_5V", 142.5, 116.2)
connect_pad("VDD_5V", "R11", "1", [(139.0, 117.825), (139.0, 115.5), pad_xy("R12", "1"), vdd_fault_via], 0.25)
connect_pad("VDD_5V", "R12", "1", [vdd_fault_via], 0.25)
track("VDD_5V", [vdd_source_via, (118.0, 123.0), (118.0, 87.0), (108.0, 87.0), pad_xy("J4", "1")], 0.35, pcbnew.In1_Cu)
track("VDD_5V", [vdd_u1_via, (108.8, 121.5), (125.5, 121.5), (125.5, 87.0), (118.0, 87.0)], 0.35, pcbnew.In1_Cu)
track("VDD_5V", [vdd_left_via, (100.9, 95.0), (105.0, 95.0), (105.0, 87.0), (118.0, 87.0)], 0.35, pcbnew.In1_Cu)
track("VDD_5V", [(118.0, 87.0), (145.5, 87.0), (145.5, 116.2), vdd_fault_via], 0.35, pcbnew.In1_Cu)

# Advertised-current status paths. LEDs are oriented so each series resistor
# connects directly without crossing the status signal at the other LED pad.
for net_name, u1_pin, pull_ref, led_ref, j4_pin, pull_via_xy, led_via_xy, u1_via_xy, trunk_x, j4_lane_y in [
    ("OUT1", "7", "R2", "D2", "2", (102.0, 107.2), (106.0, 102.4), (111.6, 116.8), 102.0, 94.0),
    ("OUT2", "8", "R3", "D3", "3", (104.0, 106.2), (110.0, 102.4), (110.2, 117.3), 116.0, 93.0),
]:
    led_signal = "LED_OUT1_A" if net_name == "OUT1" else "LED_OUT2_A"
    series_ref = "R4" if net_name == "OUT1" else "R5"
    connect_pad(led_signal, series_ref, "2", [pad_xy(led_ref, "2")], 0.25)
    u1_v = signal_via(net_name, *u1_via_xy)
    connect_pad(net_name, "U1", u1_pin, [u1_v], 0.20)
    led_v = signal_via(net_name, *led_via_xy)
    connect_pad(net_name, led_ref, "1", [led_v], 0.25)
    pull_v = signal_via(net_name, *pull_via_xy)
    connect_pad(net_name, pull_ref, "2", [pull_v], 0.25)
    j4 = pad_xy("J4", j4_pin)
    if net_name == "OUT1":
        track(net_name, [u1_v, (trunk_x, u1_v[1]), pull_v, (trunk_x, j4_lane_y), (j4[0], j4_lane_y), j4], 0.25, pcbnew.B_Cu)
        track(net_name, [led_v, (trunk_x, led_v[1])], 0.25, pcbnew.B_Cu)
    else:
        track(net_name, [u1_v, (trunk_x, u1_v[1]), (trunk_x, j4_lane_y), (j4[0], j4_lane_y), j4], 0.25, pcbnew.B_Cu)
        track(net_name, [pull_v, (trunk_x, pull_v[1])], 0.25, pcbnew.B_Cu)
        track(net_name, [led_v, (trunk_x, led_v[1])], 0.25, pcbnew.B_Cu)

# CC orientation detection: short front escapes at the Type-C connector and
# controller, with long test-point branches on B.Cu.
for net_name, connector_pad, u1_pin, tp_ref, connector_x, u1_via_xy, test_lane_y in [
    ("CC1", "A5", "1", "TP3", 108.75, (109.4, 120.8), 122.8),
    ("CC2", "B5", "2", "TP4", 111.75, (111.6, 120.8), 123.2),
]:
    conn_v = signal_via(net_name, connector_x, 126.0)
    connect_pad(net_name, "J1", connector_pad, [conn_v], 0.20)
    u1_v = signal_via(net_name, *u1_via_xy)
    connect_pad(net_name, "U1", u1_pin, [u1_v], 0.18)
    track(net_name, [conn_v, (connector_x, 124.5), (u1_v[0], 124.5), u1_v], 0.20, pcbnew.In2_Cu)
    tp = pad_xy(tp_ref, "1")
    if net_name == "CC1":
        track(net_name, [u1_v, (u1_v[0], 115.8), (125.0, 115.8), (125.0, 88.0), (tp[0], 88.0), tp], 0.20, pcbnew.In2_Cu)
    else:
        track(net_name, [u1_v, (u1_v[0], 119.0), (130.0, 119.0), (130.0, 92.0), (tp[0], 92.0), tp], 0.20, pcbnew.In2_Cu)

# VBUS presence sensing and eFuse threshold networks.
vbus_det_r_v = signal_via("VBUS_DET", 120.8, 120.0)
connect_pad("VBUS_DET", "R1", "2", [vbus_det_r_v], 0.20)
vbus_det_u_v = signal_via("VBUS_DET", 112.4, 118.2)
track("VBUS_DET", [pad_xy("U1", "4"), (112.4, 119.2), vbus_det_u_v], 0.12)
track("VBUS_DET", [vbus_det_r_v, (120.8, 118.2), vbus_det_u_v], 0.20, pcbnew.B_Cu)
connect_pad("EN_UVLO", "R6", "2", [pad_xy("R7", "1")], 0.20)
en_div_v = signal_via("EN_UVLO", 123.0, 118.5)
connect_pad("EN_UVLO", "R6", "2", [en_div_v], 0.18)
en_u2_v = signal_via("EN_UVLO", 127.5, 123.875)
connect_pad("EN_UVLO", "U2", "1", [en_u2_v], 0.12)
track("EN_UVLO", [en_div_v, (123.0, 123.875), en_u2_v], 0.18, pcbnew.B_Cu)
connect_pad("OVLO", "R8", "2", [pad_xy("R9", "1")], 0.20)
ov_div_v = signal_via("OVLO", 126.0, 118.5)
connect_pad("OVLO", "R8", "2", [ov_div_v], 0.18)
ov_u2_v = signal_via("OVLO", 127.0, 122.0)
connect_pad("OVLO", "U2", "2", [(128.0, 123.3), ov_u2_v], 0.12)
track("OVLO", [ov_div_v, (126.0, 122.0), ov_u2_v], 0.18, pcbnew.B_Cu)

# eFuse fault indication and programming pins.
fault_u2_v = signal_via("EFUSE_FLT_N", 128.0, 121.0)
connect_pad("EFUSE_FLT_N", "U2", "4", [fault_u2_v], 0.15)
fault_pull_v = signal_via("EFUSE_FLT_N", 137.0, 116.2)
connect_pad("EFUSE_FLT_N", "R11", "2", [fault_pull_v], 0.25)
track("EFUSE_FLT_N", [fault_u2_v, (128.0, 114.5), (137.0, 114.5), fault_pull_v], 0.20, pcbnew.B_Cu)
connect_pad("EFUSE_FLT_N", "D4", "1", [(139.5, 121.8), (137.0, 120.0), fault_pull_v], 0.20)
connect_pad("LED_FAULT_A", "R12", "2", [pad_xy("D4", "2")], 0.25)

connect_pad("DVDT", "U2", "7", [(131.6, 122.125), (132.0, 121.2), pad_xy("C3", "1")], 0.10)
itimer_u2_v = signal_via("ITIMER", 132.4, 123.875)
connect_pad("ITIMER", "U2", "10", [itimer_u2_v], 0.10)
itimer_c4_v = signal_via("ITIMER", 131.4, 126.5)
connect_pad("ITIMER", "C4", "1", [itimer_c4_v], 0.15)
track("ITIMER", [itimer_u2_v, (131.4, 123.875), itimer_c4_v], 0.15, pcbnew.In2_Cu)
ilm_u2_v = signal_via("ILM", 132.0, 123.3)
connect_pad("ILM", "U2", "9", [ilm_u2_v], 0.10)
ilm_r10_v = signal_via("ILM", 134.4, 128.0)
connect_pad("ILM", "R10", "1", [ilm_r10_v], 0.20)
track("ILM", [ilm_u2_v, (132.0, 128.0), ilm_r10_v], 0.15, pcbnew.B_Cu)

# Ground is supplied by filled planes. Only the input capacitor gets an
# explicit via because it sits inside the raw VBUS/TVS cluster. Fine-pitch ICs
# get short via escapes to avoid depending on narrow thermal spokes.
u1_left_gnd = signal_via("GND", 108.2, 118.5)
connect_pad("GND", "U1", "10", [u1_left_gnd], 0.10)
connect_pad("GND", "U1", "11", [u1_left_gnd], 0.10)
for ref, number, escape in [
    ("U1", "3", (112.3, 119.6)),
    ("U2", "8", (133.0, 122.2)),
]:
    gvia = signal_via("GND", *escape)
    connect_pad("GND", ref, number, [gvia], 0.10)
gvia = via("GND", 124.0, 130.0)
connect_pad("GND", "C1", "2", [gvia], 0.18)

# Give the connector-side TVS a short, low-inductance return to both ground
# planes.  The two vias sit just outside the SMA pads to remain assembly-safe.
d5_gnd = pad_xy("D5", "2")
for x in (116.8, 120.2):
    tvs_gvia = via("GND", x, d5_gnd[1], size=0.60, drill=0.30)
    track("GND", [d5_gnd, tvs_gvia], 0.80)

# Tie all connector shell tabs around the outside of the mechanical holes and
# terminate the shell through R13.
shield_left_top = (105.68, 128.22)
shield_right_top = (114.32, 128.22)
shield_left_bottom = (105.68, 132.40)
shield_right_bottom = (114.32, 132.40)
track("SHIELD", [shield_left_top, shield_left_bottom, (105.68, 133.2), (114.32, 133.2), shield_right_bottom, shield_right_top], 0.40, pcbnew.B_Cu)
connect_pad("SHIELD", "R13", "1", [(103.0, 128.2), shield_left_top], 0.30)


def silk(text_value, x, y, size=1.0, angle=0):
    text = pcbnew.PCB_TEXT(board)
    text.SetText(text_value)
    text.SetLayer(pcbnew.F_SilkS)
    text.SetPosition(point(x, y))
    text.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    text.SetTextThickness(mm(0.15))
    text.SetTextAngleDegrees(angle)
    board.Add(text)


silk("ARUVIX USB-C 5V BREAKOUT", 127.5, 102.0, 1.0)
silk("5V ONLY - NO USB PD", 127.5, 104.0, 0.85)
silk("OUTPUT LIMIT IS NOT AUTO-SELECTED", 127.5, 106.0, 0.80)
silk("O1 O2: HH=OFF  HL=DEFAULT<=0.5A  LH=1.5A  LL=3A", 127.5, 97.5, 0.80)
silk("STATUS  1:VDD  2:O1  3:O2  4:GND", 117.0, 95.5, 0.80)
silk("O1", 107.0, 101.0, 0.80)
silk("O2", 109.0, 101.0, 0.80)
silk("FAULT", 144.0, 121.0, 0.80)
silk("J2: 1=+5V  2=GND", 132.0, 109.5, 0.80)
silk("J3 LIGHT LOAD", 143.0, 130.5, 0.80)
silk("VBUS", 121.0, 93.0, 0.80)
silk("VOUT", 128.0, 93.0, 0.80)
silk("CC1", 135.0, 93.0, 0.80)
silk("CC2", 142.0, 93.0, 0.80)
silk("GND", 151.5, 96.0, 0.80)
silk("USB-C INPUT", 126.0, 132.5, 0.80)


# Zone filling is intentionally left to KiCad CLI/PCB Editor. The macOS SWIG
# binding requires a GUI application context for ZONE_FILLER and otherwise
# crashes in headless generation.
pcbnew.SaveBoard(str(OUT), board)
print(f"Generated {OUT}")
