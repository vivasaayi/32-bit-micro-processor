#!/usr/bin/env python3
"""Generate the AXS-006 DS18B20 1-Wire temperature module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge, mating pins overhanging the host.
- Only three nets: 3V3, GND, OW (the shared open-drain 1-Wire bus). GND pours
  on both layers; OW/3V3 routed explicitly.
- DS18B20 (U1) up top, away from connector heat. R1 (4.7k bus pull-up) and C1
  (VDD decoupling) beside it. J2 is the optional external-probe header (DNP)
  tapping the same 3V3/OW/GND bus.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-006-ds18b20"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-006 DS18B20 1-Wire Temperature PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "OW": "/OW",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "MSOP-8_3x3mm_P0.65mm", "U1", "DS18B20U", 110.0, 106.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 110.0, 110.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 114.8, 108.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical",
        "J2", "EXT PROBE (DNP)", 104.5, 106.0, 0)

# Mirror the schematic procurement fields for the parity check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "DS18B20U+",
           "Datasheet": "https://www.analog.com/media/en/technical-documentation/data-sheets/DS18B20.pdf",
           "Description": "Programmable-resolution 1-Wire digital thermometer"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "1-Wire bus pull-up (parasite power is not used; VDD is wired)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Sensor decoupling at U1 VDD"},
    "J2": {"Description": "Optional external 1-Wire probe header (DNP)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
# Unused PMOD pins (2,3,4,8,9,10) and U1 NC pins (2,3,5,6,7) are no-connect.
pcb.connect({
    "J1": {"1": "OW", "2": "OW", "9": "GND", "10": "GND", "11": "3V3", "12": "3V3"},
    "U1": {"1": "OW", "4": "GND", "8": "3V3"},
    "R1": {"1": "3V3", "2": "OW"},
    "C1": {"1": "3V3", "2": "GND"},
    "J2": {"1": "3V3", "2": "OW", "3": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: tie the connector's odd/even 3V3 pads, run up the left margin, and feed
# the U1/R1/C1 cluster along a top lane that clears the sensor's top pads.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.2, 117.0), (102.2, 104.4)], 0.35)
pcb.track("3V3", [(102.2, 106.0), pcb.pad_xy("J2", "1")], 0.35)
pcb.track("3V3", [(102.2, 104.4), (112.112, 104.4), pcb.pad_xy("U1", "8")], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "8"), (113.5, 105.025), (113.5, 108.0),
                  pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (112.725, 109.0), (109.175, 109.0),
                  pcb.pad_xy("R1", "1")], 0.35)

# OW (1-Wire bus): tie the connector's OW pads, up the right margin to the
# pull-up, then across the lower lane to the sensor DQ pin; J2 taps the bus.
pcb.track("OW", [pcb.pad_xy("J1", "1"), pcb.pad_xy("J1", "2")], 0.35)
pcb.track("OW", [pcb.pad_xy("J1", "1"), (117.8, 117.0), (117.8, 110.0),
                 pcb.pad_xy("R1", "2")], 0.25)
pcb.track("OW", [pcb.pad_xy("R1", "2"), (110.825, 111.5), (106.0, 111.5),
                 (106.0, 105.5), (107.0, 105.15), pcb.pad_xy("U1", "1")], 0.25)
pcb.track("OW", [pcb.pad_xy("J2", "2"), (106.0, 108.54)], 0.25)

# GND: both pours carry the plane; stitch the two SMD-only GND pads to the
# solid B.Cu pour with vias (the THT connector/probe GND pads tie in directly).
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 107.888, 107.9)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 116.0, 108.8)], 0.3)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXS-006 DS18B20", 110.0, 115.5, 0.9)
pcb.silk("1-Wire T", 110.0, 117.0, 0.8)
pcb.silk("PIN1", 118.7, 116.6, 0.8)
pcb.silk("AXS-006 rev0.1", 110.0, 113.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("J2: 3V3 / OW / GND", 110.0, 114.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
