#!/usr/bin/env python3
"""Generate the AXA-009 WS2812 LED strip driver PCB (36 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Actuator-line rules honoured here (see actuator-modules/README.md):
- Strip power (5 V, net V5_LED) is a SEPARATE, LOCAL input on the J2 screw
  terminal and never touches the PMOD plug. The PMOD carries only the 3.3 V
  DATA line plus 3V3/GND.
- The 74AHCT125 (U1) gate 1 shifts DATA 3.3 V -> 5 V; its VCC is V5_LED so the
  buffered output (DOUT_BUF) swings the full 5 V the first pixel needs.
- Wide copper on the V5_LED rail from J2 through U1/decoupling out to J3.
- GND pours on both layers; SMD-only GND pads stitched to the pour with vias.

Layout (origin 100,100; board 100..136 x, 100..130 y):
- Top edge: J2 (5 V in, 2-pos) left, J3 (strip out, 3-pos) right, wires up.
- Middle: U1 TSSOP-14, series R1, decoupling C1/C2 and DNP bulk C3.
- Bottom edge: PMOD plug J1, rotation 270, body flush to the edge.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-009-ws2812"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-009 WS2812 LED Strip Driver PMOD Module",
    rev="0.1-layout",
    size=(36.0, 42.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "DATA": "/DATA",
    "DOUT_BUF": "/DOUT_BUF",
    "DOUT": "/DOUT",
    "V5_LED": "/V5_LED",
    "J1_2": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8": "unconnected-(J1-Pin_8-Pad8)",
    "U1_6": "unconnected-(U1-Pad6)",
    "U1_8": "unconnected-(U1-Pad8)",
    "U1_11": "unconnected-(U1-Pad11)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 126.0, 135.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "5V IN (STRIP SUPPLY)", 105.0, 107.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
        "J3", "STRIP (5V/DOUT/GND)", 121.5, 107.0, 0)
pcb.add("Package_SO", "TSSOP-14_4.4x5mm_P0.65mm", "U1", "74AHCT125", 112.0, 122.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 122.5, 122.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 119.0, 122.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 25V X5R", 108.0, 128.0, 0)
pcb.add("Capacitor_SMD", "CP_Elec_8x10", "C3", "1000uF 10V (DNP)", 127.0, 128.0, 0)

# Mark the DNP bulk placeholder so the PCB mirrors the schematic attributes.
c3 = pcb.footprints["C3"]
c3.SetDNP(True)
c3.SetExcludedFromPosFiles(True)

# Mirror schematic procurement fields for the parity DRC check.
AHCT125_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "LED strip supply input: 1 V5_LED (5 V), 2 GND (joins PMOD GND here)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent",
           "Description": "WS2812 strip: 1 V5_LED, 2 DOUT (5 V data), 3 GND"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT125PW",
           "Datasheet": AHCT125_DATASHEET,
           "Description": "Quad buffer, 3-state, TTL-threshold inputs (3.3 V -> 5 V level shift)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series damping at the strip connector (kills reflections on the strip lead)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "74AHCT125 supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "Local 5 V reservoir (fitted); big bulk belongs at the strip"},
    "C3": {"Manufacturer": "TBD",
           "MPN": "TBD: 1000uF 10V SMD electrolytic, 8x10 mm can",
           "Description": "DNP placeholder for on-module electrolytic bulk; fit external bulk at the strip"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are the header/footprint pad numbers, which equal the
# connector symbol pin numbers in the netlist (see exported netlist).
pcb.connect({
    "J1": {
        "1": "DATA", "2": "J1_2", "3": "J1_3", "4": "J1_4", "5": "J1_5",
        "6": "J1_6", "7": "J1_7", "8": "J1_8",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "U1": {
        "1": "GND", "2": "DATA", "3": "DOUT_BUF", "4": "GND", "5": "GND",
        "6": "U1_6", "7": "GND", "8": "U1_8", "9": "GND", "10": "GND",
        "11": "U1_11", "12": "GND", "13": "GND", "14": "V5_LED",
    },
    "R1": {"1": "DOUT_BUF", "2": "DOUT"},
    "C1": {"1": "V5_LED", "2": "GND"},
    "C2": {"1": "V5_LED", "2": "GND"},
    "C3": {"1": "V5_LED", "2": "GND"},
    "J2": {"1": "V5_LED", "2": "GND"},
    "J3": {"1": "V5_LED", "2": "DOUT", "3": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
WV = 0.8   # wide 5 V strip-rail copper

# 3V3: the PMOD only bridges its two 3V3 pins; the net goes nowhere else.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)

# DATA (3.3 V single-wire from host) J1.1 -> 74AHCT125 gate-1 input U1.2.
# All on F.Cu (V5 rail lives on B.Cu), skirting the left margin into pad 2.
pcb.track("DATA", [pcb.pad_xy("J1", "1"), (126.0, 133.0), (104.0, 133.0),
                   (104.0, 120.7), (108.0, 120.7), pcb.pad_xy("U1", "2")], 0.25)

# DOUT_BUF (5 V buffered) U1.3 gate-1 output -> series damping R1.1. Exits the
# left pad row, drops to B.Cu, crosses under U1 to R1 (clears the V5 comb).
pcb.track("DOUT_BUF", [pcb.pad_xy("U1", "3"), (107.5, 121.35)], 0.25)
pcb.via("DOUT_BUF", 107.5, 121.35)
pcb.track("DOUT_BUF", [(107.5, 121.35), (107.5, 126.0), (121.675, 126.0)], 0.25, B)
pcb.via("DOUT_BUF", 121.675, 126.0)
pcb.track("DOUT_BUF", [(121.675, 126.0), pcb.pad_xy("R1", "1")], 0.25)

# DOUT (5 V, damped) R1.2 -> strip connector J3.2.
pcb.track("DOUT", [pcb.pad_xy("R1", "2"), (123.325, 116.0),
                   (126.58, 111.0), pcb.pad_xy("J3", "2")], 0.25)

# V5_LED: wide 5 V strip rail on B.Cu (clears every F.Cu SMD pad). THT pads
# J2.1/J3.1 tap it directly; SMD V5 pads reach it through a via + short stub.
pcb.track("V5_LED", [pcb.pad_xy("J2", "1"), (105.0, 116.0)], WV, B)     # J2 5 V in leg
pcb.track("V5_LED", [(105.0, 116.0), (123.0, 116.0)], WV, B)           # trunk
pcb.track("V5_LED", [pcb.pad_xy("J3", "1"), (121.5, 116.0)], WV, B)     # J3 5 V out leg
pcb.track("V5_LED", [(105.0, 116.0), (105.0, 128.0)], WV, B)          # to C2 via
pcb.track("V5_LED", [(123.0, 116.0), (123.0, 128.0), (121.0, 128.0)], WV, B)  # to C3 via
pcb.track("V5_LED", [(114.862, 116.0), (114.862, 118.0)], 0.5, B)     # to U1.14 via
pcb.track("V5_LED", [(119.0, 116.0), (119.0, 124.5)], 0.5, B)         # to C1 via
# vias down to the F.Cu SMD V5 pads, with short F.Cu stubs.
pcb.via("V5_LED", 114.862, 118.0)
pcb.track("V5_LED", [(114.862, 118.0), pcb.pad_xy("U1", "14")], 0.5)
pcb.via("V5_LED", 119.0, 124.5)
pcb.track("V5_LED", [(119.0, 124.5), pcb.pad_xy("C1", "1")], 0.5)
pcb.via("V5_LED", 105.0, 128.0)
pcb.track("V5_LED", [(105.0, 128.0), pcb.pad_xy("C2", "1")], 0.6)
pcb.via("V5_LED", 121.0, 128.0)
pcb.track("V5_LED", [(121.0, 128.0), pcb.pad_xy("C3", "1")], 0.6)

# GND: both-layer pours carry it. Stitch F<->B and tie in SMD-pad regions.
for gx, gy in [(101.5, 110.0), (101.5, 125.0), (101.5, 138.0),
               (133.0, 110.0), (133.0, 125.0), (133.0, 138.0),
               (112.0, 127.5), (112.0, 131.0), (128.0, 120.0)]:
    pcb.via("GND", gx, gy)

# --- silkscreen ----------------------------------------------------------
pcb.silk("AXA-009 WS2812 DRIVER", 118.0, 118.5, 0.9)
pcb.silk("5V IN", 107.5, 114.6, 0.8)
pcb.silk("STRIP 5V/DO/GND", 126.5, 114.6, 0.8)
pcb.silk("3V3->5V LEVEL SHIFT (74AHCT125)", 118.0, 132.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("DATA on PMOD pin 1; 5V is LOCAL only", 118.0, 130.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
