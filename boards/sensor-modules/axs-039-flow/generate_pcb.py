#!/usr/bin/env python3
"""Generate the AXS-039 flow-meter carrier PCB (20 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,130); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge, mating pins overhanging toward the
  host socket (same geometry as axs-007, shifted for the 30 mm height).
- J2, the 3-wire hall turbine flow-meter socket (VCC/SIGNAL/GND), sits at the
  top edge. FLOW_RAW (the open-collector hall output) is pulled up by R1 to
  3V3, then passes through R2 (100R series protection) to the PMOD FLOW pin.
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

PROJECT = "axs-039-flow"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-039 Liquid Flow Meter Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "FLOW": "/FLOW",
    "FLOW_RAW": "/FLOW_RAW",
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
        "J1", "PMOD PLUG 2x6", 116.35, 123.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x03_P2.54mm_Vertical",
        "J2", "FLOW METER SOCKET", 110.0, 106.0, 0, hide_reference=False)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 106.0, 116.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 110.0, 116.5, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 114.0, 108.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 114.0, 114.0, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x3 pin socket 2.54 mm",
           "Description": "Socket for a 3-wire hall turbine flow meter cable, pin order VCC/SIGNAL/GND",
           "PlugIn": "YF-S201-class turbine flow meter, 3.3 V-capable variant"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the meter's open-collector hall output"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven FLOW line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir at the flow-meter socket (cable inductance + hall switching)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "FLOW", "3": "J1_3_NC", "5": "J1_5_NC", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "FLOW_RAW", "3": "GND"},
    "R1": {"1": "3V3", "2": "FLOW_RAW"},
    "R2": {"1": "FLOW_RAW", "2": "FLOW"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# 3V3: left spine feeds the PMOD power pins + R1; a right spine feeds the caps.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.7, 122.5), (102.7, 106.5),
                  pcb.pad_xy("J2", "1")], 0.35)
pcb.track("3V3", [(102.7, 117.325), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J2", "1"), (116.5, 106.0), (116.5, 113.05)], 0.35)
pcb.track("3V3", [(116.5, 107.225), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(116.5, 113.05), pcb.pad_xy("C2", "1")], 0.3)

# GND: pours carry the plane; the TH pads (J1 9/10, J2 3) thermal-tie to the
# zone. Stitch the SMD-only cap grounds through vias.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 114.0, 109.8)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 114.0, 116.2)], 0.3)

# FLOW_RAW: hall output pull-up node -> R1, R2, and the meter socket signal.
pcb.track("FLOW_RAW", [pcb.pad_xy("R1", "2"), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("FLOW_RAW", [pcb.pad_xy("R2", "1"), (111.5, 115.0), (111.5, 109.3),
                       pcb.pad_xy("J2", "2")], 0.25)

# FLOW: series-protected output down to PMOD pin 1.
pcb.track("FLOW", [pcb.pad_xy("R2", "2"), (110.0, 119.0), (114.0, 121.0),
                   pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-039 FLOW", 108.5, 120.4, 0.9)
pcb.silk("VCC SIG GND", 110.0, 103.4, 0.7)
pcb.silk("PIN1", 117.2, 120.6, 0.7)
pcb.silk("AXS-039 rev0.1", 110.0, 111.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PMOD1: FLOW pulse", 110.0, 113.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
