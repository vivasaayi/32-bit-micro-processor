#!/usr/bin/env python3
"""Generate the AXS-005 rotary-encoder module PCB (24 x 42 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Alps EC11E vertical encoder at the top of the board (A/C/B on the left
  column, S1/S2 on the right). The knob/shaft silk overhangs the edges; the
  through-hole switch pads and mounting posts stay on the board.
- Signal-conditioning band in the middle: 10k pull-ups to 3V3, 10nF contact
  snubbers to GND, and 100R series-protection resistors to the PMOD lines.
- PMOD plug J1 on the bottom edge (rotation 270), body flush to the edge with
  the 6 mm mating pins overhanging toward the host socket.
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-005-encoder"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-005 Rotary Encoder PMOD Module",
    rev="0.1-layout",
    size=(24.0, 42.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ENC_A": "/ENC_A",
    "ENC_B": "/ENC_B",
    "ENC_SW": "/ENC_SW",
    "ENC_A_RAW": "/ENC_A_RAW",
    "ENC_B_RAW": "/ENC_B_RAW",
    "ENC_SW_RAW": "/ENC_SW_RAW",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 135.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Rotary_Encoder", "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
        "SW1", "EC11E15244G1", 104.75, 107.0, 0, silk_to_fab=True)

# Signal-conditioning band. Phase-A chain on the left, phase-B in the middle,
# push-switch chain on the right. Row 1 = pull-ups/snubbers, row 2 = series.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 103.0, 120.5, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "10nF 50V X7R", 106.0, 120.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 109.0, 120.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 103.0, 125.5, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "10nF 50V X7R", 106.0, 125.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 109.0, 125.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 116.5, 120.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 116.5, 125.5, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "SW1": {"Manufacturer": "Alps Alpine", "MPN": "EC11E15244G1",
            "Datasheet": "https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/",
            "Description": "Rotary encoder, 30 detents, 15 pulses, with push switch"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Phase A pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Phase B pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Push-switch pull-up"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven ENC_A line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven ENC_B line"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven ENC_SW line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "Light phase-A contact snubber; main debouncing is done in fabric"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "Light phase-B contact snubber; main debouncing is done in fabric"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header pad numbers; odd row = PMOD pins 1-6, even = 7-12.
pcb.connect({
    "J1": {
        "1": "ENC_A", "3": "ENC_B", "5": "ENC_SW", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "SW1": {"A": "ENC_A_RAW", "B": "ENC_B_RAW", "C": "GND",
            "S1": "ENC_SW_RAW", "S2": "GND"},
    "R1": {"1": "3V3", "2": "ENC_A_RAW"},
    "R2": {"1": "3V3", "2": "ENC_B_RAW"},
    "R3": {"1": "3V3", "2": "ENC_SW_RAW"},
    "R4": {"1": "ENC_A_RAW", "2": "ENC_A"},
    "R5": {"1": "ENC_B_RAW", "2": "ENC_B"},
    "R6": {"1": "ENC_SW_RAW", "2": "ENC_SW"},
    "C1": {"1": "ENC_A_RAW", "2": "GND"},
    "C2": {"1": "ENC_B_RAW", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

def P(ref, num):
    return pcb.pad_xy(ref, num)

# 3V3: left F.Cu rail feeds R1/R2 pull-ups and the PMOD pins; a B.Cu cross-lane
# under the band carries it over to the right-hand push-switch pull-up R3.
pcb.track("3V3", [(101.4, 121.0), (101.4, 134.8)], 0.35)
pcb.track("3V3", [(101.4, 121.325), P("R1", "1")], 0.35)
pcb.track("3V3", [(101.4, 126.325), P("R2", "1")], 0.35)
pcb.track("3V3", [(101.4, 134.8), P("J1", "11")], 0.35)
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], 0.35)
pcb.via("3V3", 101.4, 122.0)
pcb.track("3V3", [(101.4, 122.0), (116.5, 122.0)], 0.35, B)
pcb.via("3V3", 116.5, 122.0)
pcb.track("3V3", [(116.5, 122.0), P("R3", "1")], 0.35)

# GND: carried by the pours on both layers. The encoder GND pins (SW1.C, SW1.S2)
# and J1.9/10 are through-hole and tie to the pour directly; the 0603 snubber
# GND pads (C1.2, C2.2) are SMD and tie to the F.Cu pour directly.

# ENC_A_RAW (F.Cu): encoder A drops into the phase-A cluster (R1 pull-up,
# C1 snubber, R4 series).
pcb.track("ENC_A_RAW", [P("SW1", "A"), (108.0, 107.0), (108.0, 121.275)], 0.25)
pcb.track("ENC_A_RAW", [(108.0, 121.275), P("R4", "1")], 0.25)
pcb.track("ENC_A_RAW", [(108.0, 121.275), P("C1", "1")], 0.25)
# R1.2 (A_RAW pull-up) sits to the left of the ENC_B_RAW escape column, so hop
# to B.Cu to duck under that F.Cu track, then surface again at R1.2.
pcb.track("ENC_A_RAW", [P("C1", "1"), (105.5, 121.275)], 0.25)
pcb.via("ENC_A_RAW", 105.5, 121.275)
pcb.track("ENC_A_RAW", [(105.5, 121.275), (104.0, 121.275), (104.0, 119.675)], 0.25, B)
pcb.via("ENC_A_RAW", 104.0, 119.675)
pcb.track("ENC_A_RAW", [(104.0, 119.675), P("R1", "2")], 0.25)

# ENC_B_RAW (F.Cu): encoder B drops straight down its own column into the
# phase-B cluster (R2 pull-up, C2 snubber, R5 series).
pcb.track("ENC_B_RAW", [P("SW1", "B"), (104.75, 126.3)], 0.25)
pcb.track("ENC_B_RAW", [(104.75, 126.3), P("C2", "1"), P("R5", "1")], 0.25)
pcb.track("ENC_B_RAW", [(104.75, 126.3), (104.75, 124.675), P("R2", "2")], 0.25)

# ENC_SW_RAW (F.Cu): encoder S1 on the right feeds R3 pull-up and R6 series.
pcb.track("ENC_SW_RAW", [P("SW1", "S1"), (119.25, 119.675), P("R3", "2")], 0.25)
pcb.track("ENC_SW_RAW", [P("SW1", "S1"), (119.25, 127.0), (116.5, 127.0), P("R6", "1")], 0.25)

# ENC_A (series out) -> J1.1 on B.Cu down the right margin.
pcb.track("ENC_A", [P("R4", "2"), (110.0, 118.8)], 0.25)
pcb.via("ENC_A", 110.0, 118.8)
pcb.track("ENC_A", [(110.0, 118.8), (118.5, 118.8), (118.5, 134.0), P("J1", "1")], 0.25, B)

# ENC_B (series out) -> J1.3 on B.Cu.
pcb.track("ENC_B", [P("R5", "2"), (110.0, 124.675)], 0.25)
pcb.via("ENC_B", 110.0, 124.675)
pcb.track("ENC_B", [(110.0, 124.675), (112.5, 124.675), (112.5, 134.0), P("J1", "3")], 0.25, B)

# ENC_SW (series out) -> J1.5 on F.Cu, dropping below the band then left.
pcb.track("ENC_SW", [P("R6", "2"), (115.0, 124.675), (115.0, 130.0), (111.27, 130.0), P("J1", "5")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-005 ENCODER", 112.0, 118.0, 0.9)
pcb.silk("PIN1", 118.5, 133.6, 0.8)
pcb.silk("A", 100.9, 107.0, 0.8)
pcb.silk("SW", 123.0, 112.0, 0.8)
pcb.silk("AXS-005 rev0.1", 112.0, 129.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:A 2:B 3:SW", 112.0, 131.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("5:GND 6:3V3", 112.0, 133.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
