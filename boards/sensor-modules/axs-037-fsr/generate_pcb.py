#!/usr/bin/env python3
"""Generate the AXS-037 FSR + ADS7042 module PCB (20 x 34 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Signal chain: FSR terminal (J2) feeds a divider node (R1 10k lower leg to GND),
the node goes through R2 1k + C1 10nF anti-alias RC into the ADS7042 (U1) AINP;
AINM is grounded. U1 talks SPI (SCK/SDO/~CS) out to the PMOD plug (J1); R3 100R
protects the ADC-driven SDO->MISO line and R4 10k idles ~CS high. C2/C3 decouple
AVDD/DVDD. GND pours on both layers carry the ground return.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-037-fsr"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-037 Force Sensitive Resistor PMOD Module",
    rev="0.1-layout",
    size=(20.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_SDO": "/ADC_SDO",
    "ADC_IN": "/ADC_IN",
    "FSR_NODE": "/FSR_NODE",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 127.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J2", "FSR TERMINAL", 104.5, 104.5, 0, hide_reference=False)
pcb.add("Package_SO", "VSSOP-8_2.3x2mm_P0.5mm", "U1", "ADS7042", 110.0, 114.5, 0)
# Analog front end (top band): FSR node divider + anti-alias RC.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k 1%", 110.0, 105.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "1k", 113.5, 105.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "10nF 50V C0G", 116.5, 108.0, 90)
# Digital side (mid band): SDO series + CS pull-up.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 108.0, 120.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 116.5, 113.0, 90)
# Supply decoupling flanking U1.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 105.5, 112.5, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "1uF 10V X7R", 114.5, 118.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: Interlink FSR-402 target",
           "Description": "FSR terminal: 1 = 3V3, 2 = divider node (FSR polarity does not matter)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/ads7042.pdf",
           "Description": "12-bit 1 MSPS SAR ADC, SPI-compatible cs-framed interface"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Divider lower leg: sets the force-to-voltage curve"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Anti-alias RC series resistor / SAR input isolation"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven data line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so the output stays released until the host selects it"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "Anti-alias RC capacitor and SAR charge reservoir"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "AVDD/DVDD high-frequency decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "AVDD/DVDD bulk decoupling"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "J1_3_NC", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "FSR_NODE"},
    "U1": {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "CS_N",
           "5": "GND", "6": "ADC_IN", "7": "3V3", "8": "GND"},
    "R1": {"1": "FSR_NODE", "2": "GND"},
    "R2": {"1": "FSR_NODE", "2": "ADC_IN"},
    "C1": {"1": "ADC_IN", "2": "GND"},
    "R3": {"1": "ADC_SDO", "2": "MISO"},
    "R4": {"1": "3V3", "2": "CS_N"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left-margin spine up from the PMOD plug, a top rail above U1, and taps.
# Taps detour around the far (GND/CS) pad of each two-pad part.
pcb.track("3V3", [(103.65, 127.42), (103.65, 129.96)], 0.5)              # J1.11-J1.12
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.5, 126.0), (102.5, 109.0)], 0.4)
pcb.track("3V3", [(102.5, 109.0), (102.5, 104.5), (104.5, 104.5)], 0.35)  # -> J2.1
pcb.track("3V3", [(102.5, 110.8), (116.5, 110.8)], 0.35)                 # top rail
pcb.track("3V3", [(106.5, 110.8), (106.5, 113.275), pcb.pad_xy("C2", "1")], 0.3)  # C2.1
pcb.track("3V3", [pcb.pad_xy("U1", "1"), (107.6, 113.75), pcb.pad_xy("C2", "1")], 0.25)
pcb.track("3V3", [pcb.pad_xy("U1", "7"), (112.4, 114.25), (112.4, 110.8)], 0.25)
pcb.track("3V3", [(116.5, 110.8), (117.5, 110.8), (117.5, 113.825),
                  pcb.pad_xy("R4", "1")], 0.3)                            # R4.1 (around R4.2)
pcb.track("3V3", [pcb.pad_xy("C3", "1"), (113.5, 118.0), (113.5, 110.8)], 0.3)  # C3.1 (around C3.2)

# GND: pours carry the plane; stitch SMD pads and tie both pours with vias.
pcb.connect_pad("GND", "U1", "5", [(111.4, 116.0), pcb.via("GND", 111.4, 116.0)], 0.25)
pcb.connect_pad("GND", "U1", "8", [(111.4, 113.1), pcb.via("GND", 111.4, 113.1)], 0.25)
pcb.connect_pad("GND", "R1", "2", [pcb.via("GND", 110.0, 106.4)], 0.25)
pcb.connect_pad("GND", "C1", "2", [(116.5, 106.6), pcb.via("GND", 116.5, 106.6)], 0.25)
pcb.connect_pad("GND", "C2", "2", [(105.0, 111.725), pcb.via("GND", 105.0, 111.725)], 0.25)
pcb.connect_pad("GND", "C3", "2", [(114.5, 116.3), pcb.via("GND", 114.5, 116.3)], 0.25)

# SCK: U1 SCLK escapes left, drops the left channel into the plug.
pcb.track("SCK", [pcb.pad_xy("U1", "2"), (107.0, 114.25), (107.0, 125.5),
                  (108.73, 125.5), pcb.pad_xy("J1", "7")], 0.25)

# ADC_SDO: U1 SDO escapes left of the pad reach, then drops to R3 (below U1).
pcb.track("ADC_SDO", [pcb.pad_xy("U1", "3"), (107.5, 114.75), (107.5, 119.175),
                      pcb.pad_xy("R3", "1")], 0.25)

# MISO: R3 output hops to B.Cu and runs down into the plug (clears SCK on F.Cu).
miso_via_a = pcb.via("MISO", 108.0, 121.4)
miso_via_b = pcb.via("MISO", 111.27, 126.8)
pcb.track("MISO", [pcb.pad_xy("R3", "2"), miso_via_a], 0.25)
pcb.track("MISO", [miso_via_a, (111.27, 125.5), miso_via_b], 0.25, B)
pcb.track("MISO", [miso_via_b, pcb.pad_xy("J1", "5")], 0.25)

# CS_N: U1 ~CS hops to B.Cu, runs the right channel to the plug and up to R4.
cs_via_a = pcb.via("CS_N", 108.6, 117.0)
cs_via_b = pcb.via("CS_N", 116.35, 126.5)
cs_via_c = pcb.via("CS_N", 116.35, 112.6)
pcb.track("CS_N", [pcb.pad_xy("U1", "4"), (108.6, 117.0)], 0.25)
pcb.track("CS_N", [cs_via_a, (116.35, 117.0), cs_via_b], 0.25, B)
pcb.track("CS_N", [(116.35, 117.0), cs_via_c], 0.25, B)
pcb.track("CS_N", [cs_via_b, pcb.pad_xy("J1", "1")], 0.25)
pcb.track("CS_N", [cs_via_c, pcb.pad_xy("R4", "2")], 0.25)

# ADC_IN: anti-alias node. U1 AINP hops to B.Cu up to the top-band RC.
adc_via_a = pcb.via("ADC_IN", 112.9, 114.75)
adc_via_b = pcb.via("ADC_IN", 112.9, 106.5)
pcb.track("ADC_IN", [pcb.pad_xy("U1", "6"), (112.9, 114.75)], 0.25)
pcb.track("ADC_IN", [adc_via_a, (112.9, 106.5)], 0.25, B)
pcb.track("ADC_IN", [adc_via_b, pcb.pad_xy("R2", "2")], 0.25)
pcb.track("ADC_IN", [adc_via_b, (112.9, 108.775), pcb.pad_xy("C1", "1")], 0.25)

# FSR_NODE: J2 terminal to the divider (R1) and anti-alias series (R2).
pcb.track("FSR_NODE", [pcb.pad_xy("J2", "2"), (106.5, 107.04), (106.5, 104.175),
                       pcb.pad_xy("R1", "1")], 0.25)
pcb.track("FSR_NODE", [pcb.pad_xy("R1", "1"), pcb.pad_xy("R2", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-037 FSR", 110.0, 121.5, 0.9)
pcb.silk("ADS7042 SPI ADC", 110.0, 123.0, 0.7)
pcb.silk("FSR", 104.5, 101.0, 0.8)
pcb.silk("PIN1", 118.6, 125.4, 0.7)
pcb.silk("AXS-037 rev0.1", 110.0, 120.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:CS 3:MISO 4:SCK", 110.0, 121.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("5:GND 6:3V3 SPI RO", 110.0, 123.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
