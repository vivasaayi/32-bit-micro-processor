#!/usr/bin/env python3
"""Generate the AXA-010 CAN bus node PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator line rules: motor/bus power never through the PMOD;
5 V transceiver rail arrives on its own screw terminal J2):
- Frame 100,100..150,145 (50 x 45 mm); PMOD plug J1 on the bottom edge at
  rotation 270 with the body flush to the edge, mating pins overhanging.
- U1 (MCP2542WFD, DFN-8-1EP) centre-left, rotation 0: left column carries the
  3.3 V logic (TXD/RXD/STBY toward the PMOD plug), right column carries the
  bus pair (CANH pin7 / CANL pin6) and the two supply rails (VIO=3V3 top,
  VSS bottom). CANH/CANL exit right as a matched, equal-length pair.
- CAN bus terminal J3 (CANH/CANL/GND) on the right edge; split termination
  JP1-R3-[C1 to GND]-R4-JP2 sits directly on the CANH/CANL pair between U1 and
  J3. J2 (5 V VDD input) top-left, decoupling C2/C4 next to it, C3 (VIO) by U1.
- GND pours on both layers; SMD-only GND pads stitch to the pour via vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-010-can"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-010 CAN Bus Node PMOD Module",
    rev="0.1-layout",
    size=(50.0, 45.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "TXD": "/TXD",
    "RXD": "/RXD",
    "CAN_RXD": "/CAN_RXD",
    "STBY": "/STBY",
    "V5_CAN": "/V5_CAN",
    "CANH": "/CANH",
    "CANL": "/CANL",
    "CANH_T": "/CANH_T",
    "CANL_T": "/CANL_T",
    "TSPLIT": "/TSPLIT",
    "J1_2": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -------------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 125.0, 138.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_DFN_QFN", "DFN-8-1EP_3x3mm_P0.65mm_EP1.55x2.4mm",
        "U1", "MCP2542WFD", 120.0, 116.0, 0)

# J2 (5 V VDD input) top-left; J3 (CAN bus) on the right edge, pins stacked
# vertically (wire entry facing the +x edge, rot 90).
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "5V IN (VDD)", 110.0, 105.0, 180, silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
        "J3", "CAN BUS (H/L/GND)", 145.0, 113.0, 270, silk_to_fab=True)

# Inline split termination between U1 and J3: CANH leg (JP1-R3) on top row,
# CANL leg (JP2-R4) on the bottom row, TSPLIT bridging at the right with C1.
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "TERM H", 127.5, 113.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "60.4R 1%", 133.5, 113.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "TERM L", 127.5, 121.0, 180)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "60.4R 1%", 133.5, 121.0, 180)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "4.7nF 50V X7R", 138.0, 117.0, 90)

# Series protection + STBY pull-down feeding the PMOD (in the fan-out region).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 117.0, 127.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 126.5, 128.0, 90)

# Supply decoupling: C2/C4 by J2 (VDD 5V), C3 (VIO 3V3) on the left lane.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 110.0, 124.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 110.0, 112.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C4", "10uF 25V X5R", 117.0, 108.0, 0)

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP2542WFD-E/MF",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/MCP2542FD-4FD-2542WFD-4WFD-Data-Sheet-DS20005514C.pdf",
           "Description": "CAN FD transceiver, 8 Mbps, VIO for 3.3 V logic, wake-on-CAN standby"},
    "J2": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Transceiver supply input: 1 V5_CAN (4.5-5.5 V), 2 GND (joins PMOD GND here)"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent",
           "Description": "CAN bus: 1 CANH, 2 CANL, 3 GND reference"},
    "JP1": {"Description": "Termination enable, CANH leg (bridged = terminated)"},
    "JP2": {"Description": "Termination enable, CANL leg (bridged = terminated)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the transceiver-driven RXD line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "STBY pull-down: normal mode by default (STBY high = standby)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0760R4L", "Datasheet": YAGEO,
           "Description": "Split termination, CANH half (2x60.4R = 120R differential)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0760R4L", "Datasheet": YAGEO,
           "Description": "Split termination, CANL half"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71H472KA01D",
           "Description": "Split-termination common-mode filter capacitor"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VIO decoupling"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "VDD bulk reservoir"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header pad numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "STBY", "3": "TXD", "5": "RXD", "9": "GND", "11": "3V3",
        "2": "J1_2", "4": "J1_4", "6": "J1_6", "7": "J1_7", "8": "J1_8",
        "10": "GND", "12": "3V3",
    },
    # U1 MCP2542WFD DFN-8-1EP: 1 TXD, 2 VSS, 3 VDD, 4 RXD(CAN side),
    # 5 VIO, 6 CANL, 7 CANH, 8 STBY, 9 EP=VSS.
    "U1": {"1": "TXD", "2": "GND", "3": "V5_CAN", "4": "CAN_RXD",
           "5": "3V3", "6": "CANL", "7": "CANH", "8": "STBY", "9": "GND"},
    "J2": {"1": "V5_CAN", "2": "GND"},
    "J3": {"1": "CANH", "2": "CANL", "3": "GND"},
    "JP1": {"1": "CANH", "2": "CANH_T"},
    "JP2": {"1": "CANL_T", "2": "CANL"},
    "R3": {"1": "CANH_T", "2": "TSPLIT"},
    "R4": {"1": "TSPLIT", "2": "CANL_T"},
    "C1": {"1": "TSPLIT", "2": "GND"},
    "R1": {"1": "CAN_RXD", "2": "RXD"},
    "R2": {"1": "STBY", "2": "GND"},
    "C2": {"1": "V5_CAN", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "C4": {"1": "V5_CAN", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
# DFN-8 escape discipline: the 0.65 mm pad pitch leaves no room to route
# between pads, so every perimeter pad escapes straight out its own side
# (left column -x, right column +x) before turning. Verticals that would cross
# on F.Cu are moved to B.Cu; the wide-open board below/around U1 does the rest.
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# === V5_CAN (transceiver 5 V rail): F.Cu top trunk, B.Cu hop into U1.3 =====
# Trunk J2/C2/C4 along y=108 (open top region).
pcb.track("V5_CAN", [pcb.pad_xy("J2", "1"), (110.0, 108.0)], 0.4)
pcb.track("V5_CAN", [pcb.pad_xy("C2", "1"), (109.225, 108.0), (110.0, 108.0)], 0.4)
pcb.track("V5_CAN", [(110.0, 108.0), pcb.pad_xy("C4", "1")], 0.4)
# C4.1 -> via -> B.Cu down the x=117.5 lane -> via -> F.Cu stub into U1.3.
va = pcb.via("V5_CAN", 117.5, 109.5)
vb = pcb.via("V5_CAN", 117.5, 116.325)
pcb.track("V5_CAN", [pcb.pad_xy("C4", "1"), (117.5, 109.5)], 0.4)
pcb.track("V5_CAN", [va, vb], 0.35, B)
pcb.track("V5_CAN", [vb, pcb.pad_xy("U1", "3")], 0.3)

# === 3V3 (VIO + PMOD 3V3): U1.5 ducks under the chip on B.Cu to the left ====
p3a = pcb.via("3V3", 122.3, 117.9)
p3b = pcb.via("3V3", 112.5, 117.9)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (122.3, 116.975), p3a], 0.3)
pcb.track("3V3", [p3a, p3b], 0.3, B)
pcb.track("3V3", [p3b, (112.5, 124.0)], 0.35)
pcb.track("3V3", [(112.5, 124.0), (110.7, 124.775), pcb.pad_xy("C3", "1")], 0.3)
pcb.track("3V3", [(112.5, 124.0), (112.5, 137.0), pcb.pad_xy("J1", "11")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# === TXD: U1.1 -> F.Cu vertical (x115.7, clear of R1) -> B.Cu east to J1.3 =
tx1 = pcb.via("TXD", 115.7, 134.0)
pcb.track("TXD", [pcb.pad_xy("U1", "1"), (115.7, 115.025), (115.7, 134.0), tx1], 0.25)
pcb.track("TXD", [tx1, (122.46, 134.0), pcb.pad_xy("J1", "3")], 0.25, B)

# === CAN_RXD / RXD: U1.4 -> F.Cu south -> series R1 -> J1.5 ================
pcb.track("CAN_RXD", [pcb.pad_xy("U1", "4"), (117.0, 116.975), pcb.pad_xy("R1", "1")], 0.25)
pcb.track("RXD", [pcb.pad_xy("R1", "2"), (117.0, 133.0), (119.92, 133.0),
                  pcb.pad_xy("J1", "5")], 0.25)

# === STBY: U1.8 -> B.Cu south (x123) -> R2 pull-down + J1.1 ================
st1 = pcb.via("STBY", 123.0, 115.025)
st2 = pcb.via("STBY", 123.0, 127.0)
pcb.track("STBY", [pcb.pad_xy("U1", "8"), (123.0, 115.025), st1], 0.25)
pcb.track("STBY", [st1, st2], 0.25, B)
pcb.track("STBY", [st2, (125.0, 128.825), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("STBY", [st2, (124.0, 130.0), (125.0, 134.0), pcb.pad_xy("J1", "1")], 0.25)

# === CANH / CANL: escape right on F.Cu to the jumpers, cross to J3 on B.Cu ==
# CANH: U1.7 -> JP1.1 (F.Cu), then B.Cu at y=113 straight to J3.1.
pcb.track("CANH", [pcb.pad_xy("U1", "7"), (123.5, 115.675), (124.8, 113.8),
                   pcb.pad_xy("JP1", "1")], 0.3)
hv = pcb.via("CANH", 126.85, 113.0)
pcb.track("CANH", [hv, (144.0, 113.0), pcb.pad_xy("J3", "1")], 0.3, B)
# CANL: U1.6 -> JP2.2 (F.Cu), then B.Cu at y=121 straight to J3.2.
pcb.track("CANL", [pcb.pad_xy("U1", "6"), (123.5, 116.325), (123.5, 120.5),
                   pcb.pad_xy("JP2", "2")], 0.3)
lv = pcb.via("CANL", 126.85, 121.0)
pcb.track("CANL", [lv, (144.0, 121.0), pcb.pad_xy("J3", "2")], 0.3, B)

# === Split-termination internals (all F.Cu on the top/bottom rows) =========
pcb.track("CANH_T", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("CANL_T", [pcb.pad_xy("JP2", "1"), pcb.pad_xy("R4", "2")], 0.3)
pcb.track("TSPLIT", [pcb.pad_xy("R3", "2"), (134.325, 121.0)], 0.3)
pcb.track("TSPLIT", [(134.325, 117.4), (136.2, 117.775), pcb.pad_xy("C1", "1")], 0.25)

# === GND: pours carry the plane; stitch SMD-only pads through vias ==========
pcb.connect_pad("GND", "U1", "9", [pcb.via("GND", 120.0, 116.0)], 0.3)
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 116.6, 115.675)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 139.6, 116.225)], 0.3)
pcb.connect_pad("GND", "C2", "2", [(111.5, 111.5), pcb.via("GND", 111.5, 111.0)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 108.7, 123.225)], 0.3)
pcb.connect_pad("GND", "C4", "2", [(119.5, 109.0), pcb.via("GND", 119.5, 109.5)], 0.3)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 128.0, 127.175)], 0.3)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXA-010 CAN NODE", 118.0, 133.0, 0.9)
pcb.silk("PIN1", 126.5, 136.2, 0.8)
pcb.silk("5V VDD", 106.5, 101.5, 0.8)
pcb.silk("CAN H/L/G", 142.5, 127.0, 0.8)
pcb.silk("AXA-010 rev0.1  MCP2542WFD", 120.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1/JP2 bridged = 120R term", 120.0, 111.7, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
