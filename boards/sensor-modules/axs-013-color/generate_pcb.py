#!/usr/bin/env python3
"""Generate the AXS-013 APDS-9251 RGB+IR colour-sensor module PCB (20 x 25 mm).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (mirrors the axs-007 SHT31 gold template):
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging.
- The APDS-9251 (LGA-8) sits at the top edge, away from connector heat, with a
  clear optical aperture. Decoupling on the left, I2C pull-up chains dropping
  straight into the connector columns, INT pull-up + series R on the right.
- GND pours on both layers carry GND; SMD-only pads stitch to the pour with a
  via. A few signals hop to B.Cu to resolve crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-013-color"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-013 APDS-9251 RGB+IR Color Sensor PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "CLR_INT": "/CLR_INT",
    "COLOR_INT": "/COLOR_INT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_1_NC": "unconnected-(U1-NC-Pad1)",
    "U1_4_NC": "unconnected-(U1-NC-Pad4)",
    "U1_8_NC": "unconnected-(U1-NC-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("OptoDevice", "Broadcom_LGA-8_2x2mm_P0.5mm",
        "U1", "APDS-9251-001", 110.0, 103.6)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.4, 103.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 107.8, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 107.8, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 111.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 111.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 113.81, 108.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 116.35, 113.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 10V X7R", 104.6, 113.4, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Broadcom", "MPN": "APDS-9251-001",
           "Datasheet": "https://docs.broadcom.com/doc/APDS-9251-001-DS",
           "Description": "Digital RGB + IR color and ambient-light sensor, I2C, interrupt output"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD high-frequency decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "U1 VDD bulk decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the open-drain INT output"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT line"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "COLOR_INT", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "U1_1_NC", "2": "3V3", "3": "GND", "4": "U1_4_NC",
           "5": "SCL", "6": "SDA", "7": "CLR_INT", "8": "U1_8_NC"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "CLR_INT"},
    "R4": {"1": "CLR_INT", "2": "COLOR_INT"},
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

# 3V3: left spine off the connector, a rail below U1 feeding the pull-ups,
# and taps to the two decoupling caps and the sensor VDD pad.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.2, 117.0), (102.2, 102.4)], 0.35)
pcb.track("3V3", [(102.2, 106.975), (113.81, 106.975)], 0.35)   # rail through R1.1/R2.1
pcb.track("3V3", [(113.81, 106.975), pcb.pad_xy("R3", "1")], 0.35)
pcb.track("3V3", [(102.2, 102.825), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(102.2, 114.175), pcb.pad_xy("C2", "1")], 0.3)
# Sensor VDD escapes left and climbs over the top edge into the C1 3V3 pad
# (keeps clear of the GND stitch via and the SDA B.Cu lane below U1).
pcb.track("3V3", [pcb.pad_xy("U1", "2"), (108.0, 103.35), (108.0, 101.5),
                  (104.4, 101.5), pcb.pad_xy("C1", "1")], 0.25)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "3", [(108.4, 103.85), (108.4, 104.9),
                                   pcb.via("GND", 108.4, 104.9)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 104.4, 105.6)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 104.6, 111.5)], 0.3)
pcb.track("GND", [pcb.pad_xy("J1", "9"), pcb.pad_xy("J1", "10")], 0.5)

# SDA: sensor pin ducks onto B.Cu, crosses under U1 to the left column, and
# drops into the connector; the pull-up chain (R1->JP1) meets it at J1.7.
sda_via = pcb.via("SDA", 112.4, 103.85)
pcb.track("SDA", [pcb.pad_xy("U1", "6"), sda_via], 0.25)
pcb.track("SDA", [sda_via, (107.6, 103.85), (107.6, 117.5), pcb.pad_xy("J1", "7")], 0.25, B)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: sensor pin ducks onto B.Cu and drops straight down the SCL column.
scl_via = pcb.via("SCL", 111.7, 104.7)
pcb.track("SCL", [pcb.pad_xy("U1", "5"), scl_via], 0.25)
pcb.track("SCL", [scl_via, (111.7, 106.0), (111.27, 106.5), pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# CLR_INT: sensor INT hops to B.Cu, resurfaces at R3 (pull-up) and runs on to
# the series resistor R4.
int_via_a = pcb.via("CLR_INT", 111.9, 103.0)
int_via_b = pcb.via("CLR_INT", 113.81, 109.8)
pcb.track("CLR_INT", [pcb.pad_xy("U1", "7"), (111.5, 103.35), int_via_a], 0.25)
pcb.track("CLR_INT", [int_via_a, (113.81, 103.0), int_via_b], 0.25, B)
pcb.track("CLR_INT", [int_via_b, pcb.pad_xy("R3", "2")], 0.25)
pcb.track("CLR_INT", [pcb.pad_xy("R3", "2"), (113.81, 111.0), (116.35, 111.0),
                      pcb.pad_xy("R4", "1")], 0.25)

# COLOR_INT: series-protected INT return straight down into PMOD pin 1.
pcb.track("COLOR_INT", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-013 RGB COLOR", 110.0, 116.0, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-013 rev0.1", 110.0, 108.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x52  INT", 110.0, 110.2, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
