#!/usr/bin/env python3
"""Generate the AXO-004 MAX7219 8x8 LED matrix PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Design deviations (recorded for LAYOUT_REVIEW_NOTES.md):
- Board is 76 x 66 mm - well beyond the 20x25 default. A SOIC-24W display
  driver, a SOIC-14 level shifter, two 1x8 matrix-socket rows, a 5.08 mm
  screw terminal and three bulk/decoupling caps do not fit the standard
  outline. Still 2-layer, 0.15 mm min track/clearance, 0.6/0.3 vias.
- J4/J5 are a SOCKET CARRIER for a 1088AS-class 8x8 matrix (no stock 8x8
  footprint exists). They are placed as two 1x8 vertical sockets facing each
  other with a ~33 mm gap so the matrix module drops between them.
- The PMOD plug J1 carries 3V3 LOGIC ONLY (CS/MOSI/SCK + 3V3/GND). The 5 V
  rail arrives on its own screw terminal J3 (EXT_5V) and NEVER touches J1.
  The three host lines are level-shifted 3V3->5V through U2 (74AHCT125)
  before they reach the MAX7219; the shifted DIN/CLK/LOAD nets stay on-board.

Layout intent:
- TOP band (y ~105-124): matrix socket rows J4 (matrix pins 1-8, left) and
  J5 (matrix pins 9-16, right). ROW/COL nets fan into these.
- MIDDLE (y ~126-142): U1 MAX7219 SOIC-24W centred; ISET resistor R1 and the
  EXT_5V decoupling/bulk C1/C2/C3 clustered at its V+ side.
- LOWER LEFT (y ~145): U2 74AHCT125 level shifter close to the PMOD plug.
- RIGHT edge: J3 EXT 5V screw terminal.
- BOTTOM edge: PMOD plug J1 (rotation 270, body flush to the edge).
- GND pours on both layers carry GND; every SMD-only GND pad stitches to the
  pour through a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-004-matrix"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-004 MAX7219 8x8 LED Matrix PMOD Module",
    rev="0.1-layout",
    size=(80.0, 66.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "EXT_5V": "/EXT_5V",
    "ISET": "/ISET",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "SCK": "/SCK",
    "DIN_5V": "/DIN_5V",
    "CLK_5V": "/CLK_5V",
    "LOAD_5V": "/LOAD_5V",
    "COL1": "/COL1", "COL2": "/COL2", "COL3": "/COL3", "COL4": "/COL4",
    "COL5": "/COL5", "COL6": "/COL6", "COL7": "/COL7", "COL8": "/COL8",
    "ROW1": "/ROW1", "ROW2": "/ROW2", "ROW3": "/ROW3", "ROW4": "/ROW4",
    "ROW5": "/ROW5", "ROW6": "/ROW6", "ROW7": "/ROW7", "ROW8": "/ROW8",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_DOUT_NC": "unconnected-(U1-DOUT-Pad24)",
    "U2_11_NC": "unconnected-(U2-Pad11)",
})

R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
C0805 = ("Capacitor_SMD", "C_0805_2012Metric")
SOIC14 = ("Package_SO", "SOIC-14_3.9x8.7mm_P1.27mm")
SOIC24W = ("Package_SO", "SOIC-24W_7.5x15.4mm_P1.27mm")
SOCKET8 = ("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical")
MKDS = ("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")

# --- placement -----------------------------------------------------------
# Matrix socket rows across the top, facing each other (matrix drops between).
# Wide gap so the crossbar between U1 and the sockets has routing room.
pcb.add(*SOCKET8, "J4", "MATRIX PINS 1-8", 110.0, 106.5, 0)   # pins 1..8 down
pcb.add(*SOCKET8, "J5", "MATRIX PINS 9-16", 156.0, 106.5, 0)  # pins 9..16 down

# MAX7219 driver centred between the sockets, in the same y-band: rows exit its
# LEFT toward J4, cols exit its RIGHT toward J5, so most matrix nets are short
# near-horizontal hops. Only 3 rows + 3 cols cross sides (routed under U1).
pcb.add(*SOIC24W, "U1", "MAX7219CWG+", 133.0, 115.4, 0)

# ISET resistor and EXT_5V decoupling clustered under U1 V+/ISET (right side),
# kept below the cross-row routing lanes (y ~130-132).
pcb.add(*R0603, "R1", "28k", 146.0, 130.0, 0)
pcb.add(*C0603, "C1", "100nF 16V X7R", 152.0, 138.0, 90)
pcb.add(*C0805, "C2", "10uF 10V X5R", 158.0, 138.0, 90)

# Level shifter close to the PMOD plug; its decoupling alongside.
pcb.add(*SOIC14, "U2", "74AHCT125", 118.0, 141.0, 0)
pcb.add(*C0603, "C3", "100nF 16V X7R", 126.0, 145.0, 90)

# EXT 5 V screw terminal on the right edge.
pcb.add(*MKDS, "J3", "EXT 5V IN", 168.0, 128.0, 0)

# PMOD plug on the bottom edge, body flush, pins overhanging toward the host.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 138.0, 159.42, 270, hide_reference=False,
        silk_to_fab=True)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MAX7219_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX7219-MAX7221.pdf"
AHCT125_DS = "https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the MAX7219 and matrix: 1 +5V, 2 GND (common with PMOD GND)"},
    "J4": {"Manufacturer": "generic", "MPN": "TBD: 1x8 2.54 mm pin socket",
           "Description": "8x8 matrix socket row: matrix pins 1-8 (1088AS-class common-cathode pinout)"},
    "J5": {"Manufacturer": "generic", "MPN": "TBD: 1x8 2.54 mm pin socket",
           "Description": "8x8 matrix socket row: matrix pins 9-16 (1088AS-class common-cathode pinout)"},
    "U1": {"Manufacturer": "Analog Devices (Maxim)", "MPN": "MAX7219CWG+",
           "Datasheet": MAX7219_DS,
           "Description": "Serially interfaced 8-digit/8x8 LED display driver, 5 V"},
    "U2": {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT125D",
           "Datasheet": AHCT125_DS,
           "Description": "Quad 3-state buffer, TTL-threshold inputs (3.3 V -> 5 V level shift)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0728KL", "Datasheet": YAGEO,
           "Description": "Segment current set: RSET 28k -> ISEG ~20 mA at VLED 2.0 V (datasheet Table 11)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MAX7219 supply decoupling (datasheet-required, close to V+)"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for matrix scan current (datasheet-required)"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "74AHCT125 supply decoupling"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "J1_5_NC", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "J3": {"1": "EXT_5V", "2": "GND"},
    "J4": {"1": "ROW5", "2": "ROW7", "3": "COL2", "4": "COL3",
           "5": "ROW8", "6": "COL5", "7": "ROW6", "8": "ROW3"},
    "J5": {"1": "ROW1", "2": "COL4", "3": "COL6", "4": "ROW4",
           "5": "COL1", "6": "ROW2", "7": "COL7", "8": "COL8"},
    "U1": {
        "1": "DIN_5V", "2": "ROW1", "3": "ROW5", "4": "GND", "5": "ROW7",
        "6": "ROW3", "7": "ROW4", "8": "ROW8", "9": "GND", "10": "ROW6",
        "11": "ROW2", "12": "LOAD_5V", "13": "CLK_5V", "14": "COL1",
        "15": "COL6", "16": "COL2", "17": "COL7", "18": "ISET", "19": "EXT_5V",
        "20": "COL3", "21": "COL5", "22": "COL8", "23": "COL4", "24": "U1_DOUT_NC",
    },
    "U2": {
        "1": "GND", "2": "CS_N", "3": "LOAD_5V", "4": "GND", "5": "MOSI",
        "6": "DIN_5V", "7": "GND", "8": "CLK_5V", "9": "SCK", "10": "GND",
        "11": "U2_11_NC", "12": "GND", "13": "GND", "14": "EXT_5V",
    },
    "R1": {"1": "EXT_5V", "2": "ISET"},
    "C1": {"1": "EXT_5V", "2": "GND"},
    "C2": {"1": "EXT_5V", "2": "GND"},
    "C3": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Discipline: the matrix crossbar (16 nets, U1 <-> sockets) is routed so that
# horizontal runs and vertical runs that could collide sit on opposite layers,
# with jumper vias where a net must change layer. Same-side nets stay in their
# channel; the 6 cross nets (3 rows -> J5, 3 cols -> J4) leave via the lower
# region and climb the OUTER edge of the far socket, keeping the U1<->socket
# channels clear.
F = pcbnew.F_Cu
B = pcbnew.B_Cu
SIG = 0.25
PWR = 0.4
p = pcb.pad_xy


def seg(net, pts, width=SIG, layer=F):
    pcb.track(net, pts, width, layer)


# === SAME-SIDE ROWS -> J4 (F.Cu), nested lanes (top net = outermost lane) ===
# ROW5/7/8/6 are planar; ROW3 crosses them so it hops to B.Cu.
seg("ROW5", [p("U1", "3"), (126.5, 110.955), (126.5, 106.5), p("J4", "1")])
seg("ROW7", [p("U1", "5"), (125.5, 113.495), (125.5, 109.04), p("J4", "2")])
seg("ROW8", [p("U1", "8"), (124.5, 117.305), (124.5, 116.66), p("J4", "5")])
seg("ROW6", [p("U1", "10"), (123.5, 119.845), (123.5, 121.74), p("J4", "7")])
# ROW3 on B.Cu under the same-side row fan.
seg("ROW3", [p("U1", "6"), (127.0, 114.765)])
pcb.via("ROW3", 127.0, 114.765)
seg("ROW3", [(127.0, 114.765), (127.0, 124.28), p("J4", "8")], SIG, B)

# === SAME-SIDE COLS -> J5 (F.Cu lanes for COL4/6/1 ; COL7/COL8 on B.Cu) ===
seg("COL4", [p("U1", "23"), (140.0, 109.685), (140.0, 109.04), p("J5", "2")])
seg("COL6", [p("U1", "15"), (141.0, 119.845), (141.0, 111.58), p("J5", "3")])
seg("COL1", [p("U1", "14"), (142.0, 121.115), (142.0, 116.66), p("J5", "5")])
# COL8 (via x138) and COL7 (via x138.6) nest without crossing on B.Cu.
seg("COL8", [p("U1", "22"), (138.0, 110.955)])
pcb.via("COL8", 138.0, 110.955)
seg("COL8", [(138.0, 110.955), (138.0, 124.28), p("J5", "8")], SIG, B)
seg("COL7", [p("U1", "17"), (138.6, 117.305)])
pcb.via("COL7", 138.6, 117.305)
seg("COL7", [(138.6, 117.305), (138.6, 121.74), p("J5", "7")], SIG, B)

# === CROSS ROWS -> J5 : down (F) under U1, along a lower B bus, up the far
# right edge (right of J5), into the J5 pad.  Nested so risers/buses clear. ===
# net, U1 pad, down-riser x, bottom-lane y, far-right riser x, dest pad.
# Topmost U1 pad -> rightmost escape lane; topmost dest -> outermost riser.
cross_rows = [
    ("ROW1", "2",  132.0, 132.0, 166.0, "1"),   # -> J5.1 (y106.5)
    ("ROW4", "7",  131.0, 131.0, 165.0, "4"),   # -> J5.4 (y114.12)
    ("ROW2", "11", 130.0, 130.0, 164.0, "6"),   # -> J5.6 (y119.20)
]
for net, upad, dx, ly, rx, jpad in cross_rows:
    ux, uy = p("U1", upad)
    jx, jy = p("J5", jpad)
    seg(net, [(ux, uy), (dx, uy), (dx, ly)])          # F: escape right + down
    pcb.via(net, dx, ly)
    seg(net, [(dx, ly), (rx, ly)], SIG, B)            # B: across the bottom
    seg(net, [(rx, ly), (rx, jy)], SIG, B)            # B: up the far-right edge
    seg(net, [(rx, jy), (jx, jy)], SIG, B)            # B: into J5 from the right

# === CROSS COLS -> J4 : down (F) under U1, along a lower B bus, up the far
# left edge (left of J4), into the J4 pad. ===
cross_cols = [
    ("COL5", "21", 134.0, 133.0, 103.5, "6"),   # -> J4.6 (y119.20)
    ("COL3", "20", 135.0, 134.0, 102.5, "4"),   # -> J4.4 (y114.12)
    ("COL2", "16", 136.0, 135.0, 101.5, "3"),   # -> J4.3 (y111.58)
]
for net, upad, dx, ly, lx, jpad in cross_cols:
    ux, uy = p("U1", upad)
    jx, jy = p("J4", jpad)
    seg(net, [(ux, uy), (dx, uy), (dx, ly)])          # F: escape left + down
    pcb.via(net, dx, ly)
    seg(net, [(dx, ly), (lx, ly)], SIG, B)            # B: across the bottom
    seg(net, [(lx, ly), (lx, jy)], SIG, B)            # B: up the far-left edge
    seg(net, [(lx, jy), (jx, jy)], SIG, B)            # B: into J4 from the left

# === ISET : U1.18 -> R1.2.  Escape LEFT on B over the cross-col F risers, drop
# on B (x=133) so proximity to the F risers is layer-separated, hop to F only
# to cross the EXT bus, then B across the bottom into R1.2. ===================
seg("ISET", [p("U1", "18"), (137.3, 116.035)], SIG)
pcb.via("ISET", 137.3, 116.035)
seg("ISET", [(137.3, 116.035), (133.0, 116.035), (133.0, 124.0)], SIG, B)
pcb.via("ISET", 133.0, 124.0)
seg("ISET", [(133.0, 124.0), (133.0, 126.5)], SIG)                 # F across bus
pcb.via("ISET", 133.0, 126.5)
seg("ISET", [(133.0, 126.5), (146.825, 126.5)], SIG, B)
pcb.via("ISET", 146.825, 126.5)
seg("ISET", [(146.825, 126.5), p("R1", "2")], SIG)

# === EXT_5V : a B.Cu spine at y=125 (just under U1), drops to each node =======
seg("EXT_5V", [(120.475, 125.0), (153.0, 125.0)], PWR, B)          # spine
# U1.19 escapes LEFT on B (over the cross-col risers) and drops on B (x=132.5)
# straight into the spine.
seg("EXT_5V", [p("U1", "19"), (137.3, 114.765)], SIG)
pcb.via("EXT_5V", 137.3, 114.765)
seg("EXT_5V", [(137.3, 114.765), (132.0, 114.765), (132.0, 125.0)], SIG, B)
# R1.1 drop
pcb.via("EXT_5V", 145.175, 125.0)
seg("EXT_5V", [(145.175, 125.0), p("R1", "1")], SIG)
# C1.1 drop (approach from the left to miss C1.2/GND)
pcb.via("EXT_5V", 150.0, 125.0)
seg("EXT_5V", [(150.0, 125.0), (150.0, 138.775), p("C1", "1")], SIG)
# C2.1 + J3.1 cluster: F branch below J5 (y>=127 clears the J5 pads),
# approaching C2.1 from the right (x=160) to miss C2.2/GND at x=158.
pcb.via("EXT_5V", 153.0, 125.0)
seg("EXT_5V", [(153.0, 125.0), (153.0, 127.0), (160.0, 127.0),
               (160.0, 138.95), p("C2", "1")], PWR)
seg("EXT_5V", [p("J3", "1"), (162.0, 128.0), (162.0, 138.95), (160.0, 138.95)], PWR)
# U2.14 drop off the left end of the spine
pcb.via("EXT_5V", 120.475, 125.0)
seg("EXT_5V", [(120.475, 125.0), p("U2", "14")], SIG)
# C3.1 drop: escape sideways (x=124.5) then up to the spine.
pcb.via("EXT_5V", 124.5, 125.0)
seg("EXT_5V", [(124.5, 125.0), (124.5, 145.775), p("C3", "1")], SIG)

# === LOAD_5V : U1.12 -> U2.3, F escape/down, B sweep below U2, F into pad =====
seg("LOAD_5V", [p("U1", "12"), (128.0, 122.385), (128.0, 146.0)], SIG)
pcb.via("LOAD_5V", 128.0, 146.0)
seg("LOAD_5V", [(128.0, 146.0), (110.0, 146.0)], SIG, B)
pcb.via("LOAD_5V", 110.0, 146.0)
seg("LOAD_5V", [(110.0, 146.0), (110.0, 139.73), p("U2", "3")], SIG)

# === CLK_5V : U1.13 -> U2.8, escape x=139.4, B lane y=145, F into U2.8 ========
seg("CLK_5V", [p("U1", "13"), (139.4, 122.385), (139.4, 145.0)], SIG)
pcb.via("CLK_5V", 139.4, 145.0)
seg("CLK_5V", [(139.4, 145.0), (121.0, 145.0)], SIG, B)
pcb.via("CLK_5V", 121.0, 145.0)
seg("CLK_5V", [(121.0, 145.0), (121.0, 144.81), p("U2", "8")], SIG)

# === DIN_5V : U1.1 -> U2.6, over the top strip, down the far left (x=104.5),
# B into the U2.6 pad row. ====================================================
seg("DIN_5V", [p("U1", "1"), (129.5, 108.415), (129.5, 105.0)], SIG)
pcb.via("DIN_5V", 129.5, 105.0)
seg("DIN_5V", [(129.5, 105.0), (104.5, 105.0)], SIG, B)
pcb.via("DIN_5V", 104.5, 105.0)
seg("DIN_5V", [(104.5, 105.0), (104.5, 143.54)], SIG)
pcb.via("DIN_5V", 104.5, 143.54)
seg("DIN_5V", [(104.5, 143.54), (113.8, 143.54)], SIG, B)
pcb.via("DIN_5V", 113.8, 143.54)
seg("DIN_5V", [(113.8, 143.54), p("U2", "6")], SIG)

# === Host signals J1 (3V3 logic) -> U2 : far-left F lanes, B sweeps from J1 ===
# CS -> U2.2 (F lane x=109), MOSI -> U2.5 (F lane x=111).
seg("CS_N", [p("J1", "1"), (138.0, 157.0)], SIG)
pcb.via("CS_N", 138.0, 157.0)
seg("CS_N", [(138.0, 157.0), (109.0, 157.0)], SIG, B)
pcb.via("CS_N", 109.0, 157.0)
seg("CS_N", [(109.0, 157.0), (109.0, 138.46), p("U2", "2")], SIG)

seg("MOSI", [p("J1", "3"), (135.46, 156.0)], SIG)
pcb.via("MOSI", 135.46, 156.0)
seg("MOSI", [(135.46, 156.0), (111.0, 156.0)], SIG, B)
pcb.via("MOSI", 111.0, 156.0)
seg("MOSI", [(111.0, 156.0), (111.0, 142.27), p("U2", "5")], SIG)

# SCK -> U2.9 (right pad): B sweep at y=151, F riser at x=123.
seg("SCK", [p("J1", "7"), (130.38, 151.0)], SIG)
pcb.via("SCK", 130.38, 151.0)
seg("SCK", [(130.38, 151.0), (123.0, 151.0)], SIG, B)
pcb.via("SCK", 123.0, 151.0)
seg("SCK", [(123.0, 151.0), (123.0, 143.54), p("U2", "9")], SIG)

# 3V3: tie the two PMOD 3V3 pins together (logic-only, no other node).
seg("3V3", [p("J1", "11"), p("J1", "12")], PWR)

# === GND : both pours carry it; stitch every SMD-only GND pad through a via ===
for ref, num, vx, vy in [
    ("U1", "4", 129.0, 112.225), ("U1", "9", 129.0, 118.575),
    ("C1", "2", 152.0, 136.0), ("C2", "2", 158.0, 135.5),
    ("C3", "2", 126.0, 142.5),
    ("U2", "1", 113.0, 137.19), ("U2", "4", 113.0, 141.0),
    ("U2", "7", 113.0, 144.81), ("U2", "10", 122.0, 142.27),
    ("U2", "12", 122.0, 139.73), ("U2", "13", 122.0, 138.46),
]:
    pcb.connect_pad("GND", ref, num, [pcb.via("GND", vx, vy)], 0.3)

# A few extra stitch vias tie the two GND pours together in open areas.
for vx, vy in [(112.0, 131.0), (150.0, 120.0), (168.0, 119.0), (145.0, 121.0)]:
    pcb.via("GND", vx, vy)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXO-004 MAX7219 8x8 MATRIX", 133.0, 103.0, 1.0)
pcb.silk("EXT 5V REQUIRED - NEVER ON PMOD", 133.0, 152.0, 0.9)
pcb.silk("MATRIX 1-8", 110.0, 129.5, 0.8)
pcb.silk("MATRIX 9-16", 156.0, 129.5, 0.8)
pcb.silk("PIN1", 141.5, 156.0, 0.7)
pcb.silk("AXO-004 rev0.1 - 1088AS pinout, check part", 133.0, 118.0, 0.9,
         layer=pcbnew.B_SilkS)

pcb.save()
