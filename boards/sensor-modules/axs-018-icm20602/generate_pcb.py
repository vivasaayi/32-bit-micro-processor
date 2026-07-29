#!/usr/bin/env python3
"""Generate the AXS-018 ICM-20602 IMU module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging
  toward the host socket.
- ICM-20602 (peripheral LGA-16, 0.5 mm pitch) centred in the upper half.
  Right column (pads 9-13) plus pads 8/15 are all GND -> stitched straight
  into the pours with vias. The five left-column signals (VDDIO/SCK/MOSI/SDO
  /~CS) fan west, three ducking to B.Cu to reach the connector column.
- Series R on SDO (MISO) and INT (INT1); ~CS idle pull-up R3; VDD/VDDIO/REGOUT
  bypass caps clustered at the sensor. GND pours on both layers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-018-icm20602"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-018 ICM-20602 High-Rate 6-Axis IMU PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SCK": "/SCK",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "CS_N": "/CS_N",
    "INT1": "/INT1",
    "IMU_SDO": "/IMU_SDO",
    "IMU_INT1": "/IMU_INT1",
    "REGOUT": "/REGOUT",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_7_NC": "unconnected-(U1-RESV-Pad7)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_LGA", "LGA-16_3x3mm_P0.5mm_LayoutBorder3x5y",
        "U1", "ICM-20602", 110.0, 107.0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.6, 103.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 110.0, 102.6, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "2.2uF 10V X5R", 113.4, 103.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 113.6, 106.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 106.0, 113.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 110.325, 113.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 114.0, 113.5, 0)

YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "TDK InvenSense", "MPN": "ICM-20602",
           "Datasheet": "https://invensense.tdk.com/wp-content/uploads/2016/10/DS-000176-ICM-20602-v1.0.pdf",
           "Description": "High-performance 6-axis IMU, 3-axis gyro + 3-axis accel, SPI/I2C, 1 kB FIFO"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDDIO decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "TBD: GRM188R61A225KE34D (confirm orderable part)",
           "Description": "Module bulk decoupling"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "REGOUT internal-regulator bypass per datasheet"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT1 line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "INT1", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "SCK", "3": "MOSI", "4": "IMU_SDO", "5": "CS_N",
           "6": "IMU_INT1", "7": "U1_7_NC", "8": "GND", "9": "GND", "10": "GND",
           "11": "GND", "12": "GND", "13": "GND", "14": "REGOUT", "15": "GND", "16": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "C4": {"1": "REGOUT", "2": "GND"},
    "R1": {"1": "IMU_SDO", "2": "MISO"},
    "R2": {"1": "IMU_INT1", "2": "INT1"},
    "R3": {"1": "3V3", "2": "CS_N"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# Discipline: verticals -> B.Cu, horizontals -> F.Cu, via at each corner, so
# no two different nets meet on one layer except where intended.

# 3V3: bus above the cap row (their GND pads point right), left spine down to
# the plug, taps to the two sensor supply pads.
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (105.625, 101.6), (112.625, 101.6),
                  pcb.pad_xy("C3", "1")], 0.35)
pcb.track("3V3", [(109.225, 101.6), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("3V3", [(109.5, 101.6), pcb.pad_xy("U1", "16")], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "1"), (109.5, 106.0), pcb.pad_xy("U1", "16")], 0.3)
# left spine from the cap bus down to the plug 3V3 pins
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (105.625, 101.6), (102.3, 101.6),
                  (102.3, 117.5), (103.65, 117.5), pcb.pad_xy("J1", "11")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)
pcb.track("3V3", [(102.3, 113.5), pcb.pad_xy("R3", "1")], 0.3)

# REGOUT: sensor pad 14 north around C4's east flank into C4.1 (its lower pad).
pcb.track("REGOUT", [pcb.pad_xy("U1", "14"), (110.5, 104.2), (114.6, 104.2),
                     (114.6, 106.775), pcb.pad_xy("C4", "1")], 0.3)

# --- SPI / INT signals --------------------------------------------------------
# SCK: escape west, B.Cu lane x=108.0 down to J1.7.
pcb.track("SCK", [pcb.pad_xy("U1", "2"), (108.0, 106.4)], 0.2)
pcb.via("SCK", 108.0, 106.4)
pcb.track("SCK", [(108.0, 106.4), (108.0, 117.5), pcb.pad_xy("J1", "7")], 0.25, B)

# MOSI: escape west then down, B.Cu lane x=107.2, F.Cu jog east y=114.8, B.Cu to J1.3.
pcb.track("MOSI", [pcb.pad_xy("U1", "3"), (107.2, 107.0), (107.2, 107.5)], 0.2)
pcb.via("MOSI", 107.2, 107.5)
pcb.track("MOSI", [(107.2, 107.5), (107.2, 114.8)], 0.25, B)
pcb.via("MOSI", 107.2, 114.8)
pcb.track("MOSI", [(107.2, 114.8), (113.81, 114.8)], 0.25)
pcb.via("MOSI", 113.81, 114.8)
pcb.track("MOSI", [(113.81, 114.8), pcb.pad_xy("J1", "3")], 0.25, B)

# IMU_SDO: over the empty die centre, B.Cu lane x=109.5 down to R1.1.
pcb.track("IMU_SDO", [pcb.pad_xy("U1", "4"), (109.5, 107.5)], 0.2)
pcb.via("IMU_SDO", 109.5, 107.5)
pcb.track("IMU_SDO", [(109.5, 107.5), (109.5, 112.8)], 0.25, B)
pcb.via("IMU_SDO", 109.5, 112.8)
pcb.track("IMU_SDO", [(109.5, 112.8), pcb.pad_xy("R1", "1")], 0.25)
# MISO: R1.2 -> F.Cu jog y=114.2 -> B.Cu to J1.5.
pcb.track("MISO", [pcb.pad_xy("R1", "2"), (111.15, 114.2), (111.27, 114.2)], 0.25)
pcb.via("MISO", 111.27, 114.2)
pcb.track("MISO", [(111.27, 114.2), pcb.pad_xy("J1", "5")], 0.25, B)

# CS_N: escape down-west, B.Cu lane x=106.5 down to R3.2; then R3.2 -> F.Cu jog
# y=116.4 (below every other jog) -> B.Cu to J1.1.
pcb.track("CS_N", [pcb.pad_xy("U1", "5"), (106.5, 108.6)], 0.2)
pcb.via("CS_N", 106.5, 108.6)
pcb.track("CS_N", [(106.5, 108.6), (106.5, 112.8)], 0.25, B)
pcb.via("CS_N", 106.5, 112.8)
pcb.track("CS_N", [(106.5, 112.8), pcb.pad_xy("R3", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("R3", "2"), (106.5, 113.7), (106.5, 116.4), (116.35, 116.4)], 0.25)
pcb.via("CS_N", 116.35, 116.4)
pcb.track("CS_N", [(116.35, 116.4), pcb.pad_xy("J1", "1")], 0.25, B)

# IMU_INT1: F.Cu from U1.6 down and east to R2.1.
pcb.track("IMU_INT1", [pcb.pad_xy("U1", "6"), (109.5, 112.0), (113.175, 112.0),
                       pcb.pad_xy("R2", "1")], 0.25)
# INT1: R2.2 -> F.Cu jog y=115.6 -> B.Cu lane x=115.0 down to row-2 J1.2.
pcb.track("INT1", [pcb.pad_xy("R2", "2"), (114.825, 115.6), (115.0, 115.6)], 0.25)
pcb.via("INT1", 115.0, 115.6)
pcb.track("INT1", [(115.0, 115.6), (115.0, 120.96), pcb.pad_xy("J1", "2")], 0.25, B)

# GND: both pours carry the plane; stitch vias tie the layers and pull the
# fenced-in east-column sensor GND pads to the pour.
pcb.via("GND", 117.5, 110.0)
pcb.via("GND", 101.2, 110.0)
pcb.via("GND", 112.0, 117.2)
pcb.via("GND", 104.5, 116.8)
pcb.via("GND", 110.2, 110.2)
pcb.via("GND", 117.0, 104.5)
pcb.via("GND", 103.2, 106.5)
pcb.via("GND", 110.5, 107.0)  # ties the die-centre F.Cu island to the plane
pcb.via("GND", 105.0, 119.7)  # ties the plug 3V3/GND pocket on F.Cu
pcb.via("GND", 111.5, 102.4)  # ties the F.Cu sliver by C2's GND pad
pcb.connect_pad("GND", "U1", "13", [pcb.via("GND", 112.4, 105.4)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-018 ICM-20602 IMU", 110.0, 116.6, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("U1", 110.0, 104.0, 0.7)
pcb.silk("AXS-018 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI 4-wire <=10MHz", 110.0, 109.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:CS 2:DI 3:DO 4:CK", 110.0, 111.4, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("7:INT1  3V3 only", 110.0, 113.1, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
