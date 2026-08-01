#!/usr/bin/env python3
"""Generate the AXO-017 microSD card PMOD module PCB (30 x 36 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(130,136). The Hirose DM3AT push-push microSD socket
  (J2) sits at the top, rotated 180 so its nine contact fingers face DOWN
  toward the passive band; the card opening faces the top board edge so a card
  overhangs cleanly. PMOD plug J1 is on the bottom edge at rotation 270 with
  its body face flush to the edge and the mating pins overhanging the host.
- A passive band between the socket and the plug holds the six SD-spec 10k
  pull-ups (row 1, just under the socket contacts) and the two 100R series
  protection resistors plus the decoupling caps (row 2, above the plug).
- 3V3 runs as an F.Cu spine along the pull-up row and hops to B.Cu once to
  reach the plug down the free left margin. GND is poured on both layers and
  stitched. The SD bus fans out on F.Cu; SCK and MISO duck onto B.Cu to clear
  the fan into the plug's signal row.

Deviations from the module default (20x25, recorded in LAYOUT_REVIEW_NOTES):
- Board is 30 x 36 mm: the DM3AT socket courtyard alone is ~16 x 18 mm.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-017-microsd"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-017 microSD Card PMOD Module",
    rev="0.1-layout",
    size=(30.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "CD": "/CD",
    "SD_DAT0": "/SD_DAT0",
    "SD_DAT1": "/SD_DAT1",
    "SD_DAT2": "/SD_DAT2",
    "SD_CD": "/SD_CD",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 115.0, 133.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_Card", "microSD_HC_Hirose_DM3AT-SF-PEJM5",
        "J2", "microSD DM3AT", 115.0, 111.0, 180, silk_to_fab=True)

# SD-spec 10k pull-ups on the pull-up row (rot 90: signal pad up toward the
# socket, 3V3 pad down onto the F.Cu 3V3 spine). Positions leave clear F.Cu
# vertical channels for the SPI signals to drop into the plug.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 108.0, 123.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 111.0, 123.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 114.0, 123.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 117.0, 123.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 120.0, 123.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 123.0, 123.0, 90)

# Series protection + decoupling, above the plug (rot 270 so the 3V3 / card
# source pad faces up toward the pull-up spine).
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 103.0, 129.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 129.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "100R", 110.0, 129.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "100R", 113.5, 129.0, 270)

# --- procurement fields (schematic parity) -------------------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
DM3AT_DS = ("https://www.hirose.com/product/document?clcode=CL0609-0031-9-00"
            "&productname=DM3AT-SF-PEJM5&series=DM3&documenttype=Catalog&lang=en")
PU = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO}
SR = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO}
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Hirose", "MPN": "DM3AT-SF-PEJM5", "Datasheet": DM3AT_DS,
           "Description": "Hirose DM3AT-SF-PEJM5 push-push microSD socket with detect switch"},
    "R1": {**PU, "Description": "CMD pull-up (SD spec)"},
    "R2": {**PU, "Description": "DAT3/~CS pull-up (SD spec; also keeps the card deselected before FPGA config)"},
    "R3": {**PU, "Description": "DAT0/MISO pull-up (SD spec)"},
    "R4": {**PU, "Description": "DAT1 pull-up: unused in SPI mode but must idle high"},
    "R5": {**PU, "Description": "DAT2 pull-up: unused in SPI mode but must idle high"},
    "R6": {**PU, "Description": "Card-detect pull-up: switch to GND closes on insertion, so CD reads LOW = card present"},
    "R7": {**SR, "Description": "Series protection on the card-driven MISO line"},
    "R8": {**SR, "Description": "Series protection on the module-driven card-detect line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Card VDD high-frequency decoupling at the socket"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for card write-burst current (cards pulse tens of mA)"},
})

# --- pad nets ------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "CD", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {
        "1": "SD_DAT2", "2": "CS_N", "3": "MOSI", "4": "3V3", "5": "SCK",
        "6": "GND", "7": "SD_DAT0", "8": "SD_DAT1", "9": "SD_CD", "10": "GND",
        "SH": "GND",
    },
    "R1": {"1": "3V3", "2": "MOSI"},
    "R2": {"1": "3V3", "2": "CS_N"},
    "R3": {"1": "3V3", "2": "SD_DAT0"},
    "R4": {"1": "3V3", "2": "SD_DAT1"},
    "R5": {"1": "3V3", "2": "SD_DAT2"},
    "R6": {"1": "3V3", "2": "SD_CD"},
    "R7": {"1": "SD_DAT0", "2": "MISO"},
    "R8": {"1": "SD_CD", "2": "CD"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: F.Cu spine along the pull-up row feeds every pull-up (pad1 @ y123.825),
# the socket VDD, the two decoupling caps, and drops to the plug's power pins.
pcb.track("3V3", [(108.0, 123.825), (123.0, 123.825)], 0.4)          # pull-up spine
pcb.track("3V3", [(108.0, 123.825), (103.0, 123.825)], 0.35)         # left extension
pcb.track("3V3", [(106.0, 123.825), pcb.pad_xy("C1", "1")], 0.35)    # C1 tap
pcb.track("3V3", [(103.0, 123.825), pcb.pad_xy("C2", "1")], 0.35)    # C2 tap
pcb.track("3V3", [pcb.pad_xy("J2", "4"), (115.525, 123.825)], 0.35)  # socket VDD
pcb.track("3V3", [(103.0, 123.825), (101.7, 125.0), (101.7, 135.96)], 0.4)  # to plug

# GND: both pours carry the plane; SMD/plug GND pads tie to the pour by thermal
# spokes. Stitch vias tie the top and bottom pours together across the board.
for gx, gy in [
    (107.0, 120.5), (117.725, 119.6), (123.8, 108.5), (124.5, 111.0),
    (124.5, 124.0), (124.5, 127.5), (101.3, 113.0), (100.8, 131.0),
    (108.0, 131.5),
]:
    pcb.via("GND", gx, gy)

# --- SD bus signals ----------------------------------------------------------
# All taps drop straight ~1.5 mm below the socket pad row first, then fan to the
# pull-up, so a tap never grazes an adjacent socket pad.
# Dead-end pull-ups (DAT2/DAT1 idle high, not broken out): local F.Cu taps.
pcb.track("SD_DAT2", [pcb.pad_xy("J2", "1"), (112.225, 120.3), pcb.pad_xy("R5", "2")], 0.25)
pcb.track("SD_DAT1", [pcb.pad_xy("J2", "8"), (119.925, 120.3), pcb.pad_xy("R4", "2")], 0.25)

# CS_N: F.Cu pull-up tap; plug branch dips to B.Cu at gap x112.1 to cross the
# spine, then runs on B past MOSI (resolving the CS_N/MOSI swap) and surfaces.
pcb.track("CS_N", [pcb.pad_xy("J2", "2"), (113.325, 120.3), pcb.pad_xy("R2", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("R2", "2"), (112.1, 122.7)], 0.25)
pcb.via("CS_N", 112.1, 123.0)
pcb.track("CS_N", [(112.1, 122.7), (112.1, 123.0), (112.1, 126.0), (114.0, 126.0)], 0.25, B)
pcb.via("CS_N", 114.0, 126.0)
pcb.track("CS_N", [(114.0, 126.0), (115.0, 127.0), (115.0, 133.42)], 0.25)   # -> J1.1

# MOSI: F.Cu pull-up tap; near-vertical drop with a short B jumper over the spine.
pcb.track("MOSI", [pcb.pad_xy("J2", "3"), (114.425, 120.3), pcb.pad_xy("R1", "2")], 0.25)
pcb.track("MOSI", [pcb.pad_xy("R1", "2"), (112.9, 122.7)], 0.25)
pcb.via("MOSI", 112.9, 123.0)
pcb.track("MOSI", [(112.9, 122.7), (112.9, 123.0), (112.9, 124.6)], 0.25, B)
pcb.via("MOSI", 112.9, 124.6)
pcb.track("MOSI", [(112.9, 124.6), (112.46, 125.5), (112.46, 133.42)], 0.25)  # -> J1.3

# SCK: no pull-up; dips to B at gap x116.6 and runs left under the spine (lane 1).
pcb.track("SCK", [pcb.pad_xy("J2", "5"), (116.6, 120.5)], 0.25)
pcb.via("SCK", 116.6, 120.5)
pcb.track("SCK", [(116.6, 120.5), (116.6, 126.8), (108.0, 126.8),
                  (107.38, 128.0), (107.38, 133.42)], 0.25, B)      # -> J1.7

# SD_DAT0: F.Cu pull-up tap; B.Cu lane 2 over to the MISO series resistor R7.
pcb.track("SD_DAT0", [pcb.pad_xy("J2", "7"), (118.825, 120.3), pcb.pad_xy("R3", "2")], 0.25)
pcb.via("SD_DAT0", 118.825, 120.5)
pcb.track("SD_DAT0", [(118.825, 120.5), (118.825, 127.4), (110.0, 127.4),
                      (110.0, 128.175)], 0.25, B)
pcb.via("SD_DAT0", 110.0, 128.175)                                  # -> R7.1

# SD_CD: F.Cu pull-up tap; B.Cu lane 3 over to the card-detect series resistor R8.
pcb.track("SD_CD", [pcb.pad_xy("J2", "9"), (120.875, 120.3), pcb.pad_xy("R6", "2")], 0.25)
pcb.via("SD_CD", 120.875, 120.5)
pcb.track("SD_CD", [(120.875, 120.5), (120.875, 128.0), (113.5, 128.0),
                    (113.5, 128.175)], 0.25, B)
pcb.via("SD_CD", 113.5, 128.175)                                    # -> R8.1

# MISO / CD: series-resistor outputs to the plug (all below the spine, F.Cu).
pcb.track("MISO", [pcb.pad_xy("R7", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("CD", [pcb.pad_xy("R8", "2"), (113.75, 131.0), (113.75, 134.5),
                 pcb.pad_xy("J1", "2")], 0.25)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXO-017 microSD", 115.0, 121.0, 0.9)
pcb.silk("SPI MODE", 106.5, 121.0, 0.7)
pcb.silk("PIN1", 116.8, 132.0, 0.7)
pcb.silk("AXO-017 rev0.1 microSD SPI", 115.0, 112.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("1 CS  2 MOSI  3 MISO  4 SCK", 115.0, 114.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("7 CD (LOW=card in)   5,11 GND   6,12 3V3", 115.0, 115.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
