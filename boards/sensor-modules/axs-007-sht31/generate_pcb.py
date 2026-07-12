#!/usr/bin/env python3
"""Generate the AXS-007 SHT31 module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge (footprint body ends at local
  x=6.58) and the 6 mm mating pins overhanging toward the host socket.
- Support columns are aligned with their PMOD pad x positions so the pull-up
  chains drop straight into the connector: SDA column x=108.73, SCL column
  x=111.27, ~RESET x=113.81, ALERT x=116.35, power on the left.
- SHT31 at the top edge, away from connector heat. GND pours on both layers;
  three signals hop to B.Cu to resolve crossings (SCL, ~RESET, ADDR) plus
  the ALERT return on the right margin.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-007-sht31"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-007 SHT31 Temperature/Humidity PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "ADDR": "/ADDR",
    "RESET_N": "/RESET_N",
    "ALERT": "/ALERT",
    "SHT_ALERT": "/SHT_ALERT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor_Humidity", "Sensirion_DFN-8-1EP_2.5x2.5mm_P0.5mm_EP1.1x1.7mm",
        "U1", "SHT31-DIS-B", 110.0, 103.6)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.4, 103.6, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x44/0x45", 115.4, 103.6, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 108.73, 107.6, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 111.27, 107.6, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.73, 111.4, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.27, 111.4, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 113.81, 110.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 116.35, 113.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 10V X7R", 104.6, 113.4, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Sensirion", "MPN": "SHT31-DIS-B2.5KS",
           "Datasheet": "https://sensirion.com/media/documents/213E6A3B/63A5A569/Datasheet_SHT3x_DIS.pdf",
           "Description": "Digital temperature and relative-humidity sensor, +/-0.2C +/-2%RH"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Sensor decoupling at U1 VDD"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Module bulk decoupling at the PMOD plug"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~RESET idle pull-up so an unconfigured host FPGA pin cannot float the sensor into reset"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven ALERT line (miswire tolerance per line design rules)"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address select: 1-2 ADDR low 0x44 (default), 2-3 ADDR high 0x45"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "ALERT", "3": "RESET_N", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "SDA", "2": "ADDR", "3": "SHT_ALERT", "4": "SCL",
           "5": "3V3", "6": "RESET_N", "7": "GND", "8": "GND", "9": "GND", "": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "RESET_N"},
    "R4": {"1": "SHT_ALERT", "2": "ALERT"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "ADDR", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left spine from the connector, top lane, right spine, and taps.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.2, 117.0), (102.2, 100.8)], 0.35)
pcb.track("3V3", [(102.2, 100.8), (117.6, 100.8)], 0.35)
pcb.track("3V3", [(102.2, 114.175), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(104.4, 100.8), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(117.6, 100.8), (117.6, 109.675)], 0.35)
pcb.track("3V3", [(117.6, 102.3), pcb.pad_xy("JP3", "3")], 0.3)
pcb.track("3V3", [(117.6, 106.775), pcb.pad_xy("R2", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R2", "1"), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R2", "1"), (111.27, 104.35), pcb.pad_xy("U1", "5")], 0.3)
pcb.track("3V3", [(117.6, 109.675), pcb.pad_xy("R3", "1")], 0.35)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "9", [pcb.via("GND", 110.0, 102.3)], 0.3)
pcb.connect_pad("GND", "U1", "7", [(110.4, 103.35)], 0.25)
pcb.connect_pad("GND", "U1", "8", [(110.4, 102.85)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 104.4, 105.15)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 104.6, 111.9)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [(115.4, 105.4), pcb.via("GND", 115.0, 105.9)], 0.3)

# SDA: sensor -> left margin -> connector column; pull-up chain drops in.
# A short B.Cu hop ducks under the SHT_ALERT stub at y=103.85.
sda_via_a = pcb.via("SDA", 106.2, 103.1)
sda_via_b = pcb.via("SDA", 106.2, 104.7)
pcb.track("SDA", [pcb.pad_xy("U1", "1"), (108.2, 102.2), (106.2, 102.2), sda_via_a], 0.25)
pcb.track("SDA", [sda_via_a, sda_via_b], 0.25, B)
pcb.track("SDA", [sda_via_b, (106.2, 116.6), (108.73, 116.6), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), pcb.pad_xy("JP1", "1")], 0.25)

# SCL: sensor drops through one via to B.Cu, resurfaces at the connector.
scl_via = pcb.via("SCL", 108.2, 105.4)
pcb.track("SCL", [pcb.pad_xy("U1", "4"), (108.6, 104.8), scl_via], 0.25)
pcb.track("SCL", [scl_via, (110.0, 107.2), (110.0, 116.5), (111.27, 117.7),
                  pcb.pad_xy("J1", "5")], 0.25, B)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), pcb.pad_xy("JP2", "1")], 0.25)

# ADDR: B.Cu lane above the sensor over to the address jumper.
addr_via_a = pcb.via("ADDR", 107.3, 102.9)
addr_via_b = pcb.via("ADDR", 114.0, 102.9)
pcb.track("ADDR", [pcb.pad_xy("U1", "2"), (107.3, 103.35), addr_via_a], 0.25)
pcb.track("ADDR", [addr_via_a, addr_via_b], 0.25, B)
pcb.track("ADDR", [addr_via_b, (114.7, 103.6), pcb.pad_xy("JP3", "2")], 0.25)

# RESET_N: pull-up column drops straight into the connector; the sensor pin
# joins on B.Cu.
pcb.track("RESET_N", [pcb.pad_xy("R3", "2"), pcb.pad_xy("J1", "3")], 0.25)
rst_via = pcb.via("RESET_N", 112.3, 103.85)
pcb.track("RESET_N", [pcb.pad_xy("U1", "6"), rst_via], 0.25)
pcb.track("RESET_N", [rst_via, (113.81, 105.4), pcb.pad_xy("J1", "3")], 0.25, B)

# ALERT chain: sensor -> B.Cu top lane (clears JP3 pad 3, which reaches up to
# y=101.55 on F.Cu) -> right margin -> series R -> pin 1.
alert_via_a = pcb.via("SHT_ALERT", 105.2, 101.5)
alert_via_b = pcb.via("SHT_ALERT", 116.35, 111.1)
pcb.track("SHT_ALERT", [pcb.pad_xy("U1", "3"), (105.2, 103.85), alert_via_a], 0.25)
pcb.track("SHT_ALERT", [alert_via_a, (116.7, 101.5), (116.7, 110.55), alert_via_b], 0.25, B)
pcb.track("SHT_ALERT", [alert_via_b, pcb.pad_xy("R4", "1")], 0.25)
pcb.track("ALERT", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-007 SHT31 T/RH", 110.0, 115.3, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-007 rev0.1", 110.0, 107.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:AL 2:RS 3:SCL", 110.0, 108.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("4:SDA I2C 0x44", 110.0, 110.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
