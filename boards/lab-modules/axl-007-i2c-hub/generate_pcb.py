#!/usr/bin/env python3
"""Generate the AXL-007 I2C hub module PCB (54 x 44 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
-------------
TCA9548A 8-channel I2C mux fanning four Qwiic sockets out of a single PMOD
upstream port.

- PMOD plug J1 on the bottom edge (rot 270), body overhanging toward the host
  socket, carrying 3.3 V logic only (SDA/SCL/~RESET/3V3/GND).
- U1 (TSSOP-24) centred. Its top-row pins are the channel bus and face the four
  Qwiic sockets on the top edge; its bottom-row pins (SDA/SCL/VCC/GND/~RESET)
  face the PMOD and the upstream support row.
- The mux presents its channels left->right as CH3..CH0, so the Qwiic sockets
  are placed in that same reversed order (J5=CH3 leftmost .. J2=CH0 rightmost).
  Each channel then fans straight up to its own socket + fixed 4.7k pull-up
  pair, with no channel-to-channel crossings.
- Upstream pull-ups (R1/R2 behind JP1/JP2), the ~RESET pull-up (R11) and the
  decoupling caps (C1/C2) sit in a support row just below U1.
- GND pours on both copper layers; SMD-only GND pads are stitched to the pour
  through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-007-i2c-hub"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without routing")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-007 I2C Hub PMOD Module (TCA9548A)",
    rev="0.1-layout",
    size=(54.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3", "GND": "/GND",
    "SDA": "/SDA", "SCL": "/SCL", "RESET_N": "/RESET_N",
    "SDA_PU": "/SDA_PU", "SCL_PU": "/SCL_PU",
    "SD0": "/SD0", "SC0": "/SC0", "SD1": "/SD1", "SC1": "/SC1",
    "SD2": "/SD2", "SC2": "/SC2", "SD3": "/SD3", "SC3": "/SC3",
    "J1_1_NC": "unconnected-(J1-Pin_1-Pad1)",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_13_NC": "unconnected-(U1-SD4-Pad13)",
    "U1_14_NC": "unconnected-(U1-SC4-Pad14)",
    "U1_15_NC": "unconnected-(U1-SD5-Pad15)",
    "U1_16_NC": "unconnected-(U1-SC5-Pad16)",
    "U1_17_NC": "unconnected-(U1-SD6-Pad17)",
    "U1_18_NC": "unconnected-(U1-SC6-Pad18)",
    "U1_19_NC": "unconnected-(U1-SD7-Pad19)",
    "U1_20_NC": "unconnected-(U1-SC7-Pad20)",
})

# --- placement --------------------------------------------------------------
QWIIC = "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"

# Qwiic sockets on the top edge, reversed so the channel order matches the
# mux pin order (CH3 leftmost .. CH0 rightmost). origin -> pad1 = origin-1.5.
# CH n uses connector J(n+2): J5=CH3, J4=CH2, J3=CH1, J2=CH0.
QW_ORIGIN = {3: 107.5, 2: 120.5, 1: 133.5, 0: 146.5}
for ch, ox in QW_ORIGIN.items():
    pcb.add("Connector_JST", QWIIC, f"J{ch + 2}", f"QWIIC CH{ch}", ox, 103.6, 0)

# Mux, centred; top row = channel bus (faces the sockets).
pcb.add("Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm", "U1", "TCA9548APWR",
        127.0, 119.0, 270)

# Channel pull-up pairs, one per socket column, just above U1.
# R(3+2n)=SDn pull-up, R(4+2n)=SCn pull-up.
for ch, ox in QW_ORIGIN.items():
    sd_x = ox + 0.5   # above the SD pad (origin+0.5)
    sc_x = ox + 1.5   # above the SC pad (origin+1.5)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{3 + 2 * ch}", "4.7k",
            sd_x - 0.6, 111.5, 90)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{4 + 2 * ch}", "4.7k",
            sc_x + 0.6, 111.5, 90)

# Upstream support cluster, right of U1 (keeps the bottom-left clear for the
# PMOD signal fan-out).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 134.5, 127.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 10V X7R", 134.5, 131.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 140.0, 127.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 140.0, 131.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 145.5, 127.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 145.5, 131.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 129.0, 133.0, 0)

# PMOD plug on the bottom edge, body overhanging the edge toward the host.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 120.0, 137.4, 270,
        hide_reference=False, silk_to_fab=True)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
TCA_DS = "https://www.ti.com/lit/ds/symlink/tca9548a.pdf"
QWIIC_DS = "https://www.sparkfun.com/qwiic"
fields = {
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Module bulk decoupling"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "Upstream SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "Upstream SCL pull-up"},
    "R11": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "~RESET pull-up: hub out of reset until the host drives PMOD 2 low"},
    "JP1": {"Description": "Cut when the host or another chained module provides the upstream SDA pull-up"},
    "JP2": {"Description": "Cut when the host or another chained module provides the upstream SCL pull-up"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "TCA9548APWR", "Datasheet": TCA_DS,
           "Description": "8-channel I2C switch with reset, address 0x70"},
}
for ch in range(4):
    fields[f"J{ch + 2}"] = {
        "Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)", "Datasheet": QWIIC_DS,
        "Description": f"Qwiic socket on mux channel {ch}: 1 GND, 2 3V3, 3 SDA, 4 SCL"}
    fields[f"R{3 + 2 * ch}"] = {
        "Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
        "Description": f"Channel {ch} SDA pull-up (fixed: a deselected segment floats otherwise)"}
    fields[f"R{4 + 2 * ch}"] = {
        "Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
        "Description": f"Channel {ch} SCL pull-up (fixed)"}
pcb.set_fields(fields)

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "J1_1_NC", "3": "RESET_N", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "GND", "2": "GND", "3": "RESET_N", "4": "SD0", "5": "SC0", "6": "SD1",
        "7": "SC1", "8": "SD2", "9": "SC2", "10": "SD3", "11": "SC3", "12": "GND",
        "13": "U1_13_NC", "14": "U1_14_NC", "15": "U1_15_NC", "16": "U1_16_NC",
        "17": "U1_17_NC", "18": "U1_18_NC", "19": "U1_19_NC", "20": "U1_20_NC",
        "21": "GND", "22": "SCL", "23": "SDA", "24": "3V3",
    },
    "J2": {"1": "GND", "2": "3V3", "3": "SD0", "4": "SC0"},
    "J3": {"1": "GND", "2": "3V3", "3": "SD1", "4": "SC1"},
    "J4": {"1": "GND", "2": "3V3", "3": "SD2", "4": "SC2"},
    "J5": {"1": "GND", "2": "3V3", "3": "SD3", "4": "SC3"},
    "R3": {"1": "3V3", "2": "SD0"}, "R4": {"1": "3V3", "2": "SC0"},
    "R5": {"1": "3V3", "2": "SD1"}, "R6": {"1": "3V3", "2": "SC1"},
    "R7": {"1": "3V3", "2": "SD2"}, "R8": {"1": "3V3", "2": "SC2"},
    "R9": {"1": "3V3", "2": "SD3"}, "R10": {"1": "3V3", "2": "SC3"},
    "R1": {"1": "3V3", "2": "SDA_PU"}, "R2": {"1": "3V3", "2": "SCL_PU"},
    "R11": {"1": "3V3", "2": "RESET_N"},
    "JP1": {"1": "SDA_PU", "2": "SDA"}, "JP2": {"1": "SCL_PU", "2": "SCL"},
    "C1": {"1": "3V3", "2": "GND"}, "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ----------------------------------------------------------------
# (filled after inspecting pad coordinates)

pcb.save()
