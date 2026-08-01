#!/usr/bin/env python3
"""Generate the AXO-012 4x4 matrix keypad interface PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (60 x 38 mm frame at origin (100,100) - larger than the 20x25
family default because the board carries two connectors plus 12 resistors and
two SOT-23-6 arrays):
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge, all
  logic at 3.3 V.
- Keypad ribbon socket J2 (1x8 vertical) along the top edge at rotation 90, the
  8 keypad lines fanning down into the board (ROW1-4 left, COL1-4 right).
- Row chain (left): J1 ROW pads -> 100R series R1-R4 -> ROWi_K -> D1 (DNP) ->
  J2 pins 1-4.
- Column chain (right): J2 pins 5-8 -> COLi_K -> D2 (DNP) + 10k pull-ups
  R9-R12 to 3V3 -> 100R series R5-R8 -> COLi -> J1 COL pads.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour with
  a via. 3V3 is a routed spine feeding the pull-ups, C1, and the DNP array VP
  pins.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-012-keypad"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-012 4x4 Matrix Keypad Interface PMOD Module",
    rev="0.1-layout",
    size=(66.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ROW1": "/ROW1", "ROW2": "/ROW2", "ROW3": "/ROW3", "ROW4": "/ROW4",
    "COL1": "/COL1", "COL2": "/COL2", "COL3": "/COL3", "COL4": "/COL4",
    "ROW1_K": "/ROW1_K", "ROW2_K": "/ROW2_K", "ROW3_K": "/ROW3_K", "ROW4_K": "/ROW4_K",
    "COL1_K": "/COL1_K", "COL2_K": "/COL2_K", "COL3_K": "/COL3_K", "COL4_K": "/COL4_K",
})

# --- placement -----------------------------------------------------------
# Bottom-edge PMOD plug: board bottom is y=140, body face flush to it.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 130.0, 133.42, 270, hide_reference=False,
        silk_to_fab=True)
# Top-edge keypad ribbon socket, 8 pins fanning down (pads centred x~130).
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical",
        "J2", "KEYPAD 1x8 SOCKET", 121.11, 105.0, 90, hide_reference=False)

# Row series resistors (ROWi -> ROWi_K), left; column series (COLi_K -> COLi),
# right. K-side (pin toward J2) kept in J2 order so the top run is monotonic;
# the J1 side reverses and is resolved with B.Cu lanes.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 112.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 118.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 124.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 130.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 136.0, 124.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 142.0, 124.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "100R", 148.0, 124.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "100R", 154.0, 124.0, 270)
# Column pull-ups (3V3 -> COLi_K).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "10k", 130.0, 116.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R10", "10k", 134.0, 116.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 138.0, 116.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R12", "10k", 142.0, 116.0, 90)
# ESD/TVS arrays (DNP): D1 rows (top-left clear zone), D2 cols (top-right).
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "D1", "CDSOT236-0504C", 106.0, 109.0, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "D2", "CDSOT236-0504C", 160.0, 109.0, 0)
# Rail decoupling.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 153.0, 110.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
R100 = "RC0603FR-07100RL"
R10K = "RC0603FR-0710KL"
row_desc = {i: f"Row {i} series resistor (host-driven; miswire current bound)" for i in range(1, 5)}
col_desc = {i: f"Column {i} series resistor (keypad-driven read line)" for i in range(1, 5)}
pu_desc = {i: f"Column {i} pull-up: idle high, pressed key pulls low via the row" for i in range(1, 5)}
fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x8 pin socket 2.54 mm",
           "PlugIn": "4x4 membrane keypad, 8-pin ribbon (ROW1-4, COL1-4)",
           "Description": "Socket for the common 8-pin 4x4 membrane keypad ribbon"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Rail decoupling for the pull-ups / TVS rail clamp"},
    "D1": {"Manufacturer": "Bourns", "MPN": "CDSOT236-0504C",
           "Datasheet": "https://www.bourns.com/pdfs/cdsot236-0504.pdf",
           "Description": "4-channel ESD/TVS array on the keypad-side ROW lines (fit for harsh ESD)"},
    "D2": {"Manufacturer": "Bourns", "MPN": "CDSOT236-0504C",
           "Datasheet": "https://www.bourns.com/pdfs/cdsot236-0504.pdf",
           "Description": "4-channel ESD/TVS array on the keypad-side COL lines (fit for harsh ESD)"},
}
for i in range(1, 5):
    fields[f"R{i}"] = {"Manufacturer": "Yageo", "MPN": R100, "Datasheet": YAGEO,
                       "Description": row_desc[i]}
    fields[f"R{i + 4}"] = {"Manufacturer": "Yageo", "MPN": R100, "Datasheet": YAGEO,
                           "Description": col_desc[i]}
    fields[f"R{i + 8}"] = {"Manufacturer": "Yageo", "MPN": R10K, "Datasheet": YAGEO,
                           "Description": pu_desc[i]}
pcb.set_fields(fields)

# Mark the ESD arrays DNP to mirror the schematic.
for ref in ("D1", "D2"):
    fp = pcb.footprints[ref]
    fp.SetDNP(True)

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD logical 1-6 -> odd pads (1,3,5,7,9,11),
# logical 7-12 -> even pads (2,4,6,8,10,12).
pcb.connect({
    "J1": {
        "1": "ROW1", "3": "ROW2", "5": "ROW3", "7": "ROW4", "9": "GND", "11": "3V3",
        "2": "COL1", "4": "COL2", "6": "COL3", "8": "COL4", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "ROW1_K", "2": "ROW2_K", "3": "ROW3_K", "4": "ROW4_K",
           "5": "COL1_K", "6": "COL2_K", "7": "COL3_K", "8": "COL4_K"},
    "R1": {"1": "ROW1", "2": "ROW1_K"},
    "R2": {"1": "ROW2", "2": "ROW2_K"},
    "R3": {"1": "ROW3", "2": "ROW3_K"},
    "R4": {"1": "ROW4", "2": "ROW4_K"},
    "R5": {"1": "COL1_K", "2": "COL1"},
    "R6": {"1": "COL2_K", "2": "COL2"},
    "R7": {"1": "COL3_K", "2": "COL3"},
    "R8": {"1": "COL4_K", "2": "COL4"},
    "R9": {"1": "3V3", "2": "COL1_K"},
    "R10": {"1": "3V3", "2": "COL2_K"},
    "R11": {"1": "3V3", "2": "COL3_K"},
    "R12": {"1": "3V3", "2": "COL4_K"},
    # SOT-23-6 SRV05 array: 1=IO1,2=VN(GND),3=IO2,4=IO3,5=VP(3V3),6=IO4.
    "D1": {"1": "ROW1_K", "2": "GND", "3": "ROW2_K", "4": "ROW3_K", "5": "3V3", "6": "ROW4_K"},
    "D2": {"1": "COL1_K", "2": "GND", "3": "COL2_K", "4": "COL3_K", "5": "3V3", "6": "COL4_K"},
    "C1": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

SIG = 0.2   # signal track width
PWR = 0.35  # power track width

# === GND: pours carry the plane; stitch the SMD-only GND pads through vias. ===
# J1.9 / J1.10 are through-hole and bond to the pour automatically.  Each SMD
# GND pad escapes sideways (clear of its neighbour pads) to a stitch via.
pcb.track("GND", [pcb.pad_xy("D1", "2"), (102.4, 109.0), pcb.via("GND", 102.4, 109.0)], SIG)
pcb.track("GND", [pcb.pad_xy("D2", "2"), (156.4, 109.0), pcb.via("GND", 156.4, 109.0)], SIG)
pcb.track("GND", [pcb.pad_xy("C1", "2"), (151.2, 109.225), pcb.via("GND", 151.2, 109.225)], SIG)

# === 3V3: a B.Cu trunk (y=119.3, x109..155) links the left rail (J1.11/12,
# D1 VP) to the right loads (pull-ups, C1, D2 VP via C1).  D-tap descents stay
# outboard of the trunk span so nothing crosses it on B.Cu. ===
TY = 119.3
pcb.track("3V3", [(109.0, TY), (155.0, TY)], PWR, B)               # trunk (B.Cu)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], PWR)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (115.7, 132.0), (115.7, TY),
                  pcb.via("3V3", 115.7, TY)], PWR)
# Pull-ups: F stub just below the 3V3 pin (clear of the K-diagonal fan), then a
# B.Cu drop to the trunk.
for ref, x in (("R9", 130.0), ("R10", 134.0), ("R11", 138.0), ("R12", 142.0)):
    pcb.track("3V3", [pcb.pad_xy(ref, "1"), (x, 117.2), pcb.via("3V3", x, 117.2)], SIG)
    pcb.track("3V3", [(x, 117.2), (x, TY)], SIG, B)
# D1 VP (pad5, mid-right) escapes right, drops to the trunk left end.
pcb.track("3V3", [pcb.pad_xy("D1", "5"), (109.0, 109.0), pcb.via("3V3", 109.0, 109.0)], SIG)
pcb.track("3V3", [(109.0, 109.0), (109.0, TY)], SIG, B)
# C1 3V3 up to the trunk; D2 VP feeds in through C1 (F.Cu, below the D2 taps).
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (153.0, TY - 0.3), pcb.via("3V3", 153.0, TY - 0.3)], SIG)
pcb.track("3V3", [pcb.pad_xy("D2", "5"), (163.0, 109.0), (163.0, 113.0),
                  (153.0, 113.0), pcb.pad_xy("C1", "1")], SIG)

# === ROW_K / COL_K (J2 side): monotonic fan on F.Cu; D taps hop to B.Cu in the
# clear top corners (descents outboard of the 3V3 trunk). ===
for net, rref, jpad in (("ROW1_K", "R1", "1"), ("ROW2_K", "R2", "2"),
                        ("ROW3_K", "R3", "3")):
    pcb.track(net, [pcb.pad_xy(rref, "2"), pcb.pad_xy("J2", jpad)], SIG)
# ROW4_K bends left of R9 (which sits at x=130) before reaching J2.4.
pcb.track("ROW4_K", [pcb.pad_xy("R4", "2"), (126.5, 120.0), pcb.pad_xy("J2", "4")], SIG)
col_k = [("COL1_K", "R5", "R9", "5"), ("COL2_K", "R6", "R10", "6"),
         ("COL3_K", "R7", "R11", "7"), ("COL4_K", "R8", "R12", "8")]
for net, rref, puref, jpad in col_k:
    pcb.track(net, [pcb.pad_xy(rref, "1"), pcb.pad_xy(puref, "2")], SIG)
    pcb.track(net, [pcb.pad_xy(puref, "2"), pcb.pad_xy("J2", jpad)], SIG)

# D1 IO taps (top-left corner). Each: F escape from pad -> via -> B.Cu descent
# (unique x) -> B.Cu lane (rightmost target = highest lane) -> via -> F to R.2.
# (net, D1 pad, escape xy, descent x, lane y, R ref)
d1_taps = [
    ("ROW1_K", "1", (103.5, 108.05), 103.5, 121.8, "R1"),
    ("ROW2_K", "3", (104.5, 111.5), 104.5, 121.2, "R2"),
    ("ROW3_K", "4", (105.8, 111.5), 105.8, 120.6, "R3"),
    ("ROW4_K", "6", (108.0, 108.05), 108.0, 120.0, "R4"),
]
for net, dpad, esc, dx, lane, rref in d1_taps:
    tx = pcb.pad_xy(rref, "2")[0]
    pcb.track(net, [pcb.pad_xy("D1", dpad), esc, pcb.via(net, *esc)], SIG)
    pcb.track(net, [esc, (dx, lane), (tx, lane), pcb.via(net, tx, lane)], SIG, B)
    pcb.track(net, [(tx, lane), pcb.pad_xy(rref, "2")], SIG)

# D2 IO taps (top-right corner), mirror of D1 (leftmost target = highest lane).
d2_taps = [
    ("COL1_K", "1", (158.5, 108.05), 158.5, 120.0, "R5"),
    ("COL2_K", "3", (159.5, 111.5), 159.5, 120.6, "R6"),
    ("COL3_K", "4", (160.5, 111.5), 160.5, 121.2, "R7"),
    ("COL4_K", "6", (161.5, 108.05), 161.5, 121.8, "R8"),
]
for net, dpad, esc, dx, lane, rref in d2_taps:
    tx = pcb.pad_xy(rref, "1")[0]
    pcb.track(net, [pcb.pad_xy("D2", dpad), esc, pcb.via(net, *esc)], SIG)
    pcb.track(net, [esc, (dx, lane), (tx, lane), pcb.via(net, tx, lane)], SIG, B)
    pcb.track(net, [(tx, lane), pcb.pad_xy(rref, "1")], SIG)

# === ROW (J1 side): 4-line reversal via a B.Cu channel (unique y-lanes) with
# F.Cu vertical stubs; J1 pads are through-hole so B/F connect directly. ===
# net: (R.1 pad, src_x, src jog x, lane_y, J1 pad, dst_x)
row_bot = [
    ("ROW1", "R1", 112.0, 112.0, 129.4, "1", 130.0),
    ("ROW2", "R2", 118.0, 118.0, 127.8, "3", 127.46),
    ("ROW3", "R3", 124.0, 124.0, 127.0, "5", 124.92),
    ("ROW4", "R4", 130.0, 130.8, 128.8, "7", 122.38),
]
for net, rref, sx, jx, lane, jpad, dx in row_bot:
    pcb.track(net, [pcb.pad_xy(rref, "1"), (jx, 125.8), pcb.via(net, jx, 126.0)], SIG)
    pcb.track(net, [(jx, 126.0), (jx, lane), (dx, lane), pcb.via(net, dx, lane)], SIG, B)
    pcb.track(net, [(dx, lane), pcb.pad_xy("J1", jpad)], SIG)

# === COL (J1 side): same reversal, approached from BELOW the J1 col pad row. ===
# net: (R.2 pad, src_x, lane_y, J1 pad, dst_x)
col_bot = [
    ("COL1", "R5", 136.0, 137.0, "2", 130.0),
    ("COL2", "R6", 142.0, 137.6, "4", 127.46),
    ("COL3", "R7", 148.0, 138.2, "6", 124.92),
    ("COL4", "R8", 154.0, 138.8, "8", 122.38),
]
for net, rref, sx, lane, jpad, dx in col_bot:
    pcb.track(net, [pcb.pad_xy(rref, "2"), (sx, 125.8), pcb.via(net, sx, 126.0)], SIG)
    pcb.track(net, [(sx, 126.0), (sx, lane), (dx, lane), pcb.via(net, dx, lane)], SIG, B)
    pcb.track(net, [(dx, lane), pcb.pad_xy("J1", jpad)], SIG)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-012 4x4 KEYPAD", 131.0, 120.5, 1.0)
pcb.silk("J2: ROW1-4  COL1-4", 128.0, 108.5, 0.9)
pcb.silk("PMOD PIN1", 133.0, 131.5, 0.8)
pcb.silk("AXO-012 rev0.1", 131.0, 130.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("100R all lines; 10k COL pull-ups", 131.0, 121.8, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
