#!/usr/bin/env python3
"""Generate the AXS-025 LD2410C mmWave presence carrier PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Carrier board: the HiLink LD2410C radar module plugs into the 1.27 mm
  1x5 socket J2 near the top edge, its PCB overhanging the carrier. The
  PMOD plug J1 sits on the bottom edge (rotation 270, body flush to edge).
- Two series 100R resistors condition the module-driven outputs (OUT ->
  PRESENCE on pin 1, module TX -> host RXD). Host TXD reaches the socket RX
  directly. C1/C2 decouple the 3V3 rail right at the socket.
- GND pours on both layers carry the plane; SMD-only GND pads stitch to it
  through vias. A couple of signals hop to B.Cu to clear crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-025-mmwave"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-025 LD2410C mmWave Presence Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 30.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "PRESENCE": "/PRESENCE",
    "TXD": "/TXD",
    "RXD": "/RXD",
    "LD_OUT": "/LD_OUT",
    "LD_TX": "/LD_TX",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 123.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_1.27mm", "PinHeader_1x05_P1.27mm_Vertical",
        "J2", "LD2410C HEADER", 110.0, 106.0, 0, hide_reference=False)
# Series resistors sit directly above their J1 target columns so the
# conditioned output drops straight into the connector.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 116.35, 117.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 111.27, 117.5, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 116.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 106.0, 119.2, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x5 pin header/socket 1.27 mm",
           "Description": "LD2410C 1.27 mm header: 1 VCC(3V3), 2 GND, 3 OUT, 4 RX (host TXD), 5 TX",
           "PlugIn": "HiLink LD2410C (3.3 V; NOT the 5 V LD2410)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven presence output"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven UART TX line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Radar chirp-current bulk reservoir at the socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "PRESENCE", "3": "TXD", "5": "RXD", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "GND", "3": "LD_OUT", "4": "TXD", "5": "LD_TX"},
    "R1": {"1": "LD_OUT", "2": "PRESENCE"},
    "R2": {"1": "LD_TX", "2": "RXD"},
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

# 3V3: left-margin spine from the PMOD plug up to the socket VCC pin; caps tap.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.2, 122.0), (102.2, 106.0),
                  pcb.pad_xy("J2", "1")], 0.35)
pcb.track("3V3", [(102.2, 116.0), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(102.2, 119.2), pcb.pad_xy("C2", "1")], 0.3)

# GND: the pours carry the plane; stitch the SMD-only decoupling pads via a via.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 107.6, 116.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 108.0, 119.2)], 0.3)

# LD_OUT: socket OUT -> series R1 top pad.
pcb.track("LD_OUT", [pcb.pad_xy("J2", "3"), (116.35, 108.54), pcb.pad_xy("R1", "1")], 0.25)
# PRESENCE: R1 bottom pad drops straight into PMOD pin 1.
pcb.track("PRESENCE", [pcb.pad_xy("R1", "2"), pcb.pad_xy("J1", "1")], 0.25)

# LD_TX: socket TX -> series R2 top pad.
pcb.track("LD_TX", [pcb.pad_xy("J2", "5"), (111.27, 111.08), pcb.pad_xy("R2", "1")], 0.25)
# RXD: R2 bottom pad drops straight into PMOD pin 5.
pcb.track("RXD", [pcb.pad_xy("R2", "2"), pcb.pad_xy("J1", "5")], 0.25)

# TXD: host-driven, no series R; socket RX pin straight down to PMOD pin 3.
pcb.track("TXD", [pcb.pad_xy("J2", "4"), (113.81, 109.81), pcb.pad_xy("J1", "3")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-025 mmWAVE", 110.0, 113.6, 0.9)
pcb.silk("LD2410C", 110.0, 104.4, 0.8)
pcb.silk("PIN1", 118.6, 121.7, 0.8)
pcb.silk("FIT LD2410C 3V3 ONLY", 110.0, 121.2, 0.7)
pcb.silk("AXS-025 rev0.1", 110.0, 115.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:PRES 3:TXD 5:RXD", 110.0, 116.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("UART 256000 8N1", 110.0, 118.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
