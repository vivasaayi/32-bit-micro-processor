#!/usr/bin/env python3
"""Generate the AXC-006 ATECC608B crypto element PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket. J1 carries 3.3 V logic only.
- ATECC608B SOIC-8 at the top edge, away from connector heat, with its 100nF
  decoupling cap hugging the VCC pin. The two I2C pull-up chains (R + solder
  jumper) drop straight down the SDA / SCL connector columns so cutting a
  jumper cleanly removes a pull-up when the module is chained.
- GND pours on both copper layers; SMD-only GND pads stitch to the plane
  through vias. SCL hops to B.Cu to duck under the SDA lane.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-006-crypto"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-006 ATECC608B Crypto Element PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_1_NC": "unconnected-(U1-NC-Pad1)",
    "U1_2_NC": "unconnected-(U1-NC-Pad2)",
    "U1_3_NC": "unconnected-(U1-NC-Pad3)",
    "U1_7_NC": "unconnected-(U1-NC-Pad7)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm",
        "U1", "ATECC608B-SSHDA-T", 110.0, 105.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R",
        104.4, 105.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 110.0, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 113.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 113.6, 270)

pcb.outline()

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "5": "SCL", "6": "SCL", "7": "SDA", "8": "SDA",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
        "1": "J1_1_NC", "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC",
    },
    "U1": {"1": "U1_1_NC", "2": "U1_2_NC", "3": "U1_3_NC", "4": "GND",
           "5": "SDA", "6": "SCL", "7": "U1_7_NC", "8": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
})

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
ATECC_DATASHEET = (
    "https://ww1.microchip.com/downloads/aemDocuments/documents/SCBU/"
    "ProductDocuments/DataSheets/ATECC608B-CryptoAuthentication-Device-Summary-Data-Sheet-DS40002239.pdf"
)
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "ATECC608B-SSHDA-T",
           "Datasheet": ATECC_DATASHEET,
           "Description": "CryptoAuthentication secure element, ECC P-256, I2C, SOIC-8"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.gnd_zones()

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left-margin spine from the connector, a top lane above U1 to VCC, a
# C1 decoupling tap, and the pull-up common rail feeding R1/R2.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.0, 116.7), (102.0, 101.4)], 0.35)
pcb.track("3V3", [(102.0, 104.225), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(102.0, 101.4), (112.475, 101.4), pcb.pad_xy("U1", "8")], 0.35)
pcb.track("3V3", [(102.0, 109.175), pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1")], 0.35)

# GND: pours on both layers carry the plane; stitch the SMD-only pads through
# vias. J1's through-hole GND pads tie to the pour directly.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 104.4, 106.6)], 0.3)
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 106.4, 108.0)], 0.3)

# SDA: sensor pad ducks to B.Cu, runs under the R/JP columns to the SDA
# connector column, resurfaces below the jumper, and drops into J1.
sda_via_a = pcb.via("SDA", 112.475, 108.0)
sda_via_b = pcb.via("SDA", 108.73, 116.5)
pcb.track("SDA", [pcb.pad_xy("U1", "5"), sda_via_a], 0.25)
pcb.track("SDA", [sda_via_a, (112.475, 116.5), sda_via_b], 0.25, B)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), sda_via_b, pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: right-margin lane from U1 down to the SCL connector column, staying on
# F.Cu clear of the SDA B.Cu hop.
pcb.track("SCL", [pcb.pad_xy("U1", "6"), (114.5, 105.635), (114.5, 116.0),
                  (111.27, 116.0)], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (111.27, 116.0), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXC-006 CRYPTO", 110.0, 100.9, 0.9)
pcb.silk("ATECC608B I2C 0x60", 110.0, 111.9, 0.8)
pcb.silk("PIN1", 118.5, 116.8, 0.8)
pcb.silk("AXC-006 rev0.1", 110.0, 106.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1:SDA JP2:SCL PU", 110.0, 107.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("Wake: SDA low >60us", 110.0, 109.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
