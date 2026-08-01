#!/usr/bin/env python3
"""Generate the AXS-033 sigma-delta ADC lab module PCB (20 x 38 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- First-order sigma-delta modulator: TLV3501 fast comparator (U1) closes the
  loop through the FPGA. The comparator +in is the analog input via R1; the
  -in is the R2/C1 integrator node (SD_INT). CMP_OUT -> R4 -> SD_CMP (module
  out); SD_FB (host out) drives the integrator through R2 (R3 is a DNP
  alternate). J2 is the analog-input header (AIN/GND/3V3).
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge.
  Header pads 1/3/9/10/11/12 carry SD_CMP/SD_FB/GND/GND/3V3/3V3; pads
  2,4,5,6,7,8 are the NC PMOD pins.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour
  through vias. All other nets routed explicitly.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-033-sigma-delta"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-033 Sigma-Delta ADC Lab PMOD Module",
    rev="0.1-layout",
    size=(20.0, 38.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "AIN": "/AIN",
    "CMP_INP": "/CMP_INP",
    "CMP_OUT": "/CMP_OUT",
    "SD_INT": "/SD_INT",
    "SD_CMP": "/SD_CMP",
    "SD_FB": "/SD_FB",
    "NC2": "unconnected-(J1-Pin_2-Pad2)",
    "NC4": "unconnected-(J1-Pin_4-Pad4)",
    "NC5": "unconnected-(J1-Pin_5-Pad5)",
    "NC6": "unconnected-(J1-Pin_6-Pad6)",
    "NC7": "unconnected-(J1-Pin_7-Pad7)",
    "NC8": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 131.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical",
        "J2", "ANALOG IN", 105.5, 104.5, 90, hide_reference=False)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U1", "TLV3501", 110.5, 108.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 117.0, 110.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 107.5, 113.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 107.5, 118.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "10nF 50V C0G", 107.5, 122.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "4.7k DNP", 110.0, 118.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "22nF DNP C0G", 110.0, 122.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 114.0, 122.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x3 pin header 2.54 mm",
           "Description": "Analog input header: AIN, GND, 3V3 (input range 0..3V3)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "TLV3501AIDBVR",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/tlv3501.pdf",
           "Description": "4.5 ns rail-to-rail comparator, push-pull output"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Analog input series resistor into the comparator +in"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Feedback resistor of the RC integrator (primary option)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "Integrator capacitor (primary option)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "DNP: alternative integrator resistor for time-constant experiments"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM1885C1H223JA01D",
           "Description": "DNP: alternative integrator capacitor for time-constant experiments"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven comparator output"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Comparator supply decoupling"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "SD_CMP", "3": "SD_FB", "9": "GND", "11": "3V3",
        "2": "NC2", "4": "NC4", "5": "NC5", "6": "NC6", "7": "NC7", "8": "NC8",
        "10": "GND", "12": "3V3",
    },
    "J2": {"1": "AIN", "2": "GND", "3": "3V3"},
    "U1": {"1": "SD_INT", "2": "GND", "3": "CMP_INP", "4": "3V3", "5": "CMP_OUT", "6": "GND"},
    "R1": {"1": "AIN", "2": "CMP_INP"},
    "R2": {"1": "SD_FB", "2": "SD_INT"},
    "C1": {"1": "SD_INT", "2": "GND"},
    "R3": {"1": "SD_FB", "2": "SD_INT"},
    "C2": {"1": "SD_INT", "2": "GND"},
    "R4": {"1": "CMP_OUT", "2": "SD_CMP"},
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


def p(ref, num):
    return pcb.pad_xy(ref, num)


# AIN: analog-input header down the left margin into R1.
pcb.track("AIN", [p("J2", "1"), (105.5, 113.825), p("R1", "1")], 0.25)

# CMP_INP: R1 top pad up into the comparator +in (U1.3).
pcb.track("CMP_INP", [p("R1", "2"), (107.5, 110.7), (109.362, 110.7), p("U1", "3")], 0.25)

# SD_INT: comparator -in / integrator node. U1.1 drops to B.Cu and runs down to
# the R2/C1 (+ DNP R3/C2) bus so it can duck under the SD_FB and CMP_INP lanes.
si_top = pcb.via("SD_INT", 108.5, 107.55)
si_bus = pcb.via("SD_INT", 108.5, 118.825)
pcb.track("SD_INT", [p("U1", "1"), si_top], 0.25)
pcb.track("SD_INT", [si_top, si_bus], 0.25, B)
pcb.track("SD_INT", [p("R2", "2"), p("R3", "2")], 0.25)   # bus through si_bus via
pcb.track("SD_INT", [p("R2", "2"), p("C1", "1")], 0.25)
pcb.track("SD_INT", [p("R3", "2"), p("C2", "1")], 0.25)

# SD_FB: host-driven feedback bit from J1.3 up to the R2/R3 top pads.
pcb.track("SD_FB", [p("R2", "1"), p("R3", "1")], 0.25)
pcb.track("SD_FB", [p("R3", "1"), (112.5, 118.5), (112.5, 129.5), p("J1", "3")], 0.25)

# CMP_OUT: comparator output to the series resistor R4; B.Cu spine down the
# right-of-centre gap keeps clear of the SD_FB lane.
co_top = pcb.via("CMP_OUT", 113.0, 108.5)
co_bot = pcb.via("CMP_OUT", 114.0, 124.2)
pcb.track("CMP_OUT", [p("U1", "5"), co_top], 0.25)
pcb.track("CMP_OUT", [co_top, (113.0, 123.0), co_bot], 0.25, B)
pcb.track("CMP_OUT", [co_bot, p("R4", "1")], 0.25)

# SD_CMP: R4 -> module-out PMOD pin 1 (J1.1) down the right margin.
pcb.track("SD_CMP", [p("R4", "2"), (116.35, 121.175), p("J1", "1")], 0.25)

# 3V3: left-margin trunk from the PMOD plug up to the top rail, then across to
# the analog header, U1 V+, and the C3 decoupling cap.
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], 0.5)
pcb.track("3V3", [p("J1", "11"), (102.0, 130.0), (102.0, 102.4), (110.58, 102.4), p("J2", "3")], 0.35)
pcb.track("3V3", [p("J2", "3"), (116.225, 104.5), p("C3", "1")], 0.35)
pcb.track("3V3", [p("U1", "4"), (116.225, 109.45), p("C3", "1")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 107.6, 108.5)], 0.25)
pcb.connect_pad("GND", "U1", "6", [pcb.via("GND", 112.6, 106.8)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 106.3, 123.275)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 110.9, 123.275)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 118.4, 110.0)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-033 SIGMA-DELTA", 110.0, 128.5, 0.9)
pcb.silk("PIN1", 118.7, 130.0, 0.7)
pcb.silk("AIN", 105.5, 101.8, 0.7)
pcb.silk("AXS-033 rev0.1", 110.0, 112.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:SD_CMP 2:SD_FB", 110.0, 113.7, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("TLV3501 + RC", 110.0, 115.4, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
