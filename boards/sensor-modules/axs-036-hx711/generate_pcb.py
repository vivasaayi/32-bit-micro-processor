#!/usr/bin/env python3
"""Generate the AXS-036 HX711 load-cell ADC module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(150,146). PMOD plug on the bottom edge at rotation
  270 (body flush to the edge, mating pins overhanging), pushed to the right
  half where the digital DOUT/PD_SCK signals live.
- The load-cell screw terminal J2 sits on the TOP edge (analog zone). Its two
  bridge-signal pads (SIG_P/SIG_M) drop straight down the left side into the
  HX711 INA+/INA- analog inputs, kept clear of the digital PD_SCK/DOUT/RATE
  routing that runs on the right toward the PMOD plug.
- HX711 U1 in the middle. GND pours on both layers carry GND; SMD-only GND
  pads stitch to the pour with a via. A few digital hops use B.Cu.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-036-hx711"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-036 HX711 Load Cell ADC PMOD Module",
    rev="0.1-layout",
    size=(50.0, 50.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "DOUT": "/DOUT",
    "PD_SCK": "/PD_SCK",
    "HX_DOUT": "/HX_DOUT",
    "SIG_P": "/SIG_P",
    "SIG_M": "/SIG_M",
    "VBG": "/VBG",
    "RATE": "/RATE",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_2_NC": "unconnected-(U1-BASE-Pad2)",
    "U1_13_NC": "unconnected-(U1-XO-Pad13)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 131.35, 143.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U1", "HX711", 127.0, 126.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
        "J2", "LOAD CELL", 106.0, 108.0, 0, hide_reference=False)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "RATE 10/80Hz", 139.0, 134.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 122.3, 126.7, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 123.2, 117.5, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 128.0, 117.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 134.0, 117.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 138.0, 126.6, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 138.0, 129.2, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MURATA_C104 = "GRM188R71C104KA01D"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Avia Semiconductor", "MPN": "HX711",
           "Datasheet": "https://cdn.sparkfun.com/datasheets/Sensors/ForceFlex/hx711_english.pdf",
           "Description": "24-bit sigma-delta ADC for weigh scales, 2-wire interface"},
    "J2": {"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/4-5,08 (1715048)",
           "Description": "Load cell terminal: 1 E+ (red), 2 E- (black), 3 A+ (green), 4 A- (white)"},
    "JP1": {"Description": "HX711 RATE strap: 1-2 GND 10 Hz (default), 2-3 DVDD 80 Hz"},
    "C1": {"Manufacturer": "Murata", "MPN": MURATA_C104,
           "Description": "Band-gap reference bypass"},
    "C2": {"Manufacturer": "Murata", "MPN": MURATA_C104,
           "Description": "AVDD high-frequency decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "AVDD bulk decoupling (analog side, per datasheet)"},
    "C4": {"Manufacturer": "Murata", "MPN": MURATA_C104,
           "Description": "DVDD/VSUP decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven DOUT line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "PD_SCK pull-down: an unconfigured host must not float the part into power-down"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "DOUT", "3": "PD_SCK", "5": "J1_5_NC", "7": "J1_7_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "3V3", "2": "U1_2_NC", "3": "3V3", "4": "GND", "5": "GND", "6": "VBG",
        "7": "SIG_M", "8": "SIG_P", "9": "GND", "10": "GND", "11": "PD_SCK",
        "12": "HX_DOUT", "13": "U1_13_NC", "14": "GND", "15": "RATE", "16": "3V3",
    },
    "J2": {"1": "3V3", "2": "GND", "3": "SIG_P", "4": "SIG_M"},
    "JP1": {"1": "GND", "2": "RATE", "3": "3V3"},
    "C1": {"1": "VBG", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
    "R1": {"1": "HX_DOUT", "2": "DOUT"},
    "R2": {"1": "PD_SCK", "2": "GND"},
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


# 3V3: PMOD source, B.Cu left backbone to the load-cell E+ terminal, F stubs
# into the HX711 power pins and the decoupling / RATE-strap taps.
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], 0.5)
pcb.track("3V3", [p("J1", "11"), (117.0, 141.5), (117.0, 112.0),
                  (110.0, 109.5), p("J2", "1")], 0.4, B)
v3a = pcb.via("3V3", 123.0, 121.555)
v3b = pcb.via("3V3", 123.0, 124.095)
pcb.track("3V3", [(117.0, 120.0), v3a], 0.4, B)
pcb.track("3V3", [v3a, v3b], 0.3, B)
pcb.track("3V3", [v3a, p("U1", "1")], 0.3)
pcb.track("3V3", [v3b, p("U1", "3")], 0.3)
# Top link tying the left (U1.1) and right (U1.16) 3V3 pins together.
pcb.track("3V3", [p("U1", "1"), (124.525, 120.0), (129.475, 120.0), p("U1", "16")], 0.3)
# C2 tap onto the top link.
pcb.track("3V3", [p("C2", "1"), (122.425, 120.0), (124.525, 120.0)], 0.3)
# Right rail: U1.16 -> C3 -> C4 -> JP1 RATE-strap common (3V3 side).
pcb.track("3V3", [p("U1", "16"), (129.475, 119.5), (127.05, 119.5), p("C3", "1")], 0.3)
pcb.track("3V3", [p("C3", "1"), (127.05, 116.0), (133.225, 116.0), p("C4", "1")], 0.3)
pcb.track("3V3", [p("C4", "1"), (133.225, 116.0), (141.0, 116.0),
                  (141.0, 134.5), p("JP1", "3")], 0.3)

# SIG_P / SIG_M: analog bridge signals straight down the left side into the
# HX711 INA+ / INA- inputs, kept clear of the digital routing on the right.
pcb.track("SIG_P", [p("J2", "3"), (116.16, 130.445), p("U1", "8")], 0.25)
pcb.track("SIG_M", [p("J2", "4"), (120.5, 110.0), (120.5, 129.175), p("U1", "7")], 0.25)

# VBG reference bypass, short hop to C1.
pcb.track("VBG", [p("U1", "6"), p("C1", "1")], 0.25)

# HX_DOUT: HX711 data out -> series R1.
pcb.track("HX_DOUT", [p("U1", "12"), p("R1", "1")], 0.25)

# PD_SCK: HX711 clock in -> pull-down R2, and down to the PMOD on B.Cu.
pcb.track("PD_SCK", [p("U1", "11"), (134.0, 127.905), (134.0, 129.2), p("R2", "1")], 0.25)
v_sck = pcb.via("PD_SCK", 133.5, 130.0)
pcb.track("PD_SCK", [(134.0, 129.2), v_sck], 0.25)
pcb.track("PD_SCK", [v_sck, (131.0, 136.0), (129.0, 142.0), p("J1", "3")], 0.25, B)

# DOUT: series R1 output down to PMOD pin 1 on B.Cu.
v_dout = pcb.via("DOUT", 138.825, 127.5)
pcb.track("DOUT", [p("R1", "2"), v_dout], 0.25)
pcb.track("DOUT", [v_dout, (138.0, 135.0), (133.0, 141.0), p("J1", "1")], 0.25, B)

# RATE: HX711 rate select -> JP1 common. Routed on F.Cu up and over the top of
# the resistor field, then down the right margin, so it never crosses the DOUT /
# PD_SCK descents on B.Cu.
pcb.track("RATE", [p("U1", "15"), (131.0, 122.825), (131.0, 121.0),
                   (140.0, 121.0), (140.0, 132.0), (139.0, 133.0), p("JP1", "2")], 0.25)

# GND: pours on both layers carry the net; SMD-only pads stitch to the pour
# with a via, and open-area vias tie the F/B pours together.
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 126.3, 125.365)], 0.25)
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 126.3, 126.635)], 0.25)
pcb.connect_pad("GND", "U1", "14", [pcb.via("GND", 127.5, 124.095)], 0.25)
pcb.connect_pad("GND", "U1", "9", [pcb.via("GND", 131.2, 130.445)], 0.25)
pcb.connect_pad("GND", "U1", "10", [pcb.via("GND", 131.2, 129.175)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 123.8, 125.9)], 0.25)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 123.975, 116.3)], 0.25)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 128.95, 118.8)], 0.25)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 134.775, 119.0)], 0.25)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 137.0, 130.5)], 0.25)
pcb.connect_pad("GND", "J2", "2", [pcb.via("GND", 111.08, 111.5)], 0.25)
pcb.connect_pad("GND", "JP1", "1", [pcb.via("GND", 136.5, 135.3)], 0.25)
for gx, gy in [(103.0, 104.0), (147.0, 104.0), (103.0, 146.0), (147.0, 146.0),
               (103.0, 125.0), (147.0, 122.0), (112.5, 140.0)]:
    pcb.via("GND", gx, gy)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXS-036 HX711 LOAD CELL ADC", 118.0, 103.0, 0.9)
pcb.silk("E+", 106.0, 111.5, 0.8)
pcb.silk("E-", 111.08, 111.5, 0.8)
pcb.silk("A+", 116.16, 111.5, 0.8)
pcb.silk("A-", 121.24, 111.5, 0.8)
pcb.silk("PIN1", 133.6, 141.0, 0.8)
pcb.silk("RATE 10/80Hz", 139.0, 137.5, 0.8)
pcb.silk("AXS-036 rev0.1  HX711", 120.0, 124.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PMOD 1:DOUT 2:PD_SCK 5/11:GND 6/12:3V3", 120.0, 126.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
