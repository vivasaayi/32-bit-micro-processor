#!/usr/bin/env python3
"""Generate the AXS-042 SCD40 CO2 sensor module PCB (24 x 34 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- The SCD40 is a 10.1 x 10.1 mm photoacoustic-NDIR package whose IR emitter
  pulses draw >100 mA peaks. Board frame (100,100)-(124,134); the PMOD plug
  sits on the bottom edge at rotation 270 (body flush to the edge), the sensor
  centred in the upper half well clear of connector heat.
- Decoupling matters: the 100 nF HF cap (C1) hugs the U1 VDD/GND pins, and two
  10 uF X5R bulk reservoirs (C2, C3) sit right beside it so the emitter pulse
  current is sourced locally, not down the PMOD 3V3 pin.
- I2C pull-ups (R1/R2) with cut jumpers (JP1/JP2) drop into the SCL/SDA
  connector columns. GND pours on both layers carry the return + thermal pad.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-042-scd40"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-042 SCD40 CO2 Sensor PMOD Module",
    rev="0.1-layout",
    size=(24.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.35, 127.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor", "Sensirion_SCD4x-1EP_10.1x10.1mm_P1.25mm_EP4.8x4.8mm",
        "U1", "SCD40", 112.0, 110.0)
# Pull-up chains stacked in the connector's SDA / SCL columns (gold pattern):
# R (3V3 top) -> _PU junction -> JP -> signal straight down to the plug.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 110.73, 118.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 110.73, 122.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 113.27, 118.5, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 113.27, 122.5, 270)
# Decoupling clustered on the right, close to the U1 VDD/GND edge.
# rot270 puts each 3V3 pad up toward the y=116 feed rail, GND pad down to pour.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.5, 117.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 119.0, 117.5, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 119.0, 121.0, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Sensirion", "MPN": "SCD40-D-R2",
           "Datasheet": "https://sensirion.com/media/documents/48C4B7FB/64C134E7/Sensirion_SCD4x_Datasheet.pdf",
           "Description": "Photoacoustic NDIR CO2 sensor with integrated T/RH"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD high-frequency decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Emitter-pulse bulk reservoir (datasheet minimum)"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Second reservoir to hold droop below 0.1 V during pulses"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are schematic connector pins: 1-4 NC, 5/6 SCL, 7/8 SDA,
# 9/10 GND, 11/12 3V3.
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC",
        "5": "SCL", "6": "SCL", "7": "SDA", "8": "SDA",
        "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "U1": {"6": "GND", "7": "3V3", "9": "SCL", "10": "SDA",
           "19": "3V3", "20": "GND", "21": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine up from the plug, a feed rail across the band at y=116, taps
# down to the pull-up resistors and the decoupling caps, riser to U1.7, and a
# B.Cu jump up the middle to the duplicate top-side VDD pad (U1.19).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (105.65, 116.0)], 0.4)
pcb.track("3V3", [(105.65, 116.0), (119.0, 116.0)], 0.4)
pcb.track("3V3", [(110.73, 116.0), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [(113.27, 116.0), pcb.pad_xy("R2", "1")], 0.35)
pcb.track("3V3", [(110.75, 116.0), pcb.pad_xy("U1", "7")], 0.35)
pcb.track("3V3", [(116.5, 116.0), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(119.0, 116.0), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(119.0, 116.0), (120.6, 116.0), (120.6, 120.05), pcb.pad_xy("C3", "1")], 0.35)
# Top-side VDD (U1.19): F.Cu stub up over the package edge, B.Cu down the
# centre, resurface on the U1.7 riser.
v19a = pcb.via("3V3", 110.75, 104.4)
pcb.track("3V3", [pcb.pad_xy("U1", "19"), v19a], 0.3)
pcb.track("3V3", [v19a, (110.75, 115.5)], 0.3, B)
pcb.via("3V3", 110.75, 115.5)

# SDA: sensor pad escapes on B.Cu down past the pull-up column into the plug;
# the pull-up jumper drops straight into the same connector pad on F.Cu.
sda_top = pcb.via("SDA", 114.5, 115.2)
pcb.track("SDA", [pcb.pad_xy("U1", "10"), sda_top], 0.25)
pcb.track("SDA", [sda_top, (114.5, 125.5), (110.73, 125.5)], 0.25, B)
pcb.via("SDA", 110.73, 125.5)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: same idea, straight B.Cu drop under its own pull-up column.
scl_top = pcb.via("SCL", 113.25, 115.2)
pcb.track("SCL", [pcb.pad_xy("U1", "9"), scl_top], 0.25)
pcb.track("SCL", [scl_top, (113.27, 124.5)], 0.25, B)
pcb.via("SCL", 113.27, 124.5)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# GND: both pours carry the plane; stitch every SMD-only GND pad through a via
# and drop a few plain stitching vias to tie the top and bottom pours together.
pcb.connect_pad("GND", "U1", "6", [pcb.via("GND", 108.7, 114.8)], 0.3)
pcb.connect_pad("GND", "U1", "20", [pcb.via("GND", 109.5, 104.4)], 0.3)
pcb.via("GND", 112.0, 110.0)  # exposed thermal pad (U1.21) to the B.Cu pour
pcb.connect_pad("GND", "J1", "9", [pcb.via("GND", 108.19, 125.6)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 117.6, 117.775)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 118.0, 119.0)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 118.0, 121.95)], 0.3)
pcb.via("GND", 103.0, 112.0)
pcb.via("GND", 103.0, 124.0)
pcb.via("GND", 121.5, 110.0)
pcb.via("GND", 121.5, 124.0)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-042 SCD40 CO2", 112.0, 102.0, 0.9)
pcb.silk("I2C 0x62", 112.0, 124.5, 0.8)
pcb.silk("PIN1", 121.0, 125.9, 0.8)
pcb.silk("AXS-042 rev0.1", 112.0, 109.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SCD40 NDIR CO2/T/RH", 112.0, 111.3, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
