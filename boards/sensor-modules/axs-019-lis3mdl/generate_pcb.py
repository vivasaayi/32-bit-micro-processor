#!/usr/bin/env python3
"""Generate the AXS-019 LIS3MDL magnetometer module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging the
  host socket.
- J1 columns line up with their signal chains: 3V3 x=103.65, GND x=106.19,
  SDA x=108.73, SCL x=111.27, MAG_DRDY x=113.81, MAG_INT x=116.35.
- U1 (LIS3MDL, LGA-12 2x2mm) sits at the top edge. It is a peripheral-pad LGA
  so every net escapes radially; three signals hop to B.Cu to clear crossings.
- I2C mode only: ~CS (pin 10) is tied to 3V3. C1 is the LIS3MDL internal
  regulator cap on the C1 pin; C2/C3 are the Vdd decoupling + bulk.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-019-lis3mdl"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-019 LIS3MDL 3-Axis Magnetometer PMOD Module",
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
    "C1_REG": "/C1_REG",
    "LIS_INT": "/LIS_INT",
    "LIS_DRDY": "/LIS_DRDY",
    "MAG_INT": "/MAG_INT",
    "MAG_DRDY": "/MAG_DRDY",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_LGA", "LGA-12_2x2mm_P0.5mm", "U1", "LIS3MDL", 109.0, 104.5)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.1, 105.25, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 106.4, 108.6, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "1uF 10V X7R", 103.65, 112.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 108.9, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 113.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 108.9, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 113.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 113.81, 112.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 116.35, 112.5, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x1C/0x1E", 116.0, 106.4, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "STMicroelectronics", "MPN": "LIS3MDLTR",
           "Datasheet": "https://www.st.com/resource/en/datasheet/lis3mdl.pdf",
           "Description": "3-axis magnetometer, +/-4 to +/-16 gauss, I2C/SPI"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "C1 internal-regulator capacitor per datasheet"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Vdd/Vdd_IO decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Module bulk decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven DRDY line"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address select: 1-2 SA1 low 0x1C (default), 2-3 SA1 high 0x1E"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "MAG_INT", "3": "MAG_DRDY", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "SCL", "2": "GND", "3": "GND", "4": "C1_REG",
           "5": "3V3", "6": "3V3", "7": "LIS_INT", "8": "LIS_DRDY",
           "9": "ADDR", "10": "3V3", "11": "SDA", "12": "GND"},
    "C1": {"1": "C1_REG", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "LIS_INT", "2": "MAG_INT"},
    "R4": {"1": "LIS_DRDY", "2": "MAG_DRDY"},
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

# 3V3: left spine off the connector, top lane above U1, mid lane below U1.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.6, 118.42), (101.6, 101.0)], 0.4)
pcb.track("3V3", [(101.6, 101.0), (117.8, 101.0)], 0.35)          # top lane
pcb.track("3V3", [(117.8, 101.0), (117.8, 106.4), pcb.pad_xy("JP3", "3")], 0.3)  # to JP3 pin3
pcb.track("3V3", [(110.5, 101.0), (110.5, 103.75), pcb.pad_xy("U1", "10")], 0.3)
# mid lane below U1
pcb.track("3V3", [(101.6, 107.3), (111.5, 107.3)], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (108.75, 107.3)], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "6"), (109.25, 107.3)], 0.3)
pcb.track("3V3", [(108.73, 107.3), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [(111.27, 107.3), pcb.pad_xy("R2", "1")], 0.3)
pcb.track("3V3", [(105.625, 107.3), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("3V3", [(101.6, 111.825), pcb.pad_xy("C3", "1")], 0.3)

# GND: pours carry the plane; stitch each SMD-only pad through a via.
pcb.track("GND", [pcb.pad_xy("U1", "2"), (107.4, 104.25), (107.4, 104.5)], 0.25)
pcb.track("GND", [pcb.pad_xy("U1", "3"), (107.4, 104.75), (107.4, 104.5)], 0.25)
pcb.via("GND", 107.4, 104.5)
pcb.connect_pad("GND", "U1", "12", [(108.65, 103.3), pcb.via("GND", 108.6, 103.0)], 0.25)
pcb.connect_pad("GND", "C1", "2", [(104.5, 104.475), pcb.via("GND", 104.5, 104.475)], 0.25)
pcb.connect_pad("GND", "C2", "2", [(107.0, 108.6), pcb.via("GND", 107.0, 108.6)], 0.25)
pcb.connect_pad("GND", "C3", "2", [(104.3, 113.375), pcb.via("GND", 104.3, 113.375)], 0.25)
pcb.connect_pad("GND", "JP3", "1", [(114.7, 105.6), pcb.via("GND", 114.7, 105.6)], 0.25)

# SCL: U1 left pad escapes up to a via, hops to B.Cu, runs over the top at
# y=101.7, resurfaces at the SCL column below JP2.
scl_via_a = pcb.via("SCL", 107.3, 103.0)
scl_via_b = pcb.via("SCL", 111.27, 116.5)
pcb.track("SCL", [pcb.pad_xy("U1", "1"), (107.6, 103.4), scl_via_a], 0.25)
pcb.track("SCL", [scl_via_a, (107.3, 101.7), (111.27, 101.7), scl_via_b], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL", [scl_via_b, pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# SDA: U1 top pad hops to B.Cu at y=102.3, drops down x=108.0, resurfaces at JP1.
sda_via_a = pcb.via("SDA", 109.3, 102.7)
sda_via_b = pcb.via("SDA", 108.0, 114.25)
pcb.track("SDA", [pcb.pad_xy("U1", "11"), sda_via_a], 0.25)
pcb.track("SDA", [sda_via_a, (109.3, 102.4), (108.0, 102.4), sda_via_b], 0.25, B)
pcb.track("SDA", [sda_via_b, pcb.pad_xy("JP1", "2")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# C1_REG: internal-regulator cap sits just left of U1.
pcb.track("C1_REG", [pcb.pad_xy("U1", "4"), (106.0, 105.25), (106.0, 106.025),
                     pcb.pad_xy("C1", "1")], 0.25)

# ADDR: right pad out to the address jumper, above the R3/R4 verticals.
pcb.track("ADDR", [pcb.pad_xy("U1", "9"), (110.5, 104.25), (116.0, 104.25),
                   (116.0, 106.4), pcb.pad_xy("JP3", "2")], 0.25)

# DRDY: F.Cu down its own column to R4. INT drops below the DRDY lane, hops to
# B.Cu to clear the DRDY vertical, then climbs to R3.
pcb.track("LIS_DRDY", [pcb.pad_xy("U1", "8"), (110.5, 104.75), (113.81, 104.75),
                       pcb.pad_xy("R4", "1")], 0.25)
int_via_a = pcb.via("LIS_INT", 113.0, 106.4)
int_via_b = pcb.via("LIS_INT", 116.35, 109.5)
pcb.track("LIS_INT", [pcb.pad_xy("U1", "7"), (110.6, 105.25), (110.6, 106.4),
                      int_via_a], 0.25)
pcb.track("LIS_INT", [int_via_a, (113.0, 109.5), int_via_b], 0.25, B)
pcb.track("LIS_INT", [int_via_b, pcb.pad_xy("R3", "1")], 0.25)

# Series-protected returns drop straight into their connector columns.
pcb.track("MAG_DRDY", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "3")], 0.25)
pcb.track("MAG_INT", [pcb.pad_xy("R3", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-019 LIS3MDL", 109.0, 116.0, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-019 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x1C/0x1E", 110.0, 109.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("MAG COMPASS", 110.0, 111.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
