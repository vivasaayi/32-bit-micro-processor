#!/usr/bin/env python3
"""Generate the AXS-023 VL53L1X time-of-flight ranger PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body flush to the edge, mating pins overhanging the host socket.
- VL53L1X optical LGA-12 (U1) at the top edge with its window clear of copper;
  AVDD decoupling (C1) and the VCSEL bulk reservoir (C2, 0805) hug the sensor.
- Pull-up / jumper / series chains drop straight into their connector columns:
  SDA x=108.73, SCL x=111.27, XSHUT x=113.81, INT x=116.35. Power on the left.
- GND pours on both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-023-vl53l1x"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-023 VL53L1X Time-of-Flight Ranger PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "XSHUT": "/XSHUT",
    "TOF_INT": "/TOF_INT",
    "TOF_INT_RAW": "/TOF_INT_RAW",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_8_NC": "unconnected-(U1-DNC-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor_Distance", "ST_VL53L1x", "U1", "VL53L1CXV0FY1", 110.0, 104.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 108.2, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "4.7uF 10V X5R", 104.0, 104.9, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 110.0, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 113.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 113.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 113.81, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 116.35, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 116.35, 113.5, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "STMicroelectronics", "MPN": "VL53L1CXV0FY/1",
           "Datasheet": "https://www.st.com/resource/en/datasheet/vl53l1x.pdf",
           "Description": "Time-of-flight ranging sensor, 4 m, 940 nm VCSEL"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "AVDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A475KA73L",
           "Description": "VCSEL pulse-current reservoir"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "XSHUT pull-up: sensor enabled unless the host drives it low"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "GPIO1 open-drain interrupt pull-up"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven interrupt line"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "TOF_INT", "3": "XSHUT", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "GND", "3": "GND", "4": "GND", "5": "XSHUT", "6": "GND",
           "7": "TOF_INT_RAW", "8": "U1_8_NC", "9": "SDA", "10": "SCL",
           "11": "3V3", "12": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "XSHUT"},
    "R4": {"1": "3V3", "2": "TOF_INT_RAW"},
    "R5": {"1": "TOF_INT_RAW", "2": "TOF_INT"},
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

# 3V3: connector on the left, a vertical spine up the left margin, and taps to
# the sensor, caps and the pull-up rail across the resistor tops.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [
    pcb.pad_xy("J1", "11"), (102.0, 116.5), (102.0, 109.175), (102.0, 108.975),
    (102.0, 106.2), (102.0, 105.85), (102.0, 103.0),
], 0.4)
# taps off the spine
pcb.track("3V3", [(102.0, 105.85), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("3V3", [(102.0, 108.975), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(102.0, 103.0), (107.4, 103.0), pcb.pad_xy("U1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "11"), (107.4, 106.2), (102.0, 106.2)], 0.3)
# pull-up rail across the resistor tops (all R1..R4 pad 1 = 3V3)
pcb.track("3V3", [
    (102.0, 109.175), pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1"),
    pcb.pad_xy("R3", "1"), pcb.pad_xy("R4", "1"),
], 0.3)

# GND: pours carry the plane; stitch each SMD-only pad through a via.
# U1 top-row GND pads share a short collector to one via above the sensor.
pcb.track("GND", [pcb.pad_xy("U1", "2"), (109.2, 103.0)], 0.25)
pcb.track("GND", [pcb.pad_xy("U1", "3"), (110.0, 103.0)], 0.25)
pcb.track("GND", [pcb.pad_xy("U1", "4"), (110.8, 103.0)], 0.25)
pcb.track("GND", [(109.2, 103.0), (110.8, 103.0)], 0.25)
pcb.track("GND", [(110.0, 103.0), pcb.via("GND", 110.0, 102.6)], 0.25)
pcb.connect_pad("GND", "U1", "6", [pcb.via("GND", 112.8, 104.5)], 0.25)
pcb.connect_pad("GND", "U1", "12", [pcb.via("GND", 107.2, 104.5)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.0, 107.425)], 0.25)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 105.2, 103.95)], 0.25)

# SDA: sensor pad drops to B.Cu, ducks under R1/JP1/the 3V3 rail, resurfaces
# below the jumper into the SDA connector column.
sda_via_top = pcb.via("SDA", 110.0, 105.9)
sda_via_bot = pcb.via("SDA", 108.73, 116.0)
pcb.track("SDA", [pcb.pad_xy("U1", "9"), (110.0, 105.9)], 0.25)
pcb.track("SDA", [sda_via_top, (108.73, 106.9), (108.73, 116.0)], 0.25, B)
pcb.track("SDA", [
    pcb.pad_xy("JP1", "2"), sda_via_bot, pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8"),
], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: escapes on F.Cu clear of SDA, then B.Cu down to the SCL column.
scl_via_top = pcb.via("SCL", 109.4, 107.4)
scl_via_bot = pcb.via("SCL", 111.27, 116.0)
pcb.track("SCL", [pcb.pad_xy("U1", "10"), (109.2, 107.0), (109.4, 107.4)], 0.25)
pcb.track("SCL", [scl_via_top, (111.27, 109.0), (111.27, 116.0)], 0.25, B)
pcb.track("SCL", [
    pcb.pad_xy("JP2", "2"), scl_via_bot, pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6"),
], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# XSHUT: top-row sensor pin escapes up, runs B.Cu down the right margin to the
# pull-up column, then drops into the connector.
xshut_via_top = pcb.via("XSHUT", 111.6, 102.8)
xshut_via_bot = pcb.via("XSHUT", 114.8, 111.0)
pcb.track("XSHUT", [pcb.pad_xy("U1", "5"), (111.6, 102.8)], 0.25)
pcb.track("XSHUT", [xshut_via_top, (114.8, 102.8), (114.8, 111.0)], 0.25, B)
pcb.track("XSHUT", [xshut_via_bot, pcb.pad_xy("R3", "2")], 0.25)
pcb.track("XSHUT", [pcb.pad_xy("R3", "2"), pcb.pad_xy("J1", "3")], 0.25)

# TOF_INT chain: GPIO1 (open-drain) -> pull-up R4 + series R5 -> connector.
pcb.track("TOF_INT_RAW", [
    pcb.pad_xy("U1", "7"), (112.8, 105.8), (117.4, 105.8), (117.4, 110.825),
    pcb.pad_xy("R4", "2"),
], 0.25)
pcb.track("TOF_INT_RAW", [pcb.pad_xy("R4", "2"), pcb.pad_xy("R5", "1")], 0.25)
pcb.track("TOF_INT", [pcb.pad_xy("R5", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-023 VL53L1X ToF", 110.0, 116.6, 0.8)
pcb.silk("PIN1", 118.6, 116.6, 0.8)
pcb.silk("AXS-023 rev0.1", 110.0, 106.6, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:INT 2:XSHUT 3:SCL", 110.0, 108.3, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("4:SDA I2C 0x29", 110.0, 110.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
