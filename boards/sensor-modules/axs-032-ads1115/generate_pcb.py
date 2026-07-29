#!/usr/bin/env python3
"""Generate the AXS-032 ADS1115 module PCB (32 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(132,130); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging
  toward the host socket.
- ADS1115 U1 (TSSOP-10) sits mid-board. Analog inputs AIN0..3 route left to the
  J2 breadboard header on the left edge, away from the digital I2C traffic that
  exits bottom-right into the connector.
- Pull-ups, address jumper and decoupling live along the top; GND pours on both
  layers carry GND with via stitching for SMD-only pads.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-032-ads1115"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-032 ADS1115 16-Bit Precision ADC PMOD Module",
    rev="0.1-layout",
    size=(34.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "ADDR": "/ADDR",
    "ADC_RDY_RAW": "/ADC_RDY_RAW",
    "ADC_RDY": "/ADC_RDY",
    "AIN0": "/AIN0",
    "AIN1": "/AIN1",
    "AIN2": "/AIN2",
    "AIN3": "/AIN3",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.0, 123.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "TSSOP-10_3x3mm_P0.5mm", "U1", "ADS1115", 114.0, 112.0, 180)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x05_P2.54mm_Vertical",
        "J2", "ANALOG IN", 131.0, 112.0, 0, hide_reference=False)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 105.0, 103.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 109.0, 103.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 122.0, 109.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 126.0, 109.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 109.0, 108.5, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 105.0, 105.8, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 109.0, 105.8, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x48/0x49", 120.0, 117.5, 0)

pcb.connect({
    "J1": {
        "1": "ADC_RDY", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "ADDR", "2": "ADC_RDY_RAW", "3": "GND", "4": "AIN0", "5": "AIN1",
           "6": "AIN2", "7": "AIN3", "8": "3V3", "9": "SDA", "10": "SCL"},
    "J2": {"1": "AIN0", "2": "AIN1", "3": "AIN2", "4": "AIN3", "5": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "ADC_RDY_RAW"},
    "R4": {"1": "ADC_RDY_RAW", "2": "ADC_RDY"},
    "C1": {"1": "3V3", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "ADDR", "3": "3V3"},
})

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Description": "Analog input header: AIN0-AIN3 and GND reference"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ADS1115IDGSR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/ads1115.pdf",
           "Description": "16-bit 4-channel sigma-delta ADC with PGA and comparator"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "ALERT/RDY open-drain pull-up"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven ALERT/RDY line"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address select: 1-2 ADDR to GND 0x48 (default), 2-3 ADDR to VDD 0x49"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
pad = pcb.pad_xy


def v45(net, x, y):
    return pcb.via(net, x, y, 0.45, 0.25)


# 3V3: bottom power pins, up the left rail to the top spine feeding R1/R2/C1/U1,
# a B.Cu top rail out to R3, and a short B hop down to the address jumper.
pcb.track("3V3", [pad("J1", "11"), pad("J1", "12")], 0.5)
pcb.track("3V3", [pad("J1", "11"), (102.3, 121.0), (102.3, 101.8), (104.175, 101.8)], 0.4)
pcb.track("3V3", [(104.175, 101.8), (108.175, 101.8)], 0.35)
pcb.track("3V3", [(104.175, 101.8), pad("R1", "1")], 0.35)
pcb.track("3V3", [(108.175, 101.8), pad("R2", "1")], 0.35)
pcb.track("3V3", [(107.0, 101.8), (107.0, 108.5), pad("C1", "1")], 0.35)
# C1.1 -> U1.8 (VDD): come straight in at pad level (y=112) in the lane between
# the AIN3 and SDA escapes, then up C1's east side.
pcb.track("3V3", [pad("C1", "1"), (108.225, 109.0), (109.0, 109.0), (109.0, 112.0), pad("U1", "8")], 0.25)
# B.Cu top rail out to R3.1
pcb.track("3V3", [(108.0, 101.8), (108.0, 101.5)], 0.35)
pcb.via("3V3", 108.0, 101.5)
pcb.track("3V3", [(108.0, 101.5), (121.175, 101.5)], 0.35, B)
pcb.via("3V3", 121.175, 101.5)
pcb.track("3V3", [(121.175, 101.5), pad("R3", "1")], 0.35)
# R3.1 -> JP3.3, ducking to B.Cu (north of AIN0) across the analog fan-out.
pcb.track("3V3", [pad("R3", "1"), (121.175, 110.8), (122.9, 110.8)], 0.3)
v45("3V3", 122.9, 110.8)
pcb.track("3V3", [(122.9, 110.8), (122.9, 114.6)], 0.3, B)
v45("3V3", 122.9, 114.6)
pcb.track("3V3", [(122.9, 114.6), (122.9, 117.5), pad("JP3", "3")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "3", [(119.0, 112.0)], 0.3)
v45("GND", 119.0, 112.0)
pcb.connect_pad("GND", "C1", "2", [(109.775, 107.3)], 0.3)
pcb.via("GND", 109.775, 107.3)
pcb.connect_pad("GND", "JP3", "1", [(118.7, 118.8)], 0.3)
pcb.via("GND", 118.7, 118.8)

# SDA: chip pin straight down to J1.8; the pull-up jumper joins J1.7 on B.Cu.
pcb.track("SDA", [pad("U1", "9"), (110.0, 112.5), (110.0, 124.0), pad("J1", "8")], 0.25)
pcb.track("SDA", [pad("J1", "7"), pad("J1", "8")], 0.25)
pcb.track("SDA", [pad("JP1", "2"), (105.65, 107.0)], 0.25)
pcb.via("SDA", 105.65, 107.0)
pcb.track("SDA", [(105.65, 107.0), (105.65, 121.0), pad("J1", "7")], 0.25, B)

# SCL: chip pin straight down to J1.6; pull-up jumper joins J1.5 on B.Cu.
pcb.track("SCL", [pad("U1", "10"), (111.9, 113.0), (111.9, 124.0), pad("J1", "6")], 0.25)
pcb.track("SCL", [pad("J1", "5"), pad("J1", "6")], 0.25)
pcb.track("SCL", [pad("JP2", "2"), (108.9, 107.0)], 0.25)
pcb.via("SCL", 108.9, 107.0)
pcb.track("SCL", [(108.9, 107.0), (108.9, 121.0), pad("J1", "5")], 0.25, B)

# Pull-up taps.
pcb.track("SDA_PU", [pad("R1", "2"), pad("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pad("R2", "2"), pad("JP2", "1")], 0.25)

# ADDR: chip pin south-east into the address jumper centre pad.
pcb.track("ADDR", [pad("U1", "1"), (118.0, 114.0), (120.0, 116.0), pad("JP3", "2")], 0.25)

# ADC_RDY_RAW: chip ALERT pin ducks to B.Cu, climbs the north rail to R3.2/R4.1.
pcb.track("ADC_RDY_RAW", [pad("U1", "2"), (116.95, 112.5), (117.5, 112.8)], 0.25)
v45("ADC_RDY_RAW", 117.5, 112.8)
pcb.track("ADC_RDY_RAW", [(117.5, 112.8), (117.5, 107.5), (125.175, 107.5)], 0.25, B)
pcb.via("ADC_RDY_RAW", 122.825, 107.5)
pcb.track("ADC_RDY_RAW", [(122.825, 107.5), pad("R3", "2")], 0.25)
pcb.via("ADC_RDY_RAW", 125.175, 107.5)
pcb.track("ADC_RDY_RAW", [(125.175, 107.5), pad("R4", "1")], 0.25)

# ADC_RDY: series resistor out along the far-east margin (east of J2) on B.Cu,
# then back west under J2 to J1.1.
pcb.track("ADC_RDY", [pad("R4", "2"), (132.5, 109.0)], 0.25)
pcb.via("ADC_RDY", 132.5, 109.0)
pcb.track("ADC_RDY", [(132.5, 109.0), (132.5, 123.5), (117.0, 123.5), pad("J1", "1")], 0.25, B)

# AIN0 (F) straight to J2.1; AIN1 hops to B once to cross AIN0 then runs to J2.2.
pcb.track("AIN0", [pad("U1", "4"), (122.0, 111.5), (130.0, 111.9), pad("J2", "1")], 0.25)
pcb.track("AIN1", [pad("U1", "5"), (120.0, 111.0)], 0.25)
v45("AIN1", 120.0, 111.0)
pcb.track("AIN1", [(120.0, 111.0), (122.0, 113.0)], 0.25, B)
v45("AIN1", 122.0, 113.0)
pcb.track("AIN1", [(122.0, 113.0), (130.0, 114.3), pad("J2", "2")], 0.25)

# AIN2 / AIN3: escape the top-left corner to B.Cu, run south of the chip, east
# under the digital traffic, up to J2.3 / J2.4.
pcb.track("AIN2", [pad("U1", "6"), (110.8, 110.2)], 0.25)
v45("AIN2", 110.8, 110.2)
pcb.track("AIN2", [(110.8, 110.2), (110.8, 115.5), (126.5, 115.5), (126.5, 117.08), pad("J2", "3")], 0.25, B)
pcb.track("AIN3", [pad("U1", "7"), (110.6, 111.5), (110.2, 110.6)], 0.25)
v45("AIN3", 110.2, 110.6)
pcb.track("AIN3", [(110.2, 110.6), (110.2, 116.1), (125.0, 116.1), (125.0, 119.62), pad("J2", "4")], 0.25, B)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-032 ADS1115 16-BIT ADC", 114.0, 102.0, 0.9)
pcb.silk("ANALOG IN", 128.5, 108.0, 0.8)
pcb.silk("PIN1", 120.3, 122.0, 0.8)
pcb.silk("AXS-032 rev0.1", 114.0, 120.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP3: 1-2=0x48  2-3=0x49", 114.0, 121.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
