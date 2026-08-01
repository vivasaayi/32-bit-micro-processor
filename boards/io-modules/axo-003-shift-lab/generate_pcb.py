#!/usr/bin/env python3
"""Generate the AXO-003 shift-register lab PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (larger 78 x 62 mm frame -- noted as a non-default board size):
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge, so
  the 3.3 V logic control bus (SER, SRCLK, RCLK, ~SRCLR, GND, 3V3) hangs over
  toward the host socket.
- Two 74HC595 in a vertical stack on the left half: U1 (segment driver) feeds
  the 7-segment display U3 through the 220R ballast bank R1..R8; U2 (LED driver)
  feeds the 8-LED bank D1..D8 through the 330R ballast bank R9..R16.
- U1 QH' -> U2 SER cascade routed as a short hop. Shared control lines
  (SRCLK/RCLK/~SRCLR) run as a B.Cu bus up the middle to both chips.
- GND pours on both layers; every SMD-only GND pad stitches to the pour with a
  via. 3V3 routed as an explicit spine. 0.15 mm min track/clearance, 0.6/0.3
  vias, 3.3 V logic only on J1.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-003-shift-lab"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-003 Shift-Register Lab PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(86.0, 74.0),
)

SO = "Package_SO"
SOIC16 = "SOIC-16_3.9x9.9mm_P1.27mm"
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
LED0603 = ("LED_SMD", "LED_0603_1608Metric")

# --- nets (exact schematic net names for parity) --------------------------
nets = {
    "3V3": "/3V3",
    "GND": "/GND",
    "SER": "/SER",
    "SRCLK": "/SRCLK",
    "RCLK": "/RCLK",
    "SRCLR_N": "/SRCLR_N",
    "CASCADE": "/CASCADE",
}
for seg in ("A", "B", "C", "D", "E", "F", "G", "DP"):
    nets[f"SEG_{seg}"] = f"/SEG_{seg}"
    nets[f"SEG_{seg}_S"] = f"/SEG_{seg}_S"
for i in range(1, 9):
    nets[f"LED{i}"] = f"/LED{i}"
    nets[f"LED{i}_A"] = f"/LED{i}_A"
nets["J1_2_NC"] = "unconnected-(J1-Pin_2-Pad2)"
nets["J1_4_NC"] = "unconnected-(J1-Pin_4-Pad4)"
nets["J1_6_NC"] = "unconnected-(J1-Pin_6-Pad6)"
nets["J1_8_NC"] = "unconnected-(J1-Pin_8-Pad8)"
nets["U2_QHP_NC"] = "unconnected-(U2-QH'-Pad9)"
pcb.add_nets(nets)

# --- placement ------------------------------------------------------------
# 7-segment display, top-center-left.
pcb.add("Display_7Segment", "KCSC02-105", "U3", "KCSC02-105", 116.0, 111.0, 0)

# Shift registers: U1 rot 270 so its QA..QH outputs form a top row facing the
# display, control pins on the bottom row toward J1. U2 rot 180 so its outputs
# face the LED bank on the right. U1 sits well below the display to leave room
# for the segment ballast bank and its escape/fan routing.
pcb.add(SO, SOIC16, "U1", "74HC595", 117.0, 140.0, 270)   # segment driver
pcb.add(SO, SOIC16, "U2", "74HC595", 146.0, 130.0, 180)   # LED driver

# Segment ballast bank R1..R8 (220R): SEG_x (pin1) -> SEG_x_S (pin2), y=126.
# Each display column is served two-from-outside, two-from-the-centre gap so
# every SEG_x_S escape is a planar (nested) F.Cu run into the pad column.
SEG_ORDER = ["A", "B", "C", "D", "E", "F", "G", "DP"]
SEG_R_X = {"E": 102.5, "D": 106.0,       # far-left  -> E_S,D_S from the left
           "DP": 112.5, "C": 116.0,      # gap-left  -> DP_S,C_S from the gap
           "B": 120.0, "A": 123.5,       # gap-right -> B_S,A_S from the gap
           "F": 127.0, "G": 132.0}       # far-right -> F_S,G_S from the right
SEG_R_REF = {"A": "R1", "B": "R2", "C": "R3", "D": "R4",
             "E": "R5", "F": "R6", "G": "R7", "DP": "R8"}
for seg in SEG_ORDER:
    pcb.add(*R0603, SEG_R_REF[seg], "220R", SEG_R_X[seg], 126.0, 0)

# LED ballast bank R9..R16 (330R): LEDx (pin1) -> LEDx_A (pin2).
# Ordered top->bottom LED8..LED1 to match U2's output pin y-order.
LED_ROW = [8, 7, 6, 5, 4, 3, 2, 1]   # top to bottom
for row, led in enumerate(LED_ROW):
    y = 110.0 + 4.0 * row
    pcb.add(*R0603, f"R{8+led}", "330R", 158.0, y, 0)
    # LED bank: rot 180 so anode (pad2) faces left toward the ballast,
    # cathode (pad1) faces right toward the GND pour.
    pcb.add(*LED0603, f"D{led}", "GREEN", 166.0, y, 180)

# ~SRCLR pull-up (taps 3V3 + SRCLR_N below the chips) and supply decoupling.
pcb.add(*R0603, "R17", "10k", 125.0, 158.0, 0)
pcb.add(*C0603, "C1", "100nF 16V X7R", 115.0, 151.0, 90)
pcb.add(*C0603, "C2", "100nF 16V X7R", 151.0, 150.0, 90)

# PMOD plug, bottom edge (rot 270, body flush to edge; pins overhang).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 135.0, 165.0, 270, hide_reference=False,
        silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) -----------------
HC595_DS = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf"
KCSC_DS = "https://www.kingbrightusa.com/images/catalog/SPEC/KCSC02-105.pdf"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Nexperia", "MPN": "74HC595D,118", "Datasheet": HC595_DS,
           "Description": "8-bit serial-in parallel-out shift register with output latch"},
    "U2": {"Manufacturer": "Nexperia", "MPN": "74HC595D,118", "Datasheet": HC595_DS,
           "Description": "8-bit serial-in parallel-out shift register with output latch"},
    "U3": {"Manufacturer": "Kingbright", "MPN": "KCSC02-105", "Datasheet": KCSC_DS,
           "Description": "Single-digit 0.2in common-cathode 7-segment display, super bright orange"},
    "R17": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "~SRCLR pull-up: shift chain runs even if the host leaves PMOD pin 4 floating"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U2 supply decoupling"},
}
for i, seg in enumerate(SEG_ORDER):
    fields[f"R{i+1}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07220RL",
                         "Datasheet": YAGEO,
                         "Description": f"Segment {seg} ballast from U1 output"}
for i in range(8):
    fields[f"R{9+i}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07330RL",
                         "Datasheet": YAGEO,
                         "Description": f"LED {i+1} ballast from U2 output"}
for i in range(8):
    fields[f"D{i+1}"] = {"Manufacturer": "Kingbright", "MPN": "APT1608SGC",
                         "Datasheet": KINGBRIGHT,
                         "Description": f"LED bank bit {i+1}"}
pcb.set_fields(fields)

# --- pad nets -------------------------------------------------------------
# J1 header pad numbers: PMOD 1-6 -> odd pads 1,3,5,7,9,11; PMOD 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "SER", "3": "SRCLK", "5": "RCLK", "7": "SRCLR_N", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    # U1: segment driver. QA=15,QB=1,QC=2,QD=3,QE=4,QF=5,QG=6,QH=7.
    "U1": {"1": "SEG_B", "2": "SEG_C", "3": "SEG_D", "4": "SEG_E", "5": "SEG_F",
           "6": "SEG_G", "7": "SEG_DP", "8": "GND", "9": "CASCADE", "10": "SRCLR_N",
           "11": "SRCLK", "12": "RCLK", "13": "GND", "14": "SER", "15": "SEG_A",
           "16": "3V3"},
    # U2: LED driver. QA=15,QB=1..QH=7.
    "U2": {"1": "LED2", "2": "LED3", "3": "LED4", "4": "LED5", "5": "LED6",
           "6": "LED7", "7": "LED8", "8": "GND", "9": "U2_QHP_NC", "10": "SRCLR_N",
           "11": "SRCLK", "12": "RCLK", "13": "GND", "14": "CASCADE", "15": "LED1",
           "16": "3V3"},
    # U3 display: pin1=E_S,2=D_S,3=GND,4=C_S,5=DP_S,6=B_S,7=A_S,8=GND,9=F_S,10=G_S
    "U3": {"1": "SEG_E_S", "2": "SEG_D_S", "3": "GND", "4": "SEG_C_S", "5": "SEG_DP_S",
           "6": "SEG_B_S", "7": "SEG_A_S", "8": "GND", "9": "SEG_F_S", "10": "SEG_G_S"},
    "R1": {"1": "SEG_A", "2": "SEG_A_S"},
    "R2": {"1": "SEG_B", "2": "SEG_B_S"},
    "R3": {"1": "SEG_C", "2": "SEG_C_S"},
    "R4": {"1": "SEG_D", "2": "SEG_D_S"},
    "R5": {"1": "SEG_E", "2": "SEG_E_S"},
    "R6": {"1": "SEG_F", "2": "SEG_F_S"},
    "R7": {"1": "SEG_G", "2": "SEG_G_S"},
    "R8": {"1": "SEG_DP", "2": "SEG_DP_S"},
    "R17": {"1": "3V3", "2": "SRCLR_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})
for i in range(8):
    pcb.connect({f"R{9+i}": {"1": f"LED{i+1}", "2": f"LED{i+1}_A"}})
    pcb.connect({f"D{i+1}": {"1": "GND", "2": f"LED{i+1}_A"}})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def gnd_stitch(ref, pad, vx, vy):
    """Tie an SMD GND pad down to the B.Cu ground plane with a via."""
    pcb.connect_pad("GND", ref, pad, [pcb.via("GND", vx, vy)], 0.3)


# GND: SMD-only pads stitched to the B.Cu plane; through-hole J1 GND pads and
# the pours connect on their own.
gnd_stitch("U1", "8", 110.5, 137.0)
gnd_stitch("U1", "13", 117.635, 144.5)
gnd_stitch("U2", "8", 148.475, 123.8)
gnd_stitch("U2", "13", 145.5, 130.635)
gnd_stitch("U3", "3", 108.5, 111.0)
gnd_stitch("U3", "8", 123.5, 111.0)
gnd_stitch("C1", "2", 115.0, 148.5)
gnd_stitch("C2", "2", 151.0, 147.5)
for i in range(1, 9):
    gnd_stitch(f"D{i}", "1", 168.5, 110.0 + 4.0 * (8 - i))
# extra stitching so both pours stay one net around the routing cuts
for vx, vy in [(106.0, 143.0), (137.0, 155.0), (140.0, 160.0),
               (155.0, 143.0), (148.0, 116.0), (107.0, 116.0),
               (120.0, 162.0), (136.0, 121.0), (162.0, 152.0),
               (102.0, 141.0), (154.0, 121.0), (110.0, 156.0)]:
    pcb.via("GND", vx, vy)

# 3V3: left spine off J1 up to U1; C1 and R17 tap it; a B.Cu jumper links the
# right island (U2 + C2) across the control risers.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (121.0, 162.0), (121.0, 144.0),
                  (121.445, 144.0), pcb.pad_xy("U1", "16")], 0.4)
pcb.track("3V3", [pcb.pad_xy("R17", "1"), (124.175, 161.0), (121.0, 161.0)], 0.3)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (121.0, 151.775)], 0.3)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), (143.525, 150.775),
                  (143.525, 136.0), pcb.pad_xy("U2", "16")], 0.3)
pcb.via("3V3", 143.525, 150.775)
pcb.track("3V3", [(143.525, 150.775), (143.525, 150.5), (121.0, 150.5)], 0.3, B)
pcb.via("3V3", 121.0, 150.5)

# SRCLR_N: riser up, then a B.Cu run over to U2.10 (clearing the segment R.1
# stubs), B.Cu jog to U1.10, R17 tap on the riser.
pcb.track("SRCLR_N", [pcb.pad_xy("J1", "7"), (127.38, 137.5)], 0.25)
pcb.via("SRCLR_N", 127.38, 137.5)
pcb.track("SRCLR_N", [(127.38, 137.5), (141.5, 137.5), (141.5, 126.825)], 0.25, B)
pcb.via("SRCLR_N", 141.5, 126.825)
pcb.track("SRCLR_N", [(141.5, 126.825), pcb.pad_xy("U2", "10")], 0.25)
pcb.via("SRCLR_N", 127.38, 146.0)
pcb.track("SRCLR_N", [(127.38, 146.0), (113.825, 146.0)], 0.25, B)
pcb.via("SRCLR_N", 113.825, 146.0)
pcb.track("SRCLR_N", [(113.825, 146.0), pcb.pad_xy("U1", "10")], 0.25)
pcb.track("SRCLR_N", [pcb.pad_xy("R17", "2"), (127.38, 158.0)], 0.25)

# SRCLK: riser to U2.11, B.Cu jog to U1.11.
pcb.track("SRCLK", [pcb.pad_xy("J1", "3"), (132.46, 128.095),
                    pcb.pad_xy("U2", "11")], 0.25)
pcb.via("SRCLK", 132.46, 147.0)
pcb.track("SRCLK", [(132.46, 147.0), (115.095, 147.0)], 0.25, B)
pcb.via("SRCLK", 115.095, 147.0)
pcb.track("SRCLK", [(115.095, 147.0), pcb.pad_xy("U1", "11")], 0.25)

# RCLK: riser up, small B.Cu hop over the SRCLK riser to reach U2.12; B.Cu jog
# to U1.12.
pcb.track("RCLK", [pcb.pad_xy("J1", "5"), (129.92, 129.365), (130.0, 129.365)], 0.25)
pcb.via("RCLK", 130.0, 129.365)
pcb.track("RCLK", [(130.0, 129.365), (134.0, 129.365)], 0.25, B)
pcb.via("RCLK", 134.0, 129.365)
pcb.track("RCLK", [(134.0, 129.365), pcb.pad_xy("U2", "12")], 0.25)
pcb.via("RCLK", 129.92, 148.0)
pcb.track("RCLK", [(129.92, 148.0), (116.365, 148.0)], 0.25, B)
pcb.via("RCLK", 116.365, 148.0)
pcb.track("RCLK", [(116.365, 148.0), pcb.pad_xy("U1", "12")], 0.25)

# SER: J1 to U1.14 only, via a B.Cu jog.
pcb.track("SER", [pcb.pad_xy("J1", "1"), (135.0, 149.0)], 0.25)
pcb.via("SER", 135.0, 149.0)
pcb.track("SER", [(135.0, 149.0), (118.905, 149.0)], 0.25, B)
pcb.via("SER", 118.905, 149.0)
pcb.track("SER", [(118.905, 149.0), pcb.pad_xy("U1", "14")], 0.25)

# CASCADE: U1.9 (QH') -> U2.14 (SER) on a B.Cu run below the chips.
pcb.track("CASCADE", [pcb.pad_xy("U1", "9"), (112.555, 143.5)], 0.25)
pcb.via("CASCADE", 112.555, 143.5)
pcb.track("CASCADE", [(112.555, 143.5), (139.0, 143.5)], 0.25, B)
pcb.via("CASCADE", 139.0, 143.5)
pcb.track("CASCADE", [(139.0, 143.5), (139.0, 131.905), pcb.pad_xy("U2", "14")], 0.25)


def seg_source_to_r(net, src_pad, r_ref, y_lane):
    """Route a top-row segment output to its ballast R pin1 on a B.Cu lane."""
    sx, sy = pcb.pad_xy("U1", src_pad)
    rx, ry = pcb.pad_xy(r_ref, "1")
    pcb.track(net, [(sx, sy), (sx, y_lane)], 0.25)
    pcb.via(net, sx, y_lane)
    pcb.track(net, [(sx, y_lane), (rx, y_lane)], 0.25, B)
    pcb.via(net, rx, y_lane)
    pcb.track(net, [(rx, y_lane), (rx, ry)], 0.25)


def seg_r_to_display(net, r_ref, disp_pad, escape_y):
    """Route ballast R pin2 up and into a display pin (planar F.Cu escape)."""
    rx, ry = pcb.pad_xy(r_ref, "2")
    dx, dy = pcb.pad_xy("U3", disp_pad)
    pcb.track(net, [(rx, ry), (rx, escape_y), (dx, dy)], 0.25)


# Segment source -> R pin1: top-row outputs drop to distinct B.Cu lanes so the
# fan never self-crosses. Lane y chosen per-net so an R.1 stub is never at the
# same x as another net's source stub over an overlapping y span.
seg_source_to_r("SEG_DP", "7", "R8", 128.0)
seg_source_to_r("SEG_C", "2", "R3", 129.5)
seg_source_to_r("SEG_B", "1", "R2", 131.0)
seg_source_to_r("SEG_E", "4", "R5", 132.5)
seg_source_to_r("SEG_F", "5", "R6", 134.0)
seg_source_to_r("SEG_D", "3", "R4", 135.5)
seg_source_to_r("SEG_G", "6", "R7", 136.5)
# SEG_A comes off U1's bottom row; drop below U1, hop the 3V3 spine (x=121.0)
# on B.Cu, then climb to R1 pin1.
pcb.track("SEG_A", [pcb.pad_xy("U1", "15"), (120.175, 145.0)], 0.25)
pcb.via("SEG_A", 120.175, 145.0)
pcb.track("SEG_A", [(120.175, 145.0), (122.675, 145.0)], 0.25, B)
pcb.via("SEG_A", 122.675, 145.0)
pcb.track("SEG_A", [(122.675, 145.0), (122.675, 127.0), pcb.pad_xy("R1", "1")], 0.25)

# Ballast R pin2 -> display pin (nested planar F.Cu escapes; SEG_x_S nets).
seg_r_to_display("SEG_E_S", "R5", "1", 108.12)    # far-left
seg_r_to_display("SEG_D_S", "R4", "2", 109.56)
seg_r_to_display("SEG_DP_S", "R8", "5", 113.88)   # gap-left
seg_r_to_display("SEG_C_S", "R3", "4", 112.44)
seg_r_to_display("SEG_B_S", "R2", "6", 113.88)    # gap-right
seg_r_to_display("SEG_A_S", "R1", "7", 112.44)
seg_r_to_display("SEG_F_S", "R6", "9", 109.56)    # far-right
seg_r_to_display("SEG_G_S", "R7", "10", 108.12)

# LED bank: U2 output -> R ballast (F.Cu nested fan), R -> LED anode (short).
LED_FAN = [   # (net, u2_pad, r_ref, vertical_lane_x)
    ("LED8", "7", "R16", 150.5), ("LED7", "6", "R15", 151.0),
    ("LED6", "5", "R14", 151.5), ("LED5", "4", "R13", 152.0),
    ("LED4", "3", "R12", 152.5), ("LED3", "2", "R11", 153.0),
    ("LED2", "1", "R10", 153.5),
]
for net, u2_pad, r_ref, lane in LED_FAN:
    sx, sy = pcb.pad_xy("U2", u2_pad)
    rx, ry = pcb.pad_xy(r_ref, "1")
    pcb.track(net, [(sx, sy), (lane, sy), (lane, ry), (rx, ry)], 0.25)
# LED1 wraps U2 on B.Cu.
# Keep LED1's drop on F.Cu until it is past the SRCLR_N B.Cu run, then hop to
# B.Cu to reach R9.
pcb.track("LED1", [pcb.pad_xy("U2", "15"), (140.5, 133.175), (140.5, 139.0)], 0.25)
pcb.via("LED1", 140.5, 139.0)
pcb.track("LED1", [(140.5, 139.0), (156.0, 139.0)], 0.25, B)
pcb.via("LED1", 156.0, 139.0)
pcb.track("LED1", [(156.0, 139.0), (156.0, 138.0), pcb.pad_xy("R9", "1")], 0.25)
# R -> LED anode.
for i in range(1, 9):
    r_ref = f"R{8 + i}"
    pcb.track(f"LED{i}_A", [pcb.pad_xy(r_ref, "2"), pcb.pad_xy(f"D{i}", "2")], 0.25)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXO-003 SHIFT LAB", 138.0, 120.0, 1.0)
pcb.silk("2x 74HC595 CASCADE", 138.0, 122.0, 0.7)
pcb.silk("PIN1", 137.0, 162.5, 0.8)
pcb.silk("SER SCK RCK /SCLR", 128.0, 154.0, 0.7)
pcb.silk("AXO-003 rev0.1", 132.0, 147.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
