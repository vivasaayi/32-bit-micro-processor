#!/usr/bin/env python3
"""Generate the AXS-047 RC522 RFID carrier PMOD module PCB (28 x 46 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(128,146); PMOD plug J1 on the bottom edge at rotation
  270 with its body flush to the edge, mating pins overhanging toward the host.
- RC522 carrier socket J2 (1x8 vertical female header) runs across the top edge
  at rotation 90 so a blue MFRC522 breakout plugs in facing up.
- Line-conditioning band in the middle: R1/R2 series (MISO, IRQ return),
  R3 RST_N pull-up, C1 100nF + C2 10uF decoupling at the socket.
- GND pours on both layers; SPI signals hop to B.Cu where they cross.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-047-rfid"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-047 RC522 RFID Carrier PMOD Module",
    rev="0.1-layout",
    size=(28.0, 46.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "RC522_MISO": "/RC522_MISO",
    "SCK": "/SCK",
    "RFID_IRQ": "/RFID_IRQ",
    "RC522_IRQ": "/RC522_IRQ",
    "RST_N": "/RST_N",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 120.35, 139.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical",
        "J2", "RC522 SOCKET", 105.11, 107.0, 90, hide_reference=False)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.5, 121.0, 180)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 105.0, 124.8, 180)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 114.0, 126.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 118.0, 126.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 121.5, 114.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x8 pin socket 2.54 mm",
           "Description": "Socket for the common RC522 breakout: 1 SDA/SS, 2 SCK, 3 MOSI, 4 MISO, 5 IRQ, 6 GND, 7 RST, 8 3.3V",
           "PlugIn": "MFRC522 blue breakout (3.3 V, SPI mode)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven IRQ line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "RST_N pull-up: reader out of reset until the host drives it low"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "RF transmit-burst bulk reservoir at the socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "RFID_IRQ", "4": "RST_N", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "CS_N", "2": "SCK", "3": "MOSI", "4": "RC522_MISO",
           "5": "RC522_IRQ", "6": "GND", "7": "RST_N", "8": "3V3"},
    "R1": {"1": "RC522_MISO", "2": "MISO"},
    "R2": {"1": "RC522_IRQ", "2": "RFID_IRQ"},
    "R3": {"1": "3V3", "2": "RST_N"},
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
SIG = 0.25
PWR = 0.4

# CS_N: perimeter run on B.Cu (left edge, across the bottom, up to J1.1) so it
# clears the whole central signal fan.
pcb.track("CS_N", [pcb.pad_xy("J2", "1"), (105.11, 109.0), (101.5, 112.0),
                   (101.5, 143.3), (122.5, 143.3), (122.5, 139.42),
                   pcb.pad_xy("J1", "1")], SIG, B)

# MOSI: straight diagonal on B.Cu from socket to J1.3 (central lane is empty on
# the back layer).
pcb.track("MOSI", [pcb.pad_xy("J2", "3"), (110.19, 113.0), (117.81, 134.0),
                   pcb.pad_xy("J1", "3")], SIG, B)

# SCK: F.Cu, hugs the left of the passive column then drops to J1.7.
pcb.track("SCK", [pcb.pad_xy("J2", "2"), (108.5, 110.0), (108.5, 131.0),
                  (112.73, 135.0), pcb.pad_xy("J1", "7")], SIG)

# RC522_MISO -> R1 -> MISO -> J1.5.
pcb.track("RC522_MISO", [pcb.pad_xy("J2", "4"), (112.73, 120.0), (114.0, 123.0),
                         pcb.pad_xy("R1", "1")], SIG)
pcb.track("MISO", [pcb.pad_xy("R1", "2"), (114.0, 133.0), (115.27, 136.0),
                   pcb.pad_xy("J1", "5")], SIG)

# RC522_IRQ -> R2 -> RFID_IRQ -> J1.2 (approach J1.2 from the right so it
# clears the stacked J1.1 CS_N pad above it).
pcb.track("RC522_IRQ", [pcb.pad_xy("J2", "5"), (116.0, 120.0), (118.0, 124.0),
                        pcb.pad_xy("R2", "1")], SIG)
pcb.track("RFID_IRQ", [pcb.pad_xy("R2", "2"), (118.0, 133.0), (121.7, 137.0),
                       (121.7, 141.96), pcb.pad_xy("J1", "2")], SIG)

# RST_N: J2.7 -> R3.2 (pull-up), then exit R3.2 to the left and drop on B.Cu to
# J1.4 in a lane that clears R3.1 (3V3) and the J1.1 CS_N pad.
pcb.track("RST_N", [pcb.pad_xy("J2", "7"), (120.5, 110.0), (121.5, 112.5),
                    pcb.pad_xy("R3", "2")], SIG)
rst_via = pcb.via("RST_N", 120.0, 116.0)
pcb.track("RST_N", [pcb.pad_xy("R3", "2"), (120.0, 113.175), rst_via], SIG)
pcb.track("RST_N", [rst_via, (119.0, 119.0), (119.0, 141.0),
                    pcb.pad_xy("J1", "4")], SIG, B)

# 3V3: J2.8 taps R3.1 (from the right, clear of R3.2), then runs the right edge
# and bottom over to J1.11/12, and up the rail to the decoupling caps.
pcb.track("3V3", [pcb.pad_xy("J2", "8"), (123.5, 110.0), (123.5, 114.825),
                  pcb.pad_xy("R3", "1")], SIG)
pcb.track("3V3", [pcb.pad_xy("J2", "8"), (125.5, 110.0), (125.5, 144.3),
                  (107.65, 144.3), pcb.pad_xy("J1", "12"),
                  pcb.pad_xy("J1", "11")], PWR)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (107.65, 121.0), pcb.pad_xy("C1", "1")], PWR)
pcb.track("3V3", [(107.65, 124.8), pcb.pad_xy("C2", "1")], PWR)
pcb.track("3V3", [(107.65, 121.0), (107.65, 124.8)], PWR)

# GND: pours carry the plane; stitch the SMD-only cap pads through vias on the
# left, clear of the 3V3 rail.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 103.3, 121.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 103.0, 124.8)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-047 RC522 RFID", 114.0, 133.5, 0.9)
pcb.silk("PIN1", 122.6, 137.0, 0.8)
pcb.silk("RC522 SOCKET", 114.0, 111.0, 0.9)
pcb.silk("1 SDA/SS  8 3V3", 114.0, 104.5, 0.7)
pcb.silk("AXS-047 rev0.1  SPI RFID", 114.0, 122.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("100R MISO/IRQ, 10k RST pull-up", 114.0, 130.0, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
