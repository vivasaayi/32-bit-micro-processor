#!/usr/bin/env python3
"""Generate the AXO-006 SSD1306 OLED carrier PCB (20 x 34 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,134); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket, exactly like axs-007/axs-021.
- J2 is a 1x4 vertical pin socket along the top edge; the 0.96in SSD1306 I2C
  breakout plugs in upright. Socket order 1 GND, 2 VCC(3V3), 3 SCL, 4 SDA.
- The I2C pair runs J1 -> cuttable pull-up jumpers -> J2. R1/R2 (4.7k) pull SDA
  and SCL up to 3V3 through JP1/JP2 so the bus can be shed when chaining. C1
  (100nF) decouples the socket, C2 (10uF 0805) buffers the breakout's charge-
  pump switching current.
- PMOD J1 carries 3.3 V logic only. GND pours on both layers; SMD-only GND pads
  stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-006-oled"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-006 SSD1306 OLED Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 36.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SCL": "/SCL",
    "SDA": "/SDA",
    "SCL_PU": "/SCL_PU",
    "SDA_PU": "/SDA_PU",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 129.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J2", "SSD1306 OLED (GND/VCC/SCL/SDA)", 110.19, 104.0, 90,
        hide_reference=False)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 110.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 106.0, 113.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 106.0, 116.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 106.0, 119.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 123.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 112.8, 123.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x4 2.54 mm pin socket",
           "Datasheet": "https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf",
           "PlugIn": "0.96in SSD1306 128x64 I2C breakout, address 0x3C",
           "Description": "0.96in SSD1306 I2C breakout socket: 1 GND, 2 VCC(3V3), 3 SCL, 4 SDA - VERIFY ORDER"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Decoupling at the OLED socket"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk for the breakout's charge-pump switching current"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# Footprint pad N == schematic symbol Pin_N. Per the J1 label map: Pin1-4 NC,
# Pin5/6 SCL, Pin7/8 SDA, Pin9/10 GND, Pin11/12 3V3.
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC",
        "5": "SCL", "6": "SCL", "7": "SDA", "8": "SDA",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "J2": {"1": "GND", "2": "3V3", "3": "SCL", "4": "SDA"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine off the PMOD power pins, a comb of stubs to the support parts
# on the left half, and a top lane over to the OLED socket. Power widths.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (103.65, 127.0), (102.0, 125.5),
                  (102.0, 106.0)], 0.4)
pcb.track("3V3", [(102.0, 106.0), (112.73, 106.0), pcb.pad_xy("J2", "2")], 0.4)
pcb.track("3V3", [(102.0, 110.0), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(102.0, 113.0), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(102.0, 116.0), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [(102.0, 119.0), pcb.pad_xy("R2", "1")], 0.35)

# GND: both-layer pours carry the plane. THT GND pads (J1 9/10, J2 1) sit in the
# pour; stitch the SMD-only cap GND pads through vias, plus a couple of pour-
# bonding stitches.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 107.7, 110.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 107.9, 113.0)], 0.3)
pcb.via("GND", 117.5, 112.0)
pcb.via("GND", 109.0, 101.5)

# SDA: PMOD -> cuttable pull-up jumper -> B.Cu up-run (ducks under SCL) -> OLED
# socket SDA (a THT pin, so no via needed at the socket).
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), (108.73, 124.5), (109.38, 123.5),
                  pcb.pad_xy("JP1", "2")], 0.25)
sda_via = pcb.via("SDA", 112.5, 120.0)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), (109.38, 122.0), sda_via], 0.25)
pcb.track("SDA", [sda_via, (116.5, 108.0), (117.81, 105.0),
                  pcb.pad_xy("J2", "4")], 0.25, B)

# SDA pull-up: R1 -> JP1 (F.Cu, kept left of the SDA column).
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), (108.0, 116.0), (108.08, 121.0),
                     pcb.pad_xy("JP1", "1")], 0.25)

# SCL: PMOD -> cuttable pull-up jumper -> F.Cu up the right margin -> socket SCL.
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), (111.27, 125.5), (113.45, 125.5),
                  pcb.pad_xy("JP2", "2")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (114.0, 121.0), (114.0, 106.0),
                  (115.27, 104.5), pcb.pad_xy("J2", "3")], 0.25)

# SCL pull-up: R2 -> JP2 on B.Cu (lands from below JP2.1, clear of the SDA
# up-run and SDA F.Cu tap that share this jumper corner).
sclpu_via_a = pcb.via("SCL_PU", 107.4, 119.0)
sclpu_via_b = pcb.via("SCL_PU", 110.5, 123.0)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), sclpu_via_a], 0.25)
pcb.track("SCL_PU", [sclpu_via_a, sclpu_via_b], 0.25, B)
pcb.track("SCL_PU", [sclpu_via_b, pcb.pad_xy("JP2", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-006 OLED I2C", 110.0, 100.9, 0.9)
pcb.silk("1:GND 2:VCC 3:SCL 4:SDA", 110.0, 107.0, 0.7)
pcb.silk("VERIFY BREAKOUT ORDER", 110.0, 108.3, 0.7)
pcb.silk("PIN1", 118.7, 128.0, 0.8)
pcb.silk("AXO-006 rev0.1", 110.0, 116.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SSD1306 0x3C", 110.0, 118.3, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("cut JP1/JP2 to chain", 110.0, 120.1, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
