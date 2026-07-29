#!/usr/bin/env python3
"""Generate the AXS-046 GPS/GNSS carrier PMOD module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge, exactly as axs-007.
- J2 is a 1x5 vertical pin socket that receives a 3.3 V ATGM336H-class GPS
  breakout (3V3/RX/TX/PPS/GND). It sits in the upper area, pins running down.
- R1/R2 are 100R series-protection resistors on the module-driven GPS_TX and
  GPS_PPS lines; C1 (100nF) and C2 (10uF) decouple the socket 3V3 rail.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour
  through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-046-gps"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-046 GPS/GNSS Carrier PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "PPS": "/PPS",
    "TXD": "/TXD",
    "RXD": "/RXD",
    "GPS_TX": "/GPS_TX",
    "GPS_PPS": "/GPS_PPS",
    # PMOD plug NC pins get their own single-pad nets so they raise no ratsnest.
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad7)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad2)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad4)",
    "J1_9_NC": "unconnected-(J1-Pin_9-Pad6)",
    "J1_10_NC": "unconnected-(J1-Pin_10-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x05_P2.54mm_Vertical",
        "J2", "GPS BREAKOUT SOCKET", 105.5, 102.0, 0, hide_reference=True)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 110.5, 109.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 110.5, 112.5, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 117.0, 105.5, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 117.0, 110.0, 90)

# Mirror the schematic procurement fields for the parity check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x5 pin socket 2.54 mm",
           "Description": "Socket for a 3.3 V UART GPS breakout with PPS",
           "PlugIn": "ATGM336H-5N31 breakout or equivalent 3.3 V UART GPS"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven UART TX line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven PPS line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Acquisition-current bulk reservoir at the GPS socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {"1": "PPS", "3": "TXD", "5": "RXD", "9": "GND", "11": "3V3",
           "7": "J1_4_NC", "2": "J1_7_NC", "4": "J1_8_NC",
           "6": "J1_9_NC", "8": "J1_10_NC", "10": "GND", "12": "3V3"},
    "J2": {"1": "3V3", "2": "TXD", "3": "GPS_TX", "4": "GPS_PPS", "5": "GND"},
    "R1": {"1": "GPS_TX", "2": "RXD"},
    "R2": {"1": "GPS_PPS", "2": "PPS"},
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

# 3V3: top spine feeds the decoupling caps on the right; left spine drops to
# the PMOD 3V3 pins. Star from the socket 3V3 pin (J2.1, a THT pad).
pcb.track("3V3", [pcb.pad_xy("J2", "1"), (118.5, 102.0)], 0.35)
pcb.track("3V3", [(118.5, 102.0), (118.5, 106.275), (117.0, 106.275)], 0.35)
pcb.track("3V3", [(118.5, 106.275), (118.5, 110.95), (117.0, 110.95)], 0.35)
pcb.track("3V3", [pcb.pad_xy("J2", "1"), (101.7, 102.0), (101.7, 118.42),
                  pcb.pad_xy("J1", "11")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)

# GND: the pours on both layers carry the plane. THT GND pads (J1.9/10, J2.5)
# tie to the pour directly; stitch the two SMD cap GND pads through vias.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 115.5, 104.725)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 115.5, 109.05)], 0.3)

# GPS_TX / GPS_PPS: short F.Cu hops from the socket into the series resistors.
pcb.track("GPS_TX", [pcb.pad_xy("J2", "3"), pcb.pad_xy("R1", "1")], 0.25)
pcb.track("GPS_PPS", [pcb.pad_xy("J2", "4"), pcb.pad_xy("R2", "1")], 0.25)

# RXD: R1 -> straight down the right of R2 into PMOD pad 5 (all on F.Cu).
pcb.track("RXD", [pcb.pad_xy("R1", "2"), (112.0, 108.175), (112.0, 117.8),
                  pcb.pad_xy("J1", "5")], 0.25)

# TXD: socket -> B.Cu around the GND socket pin -> PMOD pad 3 (both THT ends).
pcb.track("TXD", [pcb.pad_xy("J2", "2"), (108.0, 107.54), (108.0, 116.5),
                  (113.81, 116.5), pcb.pad_xy("J1", "3")], 0.25, B)

# PPS: R2 -> via -> B.Cu across to the rightmost PMOD pad 1.
pps_via = pcb.via("PPS", 111.3, 111.675)
pcb.track("PPS", [pcb.pad_xy("R2", "2"), pps_via], 0.25)
pcb.track("PPS", [pps_via, (116.35, 111.675), pcb.pad_xy("J1", "1")], 0.25, B)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-046 GPS", 108.5, 100.9, 0.9)
pcb.silk("J2: 3V3 RX TX PPS GND", 108.0, 116.9, 0.75)
pcb.silk("PIN1", 118.6, 116.8, 0.8)
pcb.silk("AXS-046 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("GPS/GNSS UART+PPS", 110.0, 110.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
