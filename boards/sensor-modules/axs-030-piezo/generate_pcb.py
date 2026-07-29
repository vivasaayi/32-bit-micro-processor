#!/usr/bin/env python3
"""Generate the AXS-030 Piezo Contact-Mic module PCB (20 x 32 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,132); PMOD plug J1 on the bottom edge at rotation
  270, body flush to the edge (as in axs-007).
- Signal chain flows top->bottom: piezo input J2 at the top; D1 Schottky clamp
  and the R1/R2/R3 mid-rail bias network in the analog zone; the ADS7042 (U1)
  in the middle with its AVDD/DVDD decoupling; then the SPI lines (CS/MISO/SCK)
  drop into the connector, R5 (~CS pull-up) and R4 (MISO series) near J1.
- GND pours on both layers; analog PIEZO/VMID kept on the top half away from
  the digital SPI lanes. B.Cu hops resolve the few crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-030-piezo"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-030 Piezo Contact Mic PMOD Module",
    rev="0.1-layout",
    size=(20.0, 32.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "PIEZO": "/PIEZO",
    "VMID": "/VMID",
    "CS_N": "/CS_N",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_SDO": "/ADC_SDO",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 125.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J2", "PIEZO DISC", 106.0, 103.0, 0, hide_reference=False)
pcb.add("Package_SO", "VSSOP-8_2.3x2mm_P0.5mm", "U1", "ADS7042", 110.5, 114.5, 90)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "D1", "BAT54S", 110.5, 104.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1M", 103.0, 112.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "1M", 103.0, 108.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "1M", 103.0, 116.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 111.5, 119.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 116.35, 120.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 116.5, 110.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 10V X7R", 116.5, 114.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 27 mm piezo disc + 1x2 header",
           "Description": "Piezo contact-mic disc terminal: 1 = signal, 2 = GND (disc brass)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/ads7042.pdf",
           "Description": "12-bit 1 MSPS SAR ADC, SPI-compatible cs-framed interface"},
    "D1": {"Manufacturer": "Nexperia", "MPN": "BAT54S,215",
           "Datasheet": "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf",
           "Description": "Schottky clamp of the piezo node to the rails"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "References the piezo charge source to mid-rail"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "Mid-rail divider, upper leg"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "Mid-rail divider, lower leg"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven data line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so the output stays released until the host selects it"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "AVDD/DVDD high-frequency decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "AVDD/DVDD bulk decoupling"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "J1_3_NC", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "PIEZO", "2": "GND"},
    "U1": {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "CS_N",
           "5": "GND", "6": "PIEZO", "7": "3V3", "8": "GND"},
    "D1": {"1": "GND", "2": "3V3", "3": "PIEZO"},
    "R1": {"1": "PIEZO", "2": "VMID"},
    "R2": {"1": "3V3", "2": "VMID"},
    "R3": {"1": "VMID", "2": "GND"},
    "R4": {"1": "ADC_SDO", "2": "MISO"},
    "R5": {"1": "3V3", "2": "CS_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: connector pins tie, a left-margin riser, then a B.Cu trunk fans the rail
# out to the center/right loads (U1 power, decoupling caps, ~CS pull-up).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.0, 124.0), (101.0, 105.5)], 0.35)
pcb.track("3V3", [(101.0, 107.175), pcb.pad_xy("R2", "1")], 0.3)
tL = pcb.via("3V3", 101.0, 108.0)
tA = pcb.via("3V3", 108.3, 108.0)
tB = pcb.via("3V3", 109.562, 108.0)
tC = pcb.via("3V3", 115.725, 108.0)
pcb.track("3V3", [tL, tC], 0.4, B)  # straight B.Cu trunk passes through tA/tB
pcb.track("3V3", [tA, (108.3, 115.9), pcb.pad_xy("U1", "1")], 0.3)  # DVDD
pcb.track("3V3", [tB, pcb.pad_xy("D1", "2")], 0.3)                   # clamp high side
pcb.track("3V3", [tB, (109.562, 108.8), (110.25, 108.8), pcb.pad_xy("U1", "7")], 0.3)  # AVDD
pcb.track("3V3", [tC, pcb.pad_xy("C1", "1"), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), (115.725, 117.0), (116.35, 117.0),
                  pcb.pad_xy("R5", "1")], 0.3)

# PIEZO: charge node from the disc header, the clamp COM, into AINP, plus the
# bias tap R1. A short B.Cu hop carries the far-left R1 tap to the node.
pcb.track("PIEZO", [pcb.pad_xy("J2", "1"), (106.0, 101.7), (111.438, 101.7),
                    pcb.pad_xy("D1", "3")], 0.25)
pcb.track("PIEZO", [pcb.pad_xy("D1", "3"), (111.438, 106.0), (112.0, 106.0),
                    (112.0, 111.8), (110.75, 111.8), pcb.pad_xy("U1", "6")], 0.25)
pv1 = pcb.via("PIEZO", 103.0, 110.0)
pv2 = pcb.via("PIEZO", 112.0, 110.0)
pcb.track("PIEZO", [pcb.pad_xy("R1", "1"), (103.0, 110.0)], 0.25)
pcb.track("PIEZO", [pv1, pv2], 0.25, B)

# VMID: the R1/R2/R3 mid-rail node runs down the right side of the resistor
# column so it clears the PIEZO tap on x=103.
pcb.track("VMID", [pcb.pad_xy("R2", "2"), (104.3, 108.825), (104.3, 115.175),
                   pcb.pad_xy("R3", "1")], 0.25)
pcb.track("VMID", [(104.3, 112.825), pcb.pad_xy("R1", "2")], 0.25)

# SCK: ADC clock down to the PMOD SCK column.
pcb.track("SCK", [pcb.pad_xy("U1", "2"), (110.25, 118.5), (108.73, 120.0),
                  pcb.pad_xy("J1", "7")], 0.25)

# ADC_SDO: ADC output up into the series resistor R4.
pcb.track("ADC_SDO", [pcb.pad_xy("U1", "3"), (110.75, 117.5), (111.5, 117.5),
                      pcb.pad_xy("R4", "1")], 0.25)

# MISO: protected output from R4 to the PMOD MISO column.
pcb.track("MISO", [pcb.pad_xy("R4", "2"), (111.5, 122.5), (111.27, 123.0),
                   pcb.pad_xy("J1", "5")], 0.25)

# CS_N: chip-select from the ADC, past the pull-up R5, into the PMOD column.
pcb.track("CS_N", [pcb.pad_xy("U1", "4"), (111.25, 117.0), (115.0, 117.0),
                   (115.0, 120.825), pcb.pad_xy("R5", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("R5", "2"), pcb.pad_xy("J1", "1")], 0.25)

# GND: pours on both layers carry the plane; stitch the SMD-only pads through
# vias (the PTH header/piezo pads land in the pour directly).
pcb.connect_pad("GND", "U1", "8", [pcb.via("GND", 109.0, 113.1)], 0.25)
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 112.8, 113.1)], 0.25)
pcb.connect_pad("GND", "D1", "1", [pcb.via("GND", 108.6, 103.55)], 0.25)
pcb.connect_pad("GND", "R3", "2", [pcb.via("GND", 103.0, 117.8)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 118.2, 110.0)], 0.25)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 118.2, 114.0)], 0.25)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXS-030 PIEZO", 105.5, 101.5, 0.8)
pcb.silk("J2 DISC", 106.0, 107.6, 0.7)
pcb.silk("PIN1", 118.7, 124.6, 0.7)
pcb.silk("AXS-030 rev0.1", 110.0, 115.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PIEZO CONTACT MIC -> ADS7042", 110.0, 117.0, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
