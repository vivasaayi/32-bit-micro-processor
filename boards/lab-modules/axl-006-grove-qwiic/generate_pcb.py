#!/usr/bin/env python3
"""Generate the AXL-006 Grove + Qwiic adapter PCB (50 x 40 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Larger frame (100,100)-(150,140): four peripheral sockets need edge access
  plus a central passive cluster, so the default 20x25 mm outline is too small
  (see LAYOUT_REVIEW_NOTES.md).
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge
  exactly like axs-007, carrying 3.3 V logic only.
- Two Qwiic sockets (J2/J3, JST-SH horizontal) sit on the top edge facing off
  the board; two Grove sockets (J4/J5, 2.00 mm vertical headers) sit on the
  left/right edges. The shared I2C bus, pull-up cluster (R3/R4 + JP1/JP2) and
  decoupling (C1/C2) live in the central band; D0/D1 series resistors (R1/R2)
  sit between the GPIO Grove (J5) and the PMOD.
- GND pours on both layers carry GND; SMD/plane-only GND pads stitch to the
  pour through vias. Non-GND nets are hand-routed on F.Cu with B.Cu hops for
  crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-006-grove-qwiic"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-006 Grove + Qwiic Adapter PMOD Module",
    rev="0.1-layout",
    size=(50.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "D0": "/D0",
    "D1": "/D1",
    "G_D0": "/G_D0",
    "G_D1": "/G_D1",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
})

# --- placement -----------------------------------------------------------
JST = "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
GROVE = "PinHeader_1x04_P2.00mm_Vertical"

pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 131.35, 133.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_JST", JST, "J2", "QWIIC 1", 114.0, 105.0, 0, silk_to_fab=True)
pcb.add("Connector_JST", JST, "J3", "QWIIC 2", 133.0, 105.0, 0, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.00mm", GROVE, "J4", "GROVE 1 I2C", 104.0, 113.0, 0)
pcb.add("Connector_PinHeader_2.00mm", GROVE, "J5", "GROVE 2 GPIO", 146.0, 113.0, 0)

pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "4.7k", 119.5, 119.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "4.7k", 119.5, 122.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 122.5, 119.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 122.5, 122.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 140.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 143.0, 124.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.0, 124.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 116.0, 127.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
QWIIC_DS = "https://www.sparkfun.com/qwiic"
GROVE_DS = "https://wiki.seeedstudio.com/Grove_System/"
GROVE_MPN = "TBD: Seeed HY-2.0 4P socket (2.00 mm header is pin-compatible)"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)", "Datasheet": QWIIC_DS,
           "Description": "Qwiic / STEMMA QT socket: 1 GND, 2 3V3, 3 SDA, 4 SCL"},
    "J3": {"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)", "Datasheet": QWIIC_DS,
           "Description": "Qwiic / STEMMA QT socket: 1 GND, 2 3V3, 3 SDA, 4 SCL"},
    "J4": {"Manufacturer": "generic", "MPN": GROVE_MPN, "Datasheet": GROVE_DS,
           "Description": "Grove I2C socket (2.00 mm header stand-in): 1 SCL, 2 SDA, 3 VCC, 4 GND"},
    "J5": {"Manufacturer": "generic", "MPN": GROVE_MPN, "Datasheet": GROVE_DS,
           "Description": "Grove GPIO socket (2.00 mm header stand-in): 1 D0, 2 D1, 3 VCC, 4 GND"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the Grove D0 line (either side may drive)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the Grove D1 line (either side may drive)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Rail decoupling at the sockets"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk for plugged Qwiic/Grove devices (within the 100 mA PMOD budget)"},
    "JP1": {"Description": "Cut when a plugged Qwiic/Grove device already provides SDA pull-up"},
    "JP2": {"Description": "Cut when a plugged Qwiic/Grove device already provides SCL pull-up"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "D0", "4": "D1", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "GND", "2": "3V3", "3": "SDA", "4": "SCL"},
    "J3": {"1": "GND", "2": "3V3", "3": "SDA", "4": "SCL"},
    "J4": {"1": "SCL", "2": "SDA", "3": "3V3", "4": "GND"},
    "J5": {"1": "G_D0", "2": "G_D1", "3": "3V3", "4": "GND"},
    "R1": {"1": "G_D0", "2": "D0"},
    "R2": {"1": "G_D1", "2": "D1"},
    "R3": {"1": "3V3", "2": "SDA_PU"},
    "R4": {"1": "3V3", "2": "SCL_PU"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Layer plan: 3V3 is an F.Cu tree; SDA/SCL run as B.Cu verticals in the centre
# with short F.Cu hops where they must cross each other; GND is carried by the
# pours on both layers with stitch vias for the SMD-only pads.  D0/D1/G_D0/G_D1
# live in an isolated right-hand cluster (J5 + R1/R2 -> PMOD).
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# ---- 3V3 (F.Cu tree) --------------------------------------------------------
# Central vertical spine on the PMOD 3V3 column; it runs through R3.1/R4.1.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [(118.65, 135.96), (118.65, 105.0)], 0.35)
# Up to the two Qwiic 3V3 pads (J2.2 left, J3.2 right; B.Cu buses cross under).
pcb.track("3V3", [(118.65, 105.0), (113.5, 105.0), pcb.pad_xy("J2", "2")], 0.3)
pcb.track("3V3", [(118.65, 105.0), (132.5, 105.0), pcb.pad_xy("J3", "2")], 0.3)
# Horizontal rail at y=117 to the two Grove VCC pads (J4.3 left, J5.3 right).
pcb.track("3V3", [pcb.pad_xy("J4", "3"), (118.65, 117.0), pcb.pad_xy("J5", "3")], 0.35)
# Decoupling caps: reach the 3V3 (left) pads from below, clear of the GND pads.
pcb.track("3V3", [(118.65, 124.0), (118.65, 129.0), (114.0, 129.0),
                  (114.0, 124.0), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(114.0, 127.0), pcb.pad_xy("C2", "1")], 0.3)

# ---- GND (pours + stitch vias for SMD-only pads) ----------------------------
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 118.0, 124.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 118.2, 127.0)], 0.3)
pcb.connect_pad("GND", "J2", "1", [pcb.via("GND", 112.5, 105.0)], 0.3)
pcb.connect_pad("GND", "J3", "1", [pcb.via("GND", 131.5, 106.0)], 0.3)
# Extra pour-to-pour stitches in open copper.
for vx, vy in [(108.0, 110.0), (140.0, 109.0), (109.0, 135.0),
               (138.0, 137.0), (124.0, 131.0), (130.0, 110.0)]:
    pcb.via("GND", vx, vy)

# ---- SDA (B.Cu vertical, x=123.73) ------------------------------------------
pcb.track("SDA", [pcb.pad_xy("J1", "8"), pcb.pad_xy("J1", "7")], 0.25, B)
pcb.track("SDA", [(123.73, 135.96), (123.73, 104.0)], 0.25, B)
# JP1.2 tap.
pcb.via("SDA", 123.73, 119.0)
pcb.track("SDA", [(123.73, 119.0), pcb.pad_xy("JP1", "2")], 0.25)
# Qwiic J2.3 (left) on B.Cu, up to the SMD pad on F.Cu.
pcb.track("SDA", [(123.73, 105.0), (114.5, 105.0)], 0.25, B)
pcb.via("SDA", 114.5, 105.0)
pcb.track("SDA", [(114.5, 105.0), pcb.pad_xy("J2", "3")], 0.25)
# Qwiic J3.3 (right): hop over the SCL vertical on F.Cu, then B.Cu to the pad.
pcb.track("SDA", [(123.73, 104.0), (125.5, 104.0)], 0.25, B)
pcb.via("SDA", 125.5, 104.0)
pcb.track("SDA", [(125.5, 104.0), (127.0, 104.0)], 0.25)   # F.Cu hop over SCL
pcb.via("SDA", 127.0, 104.0)
pcb.track("SDA", [(127.0, 104.0), (133.5, 104.0)], 0.25, B)
pcb.via("SDA", 133.5, 104.0)
pcb.track("SDA", [(133.5, 104.0), pcb.pad_xy("J3", "3")], 0.25)
# Grove J4.2 (far left) on B.Cu.
pcb.track("SDA", [(123.73, 115.0), (108.0, 115.0), pcb.pad_xy("J4", "2")], 0.25, B)

# ---- SCL (B.Cu vertical, x=126.27) ------------------------------------------
pcb.track("SCL", [pcb.pad_xy("J1", "6"), pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [(126.27, 135.96), (126.27, 104.5)], 0.25, B)
# JP2.2 tap (F.Cu stub hops over the SDA vertical).
pcb.via("SCL", 126.27, 122.0)
pcb.track("SCL", [(126.27, 122.0), pcb.pad_xy("JP2", "2")], 0.25)
# Qwiic J2.4 (left): hop over the SDA vertical on F.Cu, run at y=107.
pcb.track("SCL", [(126.27, 107.0), (124.5, 107.0)], 0.25, B)
pcb.via("SCL", 124.5, 107.0)
pcb.track("SCL", [(124.5, 107.0), (123.0, 107.0)], 0.25)   # F.Cu hop over SDA
pcb.via("SCL", 123.0, 107.0)
pcb.track("SCL", [(123.0, 107.0), (115.5, 107.0)], 0.25, B)
pcb.via("SCL", 115.5, 107.0)
pcb.track("SCL", [(115.5, 107.0), pcb.pad_xy("J2", "4")], 0.25)
# Qwiic J3.4 (right) on B.Cu at y=106.
pcb.track("SCL", [(126.27, 106.0), (134.5, 106.0)], 0.25, B)
pcb.via("SCL", 134.5, 106.0)
pcb.track("SCL", [(134.5, 106.0), pcb.pad_xy("J3", "4")], 0.25)
# Grove J4.1 (far left): hop over the SDA vertical on F.Cu, run at y=113.
pcb.track("SCL", [(126.27, 113.0), (124.5, 113.0)], 0.25, B)
pcb.via("SCL", 124.5, 113.0)
pcb.track("SCL", [(124.5, 113.0), (123.0, 113.0)], 0.25)   # F.Cu hop over SDA
pcb.via("SCL", 123.0, 113.0)
pcb.track("SCL", [(123.0, 113.0), (108.0, 113.0), pcb.pad_xy("J4", "1")], 0.25, B)

# ---- pull-up chains (short F.Cu links) --------------------------------------
pcb.track("SDA_PU", [pcb.pad_xy("R3", "2"), pcb.pad_xy("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R4", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# ---- right cluster: D0/D1 (PMOD) + G_D0/G_D1 (Grove GPIO) --------------------
# G_D0: J5.1 -> R1.1 on B.Cu, approaching R1 from the left.
pcb.track("G_D0", [pcb.pad_xy("J5", "1"), (139.0, 113.0), (139.0, 124.825)], 0.25, B)
pcb.via("G_D0", 139.0, 124.825)
pcb.track("G_D0", [(139.0, 124.825), pcb.pad_xy("R1", "1")], 0.25)
# G_D1: J5.2 -> R2.1 on B.Cu, approaching R2 from the right.
pcb.track("G_D1", [pcb.pad_xy("J5", "2"), (145.0, 115.0), (145.0, 124.825)], 0.25, B)
pcb.via("G_D1", 145.0, 124.825)
pcb.track("G_D1", [(145.0, 124.825), pcb.pad_xy("R2", "1")], 0.25)
# D0: R1.2 -> J1.2 on B.Cu, reaching the outer PMOD pin from its right side.
pcb.via("D0", 140.0, 123.175)
pcb.track("D0", [pcb.pad_xy("R1", "2"), (140.0, 123.175), (140.0, 132.0),
                 (132.0, 132.0), (132.0, 135.0), pcb.pad_xy("J1", "2")], 0.25, B)
# D1: R2.2 -> J1.4 on B.Cu, reaching the pad from below to clear J1.3 (NC).
pcb.via("D1", 143.0, 123.175)
pcb.track("D1", [pcb.pad_xy("R2", "2"), (143.0, 123.175), (143.0, 130.0),
                 (129.8, 130.0), (129.8, 137.0), (128.81, 137.0),
                 pcb.pad_xy("J1", "4")], 0.25, B)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXL-006 GROVE+QWIIC", 125.0, 130.5, 0.9)
pcb.silk("QWIIC1", 114.0, 109.5, 0.7)
pcb.silk("QWIIC2", 133.0, 109.5, 0.7)
pcb.silk("GROVE I2C", 104.0, 122.5, 0.7)
pcb.silk("GROVE GPIO", 146.0, 122.5, 0.7)
pcb.silk("3V3 ONLY", 125.0, 116.0, 0.8)
pcb.silk("PIN1", 133.5, 132.0, 0.7)
pcb.silk("AXL-006 rev0.1  I2C+GPIO adapter", 125.0, 108.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
