#!/usr/bin/env python3
"""Generate the AXS-015 APDS-9960 module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging.
- APDS-9960 at the top edge (optical window faces up), decoupling C1 and bulk
  C2 hugging its VDD. Bus pull-ups (R1/R2) with cut-jumpers (JP1/JP2), the INT
  open-drain pull-up (R3) and its series protection (R4) fill the middle band,
  columns aligned to the connector pads so signals drop straight in.
- GND pours on both layers carry GND; SMD-only pads stitch to the pour via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-015-apds9960"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-015 APDS-9960 Gesture/Proximity/RGB PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "GST_INT": "/GST_INT",
    "GESTURE_INT": "/GESTURE_INT",
    "LED_K": "/LED_K",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor", "Avago_APDS-9960", "U1", "APDS-9960", 110.0, 104.0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.2, 104.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 104.6, 108.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 108.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 108.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 112.4, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 112.4, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 113.81, 108.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 116.35, 112.4, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Broadcom", "MPN": "APDS-9960",
           "Datasheet": "https://docs.broadcom.com/doc/AV02-4191EN",
           "Description": "Digital proximity, ambient light, RGB, and gesture sensor, I2C"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD high-frequency decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for the IR LED drive pulses (up to 100 mA bursts)"},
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
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "GESTURE_INT", "3": "J1_3_NC", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "SDA", "2": "GST_INT", "3": "LED_K", "4": "LED_K",
           "5": "3V3", "6": "GND", "7": "SCL", "8": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "GST_INT"},
    "R4": {"1": "GST_INT", "2": "GESTURE_INT"},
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

# 3V3: left spine up from the connector, feeding the bulk/decoupling caps and
# the sensor VDD, then a top rail across the pull-up resistors.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.4, 117.2), (102.4, 104.775)], 0.35)
pcb.track("3V3", [(102.4, 109.45), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(102.4, 104.775), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), pcb.pad_xy("U1", "8")], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "8"), (108.73, 106.2), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("R2", "1"), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (111.455, 106.2), pcb.pad_xy("R2", "1")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "6", [pcb.via("GND", 110.485, 106.2)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.2, 102.4)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 103.8, 107.55)], 0.3)

# SDA: sensor pad drops to B.Cu and runs down the left of the resistor column
# straight into the connector; the pull-up jumper joins on F.Cu.
sda_via = pcb.via("SDA", 107.0, 103.3)
pcb.track("SDA", [pcb.pad_xy("U1", "1"), sda_via], 0.25)
pcb.track("SDA", [sda_via, (107.0, 116.8), (108.73, 117.6), pcb.pad_xy("J1", "7")], 0.25, B)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: sensor pad drops to B.Cu just left of the GND stitch and runs down the
# right of the resistor column into the connector.
scl_via = pcb.via("SCL", 109.515, 106.2)
pcb.track("SCL", [pcb.pad_xy("U1", "7"), scl_via], 0.25)
pcb.track("SCL", [scl_via, (109.515, 108.2), (112.6, 109.4), (112.6, 116.8),
                  (111.27, 117.6), pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# LED_K: internal 2-pad net (LDR sink joined to the LED cathode) - short bridge.
pcb.track("LED_K", [pcb.pad_xy("U1", "3"), pcb.pad_xy("U1", "4")], 0.25)

# GST_INT: open-drain INT node from the sensor to its pull-up (R3) and the
# series-protection resistor (R4), routed on F.Cu above the resistor rail.
pcb.track("GST_INT", [pcb.pad_xy("U1", "2"), (109.515, 102.3), (114.8, 102.3),
                      (114.8, 109.425), pcb.pad_xy("R3", "2")], 0.25)
pcb.track("GST_INT", [(114.8, 109.425), (114.8, 110.8), (116.35, 111.3),
                      pcb.pad_xy("R4", "1")], 0.25)

# GESTURE_INT: protected INT leaves R4 straight down the right column to pin 1.
pcb.track("GESTURE_INT", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-015 APDS-9960", 110.0, 101.0, 0.8)
pcb.silk("PIN1", 118.6, 116.6, 0.8)
pcb.silk("GESTURE/PROX/RGB", 110.0, 115.6, 0.8)
pcb.silk("AXS-015 rev0.1", 110.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x39  3V3", 110.0, 109.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1:SDA JP2:SCL", 110.0, 111.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
