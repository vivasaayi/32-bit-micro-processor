#!/usr/bin/env python3
"""Generate the AXO-016 PS/2 keyboard/mouse PMOD module PCB (46 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(146,130); PMOD plug J1 on the bottom edge at rotation
  270 with its body flush to the edge and the mating pins overhanging toward the
  host socket. J1 carries 3.3 V logic only (PS2_CLK, PS2_DATA, GND, 3V3).
- Two BSS138 level-shift legs sit in the middle of the board (Q1 = CLK,
  Q2 = DATA). Each leg drops the 3.3 V (source) side toward J1 via a 100R series
  resistor, and the 5 V (drain) side toward the PS/2 socket J2 on the right.
- 3.3 V pull-ups (R1/R3) sit on the source columns; 5 V pull-ups (R2/R4) sit on
  the drain columns. J3 (screw terminal) brings in external 5 V on the right.
- The whole EXT_5V/HV network lives on the right third, well away from the PMOD
  plug so no 5 V net can approach a 3.3 V PMOD pin. GND pours on both layers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-016-ps2"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-016 PS/2 Keyboard/Mouse PMOD Module",
    rev="0.1-layout",
    size=(50.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "EXT_5V": "/EXT_5V",
    "PS2_CLK": "/PS2_CLK",
    "PS2_DATA": "/PS2_DATA",
    "PS2_CLK_LV": "/PS2_CLK_LV",
    "PS2_CLK_HV": "/PS2_CLK_HV",
    "PS2_DATA_LV": "/PS2_DATA_LV",
    "PS2_DATA_HV": "/PS2_DATA_HV",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
# Board (100,100)-(150,134). PMOD plug flush to the bottom edge; 3.3 V logic
# on the bottom-left, the 5 V/HV network on the right, level shifters between.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 120.0, 127.42, 270, hide_reference=False,
        silk_to_fab=True)

# Level-shift legs: DATA (Q2) left, CLK (Q1) right; drains (HV) face +x.
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q2", "BSS138", 114.0, 113.0, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q1", "BSS138", 122.0, 113.0, 0)

# 3.3 V-side pull-ups (LV) sit above their shifters on the 3V3 top lane.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 110.0, 108.0, 0)   # DATA_LV
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 118.0, 108.0, 0)   # CLK_LV
# 5 V-side pull-ups (HV): rot90, EXT_5V pad (1) at bottom on the 5V rail,
# HV pad (2) at top toward the B.Cu HV lanes.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 126.0, 116.0, 90)  # CLK_HV
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 129.0, 116.0, 90)  # DATA_HV
# 100R series resistors down to the PMOD CLK/DATA pins (LV pad left, PMOD-side
# pad right, so the CLK/DATA drop columns stay clear of the LV nets).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 114.0, 119.0, 0)  # DATA series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 122.0, 119.0, 0)  # CLK series

# PS/2 pigtail socket (5 V side), horizontal along the right, near bottom.
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J2", "PS/2 PIGTAIL (1x4 SOCKET)", 138.0, 124.0, 90)
# External 5 V screw terminal, top-right; wire entry toward the top edge.
pcb.add("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 5V IN", 136.0, 106.0, 0)

# 5 V decoupling: rot90, EXT_5V pad (1) at bottom on the rail, GND pad (2) up.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 132.0, 116.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 135.0, 116.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 105.0, 113.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
BSS138_DS = "https://www.onsemi.com/pdf/datasheet/bss138-d.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x4 2.54 mm socket strip",
           "Description": "PS/2 pigtail or Mini-DIN-6 panel adapter: 1 +5V, 2 GND, 3 CLK, 4 DATA (5 V side)",
           "PlugIn": "PS/2 pigtail or panel-mount Mini-DIN-6 adapter (keyboard/mouse)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the PS/2 device: 1 +5V, 2 GND (common with PMOD GND)"},
    "Q1": {"Manufacturer": "onsemi", "MPN": "BSS138", "Datasheet": BSS138_DS,
           "Description": "Bidirectional open-collector level shifter, PS/2 CLK line"},
    "Q2": {"Manufacturer": "onsemi", "MPN": "BSS138", "Datasheet": BSS138_DS,
           "Description": "Bidirectional open-collector level shifter, PS/2 DATA line"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "CLK pull-up, 3.3 V side"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "CLK pull-up, 5 V side"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "DATA pull-up, 3.3 V side"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "DATA pull-up, 5 V side"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the device-driven CLK line"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the bidirectional DATA line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "PS/2 device supply decoupling at the socket"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for keyboard inrush/scan current on the 5 V feed"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Module decoupling on the 3.3 V pull-up rail"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "PS2_CLK", "3": "PS2_DATA", "9": "GND", "10": "GND",
        "11": "3V3", "12": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "5": "J1_5_NC", "6": "J1_6_NC",
        "7": "J1_7_NC", "8": "J1_8_NC",
    },
    "Q1": {"1": "3V3", "2": "PS2_CLK_LV", "3": "PS2_CLK_HV"},
    "Q2": {"1": "3V3", "2": "PS2_DATA_LV", "3": "PS2_DATA_HV"},
    "R1": {"1": "3V3", "2": "PS2_CLK_LV"},
    "R2": {"1": "EXT_5V", "2": "PS2_CLK_HV"},
    "R3": {"1": "3V3", "2": "PS2_DATA_LV"},
    "R4": {"1": "EXT_5V", "2": "PS2_DATA_HV"},
    "R5": {"1": "PS2_CLK_LV", "2": "PS2_CLK"},
    "R6": {"1": "PS2_DATA_LV", "2": "PS2_DATA"},
    "C1": {"1": "EXT_5V", "2": "GND"},
    "C2": {"1": "EXT_5V", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "J2": {"1": "EXT_5V", "2": "GND", "3": "PS2_CLK_HV", "4": "PS2_DATA_HV"},
    "J3": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: PMOD 3V3 pads -> left spine past C3 -> top lane feeding gates/pull-ups.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (105.0, 124.0), pcb.pad_xy("C3", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C3", "1"), (106.5, 113.775), (106.5, 106.0),
                  (121.062, 106.0)], 0.35)
pcb.track("3V3", [(109.175, 106.0), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("3V3", [(113.062, 106.0), pcb.pad_xy("Q2", "1")], 0.3)
pcb.track("3V3", [(117.175, 106.0), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [(121.062, 106.0), pcb.pad_xy("Q1", "1")], 0.3)

# GND: both pours carry GND. THT pads (J1.9/10, J2.2, J3.2) tie to the pours
# directly; stitch the SMD-only GND pads through vias.
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 103.3, 112.225)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 132.0, 113.8)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 135.0, 113.8)], 0.3)

# EXT_5V (5 V only, right third of the board, never toward the PMOD plug):
# a horizontal rail below the pull-ups/caps, fed from J3 and out to J2.
pcb.track("EXT_5V", [(126.0, 117.8), (138.0, 117.8)], 0.4)
pcb.track("EXT_5V", [pcb.pad_xy("R2", "1"), (126.0, 117.8)], 0.35)
pcb.track("EXT_5V", [pcb.pad_xy("R4", "1"), (129.0, 117.8)], 0.35)
pcb.track("EXT_5V", [pcb.pad_xy("C1", "1"), (132.0, 117.8)], 0.35)
pcb.track("EXT_5V", [pcb.pad_xy("C2", "1"), (135.0, 117.8)], 0.35)
pcb.track("EXT_5V", [pcb.pad_xy("J3", "1"), (136.0, 110.0), (137.5, 110.0),
                     (137.5, 117.8)], 0.4)
pcb.track("EXT_5V", [(138.0, 117.8), pcb.pad_xy("J2", "1")], 0.4)

# PS2_CLK_LV: R1 pull-up -> Q1 source -> R5 series input.
pcb.track("PS2_CLK_LV", [pcb.pad_xy("R1", "2"), (118.825, 113.95),
                         pcb.pad_xy("Q1", "2"), (121.062, 119.0),
                         pcb.pad_xy("R5", "1")], 0.25)
# PS2_CLK: R5 series output -> PMOD CLK pin.
pcb.track("PS2_CLK", [pcb.pad_xy("R5", "2"), (122.775, 124.0), (120.0, 124.0),
                      pcb.pad_xy("J1", "1")], 0.25)

# PS2_DATA_LV: R3 pull-up -> Q2 source -> R6 series input.
pcb.track("PS2_DATA_LV", [pcb.pad_xy("R3", "2"), (110.825, 113.95),
                          pcb.pad_xy("Q2", "2"), (113.062, 119.0),
                          pcb.pad_xy("R6", "1")], 0.25)
# PS2_DATA: R6 series output -> PMOD DATA pin.
pcb.track("PS2_DATA", [pcb.pad_xy("R6", "2"), (114.775, 124.0), (117.46, 124.0),
                       pcb.pad_xy("J1", "3")], 0.25)

# PS2_CLK_HV: Q1 drain -> R2 pull-up, then B.Cu across to the PS/2 socket.
clkhv_via = pcb.via("PS2_CLK_HV", 126.0, 113.0)
pcb.track("PS2_CLK_HV", [pcb.pad_xy("Q1", "3"), (126.0, 113.0)], 0.25)
pcb.track("PS2_CLK_HV", [(126.0, 113.0), pcb.pad_xy("R2", "2")], 0.25)
pcb.track("PS2_CLK_HV", [(126.0, 113.0), (143.08, 113.0),
                         pcb.pad_xy("J2", "3")], 0.25, B)

# PS2_DATA_HV: Q2 drain -> B.Cu lane -> R4 pull-up tap -> PS/2 socket.
dhv_a = pcb.via("PS2_DATA_HV", 115.5, 113.0)
dhv_b = pcb.via("PS2_DATA_HV", 129.0, 111.0)
pcb.track("PS2_DATA_HV", [pcb.pad_xy("Q2", "3"), (115.5, 113.0)], 0.25)
pcb.track("PS2_DATA_HV", [(115.5, 113.0), (115.5, 111.0), (129.0, 111.0),
                          (145.62, 111.0), pcb.pad_xy("J2", "4")], 0.25, B)
pcb.track("PS2_DATA_HV", [(129.0, 111.0), pcb.pad_xy("R4", "2")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-016 PS/2 KBD/MOUSE", 120.0, 121.0, 0.9)
pcb.silk("PIN1", 121.6, 125.6, 0.8)
pcb.silk("EXT 5V", 138.0, 103.0, 0.9)
pcb.silk("PS/2: 1=5V 2=GND 3=CLK 4=DATA", 130.0, 121.5, 0.8)
pcb.silk("WARNING: J3 = 5V ONLY, NOT PMOD", 122.0, 101.0, 0.9)
pcb.silk("AXO-016 rev0.1 BSS138 level shift", 122.0, 111.5, 0.8,
         layer=pcbnew.B_SilkS)

pcb.save()
