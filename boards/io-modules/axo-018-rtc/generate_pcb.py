#!/usr/bin/env python3
"""Generate the AXO-018 DS3231 RTC + coin cell module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(134,152), 34 x 52 mm - larger than the family
  default (20x25) to seat the 20 mm Keystone 3034 coin-cell holder (~24 mm
  wide courtyard) and to open up clean routing channels. Documented
  deviation in LAYOUT_REVIEW_NOTES.md.
- PMOD plug on the bottom edge at rotation 270, body flush to the edge,
  mating pins overhanging toward the host socket (as in axs-007).
- BT1 coin holder occupies the top third; U1 DS3231 sits below it, then a
  decoupling band, a resistor band, the jumper band, and finally the plug.
- Routing discipline: horizontal transport on B.Cu lanes in the open channel
  between U1 and the resistor band, vertical escapes on F.Cu, vias at the
  corners (Manhattan) so signal nets never collide. 3V3 distributed on an
  F.Cu spine. GND pours on both layers; SMD-only GND pads stitch through vias.
- 3.3V logic only on J1.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-018-rtc"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-018 DS3231 RTC + Coin Cell PMOD Module",
    rev="0.1-layout",
    size=(34.0, 52.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SCL": "/SCL",
    "SDA": "/SDA",
    "VBAT": "/VBAT",
    "RTC_INT_N": "/RTC_INT_N",
    "RTC_INT_OC": "/RTC_INT_OC",
    "CLK32K": "/CLK32K",
    "CLK32K_OC": "/CLK32K_OC",
    "SDA_PU": "/SDA_PU",
    "SCL_PU": "/SCL_PU",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.0, 146.5, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Battery", "BatteryHolder_Keystone_3034_1x20mm",
        "BT1", "CR2032", 117.0, 113.0, 0, silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "DS3231MZ",
        110.5, 129.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 117.0, 129.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 121.0, 129.0, 90)
# Resistor band (y=137), ordered by target so runs stay short:
#   R1 SDA_PU, R2 SCL_PU, R6 CLK32K series, R4 INT_N series,
#   R5 CLK_OC pull-up, R3 INT_OC pull-up.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 106.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 110.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 114.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 118.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 122.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 126.0, 137.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 107.0, 141.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 111.0, 141.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231M.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "DS3231MZ+TRL",
           "Datasheet": DS,
           "Description": "I2C RTC, MEMS resonator +/-5 ppm, battery backup, 2 alarms, addr 0x68"},
    "BT1": {"Manufacturer": "Keystone", "MPN": "3034",
            "Datasheet": "https://www.keyelco.com/userAssets/file/M65p22.pdf",
            "Description": "CR2032 backup cell in Keystone 3034 SMD 20 mm coin-cell holder",
            "Note": "Cell (CR2032) ordered separately; holder only on the BOM"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the open-drain ~INT/SQW output"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven ~INT line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the open-drain 32 kHz output (verified open collector in the symbol/datasheet)"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven 32 kHz line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VCC decoupling at U1"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VBAT decoupling per DS3231 datasheet (0.1 uF close to pin 6)"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
# PMOD map: 1 RTC_INT_N, 2 CLK32K, 3 SCL, 4 SDA, 5 GND, 6 3V3,
#           7 NC, 8 NC, 9 SCL, 10 SDA, 11 GND, 12 3V3.
pcb.connect({
    "J1": {
        "1": "RTC_INT_N", "3": "CLK32K", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    # DS3231MZ: 1 32KHZ, 2 VCC, 3 ~INT/SQW, 4 ~RST(NC), 5 GND, 6 VBAT, 7 SDA, 8 SCL.
    "U1": {"1": "CLK32K_OC", "2": "3V3", "3": "RTC_INT_OC", "5": "GND",
           "6": "VBAT", "7": "SDA", "8": "SCL"},
    "BT1": {"1": "VBAT", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "RTC_INT_OC"},
    "R4": {"1": "RTC_INT_OC", "2": "RTC_INT_N"},
    "R5": {"1": "3V3", "2": "CLK32K_OC"},
    "R6": {"1": "CLK32K_OC", "2": "CLK32K"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "VBAT", "2": "GND"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Manhattan scheme in the U1<->resistor channel: three parallel F.Cu
# horizontals (CLK32K_OC y134.4, RTC_INT_OC y135.2, 3V3 trunk y136.0) plus
# vertical escapes/taps on B.Cu at distinct x lanes. B(vertical) crossing
# F(horizontal) is layer-legal; parallel same-layer lines never cross.
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# GND: pours carry the plane. Stitch SMD-only GND pads through vias and tie the
# big coin-holder pad to the back plane.
pcb.via("GND", 111.0, 113.0)
pcb.via("GND", 123.0, 113.0)
pcb.via("GND", 117.0, 118.0)
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 112.975, 132.2)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 118.4, 128.225)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 122.4, 128.225)], 0.3)

# VBAT: back-side spine under the coin holder joins both spring clips; taps rise
# to U1 VBAT and the VBAT decoupling cap.
pcb.track("VBAT", [pcb.pad_xy("BT1", "1"), (106.015, 118.0)], 0.4)  # left clip
pcb.via("VBAT", 106.015, 118.0)
pcb.track("VBAT", [(127.985, 113.0), (127.985, 118.0)], 0.4)        # right clip
pcb.via("VBAT", 127.985, 118.0)
pcb.track("VBAT", [(106.015, 118.0), (106.015, 123.0), (127.985, 123.0),
                   (127.985, 118.0)], 0.4, B)
# U1.6 tap: down the right of U1 on B, hop to F just right of the body.
pcb.track("VBAT", [(114.0, 123.0), (114.0, 129.635)], 0.3, B)
pcb.via("VBAT", 114.0, 129.635)
pcb.track("VBAT", [(114.0, 129.635), pcb.pad_xy("U1", "6")], 0.3)
# C2.1 tap: down the B spine to just below C2, hop up to the lower (VBAT) pad.
pcb.track("VBAT", [(121.0, 123.0), (121.0, 131.2)], 0.3, B)
pcb.via("VBAT", 121.0, 131.2)
pcb.track("VBAT", [(121.0, 131.2), pcb.pad_xy("C2", "1")], 0.3)

# 3V3: F.Cu trunk along the top of the resistor band, fed from the plug. Short
# F taps drop to the four 3V3 resistor pins (below the trunk, clear of the two
# OC horizontals); U1.2 and C1.1 reach up on their own B lanes.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.3, 136.0)], 0.4)
pcb.track("3V3", [(104.3, 136.0), (125.175, 136.0)], 0.35)
pcb.track("3V3", [(105.175, 136.0), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [(109.175, 136.0), pcb.pad_xy("R2", "1")], 0.3)
pcb.track("3V3", [(121.175, 136.0), pcb.pad_xy("R5", "1")], 0.3)
pcb.track("3V3", [(125.175, 136.0), pcb.pad_xy("R3", "1")], 0.3)
# U1.2 (VCC): escape left of U1 then down a B lane onto the trunk.
pcb.track("3V3", [pcb.pad_xy("U1", "2"), (105.6, 128.365)], 0.3)
pcb.via("3V3", 105.6, 128.365)
pcb.track("3V3", [(105.6, 128.365), (105.6, 136.0)], 0.3, B)
pcb.via("3V3", 105.6, 136.0)
# C1.1 (3V3): escape right into the open gap (past the INT_OC tap, before C2)
# then down a B lane at x119 onto the trunk.
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (119.0, 129.775)], 0.3)
pcb.via("3V3", 119.0, 129.775)
pcb.track("3V3", [(119.0, 129.775), (119.0, 136.0)], 0.3, B)
pcb.via("3V3", 119.0, 136.0)

# CLK32K_OC: F.Cu horizontal at y134.4; U1.1 escapes left and drops onto it;
# R6.1 and R5.2 tap down through B (crossing the lower F horizontals).
pcb.track("CLK32K_OC", [pcb.pad_xy("U1", "1"), (102.0, 127.095)], 0.25)
pcb.via("CLK32K_OC", 102.0, 127.095)
pcb.track("CLK32K_OC", [(102.0, 127.095), (102.0, 134.4)], 0.25, B)
pcb.via("CLK32K_OC", 102.0, 134.4)
pcb.track("CLK32K_OC", [(102.0, 134.4), (122.825, 134.4)], 0.25)
pcb.via("CLK32K_OC", 113.175, 134.4)
pcb.track("CLK32K_OC", [(113.175, 134.4), (113.175, 136.7)], 0.25, B)
pcb.via("CLK32K_OC", 113.175, 136.7)
pcb.track("CLK32K_OC", [(113.175, 136.7), pcb.pad_xy("R6", "1")], 0.25)
pcb.via("CLK32K_OC", 122.825, 134.4)
pcb.track("CLK32K_OC", [(122.825, 134.4), (122.825, 136.7)], 0.25, B)
pcb.via("CLK32K_OC", 122.825, 136.7)
pcb.track("CLK32K_OC", [(122.825, 136.7), pcb.pad_xy("R5", "2")], 0.25)

# RTC_INT_OC: F.Cu horizontal at y135.2; U1.3 escapes left and drops onto it;
# R4.1 and R3.2 tap down through B.
pcb.track("RTC_INT_OC", [pcb.pad_xy("U1", "3"), (103.0, 129.635)], 0.25)
pcb.via("RTC_INT_OC", 103.0, 129.635)
pcb.track("RTC_INT_OC", [(103.0, 129.635), (103.0, 135.2)], 0.25, B)
pcb.via("RTC_INT_OC", 103.0, 135.2)
pcb.track("RTC_INT_OC", [(103.0, 135.2), (126.825, 135.2)], 0.25)
pcb.via("RTC_INT_OC", 117.175, 135.2)
pcb.track("RTC_INT_OC", [(117.175, 135.2), (117.175, 136.9)], 0.25, B)
pcb.via("RTC_INT_OC", 117.175, 136.9)
pcb.track("RTC_INT_OC", [(117.175, 136.9), pcb.pad_xy("R4", "1")], 0.25)
pcb.via("RTC_INT_OC", 126.825, 135.2)
pcb.track("RTC_INT_OC", [(126.825, 135.2), (126.825, 136.7)], 0.25, B)
pcb.via("RTC_INT_OC", 126.825, 136.7)
pcb.track("RTC_INT_OC", [(126.825, 136.7), pcb.pad_xy("R3", "2")], 0.25)

# SDA: plug pair -> JP1 -> U1.7. Long B lane at x115.2 up the right of U1.
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.3)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), (109.38, 141.0), pcb.pad_xy("JP1", "2")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), (107.65, 142.0)], 0.25)
pcb.via("SDA", 107.65, 142.0)
pcb.track("SDA", [(107.65, 142.0), (115.2, 142.0), (115.2, 128.365)], 0.25, B)
pcb.via("SDA", 115.2, 128.365)
pcb.track("SDA", [(115.2, 128.365), pcb.pad_xy("U1", "7")], 0.25)

# SCL: plug pair -> JP2 -> U1.8. Long B lane at x116.0.
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.3)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), (111.92, 141.5), (111.65, 141.5),
                  pcb.pad_xy("JP2", "2")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (111.65, 143.0)], 0.25)
pcb.via("SCL", 111.65, 143.0)
pcb.track("SCL", [(111.65, 143.0), (116.0, 143.0), (116.0, 127.095)], 0.25, B)
pcb.via("SCL", 116.0, 127.095)
pcb.track("SCL", [(116.0, 127.095), pcb.pad_xy("U1", "8")], 0.25)

# SDA_PU / SCL_PU: pull-up resistor bottom pad to its jumper (F, below band).
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), (106.825, 139.5), (106.35, 139.5),
                     pcb.pad_xy("JP1", "1")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), (110.825, 139.5), (110.35, 139.5),
                     pcb.pad_xy("JP2", "1")], 0.25)

# CLK32K: R6 series output straight down to plug pin 3 (F).
pcb.track("CLK32K", [pcb.pad_xy("R6", "2"), (114.825, 143.5), (114.46, 143.5),
                     pcb.pad_xy("J1", "3")], 0.25)

# RTC_INT_N: R4 series output down to plug pin 1 (F).
pcb.track("RTC_INT_N", [pcb.pad_xy("R4", "2"), (118.825, 144.0), (117.0, 144.0),
                        pcb.pad_xy("J1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-018 RTC", 117.0, 133.0, 0.9)
pcb.silk("DS3231 + CR2032", 117.0, 124.0, 0.8)
pcb.silk("PIN1", 119.5, 145.0, 0.8)
pcb.silk("AXO-018 rev0.1  I2C 0x68", 117.0, 128.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:INT 2:32k 3:SCL 4:SDA", 117.0, 143.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
