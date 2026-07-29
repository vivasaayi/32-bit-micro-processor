#!/usr/bin/env python3
"""Generate the AXS-028 ICS-43434 I2S MEMS microphone PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge, mating pins overhanging the host.
- ICS-43434 top-port MEMS mic U1 near the top edge, its acoustic port hole
  (non-plated) kept clear of paste/pour. GND ring pad 3 stitched to the pours.
- Signal chain: mic SD (pad6) -> series R1 (100R) -> SD net -> R2 (100k) idle
  pull-down -> PMOD pin 3 (pad5). WS/SCK are host-driven clocks to the mic.
  LR slot select through the 3-way solder jumper JP1 (default 1-2 -> GND).
- GND pours on both layers carry the plane; SMD-only GND pads via-stitched.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-028-ics43434"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-028 ICS-43434 I2S Microphone PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "WS": "/WS",
    "SCK": "/SCK",
    "SD": "/SD",
    "MIC_SD": "/MIC_SD",
    "LR": "/LR",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor_Audio", "InvenSense_ICS-43434-6_3.5x2.65mm",
        "U1", "ICS-43434", 109.5, 106.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 110.6, 102.3, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 105.5, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100k", 108.3, 113.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "L/R SLOT", 113.5, 110.5, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434",
           "Datasheet": "https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf",
           "Description": "24-bit I2S digital MEMS microphone, -26 dBFS, 65 dB SNR"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling close to the microphone"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the microphone-driven data line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
           "Description": "SD idle pull-down: the tri-stated bus reads 0 outside this mic's slot"},
    "JP1": {"Description": "I2S slot select: 1-2 LR to GND = left/WS-low (default), 2-3 LR to VDD = right/WS-high"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "WS", "3": "J1_3_NC", "5": "SD", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "WS", "2": "LR", "3": "GND", "4": "SCK", "5": "3V3", "6": "MIC_SD"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "MIC_SD", "2": "SD"},
    "R2": {"1": "SD", "2": "GND"},
    "JP1": {"1": "GND", "2": "LR", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

F = pcbnew.F_Cu
B = pcbnew.B_Cu

# --- routing -----------------------------------------------------------------
# 3V3: left feed from the plug up to a top spine, taps for C1/U1 VDD, and a
# right riser down to the L/R jumper.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.0, 116.5), (102.0, 101.3), (114.8, 101.3)], 0.35)
pcb.track("3V3", [(109.825, 101.3), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(110.4, 101.3), pcb.pad_xy("U1", "5")], 0.3)
pcb.track("3V3", [(114.8, 101.3), pcb.pad_xy("JP1", "3")], 0.35)

# WS (host->mic word select): F.Cu escape up-left of U1.1, then B.Cu across the
# top and down the right margin into the plug pin 1 (through-hole, both layers).
pcb.track("WS", [pcb.pad_xy("U1", "1"), (107.8, 104.4)], 0.25)
ws_via = pcb.via("WS", 107.8, 104.4)
pcb.track("WS", [ws_via, (116.9, 104.4), (116.9, 117.0), pcb.pad_xy("J1", "1")], 0.25, B)

# SCK (host->mic bit clock): short F.Cu escape right of U1.4, B.Cu down to plug
# pin 4 (header pad 7).
pcb.track("SCK", [pcb.pad_xy("U1", "4"), (111.3, 106.8)], 0.25)
sck_via = pcb.via("SCK", 111.3, 106.8)
pcb.track("SCK", [sck_via, (111.3, 116.0), (108.73, 117.2), pcb.pad_xy("J1", "7")], 0.25, B)

# MIC_SD: mic data out along the top, down the left edge into series R1.
pcb.track("MIC_SD", [pcb.pad_xy("U1", "6"), (109.5, 103.6), (105.5, 103.6), pcb.pad_xy("R1", "1")], 0.25)

# SD: R1 -> idle pull-down R2 -> plug pin 3 (header pad 5).
pcb.track("SD", [pcb.pad_xy("R1", "2"), (105.5, 113.0), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("SD", [pcb.pad_xy("R2", "1"), (107.475, 114.8), (111.27, 116.8), pcb.pad_xy("J1", "5")], 0.25)

# LR (slot select): mic L/R pin down and across to the jumper wiper.
pcb.track("LR", [pcb.pad_xy("U1", "2"), (108.2, 106.4), (108.2, 108.6), (113.0, 108.6),
                 (113.5, 109.1), pcb.pad_xy("JP1", "2")], 0.25)

# GND: pours on both layers carry the plane; stitch the SMD-only pads.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 111.375, 103.4)], 0.3)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 109.125, 114.0)], 0.3)
pcb.connect_pad("GND", "JP1", "1", [pcb.via("GND", 112.2, 111.6)], 0.3)
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 112.4, 107.9)], 0.3)
pcb.via("GND", 109.5, 109.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-028 I2S MIC", 109.0, 115.7, 0.8)
pcb.silk("MK1", 106.2, 104.6, 0.7)
pcb.silk("PIN1", 118.6, 116.6, 0.8)
pcb.silk("AXS-028 rev0.1", 110.0, 106.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:WS 3:SD 4:SCK", 110.0, 108.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1 1-2=L 2-3=R", 110.0, 109.9, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
