#!/usr/bin/env python3
"""Generate the AXS-017 LSM6DSM 6-axis IMU module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging
  toward the host socket.
- LSM6DSM LGA-14 (3x2.5 mm, 0.5 mm pitch, perimeter pads only) at the top,
  rotated 180 so the SPI bus (CS/SCK/MOSI on the "13/14 border") faces down
  toward the connector. Fine-pitch escape: each perimeter pad fans straight
  out from its own side; only pin 9 (INT2) has to duck between the two VDD
  pads on the right, so it drops to B.Cu at the pad and resurfaces past them.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour
  with a via. Crossing signals hop to B.Cu.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-017-lsm6dsm"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-017 LSM6DSM 6-Axis IMU PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "INT1": "/INT1",
    "INT2": "/INT2",
    "IMU_SDO": "/IMU_SDO",
    "IMU_INT1": "/IMU_INT1",
    "IMU_INT2": "/IMU_INT2",
    "U1_SDX_NC": "unconnected-(U1-SDX-Pad2)",
    "U1_SCX_NC": "unconnected-(U1-SCX-Pad3)",
    "U1_SDOAUX_NC": "unconnected-(U1-SDO_Aux-Pad11)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_LGA", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
        "U1", "LSM6DSM", 110.0, 105.5, 180)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.3, 110.2, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 114.8, 104.6, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 111.7, 109.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 114.8, 109.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 113.0, 115.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 117.0, 103.2, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "STMicroelectronics", "MPN": "LSM6DSMTR",
           "Datasheet": "https://www.st.com/resource/en/datasheet/lsm6dsm.pdf",
           "Description": "6-axis IMU, 3-axis accelerometer + 3-axis gyroscope, SPI/I2C, 4 kB FIFO"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDDIO decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT1 line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT2 line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "INT1", "4": "INT2", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "IMU_SDO", "2": "U1_SDX_NC", "3": "U1_SCX_NC", "4": "IMU_INT1",
        "5": "3V3", "6": "GND", "7": "GND", "8": "3V3", "9": "IMU_INT2",
        "10": "3V3", "11": "U1_SDOAUX_NC", "12": "CS_N", "13": "SCK", "14": "MOSI",
    },
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "IMU_SDO", "2": "MISO"},
    "R2": {"1": "IMU_INT1", "2": "INT1"},
    "R3": {"1": "IMU_INT2", "2": "INT2"},
    "R4": {"1": "3V3", "2": "CS_N"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# GND: both-layer pours carry the plane; stitch SMD-only pads with vias.
pcb.track("GND", [pcb.pad_xy("U1", "6"), pcb.pad_xy("U1", "7"), (109.5, 103.8)], 0.3)
pcb.via("GND", 109.5, 103.8)
pcb.track("GND", [pcb.pad_xy("C1", "2"), (106.1, 109.425)], 0.3)
pcb.via("GND", 106.1, 109.425)
pcb.track("GND", [pcb.pad_xy("C2", "2"), (114.8, 104.4)], 0.3)
pcb.via("GND", 114.8, 104.4)
# Plane-stitching vias to tie the two GND pours together in open areas.
pcb.via("GND", 102.0, 108.0)
pcb.via("GND", 118.5, 108.0)

# 3V3: left spine down to the PMOD plug, a top rail across to the right, taps.
pcb.track("3V3", [(104.0, 103.0), (104.0, 118.0), pcb.pad_xy("J1", "11")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)
pcb.track("3V3", [(104.0, 103.0), (117.0, 103.0)], 0.35)          # top rail
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (104.0, 110.975)], 0.35)  # C1 -> spine
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (110.5, 103.0)], 0.3)     # U1 VDDIO -> rail
# VDD (8) and OCS_Aux (10) take separate F.Cu paths to the spine, passing above
# and below the middle INT2 pin (9) so its escape via stays clear.
pcb.track("3V3", [pcb.pad_xy("U1", "8"), (108.3, 104.75), (108.3, 104.2),
                  (104.0, 104.2)], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "10"), (108.1, 105.75), (108.1, 106.6),
                  (104.0, 106.6)], 0.3)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), (115.6, 105.375), (115.6, 103.0)], 0.3)  # C2 jog -> rail
pcb.track("3V3", [pcb.pad_xy("R4", "1"), (117.0, 103.0)], 0.3)     # R4 pull-up -> rail

# IMU_SDO -> R1 series -> MISO -> connector (SDO/SA0 is the 4-wire SPI readback).
pcb.track("IMU_SDO", [pcb.pad_xy("U1", "1"), pcb.pad_xy("R1", "1")], 0.25)
pcb.track("MISO", [pcb.pad_xy("R1", "2"), (111.27, 111.5), pcb.pad_xy("J1", "5")], 0.25)

# SCK: bottom pad straight down to the connector on F.Cu.
pcb.track("SCK", [pcb.pad_xy("U1", "13"), (110.0, 107.4), (108.73, 109.0),
                  pcb.pad_xy("J1", "7")], 0.25)

# MOSI: bottom pad drops to B.Cu, runs under the passives to the plug.
pcb.track("MOSI", [pcb.pad_xy("U1", "14"), (110.5, 108.2)], 0.25)
pcb.via("MOSI", 110.5, 108.2)
pcb.track("MOSI", [(110.5, 108.2), (110.5, 111.0), (113.81, 116.5),
                   pcb.pad_xy("J1", "3")], 0.25, B)

# CS_N: sensor drops to B.Cu and runs up-right (above the MOSI fan-out) to the
# top-right corner pull-up R4, which continues down the right edge to plug pin 1.
pcb.track("CS_N", [pcb.pad_xy("U1", "12"), (108.8, 107.8)], 0.25)
pcb.via("CS_N", 108.8, 107.8)
pcb.track("CS_N", [(108.8, 107.8), (116.3, 104.8)], 0.25, B)
pcb.via("CS_N", 116.3, 104.8)
pcb.track("CS_N", [(116.3, 104.8), pcb.pad_xy("R4", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("R4", "2"), (117.0, 117.5), pcb.pad_xy("J1", "1")], 0.3)

# IMU_INT1 -> R2 series -> INT1 -> plug back-row pin 2 (on B.Cu down the edge).
pcb.track("IMU_INT1", [pcb.pad_xy("U1", "4"), (113.0, 104.75), (113.0, 109.0),
                       pcb.pad_xy("R2", "1")], 0.25)
pcb.track("INT1", [pcb.pad_xy("R2", "2"), (116.0, 109.0)], 0.25)
pcb.via("INT1", 116.0, 109.0)
pcb.track("INT1", [(116.0, 109.0), (117.6, 110.5), (117.6, 120.96),
                   pcb.pad_xy("J1", "2")], 0.25, B)

# IMU_INT2: left-side pad escapes, ducks to B.Cu across the board to R2's twin.
pcb.track("IMU_INT2", [pcb.pad_xy("U1", "9"), (107.0, 105.25)], 0.25)
pcb.via("IMU_INT2", 107.0, 105.25)
pcb.track("IMU_INT2", [(107.0, 105.25), (107.0, 113.5), (112.175, 116.3)], 0.25, B)
pcb.via("IMU_INT2", 112.175, 116.3)
pcb.track("IMU_INT2", [(112.175, 116.3), pcb.pad_xy("R3", "1")], 0.25)

# INT2: R3 series -> plug back-row pin 4, approached from the right of pin 3.
pcb.track("INT2", [pcb.pad_xy("R3", "2"), (115.0, 116.7), (115.0, 120.96),
                   pcb.pad_xy("J1", "4")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-017 LSM6DSM IMU", 110.0, 112.0, 0.8)
pcb.silk("PIN1", 118.6, 116.6, 0.8)
pcb.silk("AXS-017 rev0.1", 110.0, 108.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI 6-AXIS IMU", 110.0, 110.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:CS 4:SCK 3:MISO", 110.0, 111.9, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
