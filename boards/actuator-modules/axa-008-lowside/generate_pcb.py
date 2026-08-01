#!/usr/bin/env python3
"""Generate the AXA-008 ULN2003A low-side driver-pack PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator-line rules):
- Motor/load power NEVER flows through the PMOD plug. The PMOD J1 carries only
  the four channel logic inputs (CH1-4), GND and 3V3.
- Load supply VLOAD enters on the J3 screw terminal (up to 24 V); the four
  driven outputs leave on the J4 screw terminal, both in wide copper.
- Flyback clamp on every driven output is intrinsic to the ULN2003A: COM (pin 9)
  is tied to VLOAD, so the array's internal clamp diodes freewheel every OUTx
  back into the load rail. C1 snubs the clamp-diode recovery edge at VLOAD-GND.
- GND pours on both layers; SMD/inner GND pads stitch to the pour with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-008-lowside"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-008 ULN2003A Low-Side Driver Pack PMOD Module",
    rev="0.1-layout",
    size=(48.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CH1": "/CH1",
    "CH2": "/CH2",
    "CH3": "/CH3",
    "CH4": "/CH4",
    "OUT1": "/OUT1",
    "OUT2": "/OUT2",
    "OUT3": "/OUT3",
    "OUT4": "/OUT4",
    "VLOAD": "/VLOAD",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_10_NC": "unconnected-(U1-O7-Pad10)",
    "U1_11_NC": "unconnected-(U1-O6-Pad11)",
    "U1_12_NC": "unconnected-(U1-O5-Pad12)",
})

# --- placement -----------------------------------------------------------
# PMOD plug on the bottom edge (board bottom y=140), body flush, pins overhang.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.0, 133.42, 270, hide_reference=False,
        silk_to_fab=True)
# ULN2003A rot 90: CH inputs (pins 1-4) on the bottom row facing the PMOD,
# outputs (pins 13-16) and COM/VLOAD (pin 9) on the top row facing the screw
# terminals.
pcb.add("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U1", "ULN2003A",
        120.0, 121.0, 90)
# Load-rail decoupling next to COM/VLOAD (VLOAD-GND at the array).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 50V X7R",
        127.5, 120.0, 0)
# Screw terminals on the top edge (wire entry off-board toward the top edge).
# J4 outputs above U1's output pins (left); J3 VLOAD toward the right, near the
# COM/VLOAD pin, so the load rail never crosses the output fan.
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
        "J4", "OUT1-OUT4", 106.0, 106.5, 0, hide_reference=False)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "VLOAD IN (MAX 24V)", 130.0, 106.5, 0, hide_reference=False)

# Mirror the schematic procurement fields for the parity DRC check.
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ULN2003ADR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/uln2003a.pdf",
           "Description": "7-channel Darlington sink driver with internal clamp diodes"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D",
           "Description": "VLOAD-GND decoupling at the array: snubs the clamp-diode recovery edge"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Load supply input: 1 VLOAD (up to 24 V), 2 GND (joins PMOD GND here)"},
    "J4": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/4-5,08 or equivalent",
           "Description": "Low-side outputs: load wires from VLOAD to OUTx; channel sinks to GND"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CH1", "3": "CH2", "5": "CH3", "7": "CH4", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "CH1", "2": "CH2", "3": "CH3", "4": "CH4",
        "5": "GND", "6": "GND", "7": "GND", "8": "GND",
        "9": "VLOAD", "10": "U1_10_NC", "11": "U1_11_NC", "12": "U1_12_NC",
        "13": "OUT4", "14": "OUT3", "15": "OUT2", "16": "OUT1",
    },
    "C1": {"1": "VLOAD", "2": "GND"},
    "J3": {"1": "VLOAD", "2": "GND"},
    "J4": {"1": "OUT1", "2": "OUT2", "3": "OUT3", "4": "OUT4"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# CH1-4 host inputs: U1 bottom row (left->right CH1..CH4) reverses into J1's
# odd row (right->left CH1..CH4). Resolve the 4-net reversal Manhattan-style:
# F.Cu verticals at each unique pad x + one B.Cu horizontal lane per net (all
# at distinct y, so nothing on either layer crosses).
ch_route = {
    "CH1": (115.555, 116.0, 128.4),
    "CH2": (116.825, 113.46, 129.4),
    "CH3": (118.095, 110.92, 130.4),
    "CH4": (119.365, 108.38, 131.4),
}
ch_jpad = {"CH1": "1", "CH2": "3", "CH3": "5", "CH4": "7"}
ch_upad = {"CH1": "1", "CH2": "2", "CH3": "3", "CH4": "4"}
for net, (xu, xj, ylane) in ch_route.items():
    pcb.track(net, [pcb.pad_xy("U1", ch_upad[net]), (xu, ylane)], 0.25, F)
    pcb.via(net, xu, ylane)
    pcb.track(net, [(xu, ylane), (xj, ylane)], 0.25, B)
    pcb.via(net, xj, ylane)
    pcb.track(net, [(xj, ylane), pcb.pad_xy("J1", ch_jpad[net])], 0.25, F)

# 3V3: the PMOD 3V3 pair is a local tie only (logic rail unused on this board).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)

# OUT1-4: U1 top row up to the J4 output screw terminal (non-reversed fan).
out_map = {"OUT1": ("16", "1"), "OUT2": ("15", "2"),
           "OUT3": ("14", "3"), "OUT4": ("13", "4")}
for net, (upad, jpad) in out_map.items():
    pcb.track(net, [pcb.pad_xy("U1", upad), pcb.pad_xy("J4", jpad)], 0.5, F)

# VLOAD load rail: COM (U1.9) fans to the J3 input terminal and to C1. Wide
# copper; kept to the right of every output trace so the rails never cross.
cx1, _ = pcb.pad_xy("C1", "1")
pcb.track("VLOAD", [pcb.pad_xy("U1", "9"), (130.0, 118.525),
                    pcb.pad_xy("J3", "1")], 0.6, F)
pcb.track("VLOAD", [(cx1, 118.525), pcb.pad_xy("C1", "1")], 0.5, F)

# GND: both pours carry the plane. Stitch SMD/array GND pads through vias and
# tie the two pours together in open copper so neither layer islands off.
for pad in ("5", "6", "7", "8"):
    x, _ = pcb.pad_xy("U1", pad)
    pcb.connect_pad("GND", "U1", pad, [pcb.via("GND", x, 126.6)], 0.3)
cx2, cy2 = pcb.pad_xy("C1", "2")
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", cx2 + 1.2, cy2)], 0.3)
for x, y in [(103.0, 116.0), (133.0, 130.0), (140.0, 120.0),
             (112.0, 128.0), (122.0, 131.0)]:
    pcb.via("GND", x, y)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXA-008 ULN2003A LOW-SIDE x4", 120.0, 114.5, 0.9)
pcb.silk("VLOAD<=24V  J3", 130.0, 114.0, 0.7)
pcb.silk("OUT1-4  J4", 108.0, 114.0, 0.7)
pcb.silk("PIN1", 118.0, 132.0, 0.8)
pcb.silk("COM->VLOAD: internal clamp diodes = flyback", 120.0, 128.5, 0.8,
         layer=pcbnew.B_SilkS)
pcb.silk("AXA-008 rev0.1  load GND joins here", 120.0, 130.5, 0.8,
         layer=pcbnew.B_SilkS)

pcb.save()
