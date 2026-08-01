#!/usr/bin/env python3
"""Generate the AXS-020 TLV493D module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging
  toward the host socket.
- TLV493D (U1, SOT-23-6) at the top centre so a diametral magnet on a shaft
  can sit above the package. C1 decoupling to the left, close to VDD/GND.
- Connector columns: SCL x=111.27 (J1 pads 5/6), SDA x=108.73 (pads 7/8),
  GND x=106.19 (pads 9/10), 3V3 x=103.65 (pads 11/12). The pull-up chains
  drop straight into their columns (R2/JP2 -> SCL, R1/JP1 -> SDA).
- U1's I2C pins are mirrored relative to the connector columns (SCL on the
  left pin, SDA on the right pin), so SDA takes a B.Cu lane to cross under
  SCL; SCL stays on F.Cu skirting to the right of R2. GND pours on both
  layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-020-tlv493d"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-020 TLV493D 3D Hall-Effect Sensor PMOD Module",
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
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U1", "TLV493D", 110.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 104.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 109.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 109.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 113.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 113.5, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Infineon", "MPN": "TLV493D-A1B6 HTSA1",
           "Datasheet": "https://www.infineon.com/dgdl/Infineon-TLV493D-A1B6-DataSheet-v01_10-EN.pdf",
           "Description": "Low-power 3D magnetic (hall) sensor, +/-130 mT, I2C, SOT-23-6"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling close to U1"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers == schematic connector pin numbers. Pins 1-4 are NC; the
# I2C/power pins double up across the two connector rows (Type 6 extended).
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC",
        "5": "SCL", "6": "SCL", "7": "SDA", "8": "SDA",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "U1": {"1": "SCL", "2": "GND", "3": "GND", "4": "3V3", "5": "GND", "6": "SDA"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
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

# 3V3: left spine from the connector, taps to C1, the pull-ups, and U1 VDD.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.0, 117.0), (102.0, 103.0)], 0.35)
pcb.track("3V3", [(102.0, 104.775), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(102.0, 108.675), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R2", "1"), (111.27, 106.0), pcb.pad_xy("U1", "4")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.track("GND", [pcb.pad_xy("U1", "2"), pcb.pad_xy("U1", "3")], 0.25)
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 108.862, 106.2)], 0.25)
pcb.track("GND", [pcb.pad_xy("U1", "5"), (110.0, 104.0), pcb.via("GND", 110.0, 105.8)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 106.0, 101.8)], 0.3)

# SDA: U1 right pin drops to B.Cu, crosses under SCL, up the left lane into
# the SDA column; the pull-up jumper and both connector rows join at J1.7.
sda_via = pcb.via("SDA", 111.138, 102.4)
pcb.track("SDA", [pcb.pad_xy("U1", "6"), sda_via], 0.25)
pcb.track("SDA", [sda_via, (107.0, 102.4), (107.0, 116.5), (108.73, 116.5),
                  pcb.pad_xy("J1", "7")], 0.25, B)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: U1 left pin skirts up and to the right of R2 on F.Cu, into JP2 and the
# SCL column.
pcb.track("SCL", [pcb.pad_xy("U1", "1"), (108.862, 101.6), (112.6, 101.6),
                  (112.6, 113.6), pcb.pad_xy("JP2", "2")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-020 TLV493D 3D", 110.0, 116.0, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-020 rev0.1", 110.0, 108.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x5E  SCL/SDA", 110.0, 110.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("magnet above U1", 110.0, 111.9, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
