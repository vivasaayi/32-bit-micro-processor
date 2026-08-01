#!/usr/bin/env python3
"""Generate the AXO-019 memory-sampler PMOD module PCB (42 x 36 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (mirrors io-modules/axo-019-memory/generate_design.py exactly):
- Board frame (100,100)-(142,136); PMOD plug J1 on the bottom edge at rotation
  270, body flush to the edge with the 6 mm mating pins overhanging toward the
  host socket. J1 carries 3.3 V logic only (Type-2 SPI top row + I2C on the
  bus-repeat pins 9/10).
- U2 (W25Q128JVS SPI NOR flash, SOIC-8 5.3 mm) sits left-of-centre facing the
  SPI corner of the connector; U1 (24LC256 I2C EEPROM, SOIC-8 3.9 mm) sits
  right, facing the I2C bus-repeat pads. Support parts (pull-ups, straps,
  decoupling) live along the top edge away from connector traffic.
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

PROJECT = "axo-019-memory"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-019 Memory Sampler (24LC256 EEPROM + W25Q128 NOR Flash) PMOD Module",
    rev="0.1-layout",
    size=(42.0, 36.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SDA": "/SDA",
    "SCL": "/SCL",
    "SCK": "/SCK",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "CS_N": "/CS_N",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "EE_A0": "/EE_A0",
    "EE_WP": "/EE_WP",
    "FLASH_DO": "/FLASH_DO",
    "FLASH_WP_N": "/FLASH_WP_N",
    "FLASH_HOLD_N": "/FLASH_HOLD_N",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -------------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 121.0, 129.42, 270, hide_reference=False,
        silk_to_fab=True)

# Memories. U2 flash (SPI) on the left with its right column sitting over the
# SPI plug pads; U1 EEPROM (I2C) on the right.
pcb.add("Package_SO", "SOIC-8_5.3x5.3mm_P1.27mm", "U2", "W25Q128JVS", 112.3, 116.0, 0)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "24LC256", 129.0, 116.0, 0)

# Top-edge support band (pull-ups + decoupling), left-to-right.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 105.0, 104.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 109.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 115.0, 104.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 119.0, 104.0, 0)
# R3 (FLASH_DO -> MISO series) lives in the open band below U2, close to both
# the flash DO pad and the MISO plug pad, so neither net has to cross the band.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 110.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 127.0, 104.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 131.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 135.0, 104.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 139.0, 108.5, 90)

# I2C pull-up disconnect jumpers, above U1.
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 127.0, 108.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 131.0, 108.0, 0)
# EEPROM straps: A0 to the left of U1 (near U1.1), WP to the right (near U1.7).
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "A0 0x50/0x51", 122.5, 116.0, 90)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP4", "WP OFF/ON", 136.5, 116.0, 90)

# --- pad nets (mirror the exported schematic netlist exactly) --------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "EE_A0", "2": "GND", "3": "GND", "4": "GND",
           "5": "SDA", "6": "SCL", "7": "EE_WP", "8": "3V3"},
    "U2": {"1": "CS_N", "2": "FLASH_DO", "3": "FLASH_WP_N", "4": "GND",
           "5": "MOSI", "6": "SCK", "7": "FLASH_HOLD_N", "8": "3V3"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "FLASH_DO", "2": "MISO"},
    "R4": {"1": "3V3", "2": "FLASH_WP_N"},
    "R5": {"1": "3V3", "2": "FLASH_HOLD_N"},
    "R6": {"1": "3V3", "2": "CS_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "EE_A0", "3": "3V3"},
    "JP4": {"1": "GND", "2": "EE_WP", "3": "3V3"},
})

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
EEPROM_DS = "https://ww1.microchip.com/downloads/en/DeviceDoc/24AA256-24LC256-24FC256-Data-Sheet-20001203X.pdf"
FLASH_DS = "https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "24LC256-I/SN", "Datasheet": EEPROM_DS,
           "Description": "32 KB I2C EEPROM, byte/page writable, addr 0x50/0x51 via A0"},
    "U2": {"Manufacturer": "Winbond", "MPN": "W25Q128JVSIQ", "Datasheet": FLASH_DS,
           "Description": "128 Mbit (16 MB) SPI NOR flash, 208-mil SOIC-8, ECP5 boot-flash family"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the flash-driven MISO line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~WP pull-up: status-register writes allowed; IO2 idle high for future quad use"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~HOLD pull-up so a floating host cannot pause the flash mid-transfer"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so the flash stays deselected before FPGA config"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 EEPROM decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U2 flash decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for flash program/erase current"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "EEPROM address: 1-2 A0 low 0x50 (default), 2-3 A0 high 0x51 (A1/A2 tied low)"},
    "JP4": {"Description": "EEPROM write protect: 1-2 WP low = writable (default), 2-3 WP high = write-protected"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
# Layer discipline: F.Cu for pad break-outs and the power rail; B.Cu for the
# left-right crossers (CS_N spine, I2C bottom lanes) and short crossing hops.
F = pcbnew.F_Cu
B = pcbnew.B_Cu
pad = pcb.pad_xy
v = pcb.via

# === 3V3 (F.Cu top rail y=101.6, drops to every 3V3 pad) ===================
RAIL = 101.6
pcb.track("3V3", [(101.5, RAIL), (139.0, RAIL)], 0.4)
pcb.track("3V3", [(139.0, RAIL), (141.0, RAIL), (141.0, 109.45), pad("C3", "1")], 0.35)
pcb.track("3V3", [pad("J1", "11"), (101.5, 127.0), (101.5, RAIL)], 0.4)
pcb.track("3V3", [pad("J1", "11"), pad("J1", "12")], 0.4)
for ref in ("R6", "R4", "C2", "R5", "R1", "R2", "C1"):
    px, _ = pad(ref, "1")
    pcb.track("3V3", [(px, RAIL), pad(ref, "1")], 0.35)
# U1 VDD + strap 3V3: C1 feeds U1.8; JP4.3 and JP3.3 join U1.8.
pcb.track("3V3", [pad("U1", "8"), (133.5, 114.095), (134.225, 110.0), pad("C1", "1")], 0.3)
pcb.track("3V3", [pad("JP4", "3"), (134.0, 114.3), (133.5, 114.095)], 0.3)
jp3_v1 = v("3V3", 122.5, 114.5)
jp3_v2 = v("3V3", 131.0, 114.5)
pcb.track("3V3", [pad("JP3", "3"), jp3_v1], 0.3)
pcb.track("3V3", [jp3_v1, jp3_v2], 0.3, B)
pcb.track("3V3", [jp3_v2, pad("U1", "8")], 0.3)
# U2 VDD tap up to C2.
pcb.track("3V3", [pad("U2", "8"), (115.888, 112.0), (114.225, 106.5), pad("C2", "1")], 0.3)

# === GND (pours carry the plane; stitch SMD-only pads through vias) =========
pcb.track("GND", [pad("U1", "2"), pad("U1", "3"), pad("U1", "4")], 0.25)
pcb.connect_pad("GND", "U1", "3", [v("GND", 125.0, 116.635)], 0.25)
pcb.connect_pad("GND", "U2", "4", [v("GND", 108.713, 119.5)], 0.25)
pcb.connect_pad("GND", "C1", "2", [v("GND", 135.775, 106.5)], 0.3)
pcb.connect_pad("GND", "C2", "2", [v("GND", 115.775, 106.5)], 0.3)
pcb.connect_pad("GND", "C3", "2", [v("GND", 139.0, 105.5)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [v("GND", 122.5, 118.7)], 0.3)
pcb.connect_pad("GND", "JP4", "1", [v("GND", 136.5, 118.7)], 0.3)
# Pour-bonding stitch vias in open copper.
v("GND", 103.0, 120.0)
v("GND", 140.0, 124.0)
v("GND", 112.0, 124.0)

# === SPI to the flash / PMOD front row =====================================
# SCK: U2.6 down-left (clears the MOSI pad below) to front-row plug pad 7.
pcb.track("SCK", [pad("U2", "6"), (113.5, 117.8), (113.38, 124.0), pad("J1", "7")], 0.25)
# MOSI: U2.5 down-right to front-row plug pad 3.
pcb.track("MOSI", [pad("U2", "5"), (117.0, 120.0), (118.46, 124.0), pad("J1", "3")], 0.25)
# FLASH_DO: U2.2 down the left margin to R3.1 on B.Cu (F.Cu ~WP crosses it).
do1 = v("FLASH_DO", 107.0, 115.365)
do2 = v("FLASH_DO", 107.0, 122.0)
pcb.track("FLASH_DO", [pad("U2", "2"), do1], 0.25)
pcb.track("FLASH_DO", [do1, (107.0, 122.0)], 0.25, B)
pcb.track("FLASH_DO", [do2, (109.0, 123.5), pad("R3", "1")], 0.25)
# MISO: R3.2 on B.Cu to just above the plug, surface into front-row pad 5.
mi1 = v("MISO", 110.7, 123.5)
mi2 = v("MISO", 115.92, 126.0)
pcb.track("MISO", [pad("R3", "2"), mi1], 0.25)
pcb.track("MISO", [mi1, (115.92, 126.0)], 0.25, B)
pcb.track("MISO", [mi2, pad("J1", "5")], 0.25)
# ~WP pull-up strap (F.Cu, far-left margin, up to R4).
pcb.track("FLASH_WP_N", [pad("U2", "3"), (105.8, 116.635), (105.8, 107.0),
                         (109.825, 105.0), pad("R4", "2")], 0.25)
# ~HOLD pull-up strap (F.Cu, exit right of the pad column, up to R5).
pcb.track("FLASH_HOLD_N", [pad("U2", "7"), (117.5, 115.365), (117.5, 106.5),
                           (119.825, 105.0), pad("R5", "2")], 0.25)

# === CS_N: B.Cu spine ties U2.1, the R6 pull-up and front-row plug pad 1 ====
r6cs = v("CS_N", 105.825, 106.0)
u2cs = v("CS_N", 108.713, 113.0)
pcb.track("CS_N", [pad("R6", "2"), r6cs], 0.25)
pcb.track("CS_N", [pad("U2", "1"), u2cs], 0.25)
pcb.track("CS_N", [r6cs, (108.0, 109.0), (108.0, 127.0), (120.5, 127.0),
                   (121.0, 128.6), pad("J1", "1")], 0.25, B)
pcb.track("CS_N", [u2cs, (108.0, 113.0)], 0.25, B)

# === I2C ===================================================================
# Pull-up chains: R -> disconnect jumper (F.Cu), jumper -> bus (B.Cu tap).
pcb.track("SDA_PU", [pad("R1", "2"), pad("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pad("R2", "2"), pad("JP2", "1")], 0.25)
# SDA bus (B.Cu) at x=134: U1.5 + JP1.2 (tap joins above the SCL bus) + bottom
# lane to back-row plug pad 8.
sda_v = v("SDA", 134.0, 117.905)
jp1_v = v("SDA", 127.65, 109.0)
pcb.track("SDA", [pad("U1", "5"), sda_v], 0.25)
pcb.track("SDA", [pad("JP1", "2"), jp1_v], 0.25)
pcb.track("SDA", [jp1_v, (134.0, 109.0), sda_v, (134.0, 135.0), (113.38, 135.0),
                  pad("J1", "8")], 0.25, B)
# SCL bus (B.Cu) at x=133: U1.6 + JP2.2 (F tap crossing the SDA tap) + bottom
# lane to back-row plug pad 6.
scl_v = v("SCL", 133.0, 116.635)
jp2_v = v("SCL", 133.0, 110.0)
pcb.track("SCL", [pad("U1", "6"), scl_v], 0.25)
pcb.track("SCL", [pad("JP2", "2"), jp2_v], 0.25)
pcb.track("SCL", [scl_v, (133.0, 110.0)], 0.25, B)
pcb.track("SCL", [scl_v, (133.0, 133.5), (115.92, 133.5), pad("J1", "6")], 0.25, B)
# EEPROM address / write-protect straps to their U1 pins (F.Cu).
pcb.track("EE_A0", [pad("U1", "1"), (124.5, 115.0), pad("JP3", "2")], 0.25)
pcb.track("EE_WP", [pad("U1", "7"), (134.0, 115.7), pad("JP4", "2")], 0.25)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXO-019 MEMORY", 121.0, 124.5, 0.9)
pcb.silk("EEPROM + NOR FLASH", 121.0, 126.2, 0.8)
pcb.silk("PIN1", 124.5, 130.0, 0.8)
pcb.silk("U2 W25Q128 SPI", 111.0, 121.5, 0.7)
pcb.silk("U1 24LC256 I2C 0x50", 129.0, 121.5, 0.7)
pcb.silk("AXO-019 rev0.1", 121.0, 116.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI 1-4  I2C 9/10", 121.0, 117.7, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
