#!/usr/bin/env python3
"""Generate the AXS-021 Ultrasonic Ranger Carrier PCB (20 x 30 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,130); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket, exactly like axs-007.
- J2 is a 1x4 vertical pin socket at the top edge; the RCWL-1601 ranger plugs in
  upright. Its pin order is VCC(3V3)/TRIG/ECHO_RAW/GND (HC-SR04 form factor).
- R1 (100R) series-protects the ranger-driven ECHO line; R2 (10k) pulls TRIG
  down so an unconfigured host pin cannot false-trigger a burst. C1 (100nF) +
  C2 (10uF) decouple / buffer the ~10 us transmit-burst current at the socket.
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-021-ultrasonic"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-021 Ultrasonic Ranger Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "TRIG": "/TRIG",
    "ECHO": "/ECHO",
    "ECHO_RAW": "/ECHO_RAW",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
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
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J2", "RCWL-1601 SOCKET", 106.19, 106.0, 90, hide_reference=False)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 112.5, 112.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 109.0, 113.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.5, 113.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 105.0, 117.5, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x4 pin socket 2.54 mm",
           "PlugIn": "Adafruit RCWL-1601 (3.3 V)",
           "Description": "Socket for a 3.3 V HC-SR04-form-factor ultrasonic ranger"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ranger-driven ECHO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "TRIG pull-down so an unconfigured host pin cannot false-trigger a burst"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Transmit-burst bulk reservoir at the ranger socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "TRIG", "3": "ECHO", "5": "J1_5_NC", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "TRIG", "3": "ECHO_RAW", "4": "GND"},
    "R1": {"1": "ECHO_RAW", "2": "ECHO"},
    "R2": {"1": "TRIG", "2": "GND"},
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

# 3V3: left spine from the connector up through the bulk/decoupling caps to the
# ranger socket. Power widths.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.05, 121.0), pcb.pad_xy("C2", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), pcb.pad_xy("C1", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (104.675, 108.5), pcb.pad_xy("J2", "1")], 0.4)

# ECHO_RAW: ranger drives it up out of the socket into the series resistor R1.
pcb.track("ECHO_RAW", [pcb.pad_xy("J2", "3"), (111.27, 109.5), pcb.pad_xy("R1", "1")], 0.25)

# ECHO: series resistor output straight down to the PMOD ECHO pin.
pcb.track("ECHO", [pcb.pad_xy("R1", "2"), (113.81, 114.0), pcb.pad_xy("J1", "3")], 0.25)

# TRIG: host-driven pulse from the PMOD up to the ranger, with R2 tapping it to
# GND as a pull-down. The J1->J2 leg hops to B.Cu to duck under the ECHO line.
pcb.track("TRIG", [pcb.pad_xy("J2", "2"), (108.73, 110.0), pcb.pad_xy("R2", "1")], 0.25)
trig_via = pcb.via("TRIG", 108.175, 115.0)
pcb.track("TRIG", [pcb.pad_xy("R2", "1"), trig_via], 0.25)
pcb.track("TRIG", [trig_via, (116.35, 121.0), pcb.pad_xy("J1", "1")], 0.25, B)

# GND: both-layer pours carry the plane. THT pads (J1 9/10, J2 4) sit in the
# pour; stitch the SMD-only GND pads through vias.
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 110.325, 114.5)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 106.325, 111.5)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 105.95, 119.0)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-021 ULTRASONIC", 110.0, 110.0, 0.9)
pcb.silk("RCWL-1601 3V3", 110.0, 102.4, 0.8)
pcb.silk("VCC TRG ECH GND", 110.0, 108.0, 0.7)
pcb.silk("PIN1", 118.7, 122.0, 0.8)
pcb.silk("AXS-021 rev0.1", 110.0, 113.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("TRIG=10us pulse", 110.0, 115.5, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
