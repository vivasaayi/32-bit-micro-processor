#!/usr/bin/env python3
"""Generate the AXS-034 INA219 current/power monitor PMOD module PCB.

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- 2-layer, 26 x 32 mm frame. PMOD plug J1 on the bottom edge at rotation 270
  with its body flush to the edge, mating pins overhanging toward the host.
- INA219 (U1) sits centre-board. Its high-side sense pins IN+ (pin 8) / IN-
  (pin 7) face the right side where the 2512 shunt R5 and the 3-pin load
  terminal J2 live. That whole VIN_P/VIN_M path is poured/routed with wide
  copper (the load current up to a few amps flows supply -> R5 -> load).
- I2C SDA/SCL leave the left side to the pull-up chain (R1/R2 + cut-jumpers
  JP1/JP2) and drop into the connector. Address jumpers JP3 (A0) / JP4 (A1)
  sit above U1. GND pours on both layers; SMD-only GND pads stitch via a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-034-ina219"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-034 INA219 Current/Power Monitor PMOD Module",
    rev="0.1-layout",
    size=(30.0, 32.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "A0": "/A0",
    "A1": "/A1",
    "VIN_P": "/VIN_P",
    "VIN_M": "/VIN_M",
    "NC1": "unconnected-(J1-Pin_1-Pad1)",
    "NC2": "unconnected-(J1-Pin_2-Pad2)",
    "NC3": "unconnected-(J1-Pin_3-Pad3)",
    "NC4": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 121.35, 125.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm",
        "U1", "INA219", 112.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_2512_6332Metric", "R5", "0.1R 1% 2W", 119.5, 108.0, 270)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical",
        "J2", "LOAD PATH", 125.0, 108.0, 0, hide_reference=False)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 110.0, 118.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "A0", 110.0, 104.5, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP4", "A1", 114.8, 104.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 113.73, 117.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 116.27, 117.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 113.73, 121.0, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 116.27, 121.0, 270)

# Mirror the schematic procurement fields for the parity check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "INA219AIDR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/ina219.pdf",
           "Description": "High-side current shunt and power monitor, 26 V bus"},
    "R5": {"Manufacturer": "Bourns", "MPN": "CRA2512-FZ-R100ELF",
           "Description": "Current shunt (kelvin-route the sense traces at layout)"},
    "J2": {"Description": "1 supply-in, 2 load-out (through shunt), 3 GND reference"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Supply decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "A0 select: 1-2 GND (default), 2-3 VDD"},
    "JP4": {"Description": "A1 select: 1-2 GND (default), 2-3 VDD"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "NC1", "3": "NC3", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "NC2", "4": "NC4", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "A1", "2": "A0", "3": "SDA", "4": "SCL",
           "5": "3V3", "6": "GND", "7": "VIN_M", "8": "VIN_P"},
    "R5": {"1": "VIN_P", "2": "VIN_M"},
    "J2": {"1": "VIN_P", "2": "VIN_M", "3": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "A0", "3": "3V3"},
    "JP4": {"1": "GND", "2": "A1", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# High-current load path: J2 supply-in -> shunt R5 -> J2 load-out, plus the
# INA219 kelvin sense taps (thin) at each end of the shunt.  Wide copper for
# the J2<->R5 segments (several amps), narrow for the sense pins.
pcb.track("VIN_P", [pcb.pad_xy("R5", "1"), pcb.pad_xy("J2", "1")], 0.8)
pcb.track("VIN_P", [pcb.pad_xy("U1", "8"), pcb.pad_xy("R5", "1")], 0.4)
pcb.track("VIN_M", [pcb.pad_xy("R5", "2"), pcb.pad_xy("J2", "2")], 0.8)
pcb.track("VIN_M", [pcb.pad_xy("U1", "7"), pcb.pad_xy("R5", "2")], 0.4)

# 3V3: connector -> C1 -> right group (U1 VS, R1/R2 pull-ups); a left riser
# carries it up to a top rail feeding the address jumpers.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)
v3 = pcb.via("3V3", 109.225, 119.0)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (108.65, 119.0), v3], 0.35, B)
pcb.track("3V3", [v3, pcb.pad_xy("C1", "1"), (109.225, 116.0), (114.475, 116.0)], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (114.475, 116.0)], 0.35)
pcb.track("3V3", [(113.73, 116.0), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [(114.475, 116.0), (116.27, 116.0), pcb.pad_xy("R2", "1")], 0.35)
pcb.track("3V3", [(109.225, 116.0), (107.0, 116.0), (107.0, 102.5), (116.1, 102.5)], 0.35)
pcb.track("3V3", [(111.3, 102.5), pcb.pad_xy("JP3", "3")], 0.3)
pcb.track("3V3", [(116.1, 102.5), pcb.pad_xy("JP4", "3")], 0.3)

# 3V3 pull-up feeds (short verticals on each connector column).
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# SDA: U1 -> (B.Cu diagonal) -> JP1/J1 SDA column.  Jumper and connector share
# the x=113.73 column so JP1.2 -> J1.7 is a straight drop.
vsda = pcb.via("SDA", 108.0, 114.0)
pcb.track("SDA", [pcb.pad_xy("U1", "3"), (108.0, 111.635), vsda], 0.25)
pcb.track("SDA", [vsda, (113.73, 122.5), pcb.pad_xy("J1", "7")], 0.25, B)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)

# SCL: U1 -> (B.Cu diagonal) -> JP2/J1 SCL column (x=116.27).
vscl = pcb.via("SCL", 109.525, 114.3)
pcb.track("SCL", [pcb.pad_xy("U1", "4"), vscl], 0.25)
pcb.track("SCL", [vscl, (116.27, 122.5), pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)

# A0: JP3 centre pin down to U1 pin 2 (F.Cu, clear left channel); approach the
# pad from below so it stays clear of the A1 pad directly above it.
pcb.track("A0", [pcb.pad_xy("JP3", "2"), (110.0, 107.0), (111.0, 108.5),
                 (111.0, 110.8), pcb.pad_xy("U1", "2")], 0.25)

# A1: JP4 centre pin -> B.Cu hop across the top of U1 -> U1 pin 1.
va1a = pcb.via("A1", 114.8, 105.8)
va1b = pcb.via("A1", 109.2, 107.8)
pcb.track("A1", [pcb.pad_xy("JP4", "2"), va1a], 0.25)
pcb.track("A1", [va1a, va1b], 0.25, B)
pcb.track("A1", [va1b, pcb.pad_xy("U1", "1")], 0.25)

# GND: pours carry the plane on both layers; stitch the SMD-only GND pads to
# the pour through a via.  THT GND pads (J1.9/10, J2.3) auto-connect.
pcb.connect_pad("GND", "U1", "6", [(112.5, 111.635), pcb.via("GND", 112.5, 114.0)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 110.775, 119.5)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [pcb.via("GND", 108.0, 105.5)], 0.3)
pcb.connect_pad("GND", "JP4", "1", [pcb.via("GND", 112.8, 105.5)], 0.3)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXS-034 INA219", 108.0, 101.0, 0.9)
pcb.silk("PWR MONITOR", 108.0, 122.5, 0.8)
pcb.silk("PIN1", 122.0, 123.2, 0.7)
pcb.silk("VIN+ VIN- GND", 121.6, 108.0, 0.7, angle=90)
pcb.silk("AXS-034 rev0.1", 108.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x40-0x45 JP3/JP4", 108.0, 112.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
