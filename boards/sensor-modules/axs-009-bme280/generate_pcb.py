#!/usr/bin/env python3
"""Generate the AXS-009 BME280 module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body flush to the edge, mating pins overhanging the host.
- BME280 (LGA-8) near the top edge, rotated 180 so SCL/SDA escape toward the
  connector and ADDR escapes upward to the address jumper JP3.
- I2C is a plain 2-wire bus (CSB tied to 3V3 for I2C mode, SDO -> ADDR jumper
  selects 0x76/0x77). Pull-ups R1/R2 with cut jumpers JP1/JP2; C1/C2 decouple
  VDD and VDDIO. GND pours on both layers; SMD-only GND pads stitch via vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-009-bme280"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-009 BME280 Environment Sensor PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "ADDR": "/ADDR",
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
pcb.add("Package_LGA", "Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering",
        "U1", "BME280", 108.0, 104.2, 180)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 103.6, 103.6, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 103.6, 106.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 107.7, 110.4, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 110.6, 110.4, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 107.7, 113.8, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 110.6, 113.8, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x76/0x77", 111.5, 102.4, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Bosch Sensortec", "MPN": "BME280",
           "Datasheet": "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf",
           "Description": "Combined temperature, humidity, and pressure sensor"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDDIO decoupling"},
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
# PMOD map: 1 NC 2 NC 3 SCL 4 SDA 5 GND 6 3V3 / 7 NC 8 NC 9 SCL 10 SDA 11 GND 12 3V3
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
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

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "1", [pcb.via("GND", 110.2, 106.4)], 0.3)
pcb.connect_pad("GND", "U1", "7", [pcb.via("GND", 108.75, 104.25)], 0.25)  # center gap
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 102.7, 104.375)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 102.7, 107.375)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [pcb.via("GND", 111.5, 105.0)], 0.3)

# 3V3: left spine from the connector feeds the caps; a top rail crosses to the
# sensor supply pads (VDD/VDDIO/CSB) and JP3; R pull-ups tap the spine/rail.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.7, 117.5), (101.7, 102.4)], 0.4)
pcb.track("3V3", [(101.7, 102.825), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(101.7, 105.825), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (104.6, 102.825), (104.6, 101.4), (111.5, 101.4)], 0.3)
pcb.track("3V3", [(107.675, 101.4), pcb.pad_xy("U1", "6")], 0.3)
pcb.track("3V3", [(108.975, 101.4), pcb.pad_xy("U1", "8")], 0.3)
pcb.track("3V3", [(111.5, 101.4), pcb.pad_xy("JP3", "3")], 0.3)
# CSB (pad2) escapes down-left to the SDA pull-up node R1.1; R1.1 ties to spine.
pcb.track("3V3", [pcb.pad_xy("U1", "2"), (108.325, 106.5), (107.7, 107.3), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), (107.7, 108.7), (101.7, 108.7)], 0.3)
# R2.1 fed by a right-side branch off the top rail.
pcb.track("3V3", [(111.5, 101.4), (112.9, 101.4), (112.9, 108.7), (110.6, 108.7), pcb.pad_xy("R2", "1")], 0.3)

# SDA: sensor SDI -> short B.Cu hop ducks under the CSB (pad2) stub -> F column
# down to the connector; the pull-up jumper taps the column.
sda_v1 = pcb.via("SDA", 107.7, 106.1)
sda_v2 = pcb.via("SDA", 108.9, 106.9)
pcb.track("SDA", [pcb.pad_xy("U1", "3"), sda_v1], 0.25)
pcb.track("SDA", [sda_v1, sda_v2], 0.25, B)
pcb.track("SDA", [sda_v2, (108.9, 116.5), (108.73, 117.3), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), (108.9, 114.45)], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: sensor SCK drops to B.Cu and runs diagonally to the connector column;
# the pull-up jumper joins on F near the connector.
scl_v = pcb.via("SCL", 106.5, 105.9)
pcb.track("SCL", [pcb.pad_xy("U1", "4"), scl_v], 0.25)
pcb.track("SCL", [scl_v, (110.6, 116.8), (111.27, 117.5), pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (111.27, 115.2), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# ADDR: SDO -> B.Cu lane under the sensor over to the address jumper JP3.
addr_v1 = pcb.via("ADDR", 105.9, 103.175)
addr_v2 = pcb.via("ADDR", 110.6, 102.2)
pcb.track("ADDR", [pcb.pad_xy("U1", "5"), addr_v1], 0.25)
pcb.track("ADDR", [addr_v1, addr_v2], 0.25, B)
pcb.track("ADDR", [addr_v2, pcb.pad_xy("JP3", "2")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-009 BME280 T/RH/P", 107.5, 115.7, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-009 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x76/0x77 JP3", 110.0, 109.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
