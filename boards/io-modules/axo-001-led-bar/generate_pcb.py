#!/usr/bin/env python3
"""Generate the AXO-001 LED bar + traffic light module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- 60 x 42 mm board. PMOD plug J1 on the bottom edge at rotation 270, body
  face flush to the edge (odd pads 6.58 mm inside the edge), pins overhanging
  toward the host socket. J1 carries 3.3 V logic only (8 GPIO + GND + 3V3).
- Eight bar segments D1..D8 run left-to-right across the top as vertical
  LED-over-resistor stacks: cathode -> GND pour via at the very top, anode
  down to the ballast resistor, resistor bottom (BARi) drops toward J1.
- The traffic head D9(R)/D10(Y)/D11(G) is a vertical column on the right; each
  traffic ballast taps the matching bar segment node (BAR0/1/2) so PMOD pins
  1-3 light the traffic head and the bar LSBs together.
- GND pours on both layers carry GND; SMD cathodes stitch to the pour by via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-001-led-bar"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-001 LED Bar + Traffic Light PMOD Module",
    rev="0.1-layout",
    size=(60.0, 42.0),
)

# --- nets ------------------------------------------------------------------
nets = {"3V3": "/3V3", "GND": "/GND"}
for i in range(8):
    nets[f"BAR{i}"] = f"/BAR{i}"
    nets[f"BAR{i}_A"] = f"/BAR{i}_A"
nets["TRAF_R_A"] = "/TRAF_R_A"
nets["TRAF_Y_A"] = "/TRAF_Y_A"
nets["TRAF_G_A"] = "/TRAF_G_A"
pcb.add_nets(nets)

# --- placement -------------------------------------------------------------
R0603 = "R_0603_1608Metric"
LED0603 = "LED_0603_1608Metric"

# Bar columns across the top.
COLX = [104.0 + 7.0 * i for i in range(8)]
LED_Y = 105.0
RES_Y = 110.0
for i in range(8):
    x = COLX[i]
    pcb.add("LED_SMD", LED0603, f"D{i + 1}", "GREEN", x, LED_Y, 90)
    pcb.add("Resistor_SMD", R0603, f"R{i + 1}", "330R", x, RES_Y, 90)

# Traffic head: R/Y/G stacked below bar columns 0/1/2 so each ballast taps the
# matching BARi node with a short same-x connection. Resistor above (angle 270,
# BARi pad at top), LED below (angle 90, anode pad at top).
TRAF = [("D9", "R9", "RED", "TRAF_R_A", "BAR0", COLX[0]),
        ("D10", "R10", "YELLOW", "TRAF_Y_A", "BAR1", COLX[1]),
        ("D11", "R11", "GREEN", "TRAF_G_A", "BAR2", COLX[2])]
TRAF_RES_Y = 119.0
TRAF_LED_Y = 124.0
for dref, rref, colour, anode, barnet, x in TRAF:
    pcb.add("Resistor_SMD", R0603, rref, "330R", x, TRAF_RES_Y, 270)
    pcb.add("LED_SMD", LED0603, dref, colour, x, TRAF_LED_Y, 90)

# PMOD plug: pad1 (footprint origin) at 6.58 mm inside the bottom edge (y=142),
# header centred in x on the board.
J1X = 136.35
J1Y = 135.42
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", J1X, J1Y, 270, hide_reference=False,
        silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"
fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
}
for i in range(8):
    fields[f"R{i + 1}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07330RL",
                           "Datasheet": YAGEO,
                           "Description": f"Ballast for bar segment {i}"}
    fields[f"D{i + 1}"] = {"Manufacturer": "Kingbright", "MPN": "APT1608SGC",
                           "Datasheet": KINGBRIGHT,
                           "Description": f"Bar segment {i} (green 0603)"}
traf_desc = {
    "D9": ("APT1608SURCK", "Traffic red LED, parallel with bar segment 0"),
    "D10": ("APT1608SYCK", "Traffic yellow LED, parallel with bar segment 1"),
    "D11": ("APT1608SGC", "Traffic green LED, parallel with bar segment 2"),
}
for idx, (dref, rref, colour, anode, barnet, x) in enumerate(TRAF):
    mpn, desc = traf_desc[dref]
    fields[dref] = {"Manufacturer": "Kingbright", "MPN": mpn,
                    "Datasheet": KINGBRIGHT, "Description": desc}
    fields[rref] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07330RL",
                    "Datasheet": YAGEO,
                    "Description": f"Ballast for traffic {colour.lower()} LED "
                                   f"(shares {barnet} with the bar)"}
pcb.set_fields(fields)

# --- pad nets --------------------------------------------------------------
# Device:LED pin1=K(cathode), pin2=A(anode). Device:R pin1=top, pin2=bottom.
conn = {
    "J1": {
        "1": "BAR0", "3": "BAR1", "5": "BAR2", "7": "BAR3",
        "9": "GND", "11": "3V3",
        "2": "BAR4", "4": "BAR5", "6": "BAR6", "8": "BAR7",
        "10": "GND", "12": "3V3",
    },
}
for i in range(8):
    conn[f"D{i + 1}"] = {"1": "GND", "2": f"BAR{i}_A"}
    conn[f"R{i + 1}"] = {"1": f"BAR{i}", "2": f"BAR{i}_A"}
for dref, rref, colour, anode, barnet, x in TRAF:
    conn[dref] = {"1": "GND", "2": anode}
    conn[rref] = {"1": barnet, "2": anode}
pcb.connect(conn)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# J1 signal-pad geometry.
ODD_Y = 135.42
EVEN_Y = 137.96
PAD_X = [136.35, 133.81, 131.27, 128.73]  # index = column, left row = high x

# 3V3: only the two J1 pads (logic rail, no module load).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# --- bar LED anodes + cathodes ----------------------------------------------
for i in range(8):
    x = COLX[i]
    # anode BARi_A: LED top pad jogs left around the cathode pad to the resistor.
    pcb.track(f"BAR{i}_A", [pcb.pad_xy(f"D{i + 1}", "2"), (x - 1.5, 104.213),
                            (x - 1.5, 109.175), pcb.pad_xy(f"R{i + 1}", "2")], 0.25)
    # cathode -> GND pour via, stepped to the right of the stack.
    pcb.connect_pad("GND", f"D{i + 1}", "1",
                    [(x + 2.0, 105.787), pcb.via("GND", x + 2.0, 105.787)], 0.3)

# --- odd bar nets BAR0..3: sources fan to the odd J1 row -------------------
# The source->pad map is a left/right reversal, so it cannot be single-layer.
# Source verticals and pad down-verticals stay on F.Cu; the horizontal lane
# runs on B.Cu so every fanout crossing is inter-layer (no short).
ODD_LANE = [115.2, 116.2, 117.2, 118.2]
for i in range(4):
    x = COLX[i]
    px, lane = PAD_X[i], ODD_LANE[i]
    v1 = pcb.via(f"BAR{i}", x, lane)
    v2 = pcb.via(f"BAR{i}", px, lane)
    pcb.track(f"BAR{i}", [pcb.pad_xy(f"R{i + 1}", "1"), v1], 0.3)
    pcb.track(f"BAR{i}", [v1, v2], 0.3, B)
    pcb.track(f"BAR{i}", [v2, (px, ODD_Y)], 0.3)

# --- even bar nets BAR4..7: B.Cu monotonic fanout from below ----------------
EVEN_TOPH = [112.0, 112.7, 113.4, 114.1]
EVEN_DESC = [137.8, 138.5, 139.2, 139.9]
EVEN_LANE = [139.0, 139.7, 140.4, 141.1]
for k in range(4):
    i = 4 + k
    x = COLX[i]
    px, toph, desc, lane = PAD_X[k], EVEN_TOPH[k], EVEN_DESC[k], EVEN_LANE[k]
    v = pcb.via(f"BAR{i}", x, 111.3)
    pcb.track(f"BAR{i}", [pcb.pad_xy(f"R{i + 1}", "1"), v], 0.3)
    pcb.track(f"BAR{i}", [v, (x, toph), (desc, toph), (desc, lane),
                          (px, lane), (px, EVEN_Y)], 0.3, B)

# --- traffic head: anodes, cathodes, and BARi taps --------------------------
for k, (dref, rref, colour, anode, barnet, x) in enumerate(TRAF):
    # anode: traffic resistor bottom -> LED top (straight, same x).
    pcb.track(anode, [pcb.pad_xy(rref, "2"), pcb.pad_xy(dref, "2")], 0.25)
    # cathode -> GND pour via below the LED.
    pcb.connect_pad("GND", dref, "1", [pcb.via("GND", x, 126.0)], 0.3)
    # BARi tap: straight F.Cu drop from the bar ballast (BARi source) down to
    # the traffic ballast, same column. The odd fanout lanes it crosses are on
    # B.Cu, so these stay short-free.
    pcb.track(barnet, [pcb.pad_xy(f"R{k + 1}", "1"), pcb.pad_xy(rref, "1")], 0.25)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXO-001 LED BAR", 130.0, 101.5, 1.0)
pcb.silk("0  1  2  3  4  5  6  7", 130.0, 108.5, 0.9)
pcb.silk("TRAFFIC R Y G", 111.0, 130.5, 0.9)
pcb.silk("PIN1", 138.6, 133.0, 0.8)
pcb.silk("AXO-001 rev0.1  3V3 logic", 130.0, 120.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
