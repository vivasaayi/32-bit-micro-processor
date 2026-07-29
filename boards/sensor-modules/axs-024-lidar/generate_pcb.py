#!/usr/bin/env python3
"""Generate the AXS-024 TFmini-S lidar carrier PCB (42 x 32 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(142,132); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket.
- This is a carrier: the TFmini-S mates through J2 (JST GH SM04B-GHS-TB, the
  4-pin lidar pigtail socket) and is powered from external 5 V on J3 (Phoenix
  MKDS screw terminal). Only 3.3 V UART (TXD/RXD) and GND touch the PMOD.
- C1/C2 decouple the 5 V feed at the socket; R1 is the series resistor on the
  lidar's TX output back to the host RX. GND pours on both layers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-024-lidar"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-024 TFmini-S Lidar Carrier PMOD Module",
    rev="0.1-layout",
    size=(42.0, 32.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "TXD": "/TXD",
    "RXD": "/RXD",
    "LIDAR_TX": "/LIDAR_TX",
    "EXT_5V": "/EXT_5V",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.0, 125.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_JST", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
        "J2", "TFmini-S (JST GH 4P)", 114.0, 106.0, 180, silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 5V IN", 128.0, 108.0, 0, silk_to_fab=True)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 111.0, 118.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 120.0, 121.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 128.0, 121.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "JST", "MPN": "SM04B-GHS-TB",
           "Datasheet": "https://www.jst.com/products/crimp-style-connectors-wire-to-board-type/gh-connector/",
           "Description": "TFmini-S pigtail: 1 +5V, 2 lidar RXD (host TXD), 3 lidar TXD, 4 GND",
           "PlugIn": "Benewake TFmini-S (5 V supply, 3.3 V UART logic)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the TFmini-S: 1 +5V, 2 GND (common with PMOD GND)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the lidar-driven UART TX line (3.3 V logic)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "TFmini-S supply decoupling at the socket"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for the lidar transmit-pulse current on the 5 V feed"},
})

pcb.connect({
    "J1": {
        "1": "J1_1_NC", "2": "J1_2_NC", "3": "TXD", "4": "J1_4_NC",
        "5": "RXD", "6": "J1_6_NC", "7": "J1_7_NC", "8": "J1_8_NC",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "J2": {"1": "EXT_5V", "2": "TXD", "3": "LIDAR_TX", "4": "GND"},
    "J3": {"1": "EXT_5V", "2": "GND"},
    "R1": {"1": "LIDAR_TX", "2": "RXD"},
    "C1": {"1": "EXT_5V", "2": "GND"},
    "C2": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# J2 is rotated 180 so its pad order (L->R) is GND, LIDAR_TX, TXD, EXT_5V.
# Power lands on the right and fans straight out to J3/caps; the UART pair
# drops down to the PMOD; no track crossings, everything on F.Cu.
F = pcbnew.F_Cu
B = pcbnew.B_Cu

j2_1x = pcb.pad_xy("J2", "1")[0]
j2_2x = pcb.pad_xy("J2", "2")[0]
j2_3x = pcb.pad_xy("J2", "3")[0]
j2_4x = pcb.pad_xy("J2", "4")[0]
j3_1 = pcb.pad_xy("J3", "1")
c1x = pcb.pad_xy("C1", "1")[0]
c2x = pcb.pad_xy("C2", "1")[0]
r1_1x = pcb.pad_xy("R1", "1")[0]

# 3V3: only the two PMOD 3V3 pins; short spine between them.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)

# TXD (host TX -> lidar RXD): J2 pad2 straight down to the PMOD.
pcb.track("TXD", [pcb.pad_xy("J2", "2"), (j2_2x, 110.0), pcb.pad_xy("J1", "3")], 0.25)

# LIDAR_TX (lidar TX out): J2 pad3 turns left into the series resistor R1.
pcb.track("LIDAR_TX", [pcb.pad_xy("J2", "3"), (j2_3x, 109.7), (r1_1x, 109.7),
                       pcb.pad_xy("R1", "1")], 0.25)

# RXD (R1 -> host RX): straight drop from R1 pad2 to the PMOD.
pcb.track("RXD", [pcb.pad_xy("R1", "2"), pcb.pad_xy("J1", "5")], 0.25)

# EXT_5V: J2 pad1 out to an F.Cu bus feeding the two caps and the screw
# terminal J3.
pcb.track("EXT_5V", [pcb.pad_xy("J2", "1"), (j2_1x, 112.0), (c1x, 112.0),
                     (c2x, 112.0), (j3_1[0], 112.0), j3_1], 0.35)
pcb.track("EXT_5V", [(c1x, 112.0), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("EXT_5V", [(c2x, 112.0), pcb.pad_xy("C2", "1")], 0.35)

# GND: pours carry the plane on both layers; stitch the SMD-only pads.
pcb.connect_pad("GND", "J2", "4", [pcb.via("GND", j2_4x, 108.4)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", pcb.pad_xy("C1", "2")[0], 122.4)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", pcb.pad_xy("C2", "2")[0], 122.4)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-024 LIDAR", 124.0, 127.0, 0.9)
pcb.silk("PIN1", 118.8, 124.0, 0.7)
pcb.silk("LIDAR", 114.0, 101.2, 0.8)
pcb.silk("EXT 5V", 128.0, 115.5, 0.8)
pcb.silk("AXS-024 rev0.1", 121.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("UART 115200 8N1", 121.0, 110.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
