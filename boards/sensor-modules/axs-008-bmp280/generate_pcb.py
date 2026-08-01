#!/usr/bin/env python3
"""Generate the AXS-008 BMP280 module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket (exactly like axs-007-sht31).
- BMP280 (LGA-8) at the top edge, away from connector heat. Support columns are
  aligned with their PMOD pad x positions so the pull-up chains drop straight
  into the connector: SDA column x=108.73, SCL column x=111.27.
- GND pours on both layers; SMD-only GND pads stitch to the pour with vias.
  I2C data lines hop to B.Cu where they need to cross.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-008-bmp280"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-008 BMP280 Barometric Pressure PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "ADDR": "/ADDR",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_LGA", "Bosch_LGA-8_2x2.5mm_P0.65mm_ClockwisePinNumbering",
        "U1", "BMP280", 110.0, 104.0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.6, 103.6, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 104.6, 107.6, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 108.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 108.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 112.4, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 112.4, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x76/0x77", 115.4, 104.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Bosch Sensortec", "MPN": "BMP280",
           "Datasheet": "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp280-ds001.pdf",
           "Description": "Absolute barometric pressure and temperature sensor, 300-1100 hPa, I2C/SPI"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDDIO decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address select: 1-2 SDO low 0x76 (default), 2-3 SDO high 0x77"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    # BMP280: 1 GND, 2 CSB(=3V3), 3 SDI(=SDA), 4 SCK(=SCL), 5 SDO(=ADDR),
    # 6 VDDIO(=3V3), 7 GND, 8 VDD(=3V3).
    "U1": {"1": "GND", "2": "3V3", "3": "SDA", "4": "SCL",
           "5": "ADDR", "6": "3V3", "7": "GND", "8": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "ADDR", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine from the connector, top rail, and a mid sub-rail for R/U taps.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (103.0, 117.5), (103.0, 101.0)], 0.4)
pcb.track("3V3", [(103.0, 101.0), (115.4, 101.0)], 0.35)          # top rail
pcb.track("3V3", [(115.4, 101.0), pcb.pad_xy("JP3", "3")], 0.3)   # -> JP3.3
pcb.track("3V3", [(103.0, 104.375), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(103.0, 108.375), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("3V3", [(109.675, 101.0), pcb.pad_xy("U1", "2")], 0.25)  # U1.2 escape
pcb.track("3V3", [(103.0, 107.775), (111.27, 107.775)], 0.3)      # sub-rail R1.1/R2.1
pcb.track("3V3", [pcb.pad_xy("U1", "8"), (109.025, 105.8), (108.0, 105.8), (108.0, 107.775)], 0.25)
pcb.track("3V3", [pcb.pad_xy("U1", "6"), (110.325, 105.8), (110.325, 107.775)], 0.25)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "1", [pcb.via("GND", 109.025, 102.3)], 0.25)
pcb.connect_pad("GND", "U1", "7", [pcb.via("GND", 109.675, 105.7)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.6, 102.825)], 0.25)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 105.6, 106.825)], 0.25)
pcb.connect_pad("GND", "JP3", "1", [pcb.via("GND", 116.2, 105.3)], 0.25)

# SDA: U1.3 hops to B.Cu, runs down under the passives to the SDA column.
pcb.track("SDA", [pcb.pad_xy("U1", "3"), pcb.via("SDA", 110.325, 101.9)], 0.2)
pcb.track("SDA", [(110.325, 101.9), (110.325, 106.5), (108.73, 106.5), (108.73, 113.6)], 0.25, B)
pcb.via("SDA", 108.73, 113.6)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), (108.73, 113.6), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: U1.4 hops to B.Cu, mirrors SDA into the SCL column.
pcb.track("SCL", [pcb.pad_xy("U1", "4"), pcb.via("SCL", 110.975, 102.5)], 0.2)
pcb.track("SCL", [(110.975, 102.5), (110.975, 106.8), (111.27, 106.8), (111.27, 113.6)], 0.25, B)
pcb.via("SCL", 111.27, 113.6)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (111.27, 113.6), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# ADDR: sensor SDO down and across on F.Cu to the address jumper.
pcb.track("ADDR", [pcb.pad_xy("U1", "5"), (110.975, 105.8), (114.2, 105.8),
                   (114.2, 104.0), pcb.pad_xy("JP3", "2")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-008 BMP280", 110.0, 115.7, 0.9)
pcb.silk("PRESSURE", 110.0, 117.1, 0.8)
pcb.silk("PIN1", 118.6, 116.6, 0.8)
pcb.silk("AXS-008 rev0.1", 110.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x76/0x77", 110.0, 111.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
