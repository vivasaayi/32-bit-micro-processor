#!/usr/bin/env python3
"""Generate the AXS-003 PIR motion-sensor carrier PMOD PCB (20 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,130); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket.
- J2 is a 1x3 vertical pin socket at the top edge that carries the mini PIR
  breakout (VCC / OUT / GND). C1 (100nF) and C2 (10uF bulk) decouple the socket
  supply; R1 (100R) is series protection on the PIR_OUT -> PIR line.
- Only three real signals cross the board: PIR (J1.1 <- R1 <- J2.2 OUT),
  3V3 and GND. GND pours on both layers; through-hole socket pins stitch the
  plane for free.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-003-pir"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-003 PIR Motion Sensor Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "PIR": "/PIR",
    "PIR_OUT": "/PIR_OUT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 123.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x03_P2.54mm_Vertical",
        "J2", "PIR BREAKOUT SOCKET", 110.0, 106.0, 0, hide_reference=False)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 110.0, 117.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.0, 117.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 115.0, 117.0, 90)

pcb.connect({
    "J1": {
        "1": "PIR", "3": "J1_3_NC", "5": "J1_5_NC", "7": "J1_7_NC",
        "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "PIR_OUT", "3": "GND"},
    "R1": {"1": "PIR_OUT", "2": "PIR"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x3 pin socket 2.54 mm",
           "PlugIn": "AS312/AM312-class 3.3 V mini PIR breakout",
           "Description": "Socket for a 3.3 V mini PIR module, pin order VCC/OUT/GND"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven PIR line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir at the PIR socket (pyro front ends hate supply ripple)"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# 3V3: bridge the two PMOD 3V3 pads, left spine up to a top lane feeding the
# socket, with side taps into each cap's 3V3 pad (the pad nearer J1). The caps
# sit with 3V3 pins facing the connector and GND pins facing the socket.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.2, 122.0), (102.2, 105.3)], 0.4)
pcb.track("3V3", [(102.2, 105.3), (117.0, 105.3)], 0.4)
pcb.track("3V3", [(110.0, 105.3), pcb.pad_xy("J2", "1")], 0.4)
pcb.track("3V3", [(102.2, 117.775), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(117.0, 105.3), (117.0, 117.95), pcb.pad_xy("C2", "1")], 0.35)

# GND: pours on both layers carry the plane; the SMD-only cap returns stitch
# into the pour through a via each (routed off the GND pad, which faces the
# socket). J1 and J2 GND pins are through-hole and tie the pour directly.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.0, 114.6)], 0.3)
pcb.connect_pad("GND", "C2", "2", [(113.3, 116.05), pcb.via("GND", 113.3, 114.6)], 0.3)

# PIR: sensor return R1 -> PMOD pin 1, dropping below the passives to the plug.
pcb.track("PIR", [pcb.pad_xy("R1", "2"), (110.825, 120.3), (116.35, 120.3),
                  pcb.pad_xy("J1", "1")], 0.25)

# PIR_OUT: socket OUT pin up into the series resistor, kept 2 mm off the
# socket GND pin so no solder-mask sliver forms.
pcb.track("PIR_OUT", [pcb.pad_xy("R1", "1"), (108.0, 114.5), (108.0, 108.54),
                      pcb.pad_xy("J2", "2")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-003 PIR", 110.0, 103.0, 0.9)
pcb.silk("VCC", 112.6, 106.0, 0.7)
pcb.silk("OUT", 112.6, 108.54, 0.7)
pcb.silk("GND", 112.6, 111.08, 0.7)
pcb.silk("PIN1", 118.6, 121.6, 0.8)
pcb.silk("AXS-003 rev0.1", 110.0, 120.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PIR OUT active-high", 110.0, 121.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
