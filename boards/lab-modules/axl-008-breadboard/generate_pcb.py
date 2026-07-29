#!/usr/bin/env python3
"""Generate the AXL-008 breadboard-adapter PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (pure pass-through classroom adapter, 3.3V logic only on J1):
- Board frame (105,100)-(135,138); PMOD plug J1 on the bottom edge at rotation
  270 with its body flush to the edge (as axs-007). It carries 3.3V logic only.
- The two labelled breadboard rows J2 (PMOD 1-6) and J3 (PMOD 7-12) sit at the
  top, stacked 7.62 mm (0.3") apart so the finished module straddles a
  breadboard centre channel, and are aligned column-for-column with J1's signal
  pads. J2/J3 pin1..4 and J1's P1..P4 / P7..P10 share four signal columns at
  x = 126.35 / 123.81 / 121.27 / 118.73; GND shares x=116.19; 3V3 shares
  x=113.65.
- Eight 100R series resistors sit in the mid band. The upper group (R1..R4,
  J2/PMOD 1-4) routes entirely on F.Cu inside the signal columns. The lower
  group (R5..R8, J3/PMOD 7-10) sits in the column-to-column gaps and routes on
  B.Cu (a via at each resistor pad) so the two signals sharing every column
  never touch. 3V3 is a hand-routed spine down the left column; GND is carried
  by the pours on both layers and its through-hole pads self-connect.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-008-breadboard"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-008 Breadboard Adapter PMOD Module",
    rev="0.1-layout",
    origin=(105.0, 100.0),
    size=(30.0, 38.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "B1": "/B1", "B2": "/B2", "B3": "/B3", "B4": "/B4",
    "B7": "/B7", "B8": "/B8", "B9": "/B9", "B10": "/B10",
    "P1": "/P1", "P2": "/P2", "P3": "/P3", "P4": "/P4",
    "P7": "/P7", "P8": "/P8", "P9": "/P9", "P10": "/P10",
})

# --- geometry constants ----------------------------------------------------
# Signal columns: J1 top pad = J1 bottom pad = J2 pin = J3 pin all share x.
COL = {1: 126.35, 2: 123.81, 3: 121.27, 4: 118.73}
GND_X = 116.19
V3_X = 113.65
J2_Y = 104.0            # PMOD 1-6 breadboard row (top)
J3_Y = 111.62          # PMOD 7-12 breadboard row (0.3" below J2)
J1_TOP_Y = 131.42      # J1 odd pads (PMOD 1-6)
J1_BOT_Y = 133.96      # J1 even pads (PMOD 7-12)
RU_Y = 119.0           # upper resistor row (R1..R4), in the columns
RL_Y = 126.0           # lower resistor row (R5..R8), in the right-hand gaps
GAP = 1.27             # half the 2.54 mm column pitch

# --- placement -------------------------------------------------------------
# PMOD plug: body flush to the bottom edge (y1=138 -> centre 138-6.58).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", COL[1], J1_TOP_Y, 270, hide_reference=False,
        silk_to_fab=True)
# Two breadboard rows, rot 270 so pin1..6 run high->low x and line up with J1.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical",
        "J2", "ROW A (PMOD 1-6)", COL[1], J2_Y, 270)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical",
        "J3", "ROW B (PMOD 7-12)", COL[1], J3_Y, 270)

# Upper resistors (R1..R4) sit inside their signal columns, rot 90 so pad2 is
# the top (breadboard) pad and pad1 the bottom (PMOD) pad.
for i in range(4):
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{i + 1}", "100R",
            COL[i + 1], RU_Y, 90)
# Lower resistors (R5..R8) sit in the gap to the RIGHT of their column.
for i in range(4):
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{i + 5}", "100R",
            COL[i + 1] + GAP, RL_Y, 90)

# Keep the long value strings off the silk (they hang past the board edge).
for ref in ("J2", "J3"):
    pcb.footprints[ref].Value().SetVisible(False)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x6 vertical 2.54 mm male pin header",
           "Description": "Breadboard row A: B1 B2 B3 B4 GND 3V3 (PMOD upper row order)"},
    "J3": {"Manufacturer": "generic",
           "MPN": "TBD: 1x6 vertical 2.54 mm male pin header",
           "Description": "Breadboard row B: B7 B8 B9 B10 GND 3V3 (PMOD lower row order)"},
})
for i, (pin, brd) in enumerate([(1, 1), (2, 2), (3, 3), (4, 4),
                                (7, 7), (8, 8), (9, 9), (10, 10)]):
    pcb.set_fields({f"R{i + 1}": {
        "Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
        "Description": f"Series protection between PMOD pin {pin} and breadboard row pin B{brd}",
    }})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even pads.
pcb.connect({
    "J1": {
        "1": "P1", "3": "P2", "5": "P3", "7": "P4", "9": "GND", "11": "3V3",
        "2": "P7", "4": "P8", "6": "P9", "8": "P10", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "B1", "2": "B2", "3": "B3", "4": "B4", "5": "GND", "6": "3V3"},
    "J3": {"1": "B7", "2": "B8", "3": "B9", "4": "B10", "5": "GND", "6": "3V3"},
    "R1": {"1": "P1", "2": "B1"}, "R2": {"1": "P2", "2": "B2"},
    "R3": {"1": "P3", "2": "B3"}, "R4": {"1": "P4", "2": "B4"},
    "R5": {"1": "P7", "2": "B7"}, "R6": {"1": "P8", "2": "B8"},
    "R7": {"1": "P9", "2": "B9"}, "R8": {"1": "P10", "2": "B10"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# Upper group (R1..R4 -> PMOD 1-4 / breadboard B1-B4), all on F.Cu.
#   * P-side: straight down the column to the J1 top-row pad.
#   * B-side: up to the J2 pin, jogging one gap left to clear the J3 pin that
#     sits between the resistor and J2 in the same column.
for i in range(1, 5):
    x = COL[i]
    jog = x - GAP
    ru = pcb.footprints[f"R{i}"]
    top = pcb.pad_xy(f"R{i}", "2")   # B-side (breadboard)
    bot = pcb.pad_xy(f"R{i}", "1")   # P-side (PMOD)
    # P-side down to J1 odd pad.
    pcb.track(f"P{i}", [bot, (x, J1_TOP_Y)], 0.3)
    # B-side up to J2, ducking around the J3 pin via the left gap.
    pcb.track(f"B{i}", [top, (x, 117.4), (jog, 116.4), (jog, 105.6),
                        (x, 104.0)], 0.25)

# Lower group (R5..R8 -> PMOD 7-10 / breadboard B7-B10) on B.Cu so it never
# meets the upper-group copper that shares each column.
for i in range(1, 5):
    r = i + 4
    x = COL[i]
    gx = x + GAP                      # resistor sits in the right-hand gap
    top = pcb.pad_xy(f"R{r}", "2")    # B-side (breadboard)
    bot = pcb.pad_xy(f"R{r}", "1")    # P-side (PMOD)
    bnet = {1: "B7", 2: "B8", 3: "B9", 4: "B10"}[i]
    pnet = {1: "P7", 2: "P8", 3: "P9", 4: "P10"}[i]
    # B-side: via down to B.Cu, up-left to the J3 pin.
    pcb.via(bnet, *top)
    pcb.track(bnet, [top, (gx, 124.6), (x, 113.2), (x, J3_Y)], 0.25, B)
    # P-side: via down to B.Cu, down to the J1 even pad (approach from the gap
    # so the J1 odd pad in the same column is cleared).
    pcb.via(pnet, *bot)
    pcb.track(pnet, [bot, (gx, 127.4), (gx, J1_BOT_Y), (x, J1_BOT_Y)], 0.25, B)

# 3V3: left-hand column spine tying both J1 pads to both breadboard rows.
pcb.track("3V3", [(V3_X, J1_BOT_Y), (V3_X, J1_TOP_Y), (V3_X, J3_Y),
                  (V3_X, J2_Y)], 0.4)

# GND: carried by the pours. Through-hole GND pads self-connect to the zone;
# stitch the two planes together in the open margins.
for x, y in [(108.5, 108.0), (108.5, 128.0), (131.5, 108.0),
             (131.5, 128.0), (110.0, 120.0)]:
    pcb.via("GND", x, y)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXL-008 BREADBOARD ADAPTER", 120.0, 116.0, 0.9)
pcb.silk("PIN1", 128.0, 130.4, 0.8)
pcb.silk("ROW A: B1 B2 B3 B4 G 3V3", 120.0, 101.6, 0.8)
pcb.silk("ROW B: B7 B8 B9 B10 G 3V3", 120.0, 109.2, 0.8)
pcb.silk("100R SERIES - 3V3 LOGIC ONLY", 120.0, 121.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
