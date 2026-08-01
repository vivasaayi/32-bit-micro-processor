#!/usr/bin/env python3
"""Generate the AXS-004 SW-420 vibration-sensor module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(122,130); PMOD plug J1 on the bottom edge at
  rotation 270 with its body face flush to the edge and the mating pins
  overhanging toward the host socket.
- Signal chain flows top->bottom: SW-420 spring element J2 top-left, the bias
  pull-up R1 and RC filter (R2/C2) across the upper-left, the LMV7219
  comparator U1 in the centre with its RV1 threshold trimmer to the right and
  C1 decoupling above, and series R3 dropping the push-pull VIB output into the
  plug's pin 1.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour via
  a via, THT GND pads (J1.9/10, J2.2) sit directly in the pour.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-004-vibration"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-004 SW-420 Vibration Sensor PMOD Module",
    rev="0.1-layout",
    size=(22.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "VIB": "/VIB",
    "VIB_ELEM": "/VIB_ELEM",
    "VIB_FILT": "/VIB_FILT",
    "VIB_TH": "/VIB_TH",
    "VIB_CMP": "/VIB_CMP",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.35, 123.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J2", "SW-420 ELEMENT", 104.5, 103.5, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23-5", "U1", "LMV7219M5", 111.5, 110.0, 0)
pcb.add("Potentiometer_SMD", "Potentiometer_Bourns_TC33X_Vertical",
        "RV1", "10k TRIM", 117.5, 110.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1M", 110.0, 103.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 104.5, 110.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 104.5, 113.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 110.0, 117.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.0, 104.5, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: SW-420 spring vibration element",
           "Description": "SW-420 spring vibration element soldered across two THT pads (non-polarized)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "LMV7219M5X",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/lmv7219.pdf",
           "Description": "7 ns push-pull comparator, 2.7-5 V, SOT-23-5"},
    "RV1": {"Manufacturer": "Bourns", "MPN": "TC33X-2-103E",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
            "Description": "Threshold-set trimmer, 10k, Bourns TC33X"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "Element bias pull-up: node sits high, dips while the spring contact closes"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "RC filter series element (with C2) smoothing contact chatter"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven VIB line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Comparator supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "RC filter capacitor (with R2), ~1 ms time constant"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "VIB", "3": "J1_3_NC", "5": "J1_5_NC", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "VIB_ELEM", "2": "GND"},
    "U1": {"1": "VIB_CMP", "2": "GND", "3": "VIB_FILT", "4": "VIB_TH", "5": "3V3"},
    "RV1": {"1": "3V3", "2": "VIB_TH", "3": "GND"},
    "R1": {"1": "3V3", "2": "VIB_ELEM"},
    "R2": {"1": "VIB_ELEM", "2": "VIB_FILT"},
    "C2": {"1": "VIB_FILT", "2": "GND"},
    "R3": {"1": "VIB_CMP", "2": "VIB"},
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

# VIB_ELEM: J2 element node -> bias R1 (top lane) and series R2 (left lane).
pcb.track("VIB_ELEM", [pcb.pad_xy("J2", "1"), (104.5, 102.3), (110.825, 102.3),
                       pcb.pad_xy("R1", "2")], 0.25)
pcb.track("VIB_ELEM", [pcb.pad_xy("J2", "1"), (102.7, 104.5), (102.7, 110.825),
                       pcb.pad_xy("R2", "1")], 0.25)

# VIB_FILT: R2 -> filter cap C2 and comparator + input U1.3.
pcb.track("VIB_FILT", [pcb.pad_xy("R2", "2"), (107.0, 109.175), (107.0, 114.275),
                       pcb.pad_xy("C2", "1")], 0.25)
pcb.track("VIB_FILT", [(107.0, 110.95), pcb.pad_xy("U1", "3")], 0.25)

# VIB_TH: RV1 wiper -> comparator - input U1.4 (routed below the trimmer body).
pcb.track("VIB_TH", [pcb.pad_xy("U1", "4"), (112.638, 112.6), (118.95, 112.6),
                     pcb.pad_xy("RV1", "2")], 0.25)

# VIB_CMP: comparator output U1.1 -> series R3 (drops to B.Cu past the parts).
cmp_via_a = pcb.via("VIB_CMP", 110.362, 108.0)
cmp_via_b = pcb.via("VIB_CMP", 109.175, 116.5)
pcb.track("VIB_CMP", [pcb.pad_xy("U1", "1"), cmp_via_a], 0.25)
pcb.track("VIB_CMP", [cmp_via_a, (110.362, 116.5), cmp_via_b], 0.25, B)
pcb.track("VIB_CMP", [cmp_via_b, pcb.pad_xy("R3", "1")], 0.25)

# VIB: series R3 -> PMOD pin 1.
pcb.track("VIB", [pcb.pad_xy("R3", "2"), (117.35, 117.5), pcb.pad_xy("J1", "1")], 0.25)

# 3V3: B.Cu trunk up from the plug, F.Cu taps to the parts.
n3v3 = pcb.via("3V3", 113.9, 108.0)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.65, 120.0), (113.9, 120.0), n3v3], 0.4, B)
pcb.track("3V3", [n3v3, (112.638, 108.0), pcb.pad_xy("U1", "5")], 0.3)
pcb.track("3V3", [n3v3, (115.7, 108.0), pcb.pad_xy("RV1", "1")], 0.3)
pcb.track("3V3", [n3v3, (113.9, 104.5), pcb.pad_xy("C1", "1")], 0.3)
# R1 bias pull-up fed on B.Cu to avoid the crowded top-left F.Cu lanes.
r1_via = pcb.via("3V3", 109.175, 105.7)
pcb.track("3V3", [n3v3, (113.9, 107.0), (109.175, 107.0), r1_via], 0.3, B)
pcb.track("3V3", [r1_via, pcb.pad_xy("R1", "1")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "2", [(109.0, 110.0), pcb.via("GND", 109.0, 110.0)], 0.3)
pcb.connect_pad("GND", "RV1", "3", [(114.8, 111.0), pcb.via("GND", 114.8, 111.8)], 0.3)
pcb.connect_pad("GND", "C2", "2", [(106.0, 112.725), pcb.via("GND", 106.0, 112.725)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 116.775, 106.0)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-004 VIBRATION", 111.0, 121.0, 0.8)
pcb.silk("PIN1", 119.6, 121.6, 0.7)
pcb.silk("SW-420", 104.5, 100.9, 0.8)
pcb.silk("AXS-004 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:VIB (push-pull)", 110.0, 109.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("RV1 sets threshold", 110.0, 111.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
