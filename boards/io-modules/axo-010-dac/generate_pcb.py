#!/usr/bin/env python3
"""Generate the AXO-010 dual-DAC PMOD module PCB (42 x 36 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (mirrors io-modules/axo-010-dac/generate_design.py exactly):
- Board frame (100,100)-(142,136); PMOD plug J1 on the bottom edge at rotation
  270, body flush to the edge with the 6 mm mating pins overhanging toward the
  host socket. J1 carries 3.3 V logic only (SPI top row + I2C bus-repeat).
- U2 (MCP4822 SOIC-8, SPI dual DAC) sits left-of-centre; U1 (MCP4725 SOT-23-6,
  I2C single DAC) sits right. The two waveform DACs feed 100R series resistors
  (R1..R3) that fan into the 1x04 output header J2 on the right edge.
- Pull-ups (R4/R5 via JP1/JP2), ~LDAC pull-down (R6), address jumper (JP3) and
  decoupling (C1/C2/C3) live along the top edge, away from connector traffic.
- GND pours on both copper layers carry GND; SMD-only GND pads are stitched to
  the pour with vias. Signals that would cross hop to B.Cu.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-010-dac"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-010 Dual Waveform DAC (MCP4725 I2C + MCP4822 SPI) PMOD Module",
    rev="0.1-layout",
    size=(42.0, 36.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "A0": "/A0",
    "CS_N": "/CS_N",
    "SCK": "/SCK",
    "MOSI": "/MOSI",
    "LDAC_N": "/LDAC_N",
    "DAC_I2C": "/DAC_I2C",
    "DAC_A": "/DAC_A",
    "DAC_B": "/DAC_B",
    "OUT_I2C": "/OUT_I2C",
    "OUT_A": "/OUT_A",
    "OUT_B": "/OUT_B",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
})

# --- placement -------------------------------------------------------------
# U2 (SPI DAC) sits left-of-centre above J1's SPI/I2C pins; U1 (I2C DAC) sits
# right. Both DAC output pairs face east into the R1..R3 series column and the
# J2 output header on the right edge. Support parts fill the top edge and the
# pocket between the two chips.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 121.0, 129.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U1", "MCP4725A0", 112.0, 112.0, 0)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U2", "MCP4822", 120.0, 114.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
        "J2", "DAC OUT", 139.0, 110.0, 0, hide_reference=False)

pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 135.0, 110.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 135.0, 112.54, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 135.0, 115.08, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "4.7k", 107.0, 104.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "4.7k", 111.0, 104.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 126.0, 120.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 123.0, 106.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 104.0, 116.0, 90)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 107.0, 107.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.0, 107.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x60/0x61", 116.0, 108.0, 0)

# --- pad nets (mirror the exported schematic netlist exactly) --------------
pcb.connect({
    "J1": {
        "1": "CS_N", "2": "LDAC_N", "3": "MOSI", "4": "J1_4_NC", "5": "J1_5_NC",
        "6": "SCL", "7": "SCK", "8": "SDA", "9": "GND", "10": "GND",
        "11": "3V3", "12": "3V3",
    },
    "U1": {"1": "DAC_I2C", "2": "GND", "3": "3V3", "4": "SDA", "5": "SCL", "6": "A0"},
    "U2": {"1": "3V3", "2": "CS_N", "3": "SCK", "4": "MOSI", "5": "LDAC_N",
           "6": "DAC_B", "7": "GND", "8": "DAC_A"},
    "J2": {"1": "OUT_I2C", "2": "OUT_A", "3": "OUT_B", "4": "GND"},
    "R1": {"1": "DAC_I2C", "2": "OUT_I2C"},
    "R2": {"1": "DAC_A", "2": "OUT_A"},
    "R3": {"1": "DAC_B", "2": "OUT_B"},
    "R4": {"1": "3V3", "2": "SDA_PU"},
    "R5": {"1": "3V3", "2": "SCL_PU"},
    "R6": {"1": "LDAC_N", "2": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "A0", "3": "3V3"},
})

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin header",
           "Description": "Waveform outputs: 1 OUT_I2C (MCP4725), 2 OUT_A, 3 OUT_B (MCP4822), 4 GND"},
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP4725A0T-E/CH",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/22039d.pdf",
           "Description": "12-bit DAC with EEPROM, I2C, VDD-referenced rail-to-rail output"},
    "U2": {"Manufacturer": "Microchip", "MPN": "MCP4822-E/SN",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf",
           "Description": "Dual 12-bit DAC, SPI, internal 2.048 V reference, 1x/2x gain"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series isolation on OUT_I2C (op-amp output vs cable capacitance + miswire)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series isolation on OUT_A (op-amp output vs cable capacitance + miswire)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series isolation on OUT_B (op-amp output vs cable capacitance + miswire)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~LDAC pull-DOWN: writes latch at ~CS rise by default; host raises then pulses for synchronized A+B update"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MCP4725 supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MCP4822 supply decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Module bulk decoupling (DAC output step loads)"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "MCP4725 address: 1-2 A0 to GND 0x60 (default), 2-3 A0 to VDD 0x61"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
pad = pcb.pad_xy

# 3V3: bottom power pins -> left rail -> top rail with taps to the passives and
# both chips. All on F.Cu; the GND pours void around it.
pcb.track("3V3", [pad("J1", "11"), pad("J1", "12")], 0.5)
pcb.track("3V3", [pad("J1", "11"), (102.5, 129.42), (102.5, 102.5)], 0.4)
pcb.track("3V3", [(102.5, 102.5), (122.225, 102.5)], 0.35)
pcb.track("3V3", [(106.175, 102.5), pad("R4", "1")], 0.3)
pcb.track("3V3", [(110.175, 102.5), pad("R5", "1")], 0.3)
pcb.track("3V3", [(115.225, 102.5), pad("C1", "1")], 0.3)
pcb.track("3V3", [(122.225, 102.5), pad("C2", "1")], 0.3)
pcb.track("3V3", [(102.5, 116.95), pad("C3", "1")], 0.3)
# U1 VDD feed (x=109 drop, then east into the left-column bottom pad)
pcb.track("3V3", [(109.0, 102.5), (109.0, 112.95), pad("U1", "3")], 0.3)
# U2 VDD feed from C2
pcb.track("3V3", [pad("C2", "1"), (122.225, 110.5), (117.525, 110.5), pad("U2", "1")], 0.3)
# JP3 high side (MCP4725 ADDR=VDD) ties into the U2 VDD feed lane
pcb.track("3V3", [pad("JP3", "3"), (117.3, 110.5), (117.525, 110.5)], 0.3)

# GND: both pours carry the plane; stitch SMD-only GND pads through vias.
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 109.7, 112.0)], 0.3)
pcb.connect_pad("GND", "U2", "7", [pcb.via("GND", 124.0, 113.365)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 116.775, 105.6)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 123.775, 107.6)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 105.4, 115.05)], 0.3)
pcb.connect_pad("GND", "R6", "2", [pcb.via("GND", 128.0, 120.0)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [pcb.via("GND", 114.7, 106.5)], 0.3)

# DAC output spines (F.Cu) into the R1..R3 series column and out to J2.
pcb.track("DAC_A", [pad("U2", "8"), (133.0, 112.095), (133.0, 112.54), pad("R2", "1")], 0.25)
pcb.track("DAC_B", [pad("U2", "6"), (133.0, 114.635), (133.0, 115.08), pad("R3", "1")], 0.25)
pcb.track("OUT_I2C", [pad("R1", "2"), pad("J2", "1")], 0.25)
pcb.track("OUT_A", [pad("R2", "2"), pad("J2", "2")], 0.25)
pcb.track("OUT_B", [pad("R3", "2"), pad("J2", "3")], 0.25)

# DAC_I2C: MCP4725 VOUT ducks to B.Cu on a clear top lane over to R1.
pcb.track("DAC_I2C", [pad("U1", "1"), pcb.via("DAC_I2C", 110.862, 109.5)], 0.25)
pcb.track("DAC_I2C", [(110.862, 109.5), (132.5, 109.5), (132.5, 110.0),
                      pcb.via("DAC_I2C", 132.5, 110.0)], 0.25, B)
pcb.track("DAC_I2C", [(132.5, 110.0), pad("R1", "1")], 0.25)

# A0: MCP4725 address pin east to the JP3 wiper; a short B.Cu hop ducks under
# the SCL escape column.
pcb.track("A0", [pad("U1", "6"), (114.0, 111.05), pcb.via("A0", 114.0, 111.05)], 0.25)
pcb.track("A0", [(114.0, 111.05), (116.0, 111.05), pcb.via("A0", 116.0, 111.05)], 0.25, B)
pcb.track("A0", [(116.0, 111.05), pad("JP3", "2")], 0.25)

# SDA: U1 SDA west to the pull-up jumper, with a B.Cu drop into J1.8 from below
# (the under-connector lane clears the J1.7 through-hole).
pcb.track("SDA", [pad("U1", "4"), (113.138, 114.0), (108.5, 114.0), (108.5, 109.0),
                  pad("JP1", "2")], 0.25)
pcb.track("SDA", [pcb.via("SDA", 112.11, 114.0), (112.11, 133.5), (113.38, 133.5),
                  pad("J1", "8")], 0.25, B)

# SCL: U1 SCL east one lane, B.Cu drop into J1.6 from below; pull-up jumper taps.
pcb.track("SCL", [pad("U1", "5"), (114.65, 112.0), pcb.via("SCL", 114.65, 112.5)], 0.25)
pcb.track("SCL", [(114.65, 112.5), (114.65, 133.5), (115.92, 133.5), pad("J1", "6")], 0.25, B)
pcb.track("SCL", [pad("JP2", "2"), (111.65, 110.0), (114.65, 110.0), (114.65, 112.0)], 0.25)

# Pull-up chains up to the top-edge resistors.
pcb.track("SDA_PU", [pad("R4", "2"), (107.825, 105.5), (106.35, 105.5), pad("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pad("R5", "2"), (111.825, 105.5), (110.35, 105.5), pad("JP2", "1")], 0.25)

# SPI (U2 MCP4822) down into the connector. CS ducks to B.Cu; SCK/MOSI stay on F.
pcb.track("CS_N", [pad("U2", "2"), (119.0, 113.365), pcb.via("CS_N", 119.0, 113.365)], 0.25)
pcb.track("CS_N", [(119.0, 113.365), (119.0, 125.0), (121.0, 125.0), pad("J1", "1")], 0.25, B)
pcb.track("SCK", [pad("U2", "3"), (116.0, 114.635), (116.0, 127.0), (113.38, 127.0),
                  pad("J1", "7")], 0.25)
pcb.track("MOSI", [pad("U2", "4"), (117.525, 118.8), (118.46, 118.8), pad("J1", "3")], 0.25)

# LDAC: U2 ~LDAC to the pull-down R6 and down to J1.2 (approached from the east).
pcb.track("LDAC_N", [pad("U2", "5"), (122.475, 120.0), pad("R6", "1")], 0.25)
pcb.track("LDAC_N", [(122.475, 120.0), (122.475, 131.96), pad("J1", "2")], 0.25)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXO-010 DUAL DAC", 121.0, 108.5, 0.9)
pcb.silk("MCP4725 I2C", 111.0, 116.7, 0.7)
pcb.silk("MCP4822 SPI", 120.0, 110.2, 0.7)
pcb.silk("DAC OUT", 136.5, 121.5, 0.7)
pcb.silk("PIN1", 122.6, 127.3, 0.7)
pcb.silk("AXO-010 rev0.1", 121.0, 111.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI:1CS 2MOSI 4SCK 7LDAC", 121.0, 113.2, 0.7, layer=pcbnew.B_SilkS)
pcb.silk("I2C:9SCL 10SDA  0x60/0x61", 121.0, 114.9, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
