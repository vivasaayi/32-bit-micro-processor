#!/usr/bin/env python3
"""Generate the AXS-001 Button & Switch Pack module PCB (20 x 40 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Tall 20x40 frame to fit four SMD tactile buttons plus an SPDT slide switch.
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge, the
  odd pad row (PMOD pins 1-6) inboard and the even row overhanging the host.
- SPDT slide SW5 at the top. Four SKQG buttons in a 2x2 grid below it. Each
  button's active-low pull-up (10k to 3V3) and series-protection resistor
  (100R to the PMOD line) sit in the resistor bands above/below their row.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour with
  vias. 3V3 runs up the left spine; button signals route to the connector.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-001-buttons"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-001 Button & Switch Pack PMOD Module",
    rev="0.1-layout",
    size=(20.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "BTN1": "/BTN1",
    "BTN2": "/BTN2",
    "BTN3": "/BTN3",
    "BTN4": "/BTN4",
    "BTN1_N": "/BTN1_N",
    "BTN2_N": "/BTN2_N",
    "BTN3_N": "/BTN3_N",
    "BTN4_N": "/BTN4_N",
    "SLIDE": "/SLIDE",
    "SLIDE_C": "/SLIDE_C",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 133.4, 270, hide_reference=False,
        silk_to_fab=True)

# SPDT slide switch at the top, series resistor to its right.
pcb.add("Button_Switch_SMD", "SW_SPDT_CK_JS102011SAQN",
        "SW5", "SPDT SLIDE", 110.0, 105.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "100R", 117.5, 105.5, 90)

# Four tactile buttons in a 2x2 grid. Columns are aligned with the PMOD button
# pins so each series resistor drops straight to the connector: left column
# (SW3->pin5, SW4->pin7), right column (SW2->pin3, SW1->pin1).
pcb.add("Button_Switch_SMD", "SW_SPST_SKQG_WithoutStem", "SW3", "SKQG 5.2mm", 105.0, 116.0, 0)
pcb.add("Button_Switch_SMD", "SW_SPST_SKQG_WithoutStem", "SW2", "SKQG 5.2mm", 114.5, 116.0, 0)
pcb.add("Button_Switch_SMD", "SW_SPST_SKQG_WithoutStem", "SW4", "SKQG 5.2mm", 105.0, 124.0, 0)
pcb.add("Button_Switch_SMD", "SW_SPST_SKQG_WithoutStem", "SW1", "SKQG 5.2mm", 114.5, 124.0, 0)

# Resistor band above the top button row (SW3 left, SW2 right).
# Each pair: pull-up (10k, pin1=3V3) then series (100R, pin2=BTN).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 103.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "100R", 107.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 112.5, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 116.5, 111.0, 0)

# Resistor band below the bottom button row (SW4 left, SW1 right).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 103.0, 129.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "100R", 107.0, 129.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 112.5, 129.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 116.5, 129.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
ALPS = "https://tech.alpsalpine.com/e/products/detail/SKQGABE010/"
PU = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
      "Description": "Active-low button pull-up"}
SER = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
       "Description": "Series protection on the module-driven button line"}
BTN = {"Manufacturer": "Alps Alpine", "MPN": "SKQGABE010", "Datasheet": ALPS,
       "Description": "Low-profile SMD tactile button"}
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "SW1": BTN, "SW2": BTN, "SW3": BTN, "SW4": BTN,
    "SW5": {"Manufacturer": "C&K", "MPN": "JS102011SAQN",
            "Datasheet": "https://www.ckswitches.com/media/1422/js.pdf",
            "Description": "SPDT slide switch between 3V3 and GND"},
    "R1": PU, "R2": PU, "R3": PU, "R4": PU,
    "R5": SER, "R6": SER, "R7": SER, "R8": SER,
    "R9": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven slide line"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "BTN1", "3": "BTN2", "5": "BTN3", "7": "BTN4", "9": "GND", "11": "3V3",
        "2": "SLIDE", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "SW1": {"1": "BTN1_N", "2": "GND"},
    "SW2": {"1": "BTN2_N", "2": "GND"},
    "SW3": {"1": "BTN3_N", "2": "GND"},
    "SW4": {"1": "BTN4_N", "2": "GND"},
    "SW5": {"1": "3V3", "2": "SLIDE_C", "3": "GND", "": "GND"},
    "R1": {"1": "3V3", "2": "BTN1_N"},
    "R2": {"1": "3V3", "2": "BTN2_N"},
    "R3": {"1": "3V3", "2": "BTN3_N"},
    "R4": {"1": "3V3", "2": "BTN4_N"},
    "R5": {"1": "BTN1_N", "2": "BTN1"},
    "R6": {"1": "BTN2_N", "2": "BTN2"},
    "R7": {"1": "BTN3_N", "2": "BTN3"},
    "R8": {"1": "BTN4_N", "2": "BTN4"},
    "R9": {"1": "SLIDE_C", "2": "SLIDE"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: B.Cu spine up the left margin (clears the F.Cu button pads and holds the
# 0.5 mm edge clearance), with two B.Cu branches that tap up to F.Cu at each
# pull-up pin1 and the slide switch. Header pins 11/12 anchor the spine.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.0, 132.0), (101.0, 108.0)], 0.35, B)
pcb.track("3V3", [(101.0, 109.5), (111.675, 109.5)], 0.35, B)   # top branch
pcb.track("3V3", [(101.0, 127.5), (111.675, 127.5)], 0.35, B)   # bottom branch
for ref, pin, bx, by in [("R3", "1", 102.175, 109.5), ("R2", "1", 111.675, 109.5),
                         ("R4", "1", 102.175, 127.5), ("R1", "1", 111.675, 127.5)]:
    v = pcb.via("3V3", bx, by)
    pcb.track("3V3", [v, pcb.pad_xy(ref, pin)], 0.3)
sw5_via = pcb.via("3V3", 107.5, 109.5)
pcb.track("3V3", [sw5_via, pcb.pad_xy("SW5", "1")], 0.3)

# BTN_N button nodes: each ties its switch pad1, pull-up pad2, series pad1.
pcb.track("BTN3_N", [pcb.pad_xy("R3", "2"), pcb.pad_xy("R7", "1")], 0.25)
pcb.track("BTN3_N", [pcb.pad_xy("R7", "1"), (106.175, 114.15)], 0.25)
pcb.track("BTN3_N", [(101.9, 114.15), (108.1, 114.15)], 0.25)

pcb.track("BTN2_N", [pcb.pad_xy("R2", "2"), pcb.pad_xy("R6", "1")], 0.25)
pcb.track("BTN2_N", [pcb.pad_xy("R6", "1"), (115.675, 114.15)], 0.25)
pcb.track("BTN2_N", [(111.4, 114.15), (117.6, 114.15)], 0.25)

# SW4/SW1 verticals run up the switch centre strip (the SKQG keeps out the
# pad-side regions, only x within +-1 mm of centre is routable).
pcb.track("BTN4_N", [pcb.pad_xy("R4", "2"), pcb.pad_xy("R8", "1")], 0.25)
pcb.track("BTN4_N", [(105.0, 129.0), (105.0, 122.15)], 0.25)
pcb.track("BTN4_N", [(101.9, 122.15), (108.1, 122.15)], 0.25)

pcb.track("BTN1_N", [pcb.pad_xy("R1", "2"), pcb.pad_xy("R5", "1")], 0.25)
pcb.track("BTN1_N", [(114.5, 129.0), (114.5, 122.15)], 0.25)
pcb.track("BTN1_N", [(111.4, 122.15), (117.6, 122.15)], 0.25)

# BTN button lines to the connector.
# BTN3: F.Cu down the inter-column corridor to pin5.
pcb.track("BTN3", [pcb.pad_xy("R7", "2"), (109.75, 111.0), (109.75, 131.0),
                   (111.27, 131.0), pcb.pad_xy("J1", "5")], 0.25)
# BTN1: F.Cu short drop to pin1.
pcb.track("BTN1", [pcb.pad_xy("R5", "2"), (117.325, 131.0), (116.35, 131.0),
                   pcb.pad_xy("J1", "1")], 0.25)
# BTN4: F.Cu short drop to pin7.
pcb.track("BTN4", [pcb.pad_xy("R8", "2"), (107.825, 131.0), (108.73, 131.0),
                   pcb.pad_xy("J1", "7")], 0.25)
# BTN2: B.Cu down the right margin to pin3 (clears the F.Cu drops).
btn2_via = pcb.via("BTN2", 117.325, 112.5)
pcb.track("BTN2", [pcb.pad_xy("R6", "2"), btn2_via], 0.25)
pcb.track("BTN2", [btn2_via, (117.325, 131.0), (113.81, 131.0),
                   pcb.pad_xy("J1", "3")], 0.25, B)

# SLIDE chain: SW5 wiper -> R9 -> connector pin2.
# SLIDE_C: F.Cu stub down from the wiper, B.Cu hop across to R9 pin1.
slc_via_a = pcb.via("SLIDE_C", 110.0, 108.0)
slc_via_b = pcb.via("SLIDE_C", 117.5, 108.0)
pcb.track("SLIDE_C", [pcb.pad_xy("SW5", "2"), slc_via_a], 0.25)
pcb.track("SLIDE_C", [slc_via_a, slc_via_b], 0.25, B)
pcb.track("SLIDE_C", [slc_via_b, pcb.pad_xy("R9", "1")], 0.25)
# SLIDE: R9 pin2 -> B.Cu down the right margin -> connector pin2 (even row).
sl_via = pcb.via("SLIDE", 118.7, 104.675)
pcb.track("SLIDE", [pcb.pad_xy("R9", "2"), sl_via], 0.25)
pcb.track("SLIDE", [sl_via, (118.7, 135.94), pcb.pad_xy("J1", "2")], 0.25, B)

# GND: pours carry the plane; stitch each SMD-only GND cluster to the B.Cu
# pour with a via so no island is left floating.
pcb.via("GND", 105.0, 117.85)
pcb.via("GND", 114.5, 117.85)
pcb.via("GND", 103.5, 125.85)
pcb.via("GND", 113.0, 125.85)
pcb.via("GND", 114.5, 105.5)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXS-001 BUTTONS", 110.0, 100.4, 0.9)
pcb.silk("PIN1", 118.6, 132.0, 0.7)
pcb.silk("SW4", 105.0, 120.0, 0.7)
pcb.silk("SW3", 105.0, 112.9, 0.7)
pcb.silk("SW1", 114.5, 120.0, 0.7)
pcb.silk("SW2", 114.5, 112.9, 0.7)
pcb.silk("SLIDE", 110.0, 110.6, 0.7)
pcb.silk("AXS-001 rev0.1", 110.0, 121.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1-4 BTN  7 SLIDE", 110.0, 123.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
