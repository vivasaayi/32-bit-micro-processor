#!/usr/bin/env python3
"""Generate the AXO-002 4-digit 7-segment direct-scan dual-PMOD module PCB.

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (io-line rules, 3.3 V logic only through the PMODs):
- 84 x 68 mm 2-layer board.  The Kingbright CA56-12SEKWA 4-digit common-anode
  display U1 sits across the top (rotated 90 so the four digits read left to
  right).  Two PMOD plugs on 0.9" (22.86 mm) centres hang off the bottom edge
  at rotation 270: J1 (left) = the eight segment cathodes, J3 (right) = the four
  digit-enable lines.  Both bodies flush to the bottom edge, mating pins
  overhanging toward the host sockets.
- Middle band: R1..R8 220R segment ballast resistors below the display; the
  cathode side taps straight into U1, the anode side drops to J1.
- Lower band: the four common-anode high-side P-FETs Q1..Q4 (AO3401A), each with
  its 1k gate series resistor and 10k gate pull-up.  Source = 3V3, drain = the
  display's digit common pin.
- GND poured on both copper layers; SMD-only GND pads stitch to the pour with a
  via.  B.Cu is the through-highway (runs freely under the display body, whose
  only copper there is the F.Cu pads); F.Cu carries short pad stubs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-002-7seg"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AO3401_DS = "http://www.aosmd.com/pdfs/datasheet/AO3401A.pdf"
CA56_DS = "https://www.kingbrightusa.com/images/catalog/SPEC/CA56-12SEKWA.pdf"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-002 4-Digit 7-Segment Direct-Scan Dual-PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(92.0, 68.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SEG_A": "/SEG_A", "SEG_B": "/SEG_B", "SEG_C": "/SEG_C", "SEG_D": "/SEG_D",
    "SEG_E": "/SEG_E", "SEG_F": "/SEG_F", "SEG_G": "/SEG_G", "SEG_DP": "/SEG_DP",
    "SEG_A_K": "/SEG_A_K", "SEG_B_K": "/SEG_B_K", "SEG_C_K": "/SEG_C_K",
    "SEG_D_K": "/SEG_D_K", "SEG_E_K": "/SEG_E_K", "SEG_F_K": "/SEG_F_K",
    "SEG_G_K": "/SEG_G_K", "SEG_DP_K": "/SEG_DP_K",
    "DIG1": "/DIG1", "DIG2": "/DIG2", "DIG3": "/DIG3", "DIG4": "/DIG4",
    "DIG1_A": "/DIG1_A", "DIG2_A": "/DIG2_A", "DIG3_A": "/DIG3_A", "DIG4_A": "/DIG4_A",
    "DIG1_G": "/DIG1_G", "DIG2_G": "/DIG2_G", "DIG3_G": "/DIG3_G", "DIG4_G": "/DIG4_G",
    "J3_2_NC": "unconnected-(J3-Pin_2-Pad2)",
    "J3_4_NC": "unconnected-(J3-Pin_4-Pad4)",
    "J3_6_NC": "unconnected-(J3-Pin_6-Pad6)",
    "J3_8_NC": "unconnected-(J3-Pin_8-Pad8)",
})

# --- placement -------------------------------------------------------------
# Display across the top, rotated 90 (digits read left->right).
pcb.add("Display_7Segment", "CA56-12SEKWA", "U1", "CA56-12SEKWA",
        124.0, 122.0, 90)

# SEGMENT half (LEFT): 220R ballast resistors in a row just below the display,
# left of the display pads.  Placed in the J1 fan order (D,DP,C,G,B,F,A,E left->
# right) so the SEG side is a planar fan out of J1.  R.1 = SEG (down to J1),
# R.2 = SEG_x_K (up to U1).  Every ballast x is unique and < the display pad x's
# so each cathode gets its own B.Cu riser under the body.
SEG_R_X = {  # ref -> (x, seg)
    "R4": (102.5, "SEG_D"), "R8": (105.2, "SEG_DP"), "R3": (107.9, "SEG_C"),
    "R7": (110.6, "SEG_G"), "R2": (113.3, "SEG_B"), "R6": (116.0, "SEG_F"),
    "R1": (118.7, "SEG_A"), "R5": (121.4, "SEG_E"),
}
for ref, (rx, _seg) in SEG_R_X.items():
    pcb.add("Resistor_SMD", "R_0603_1608Metric", ref, "220R", rx, 131.0, 90)

# DIGIT half (RIGHT): the four common-anode high-side switches + gate resistors,
# below/right of the display.  Clusters ordered Q4..Q1 left->right so the DIG
# side (J3 -> R1k) is a planar fan; anodes rise back to the display digit pins.
QX = {1: 180.0, 2: 169.0, 3: 158.0, 4: 147.0}
for d, qx in QX.items():
    pcb.add("Package_TO_SOT_SMD", "SOT-23", f"Q{d}", "AO3401A", qx, 144.0, 0)
    # 1k gate series resistor (DIGn from J3 -> gate), below the FET
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{8 + d}", "1k", qx, 150.0, 90)
    # 10k gate pull-up (3V3 -> gate), above/left of the FET (clear of the pad column)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{12 + d}", "10k", qx - 2.6, 138.0, 90)

# Rail decoupling at the far right.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 188.0, 128.0, 90)

# Two PMOD plugs on 22.86 mm centres, bodies flush to the bottom edge.
YB = 161.42  # plug origin y (board bottom at y=168, body top ~152.85)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD A: SEGMENTS", 118.0, YB, 270,
        hide_reference=False, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J3", "PMOD B: DIGITS", 140.86, YB, 270,
        hide_reference=False, silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) ------------------
R220 = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07220RL", "Datasheet": YAGEO}
R1K = {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO}
R10K = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO}
SEG_NAMES = ["A", "B", "C", "D", "E", "F", "G", "DP"]
fields = {
    "U1": {"Manufacturer": "Kingbright", "MPN": "CA56-12SEKWA", "Datasheet": CA56_DS,
           "Description": "4-digit 0.56in common-anode 7-segment display, super bright orange"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Rail decoupling at the digit switches"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J3": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
}
for i, seg in enumerate(SEG_NAMES):
    fields[f"R{i + 1}"] = {**R220,
                           "Description": f"Segment {seg} cathode ballast (host pin sinks segment current)"}
for d in (1, 2, 3, 4):
    fields[f"Q{d}"] = {"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3401A",
                       "Datasheet": AO3401_DS,
                       "Description": f"Digit {d} common-anode high-side switch (P-channel, -4 A)"}
    fields[f"R{8 + d}"] = {**R1K, "Description": f"Digit {d} gate series resistor from PMOD B"}
    fields[f"R{12 + d}"] = {**R10K,
                            "Description": f"Digit {d} gate pull-up: digit OFF until the host drives DIG{d} low"}
pcb.set_fields(fields)

# --- pad nets (mirror the exported schematic netlist) ----------------------
# J1/J3 keys are header pad numbers.  PMOD 1-6 -> odd pads, 7-12 -> even pads.
pcb.connect({
    "J1": {
        "1": "SEG_A", "3": "SEG_B", "5": "SEG_C", "7": "SEG_D",
        "9": "GND", "11": "3V3",
        "2": "SEG_E", "4": "SEG_F", "6": "SEG_G", "8": "SEG_DP",
        "10": "GND", "12": "3V3",
    },
    "J3": {
        "1": "DIG1", "3": "DIG2", "5": "DIG3", "7": "DIG4",
        "9": "GND", "11": "3V3",
        "2": "J3_2_NC", "4": "J3_4_NC", "6": "J3_6_NC", "8": "J3_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {
        "11": "SEG_A_K", "7": "SEG_B_K", "4": "SEG_C_K", "2": "SEG_D_K",
        "1": "SEG_E_K", "10": "SEG_F_K", "5": "SEG_G_K", "3": "SEG_DP_K",
        "12": "DIG1_A", "9": "DIG2_A", "8": "DIG3_A", "6": "DIG4_A",
    },
    "R1": {"1": "SEG_A", "2": "SEG_A_K"},
    "R2": {"1": "SEG_B", "2": "SEG_B_K"},
    "R3": {"1": "SEG_C", "2": "SEG_C_K"},
    "R4": {"1": "SEG_D", "2": "SEG_D_K"},
    "R5": {"1": "SEG_E", "2": "SEG_E_K"},
    "R6": {"1": "SEG_F", "2": "SEG_F_K"},
    "R7": {"1": "SEG_G", "2": "SEG_G_K"},
    "R8": {"1": "SEG_DP", "2": "SEG_DP_K"},
    "Q1": {"1": "DIG1_G", "2": "3V3", "3": "DIG1_A"},
    "Q2": {"1": "DIG2_G", "2": "3V3", "3": "DIG2_A"},
    "Q3": {"1": "DIG3_G", "2": "3V3", "3": "DIG3_A"},
    "Q4": {"1": "DIG4_G", "2": "3V3", "3": "DIG4_A"},
    "R9": {"1": "DIG1", "2": "DIG1_G"},
    "R10": {"1": "DIG2", "2": "DIG2_G"},
    "R11": {"1": "DIG3", "2": "DIG3_G"},
    "R12": {"1": "DIG4", "2": "DIG4_G"},
    "R13": {"1": "3V3", "2": "DIG1_G"},
    "R14": {"1": "3V3", "2": "DIG2_G"},
    "R15": {"1": "3V3", "2": "DIG3_G"},
    "R16": {"1": "3V3", "2": "DIG4_G"},
    "C1": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones(margin=0.6)

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
# B.Cu is the through-highway (runs freely under the display body and under the
# F.Cu SMD pads); F.Cu carries short pad stubs and the 3V3 comb.  GND is poured
# on both layers, so only the SMD-only GND pad (C1) is stitched with a via.
F = pcbnew.F_Cu
B = pcbnew.B_Cu
SIG, P3 = 0.2, 0.35


def P(ref, pad):
    return pcb.pad_xy(ref, pad)


# ===========================================================================
# SEGMENTS: J1 seg pad -> ballast R.1.  The eight nets split into a planar
# odd-row fan (SEG_D/C/B/A) routed entirely on B.Cu and a planar even-row fan
# (SEG_DP/G/F/E) routed entirely on F.Cu, so an odd/even pair sharing a J1 x
# never conflicts (different layers) and neither fan self-crosses (monotonic).
# ---------------------------------------------------------------------------
# seg -> (J1 pad, ballast ref, transport y).  hy nested so the leftward fan does
# not self-cross (each horizontal stays clear of risers to its left).
SEG_ODD = {"SEG_D": ("7", "R4", 152.0), "SEG_C": ("5", "R3", 150.0),
           "SEG_B": ("3", "R2", 148.0), "SEG_A": ("1", "R1", 146.0)}
SEG_EVEN = {"SEG_DP": ("8", "R8", 153.0), "SEG_G": ("6", "R7", 151.0),
            "SEG_F": ("4", "R6", 149.0), "SEG_E": ("2", "R5", 147.0)}
for seg, (jp, rref, hy) in SEG_ODD.items():
    src = P("J1", jp)
    r1 = P(rref, "1")
    pcb.track(seg, [src, (src[0], hy), (r1[0], hy), (r1[0], 133.6)], SIG, B)
    pcb.via(seg, r1[0], 133.6)
    pcb.track(seg, [(r1[0], 133.6), r1], SIG, F)
# Even-row segments run entirely on F.Cu.  They step sideways off the shared J1
# column first so the riser never crosses the odd-row pad directly above.
for seg, (jp, rref, hy) in SEG_EVEN.items():
    src = P("J1", jp)
    r1 = P(rref, "1")
    nudge_x = src[0] + (1.3 if r1[0] > src[0] else -1.3)
    pcb.track(seg, [src, (nudge_x, 163.0), (nudge_x, hy), (r1[0], hy), r1], SIG, F)

# ===========================================================================
# DIGITS: J3 pad -> R(1k).1.  Planar fan on the right, all on B.Cu; a via +
# short F.Cu stub drops into each R.1 pad.
# ---------------------------------------------------------------------------
# hy nested so no horizontal crosses a riser: rightmost source (DIG1) turns
# lowest (largest y), leftmost source (DIG4) rises highest before turning.
DIG = {"DIG1": ("1", "R9", 157.0), "DIG2": ("3", "R10", 156.0),
       "DIG3": ("5", "R11", 155.0), "DIG4": ("7", "R12", 154.0)}
for net, (jp, rref, hy) in DIG.items():
    src = P("J3", jp)
    r1 = P(rref, "1")
    pcb.track(net, [src, (src[0], hy), (r1[0], hy), (r1[0], 152.4)], SIG, B)
    pcb.via(net, r1[0], 152.4)
    pcb.track(net, [(r1[0], 152.4), r1], SIG, F)

# ===========================================================================
# GATES: DIGn_G ties R(1k).2 (below) + R(10k).2 (above) + Q.1, all stacked in
# the FET column x=qx.  A B.Cu spine runs the column (crossing the 3V3 trunk and
# 3V3 pull-up tap on the other layer); short F.Cu stubs land in each pad.
# ---------------------------------------------------------------------------
GATE = {1: ("R9", "R13", "Q1"), 2: ("R10", "R14", "Q2"),
        3: ("R11", "R15", "Q3"), 4: ("R12", "R16", "Q4")}
for d, (rser, rpu, q) in GATE.items():
    g = f"DIG{d}_G"
    rser2 = P(rser, "2")   # 1k series pad (below the FET)
    rpu2 = P(rpu, "2")     # 10k pull-up pad (above the FET)
    q1 = P(q, "1")         # gate (left column of the SOT-23)
    qx = rser2[0]
    pcb.track(g, [rser2, (qx, 148.5)], SIG, F)
    pcb.via(g, qx, 148.5)
    pcb.track(g, [(qx, 148.5), (qx, 137.8)], SIG, B)
    pcb.via(g, qx, 137.8)
    pcb.track(g, [(qx, 137.8), rpu2], SIG, F)
    pcb.track(g, [(qx, 143.5), (q1[0], 143.5)], SIG, B)
    pcb.via(g, q1[0], 143.5)
    pcb.track(g, [(q1[0], 143.5), q1], SIG, F)

# ===========================================================================
# DISPLAY connections (8 cathodes + 4 anodes): a guaranteed non-crossing 2-layer
# scheme.  Each net: B.Cu riser at its source x -> via -> F.Cu horizontal at a
# UNIQUE y in the clear band between the two pad rows -> via -> B.Cu vertical in
# the pad column -> via -> short F.Cu stub into the pad.  Risers are at unique x,
# horizontals at unique y, so nothing shorts.
# ---------------------------------------------------------------------------
TOP_Y, BOT_Y = 106.76, 122.0
# net -> (source ref, source pad, px column, is_top, entry_y)
DISPLAY = {
    # bottom-row pads (approached from below): entry_y 116..121, all < 121.5
    "SEG_E_K":  ("R5", "2", 124.00, False, 121.0),
    "SEG_D_K":  ("R4", "2", 126.54, False, 120.0),
    "SEG_DP_K": ("R8", "2", 129.08, False, 119.0),
    "SEG_C_K":  ("R3", "2", 131.62, False, 118.0),
    "SEG_G_K":  ("R7", "2", 134.16, False, 117.0),
    "DIG4_A":   ("Q4", "3", 136.70, False, 116.0),
    # top-row pads (approached from below at y=108.9): entry_y 110.5..115.5,
    # ordered so each column keeps a wide gap from its bottom-row partner
    # (SEG_B_K shares column 136.70 with DIG4_A, so it takes the highest lane).
    "SEG_B_K":  ("R2", "2", 136.70, True, 110.5),
    "DIG3_A":   ("Q3", "3", 134.16, True, 111.5),
    "DIG2_A":   ("Q2", "3", 131.62, True, 112.5),
    "DIG1_A":   ("Q1", "3", 124.00, True, 113.5),
    "SEG_A_K":  ("R1", "2", 126.54, True, 114.5),
    "SEG_F_K":  ("R6", "2", 129.08, True, 115.5),
}
for net, (sref, spad, px, is_top, ey) in DISPLAY.items():
    sp = P(sref, spad)
    rvy = sp[1] - 1.3            # via just toward the display from the source pad
    py = TOP_Y if is_top else BOT_Y
    approach = py + (2.14 if is_top else 1.3)   # both rows approached from below
    pcb.track(net, [sp, (sp[0], rvy)], SIG, F)
    pcb.via(net, sp[0], rvy)
    pcb.track(net, [(sp[0], rvy), (sp[0], ey)], SIG, B)
    pcb.via(net, sp[0], ey)
    pcb.track(net, [(sp[0], ey), (px, ey)], SIG, F)
    pcb.via(net, px, ey)
    pcb.track(net, [(px, ey), (px, approach)], SIG, B)
    pcb.via(net, px, approach)
    pcb.track(net, [(px, approach), (px, py)], SIG, F)

# ===========================================================================
# 3V3: F.Cu comb across the digit cluster (right); J3.11 feeds it directly, and
# J1.11 reaches it up the empty left margin and across the top strip above the
# display.  Taps to every FET source, gate pull-up, and C1.
# ===========================================================================
TRUNK_Y = 146.5
pcb.track("3V3", [(128.16, TRUNK_Y), (186.0, TRUNK_Y)], P3, F)
# PMOD 3V3 pin pairs
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], SIG, F)
pcb.track("3V3", [P("J3", "11"), P("J3", "12")], SIG, F)
# J3.11 riser straight up to the trunk
pcb.track("3V3", [P("J3", "11"), (128.16, TRUNK_Y - 0.5)], P3, B)
pcb.via("3V3", 128.16, TRUNK_Y - 0.5)
pcb.track("3V3", [(128.16, TRUNK_Y - 0.5), (128.16, TRUNK_Y)], SIG, F)
# J1.11 up the left margin, across the top, down to the trunk right end
pcb.track("3V3", [P("J1", "11"), (101.3, 159.5), (101.3, 102.0),
                  (186.0, 102.0), (186.0, TRUNK_Y)], P3, F)
# taps to FET sources and 10k pull-ups
for q in ("Q1", "Q2", "Q3", "Q4"):
    s = P(q, "2")
    pcb.track("3V3", [(s[0], TRUNK_Y), s], SIG, F)
for rpu in ("R13", "R14", "R15", "R16"):
    s = P(rpu, "1")
    pcb.track("3V3", [(s[0], TRUNK_Y), s], SIG, F)
# branch to C1
pcb.track("3V3", [(186.0, TRUNK_Y), (186.0, 130.0), P("C1", "1")], SIG, F)

# ===========================================================================
# GND: pours carry it (PMOD GND pins are through-hole, caught by both pours).
# Stitch the SMD-only C1 GND pad, plus a few pour-binding vias in open copper.
# ===========================================================================
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 190.0, 127.225)], 0.3)
for gx, gy in ((115.0, 101.0), (140.0, 101.0), (170.0, 101.0),
               (191.0, 118.0), (191.0, 140.0)):
    pcb.via("GND", gx, gy)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-002 4-DIGIT 7-SEG", 131.0, 127.0, 1.0)
pcb.silk("PIN1", 119.0, 159.5, 0.7)
pcb.silk("SEG", 111.0, 159.5, 0.8)
pcb.silk("DIG", 142.0, 159.5, 0.8)
pcb.silk("AXO-002 rev0.1  direct-scan common-anode", 131.0, 137.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("J1=SEG A-G/DP  J3=DIG1-4  active-low", 131.0, 139.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
