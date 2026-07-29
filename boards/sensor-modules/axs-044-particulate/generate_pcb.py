#!/usr/bin/env python3
"""Generate the AXS-044 PMS5003 particulate-matter carrier PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- 40 x 34 mm frame (100,100)-(140,134). PMOD plug J1 on the bottom edge at
  rotation 270, body flush to the edge, mating pins overhanging the host.
- J2 is the PMS5003 mating header (1.27 mm 2x5). Pad N = PMS5003 pin N. It
  sits at the top so the sensor cable clears the board.
- J3 is the external 5 V screw terminal on the right edge (wire entry outward).
  The 5 V rail (EXT_5V) stays local to J2/J3/C1/C2; only 3.3 V logic, GND, and
  the UART/control signals cross to the PMOD plug.
- GND pours on both layers; SMD-only GND pads stitched to the pour with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-044-particulate"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-044 PMS5003 Particulate Matter Carrier PMOD Module",
    rev="0.1-layout",
    size=(40.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "EXT_5V": "/EXT_5V",
    "RESET_N": "/PM_RESET_N",
    "PM_SET": "/PM_SET",
    "PM_TX": "/PM_TX",
    "RXD": "/RXD",
    "TXD": "/TXD",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "J2_6_NC": "unconnected-(J2-Pin_6-Pad6)",
    "J2_8_NC": "unconnected-(J2-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 123.81, 127.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_1.27mm", "PinHeader_2x05_P1.27mm_Horizontal",
        "J2", "PMS5003 (2x5 1.27mm)", 105.0, 104.0, 0, silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 5V IN", 125.5, 108.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 115.0, 123.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 119.0, 123.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 123.0, 123.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 117.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 117.0, 108.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
PLANTOWER = "https://www.plantower.com/en/products_33/74.html"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1.27 mm 2x5 shrouded header matching the PMS5003 cable",
           "PlugIn": "Plantower PMS5003 (5 V supply, 3.3 V logic)",
           "Datasheet": PLANTOWER,
           "Description": "PMS5003 header, pad N = sensor pin N: 1/2 VCC(5V), 3/4 GND, 5 RESET, 7 RX, 9 TX, 10 SET"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the PMS5003: 1 +5V, 2 GND (common with PMOD GND)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven UART TX line (3.3 V logic)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "SET pull-up: sensor runs (normal mode) when the host leaves pin 1 alone"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "RESET pull-up: sensor out of reset when the host leaves pin 7 alone"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "PMS5003 supply decoupling at the header"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Fan start-up bulk reservoir on the 5 V feed"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header pads; PMOD pins 1-6 -> odd pads 1/3/5/7/9/11,
# pins 7-12 -> even pads 2/4/6/8/10/12.
pcb.connect({
    "J1": {
        "1": "PM_SET", "3": "TXD", "5": "RXD", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "RESET_N", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {
        "1": "EXT_5V", "2": "EXT_5V", "3": "GND", "4": "GND", "5": "RESET_N",
        "6": "J2_6_NC", "7": "TXD", "8": "J2_8_NC", "9": "PM_TX", "10": "PM_SET",
    },
    "J3": {"1": "EXT_5V", "2": "GND"},
    "R1": {"1": "PM_TX", "2": "RXD"},
    "R2": {"1": "3V3", "2": "PM_SET"},
    "R3": {"1": "3V3", "2": "RESET_N"},
    "C1": {"1": "EXT_5V", "2": "GND"},
    "C2": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# EXT_5V: 5 V island kept to the top edge, local to J2/J3/C1/C2.
pcb.track("EXT_5V", [pcb.pad_xy("J2", "1"), pcb.pad_xy("J2", "2")], 0.4)
pcb.track("EXT_5V", [pcb.pad_xy("J2", "2"), (107.0, 103.0), (124.5, 103.0)], 0.4)
pcb.track("EXT_5V", [(124.5, 103.0), (125.5, 103.0), pcb.pad_xy("J3", "1")], 0.4)
pcb.track("EXT_5V", [(116.225, 103.0), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("EXT_5V", [pcb.pad_xy("C1", "1"), (116.05, 106.0), pcb.pad_xy("C2", "1")], 0.35)

# GND: pours carry the plane. THT GND pads (J1.9/10, J2.3/4, J3.2) sit in the
# pour on both layers; stitch the SMD-only decoupling grounds through vias.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 118.7, 104.9)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 118.9, 108.9)], 0.3)
pcb.via("GND", 108.0, 118.0)   # F/B plane stitch
pcb.via("GND", 127.0, 122.0)   # F/B plane stitch

# 3V3: from the PMOD plug up to the two pull-up commons on a low B.Cu bus.
v3 = pcb.via("3V3", 111.11, 125.0)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), v3], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [v3, (122.175, 125.0)], 0.4, B)
r2a = pcb.via("3V3", 118.175, 125.0)
r3a = pcb.via("3V3", 122.175, 125.0)
pcb.track("3V3", [r2a, pcb.pad_xy("R2", "1")], 0.35)
pcb.track("3V3", [r3a, pcb.pad_xy("R3", "1")], 0.35)

# The four J2 control/UART signals fan out on staggered B.Cu buses (unique y)
# with F.Cu stubs at each end, so no two same-layer tracks of different nets
# cross. Bus y: RESET_N 111.5, TXD 112.5, PM_TX 113.5, PM_SET 114.5.

# J2 pads are 1.0 mm round at 1.27 mm pitch, so each left-column signal breaks
# out horizontally to its own column (left of the header) before dropping to
# its bus via -- no track ever runs between two adjacent J2 pads.

# RESET_N: J2.5 -> R3 pull-up -> PMOD pin (J1.2, back row, reached from below).
rst_l = pcb.via("RESET_N", 102.6, 111.5)
pcb.track("RESET_N", [pcb.pad_xy("J2", "5"), (102.6, 106.54), rst_l], 0.25)
pcb.track("RESET_N", [rst_l, (125.3, 111.5)], 0.25, B)
rst_r3 = pcb.via("RESET_N", 123.825, 111.5)
pcb.track("RESET_N", [rst_r3, pcb.pad_xy("R3", "2")], 0.25)
rst_j1 = pcb.via("RESET_N", 125.3, 111.5)
pcb.track("RESET_N", [rst_j1, (125.3, 131.0), (123.81, 131.0), pcb.pad_xy("J1", "2")], 0.25)

# TXD: host serial out, J2.7 -> J1.3.
txd_l = pcb.via("TXD", 103.4, 112.5)
pcb.track("TXD", [pcb.pad_xy("J2", "7"), (103.4, 107.81), txd_l], 0.25)
pcb.track("TXD", [txd_l, (121.27, 112.5)], 0.25, B)
txd_r = pcb.via("TXD", 121.27, 112.5)
pcb.track("TXD", [txd_r, pcb.pad_xy("J1", "3")], 0.25)

# PM_TX: sensor serial out -> series R1 (R1.2 continues to RXD/J1.5).
ptx_l = pcb.via("PM_TX", 104.2, 113.5)
pcb.track("PM_TX", [pcb.pad_xy("J2", "9"), (104.2, 109.08), ptx_l], 0.25)
pcb.track("PM_TX", [ptx_l, (114.175, 113.5)], 0.25, B)
ptx_r = pcb.via("PM_TX", 114.175, 113.5)
pcb.track("PM_TX", [ptx_r, pcb.pad_xy("R1", "1")], 0.25)

# PM_SET: J2.10 (right column, bottom pad) drops straight down to its bus.
set_l = pcb.via("PM_SET", 106.27, 114.5)
pcb.track("PM_SET", [pcb.pad_xy("J2", "10"), set_l], 0.25)
pcb.track("PM_SET", [set_l, (123.81, 114.5)], 0.25, B)
set_r2 = pcb.via("PM_SET", 119.825, 114.5)
pcb.track("PM_SET", [set_r2, pcb.pad_xy("R2", "2")], 0.25)
pcb.track("PM_SET", [(123.81, 114.5), (123.81, 126.5)], 0.25, B)
set_j1 = pcb.via("PM_SET", 123.81, 126.5)
pcb.track("PM_SET", [set_j1, pcb.pad_xy("J1", "1")], 0.25)

# RXD: host serial in, R1.2 -> J1.5 (short F.Cu jog under the 3V3 bus).
pcb.track("RXD", [pcb.pad_xy("R1", "2"), (115.825, 126.0), (118.73, 126.0),
                  pcb.pad_xy("J1", "5")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-044 PMS5003 PM", 112.0, 118.5, 0.9)
pcb.silk("PARTICULATE", 112.0, 120.2, 0.9)
pcb.silk("PIN1", 126.2, 126.4, 0.7)
pcb.silk("EXT 5V", 128.0, 104.5, 0.8)
pcb.silk("AXS-044 rev0.1  9600 8N1 UART", 116.0, 121.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("J2: pad N = PMS5003 pin N", 116.0, 116.5, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
