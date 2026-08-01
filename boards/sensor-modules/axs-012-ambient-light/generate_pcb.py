#!/usr/bin/env python3
"""Generate the AXS-012 APDS-9301 ambient-light module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins
  overhanging toward the host socket (identical placement to axs-007).
- APDS-9301 light sensor centred at the top edge (clear window, away from
  connector heat). Support columns are aligned with their PMOD pad x positions
  so the pull-up chains drop straight into the connector: SDA column x=108.73,
  SCL column x=111.27, INT pull-up at x=113.81, series R at x=116.35.
- GND pours on both layers; a few signals hop to B.Cu to resolve crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-012-ambient-light"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-012 APDS-9301 Ambient Light PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "ADDR_SEL": "/ADDR_SEL",
    "ALS_INT": "/ALS_INT",
    "LIGHT_INT": "/LIGHT_INT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("OptoDevice", "Broadcom_APDS-9301", "U1", "APDS-9301", 110.0, 104.0, 0,
        lib_path=Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/OptoDevice.pretty"))
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.6, 103.4, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 107.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 107.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 111.4, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 111.4, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 116.35, 106.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 116.35, 110.0, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x29/0x49", 104.5, 112.5, 180)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Broadcom", "MPN": "APDS-9301-020",
           "Datasheet": "https://docs.broadcom.com/doc/AV02-2315EN",
           "Description": "Miniature ambient-light photo sensor, dual channel, I2C, lux output"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the open-drain INT output"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT line"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address: 1-2 GND 0x29 (default), 2-3 VDD 0x49, all open (cut 1-2) float 0x39"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "LIGHT_INT", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "GND", "3": "ADDR_SEL", "4": "SCL", "5": "SDA", "6": "ALS_INT"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "ALS_INT"},
    "R4": {"1": "ALS_INT", "2": "LIGHT_INT"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "ADDR_SEL", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine from the connector feeds a top rail (to U1 VDD and C1) and a
# resistor rail (R1/R2/R3 tops), plus the address jumper.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (103.65, 116.8), (102.0, 116.8),
                  (102.0, 101.5)], 0.4)
# top rail to U1 VDD and C1 decoupling
pcb.track("3V3", [(102.0, 101.5), (109.0, 101.5), pcb.pad_xy("U1", "1")], 0.35)
pcb.track("3V3", [(102.0, 104.175), pcb.pad_xy("C1", "1")], 0.35)
# resistor rail (R1 and R2 pad1 sit on it) then branch up to R3 pad1
pcb.track("3V3", [(102.0, 106.775), pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1"),
                  (114.0, 106.775), (114.0, 105.175), pcb.pad_xy("R3", "1")], 0.35)
# address jumper 3V3 (JP3 rotated 180 so pad3 is on the left, near the spine)
pcb.track("3V3", [(102.0, 112.5), pcb.pad_xy("JP3", "3")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias. The PMOD
# header GND pads (PTH) tie to the pour directly.
pcb.connect_pad("GND", "U1", "2", [(108.5, 105.8), pcb.via("GND", 108.5, 105.8)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.7, 102.625)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [(106.8, 112.5), pcb.via("GND", 106.8, 112.5)], 0.3)

# SDA: sensor -> B.Cu duck down the middle -> connector SDA column; pull-up
# chain (R1/JP1) drops straight into J1 pad 7.
sda_top = pcb.via("SDA", 112.3, 102.9)
sda_bot = pcb.via("SDA", 108.73, 115.0)
pcb.track("SDA", [pcb.pad_xy("U1", "5"), sda_top], 0.25)
pcb.track("SDA", [sda_top, (112.3, 115.0), sda_bot], 0.25, B)
pcb.track("SDA", [sda_bot, pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), sda_bot], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: sensor -> B.Cu straight down the SCL column -> connector SCL pad.
scl_top = pcb.via("SCL", 111.27, 105.6)
scl_bot = pcb.via("SCL", 111.27, 113.5)
pcb.track("SCL", [pcb.pad_xy("U1", "4"), scl_top], 0.25)
pcb.track("SCL", [scl_top, scl_bot], 0.25, B)
pcb.track("SCL", [scl_bot, pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), scl_bot], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# ADDR_SEL: sensor -> B.Cu lane over to the address jumper on the left.
addr_top = pcb.via("ADDR_SEL", 110.0, 106.0)
addr_bot = pcb.via("ADDR_SEL", 104.5, 111.5)
pcb.track("ADDR_SEL", [pcb.pad_xy("U1", "3"), addr_top], 0.25)
pcb.track("ADDR_SEL", [addr_top, (110.0, 111.5), addr_bot], 0.25, B)
pcb.track("ADDR_SEL", [addr_bot, pcb.pad_xy("JP3", "2")], 0.25)

# ALS_INT chain: sensor INT -> B.Cu top-right lane -> R3 pull-up / R4 series;
# R4 -> J1 pin 1 (LIGHT_INT) down the right margin.
ai_top = pcb.via("ALS_INT", 110.0, 101.9)
ai_bot = pcb.via("ALS_INT", 115.9, 106.825)
pcb.track("ALS_INT", [pcb.pad_xy("U1", "6"), ai_top], 0.25)
pcb.track("ALS_INT", [ai_top, (115.0, 101.9), (115.0, 106.825), ai_bot], 0.25, B)
pcb.track("ALS_INT", [ai_bot, pcb.pad_xy("R3", "2")], 0.25)
pcb.track("ALS_INT", [pcb.pad_xy("R3", "2"), pcb.pad_xy("R4", "1")], 0.25)
pcb.track("LIGHT_INT", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-012 APDS-9301 LUX", 110.0, 115.6, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-012 rev0.1", 110.0, 107.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:INT 3:SCL 4:SDA", 110.0, 108.9, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x29 (JP3 0x49)", 110.0, 110.6, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
