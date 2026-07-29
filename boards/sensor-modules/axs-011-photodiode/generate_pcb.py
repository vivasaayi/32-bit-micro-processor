#!/usr/bin/env python3
"""Generate the AXS-011 photodiode light-sensor module PCB (20 x 26 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,126); PMOD plug on the bottom edge at rotation
  270 with its body flush to the edge and the mating pins overhanging toward
  the host socket.
- BPW34S photodiode D1 up top with a clear aperture. Its anode node (LIGHT_NODE)
  fans to the 1M load R1, the raw-probe series R3, and the comparator + input.
- LMV7219 comparator U1 slices LIGHT_NODE against the RV1 trimmer threshold
  (LIGHT_TH); its output goes through series R2 (LIGHT) to PMOD pin 1.
- GND pours on both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-011-photodiode"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-011 Photodiode Light Sensor PMOD Module",
    rev="0.1-layout",
    size=(20.0, 26.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "LIGHT": "/LIGHT",
    "LIGHT_RAW": "/LIGHT_RAW",
    "LIGHT_NODE": "/LIGHT_NODE",
    "LIGHT_TH": "/LIGHT_TH",
    "LIGHT_CMP": "/LIGHT_CMP",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 119.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("OptoDevice", "Osram_BPW34S-SMD", "D1", "BPW34S", 108.0, 104.5, 0,
        lib_path=Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/OptoDevice.pretty"))
pcb.add("Package_TO_SOT_SMD", "SOT-23-5", "U1", "LMV7219M5", 112.5, 109.5, 0)
pcb.add("Potentiometer_SMD", "Potentiometer_Bourns_TC33X_Vertical",
        "RV1", "10k TRIM", 106.0, 111.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.0, 104.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1M", 103.0, 107.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "1M", 111.0, 114.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 117.0, 109.5, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "D1": {"Manufacturer": "ams-OSRAM", "MPN": "BPW34S",
           "Datasheet": "https://ams-osram.com/products/photodetectors/photodiodes/osram-bpw-34-s",
           "Description": "Silicon PIN photodiode, 850 nm peak, SMD"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "LMV7219M5X",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/lmv7219.pdf",
           "Description": "7 ns push-pull comparator, 2.7-5 V, SOT-23-5"},
    "RV1": {"Manufacturer": "Bourns", "MPN": "TC33X-2-103E",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
            "Description": "Threshold-set trimmer, 10k, Bourns TC33X"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "Photoconductive load: photocurrent x 1M = node voltage"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven LIGHT line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the raw analog node brought out for probing"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Comparator supply decoupling"},
})

# --- pad nets --------------------------------------------------------------
# Pad numbers are footprint pad numbers; J1 map is the schematic netlist.
pcb.connect({
    "J1": {
        "1": "LIGHT", "3": "LIGHT_RAW", "9": "GND", "10": "GND",
        "11": "3V3", "12": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "5": "J1_5_NC",
        "6": "J1_6_NC", "7": "J1_7_NC", "8": "J1_8_NC",
    },
    "D1": {"1": "3V3", "2": "LIGHT_NODE"},
    "U1": {"1": "LIGHT_CMP", "2": "GND", "3": "LIGHT_NODE", "4": "LIGHT_TH", "5": "3V3"},
    "RV1": {"1": "3V3", "2": "LIGHT_TH", "3": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "LIGHT_NODE", "2": "GND"},
    "R2": {"1": "LIGHT_CMP", "2": "LIGHT"},
    "R3": {"1": "LIGHT_NODE", "2": "LIGHT_RAW"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine off the connector, a top lane bridging to the right cluster.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.4, 118.6)], 0.4)
pcb.track("3V3", [(101.4, 118.6), (101.4, 101.4)], 0.4)
pcb.track("3V3", [(101.4, 104.5), pcb.pad_xy("D1", "1")], 0.35)
pcb.track("3V3", [(101.4, 110.5), pcb.pad_xy("RV1", "1")], 0.35)
pcb.track("3V3", [(101.4, 101.4), (114.5, 101.4)], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (113.638, 101.4)], 0.35)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (114.5, 105.275), (114.5, 101.4)], 0.35)

# LIGHT: comparator output series R2 down the right margin to PMOD pin 1.
pcb.track("LIGHT", [pcb.pad_xy("R2", "2"), (118.3, 109.5), (118.3, 118.0),
                    pcb.pad_xy("J1", "1")], 0.3)

# LIGHT_RAW: raw analog node series R3 to PMOD pin 3.
pcb.track("LIGHT_RAW", [pcb.pad_xy("R3", "2"), (113.81, 116.6),
                        pcb.pad_xy("J1", "3")], 0.3)

# LIGHT_NODE: photodiode anode fans to the load R1, raw R3 and comparator +in.
pcb.track("LIGHT_NODE", [(109.0, 106.0), (109.0, 110.45)], 0.3)
pcb.track("LIGHT_NODE", [pcb.pad_xy("D1", "2"), (109.0, 106.0)], 0.3)
pcb.track("LIGHT_NODE", [pcb.pad_xy("R1", "1"), (109.0, 108.325)], 0.3)
pcb.track("LIGHT_NODE", [(109.0, 110.45), pcb.pad_xy("U1", "3")], 0.3)
pcb.track("LIGHT_NODE", [pcb.pad_xy("R3", "1"), (110.175, 111.0),
                         (109.0, 110.6), (109.0, 110.45)], 0.3)

# LIGHT_TH: trimmer wiper hops to B.Cu, under the node lanes, up to U1 -in.
th_via_a = pcb.via("LIGHT_TH", 108.2, 112.2)
th_via_b = pcb.via("LIGHT_TH", 114.3, 110.8)
pcb.track("LIGHT_TH", [pcb.pad_xy("RV1", "2"), th_via_a], 0.25)
pcb.track("LIGHT_TH", [th_via_a, (114.3, 112.2), th_via_b], 0.25, B)
pcb.track("LIGHT_TH", [th_via_b, pcb.pad_xy("U1", "4")], 0.25)

# LIGHT_CMP: comparator output hops to B.Cu, out to series R2 top pad.
cmp_via_a = pcb.via("LIGHT_CMP", 111.362, 107.4)
cmp_via_b = pcb.via("LIGHT_CMP", 117.0, 111.2)
pcb.track("LIGHT_CMP", [pcb.pad_xy("U1", "1"), cmp_via_a], 0.25)
pcb.track("LIGHT_CMP", [cmp_via_a, (117.0, 107.4), cmp_via_b], 0.25, B)
pcb.track("LIGHT_CMP", [cmp_via_b, pcb.pad_xy("R2", "1")], 0.25)

# GND: pours on both layers carry the plane; stitch SMD-only pads with a via.
pcb.connect_pad("GND", "R1", "2", [(104.5, 106.675), pcb.via("GND", 104.5, 106.675)], 0.3)
pcb.connect_pad("GND", "RV1", "3", [pcb.via("GND", 102.6, 113.5)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 116.0, 102.4)], 0.3)
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 112.5, 109.5)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-011 LIGHT", 108.5, 117.0, 0.8)
pcb.silk("PIN1", 118.6, 117.4, 0.7)
pcb.silk("D1", 108.0, 101.6, 0.7)
pcb.silk("AXS-011 rev0.1", 110.0, 106.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:LIGHT 3:RAW", 110.0, 108.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("RV1=threshold", 110.0, 109.9, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
