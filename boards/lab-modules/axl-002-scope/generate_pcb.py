#!/usr/bin/env python3
"""Generate the AXL-002 oscilloscope front-end dual-PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- 82 x 58 mm frame (100,100)-(182,158). Two PMOD plugs on the bottom edge at
  rotation 270, bodies flush to the edge, on 22.86 mm centres (adjacent host
  sockets): J1 = DATA (D0-D7), J3 = CTRL (CLK / OTR / STBY). Both carry 3.3 V
  logic only (the ADC DRVDD rail is 3V3).
- Analog front end runs left-to-right along the top: BNC J4 + header J2 ->
  R1/R2 divider + JP3 -> D1 BAT54S clamp -> U2 OPA356 buffer -> AIN. Kept
  compact and away from the digital fan-out.
- U1 AD9280 sits centre-right; its left side (data pins 5-12, OTR pin 13) faces
  the data fan-out and J1, its right side (analog/reference pins 18-28, CLK
  pin 15, STBY pin 17) faces the reference network and J3.
- Single ground: the schematic ties AVSS/DRVSS/REFBS/clamp all to /GND, so one
  GND pour on both layers carries it; SMD-only GND pads stitch through vias.
- AVDD_F is the R5-filtered analog supply (its own routed net), not a ground.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-002-scope"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-002 Oscilloscope Front End Dual-PMOD Module",
    rev="0.1-layout",
    size=(82.0, 58.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "AIN": "/AIN",
    "AVDD_F": "/AVDD_F",
    "CLK": "/CLK",
    "OTR": "/OTR",
    "STBY": "/STBY",
    "STBY_S": "/STBY_S",
    "SIG_IN": "/SIG_IN",
    "VIN": "/VIN",
    "VREF": "/VREF",
    "REFTF": "/REFTF",
    "REFBF": "/REFBF",
    "REFSENSE": "/REFSENSE",
    "REF_DIV": "/REF_DIV",
    "D0": "/D0", "D1": "/D1", "D2": "/D2", "D3": "/D3",
    "D4": "/D4", "D5": "/D5", "D6": "/D6", "D7": "/D7",
    "ADC_D0": "/ADC_D0", "ADC_D1": "/ADC_D1", "ADC_D2": "/ADC_D2", "ADC_D3": "/ADC_D3",
    "ADC_D4": "/ADC_D4", "ADC_D5": "/ADC_D5", "ADC_D6": "/ADC_D6", "ADC_D7": "/ADC_D7",
    "ADC_OTR": "/ADC_OTR",
    "J3_2_NC": "unconnected-(J3-Pin_2-Pad2)",
    "J3_4_NC": "unconnected-(J3-Pin_4-Pad4)",
    "J3_6_NC": "unconnected-(J3-Pin_6-Pad6)",
    "J3_7_NC": "unconnected-(J3-Pin_7-Pad7)",
    "J3_8_NC": "unconnected-(J3-Pin_8-Pad8)",
    "U2_1_NC": "unconnected-(U2-NC-Pad1)",
    "U2_5_NC": "unconnected-(U2-NC-Pad5)",
    "U2_8_NC": "unconnected-(U2-NC-Pad8)",
})

# --- placement -------------------------------------------------------------
# PMOD plugs, bottom edge, 22.86 mm centres, bodies flush to the edge.
YB = 151.42
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD A: DATA", 120.0, YB, 270, hide_reference=False, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J3", "PMOD B: CTRL", 142.86, YB, 270, hide_reference=False, silk_to_fab=True)

# Analog front-end input (top-left). BNC body overhangs the top edge.
pcb.add("Connector_Coaxial", "BNC_Amphenol_B6252HB-NPP3G-50_Horizontal",
        "J4", "BNC", 111.0, 113.0, 0, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J2", "SIG IN", 122.0, 108.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "910k", 128.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100k", 128.0, 116.0, 90)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP3", "1:1 (CUT 10:1)", 134.0, 111.0, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "D1", "BAT54S", 140.0, 112.0, 0)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm",
        "U2", "OPA356", 150.0, 113.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C10", "100nF", 158.0, 113.0, 90)

# ADC.
pcb.add("Package_SO", "SSOP-28_5.3x10.2mm_P0.65mm", "U1", "AD9280ARS",
        140.0, 130.0, 0)

# Reference network + AVDD filter, right of U1. Spread on a grid with clear
# routing channels (AVDD_F row y122, reference divider/decoupling below).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10R", 150.0, 122.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C7", "10uF", 156.0, 122.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C8", "100nF", 162.0, 122.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "6.2k", 150.0, 127.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 150.0, 131.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP4", "VREF 2.0/1.25", 156.0, 129.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF", 150.0, 135.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF", 150.0, 139.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF", 157.0, 137.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "100nF", 162.0, 127.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C9", "100nF", 166.0, 120.0, 0)

# Data series resistors R7-R14 (D0-D7), column left of U1, feeding J1.
# Angle 180 so pin 2 (Dx) is on the left toward J1 and pin 1 (ADC_Dx) on the
# right toward the U1 left-side data pins.
DATA_R = ["R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14"]
for i, ref in enumerate(DATA_R):
    pcb.add("Resistor_SMD", "R_0603_1608Metric", ref, "100R",
            130.0, 124.5 + 2.4 * i, 180)

# Control resistors and strap between U1 (bottom) and J3 (top pads).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R15", "100R", 139.0, 144.0, 0)  # OTR series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R16", "100R", 143.0, 144.0, 0)  # STBY series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 147.0, 140.0, 90)   # STBY strap
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C11", "10uF", 122.0, 146.0, 0)  # bulk near J1 3V3

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AD9280_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/AD9280.pdf"
OPA356_DS = "https://www.ti.com/lit/ds/symlink/opa356.pdf"
BAT54_DS = "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf"
BNC_DS = "https://www.amphenolrf.com/b6252hb-npp3g-50.html"
MUR104 = {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"}
MUR106 = {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"}


def rfield(mpn: str, desc: str) -> dict:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO, "Description": desc}


pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J3": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x2 vertical 2.54 mm male pin header",
           "Description": "Signal input header: 1 signal, 2 GND (parallel with the BNC)"},
    "J4": {"Manufacturer": "Amphenol RF", "MPN": "B6252HB-NPP3G-50", "Datasheet": BNC_DS,
           "Description": "BNC input, parallel with J2 (stock footprint verified)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "AD9280ARSZ", "Datasheet": AD9280_DS,
           "Description": "8-bit 32 MSPS parallel ADC, single supply"},
    "U2": {"Manufacturer": "Texas Instruments", "MPN": "OPA356AIDR", "Datasheet": OPA356_DS,
           "Description": "200 MHz CMOS rail-to-rail op-amp, unity buffer driving the ADC input"},
    "D1": {"Manufacturer": "Nexperia", "MPN": "BAT54S,215", "Datasheet": BAT54_DS,
           "Description": "Input clamp: VIN held between GND-0.3V and 3V3+0.3V ahead of the buffer"},
    "JP3": {"Description": "Bridged (default) = 1:1 direct input; cut = 10.1:1 divider via R1/R2"},
    "JP4": {"Description": "Internal reference select: 1-2 (default) VREF=2.02V via R3/R4, 2-3 VREF=1.25V"},
    "R1": rfield("RC0603FR-07910KL", "Divider top leg; 910k/100k = 10.1:1 (910k is the closest E24 value to 900k)"),
    "R2": rfield("RC0603FR-07100KL", "Divider bottom leg / input bleed (100k input impedance in 1:1 mode)"),
    "R3": rfield("RC0603FR-076K2L", "REFSENSE divider top: VREF = 1.25 V x (1 + R3/R4) = 2.02 V"),
    "R4": rfield("RC0603FR-0710KL", "REFSENSE divider bottom"),
    "R5": rfield("RC0603FR-0710RL", "AVDD supply filter (with C7/C8; no stock-verified ferrite bead, documented)"),
    "R6": rfield("RC0603FR-0710KL", "STBY default-run strap: ADC active until the host drives STBY high"),
    "R7": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D0 line"),
    "R8": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D1 line"),
    "R9": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D2 line"),
    "R10": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D3 line"),
    "R11": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D4 line"),
    "R12": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D5 line"),
    "R13": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D6 line"),
    "R14": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven D7 line"),
    "R15": rfield("RC0603FR-07100RL", "Series protection on the ADC-driven out-of-range flag"),
    "R16": rfield("RC0603FR-07100RL", "Series on the host STBY control line"),
    "C3": {**MUR104, "Description": "REFTF decoupling (datasheet reference decoupling)"},
    "C4": {**MUR104, "Description": "REFBF decoupling"},
    "C5": {**MUR106, "Description": "Reference force-node bulk (datasheet: 10uF across REFTF-REFBF)"},
    "C6": {**MUR104, "Description": "VREF decoupling"},
    "C7": {**MUR106, "Description": "AVDD filter bulk (10R + 10uF)"},
    "C8": {**MUR104, "Description": "AVDD decoupling at the pin"},
    "C9": {**MUR104, "Description": "DRVDD decoupling"},
    "C10": {**MUR104, "Description": "U2 op-amp decoupling"},
    "C11": {**MUR106, "Description": "Module bulk decoupling at the PMOD plugs"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    # J1 DATA: odd pads 1/3/5/7 = PMOD 1-4 (D0-D3), 9/11 = GND/3V3;
    # even pads 2/4/6/8 = PMOD 7-10 (D4-D7), 10/12 = GND/3V3.
    "J1": {
        "1": "D0", "3": "D1", "5": "D2", "7": "D3", "9": "GND", "11": "3V3",
        "2": "D4", "4": "D5", "6": "D6", "8": "D7", "10": "GND", "12": "3V3",
    },
    # J3 CTRL: 1 CLK, 3 OTR, 5 STBY, 9/11 GND/3V3; rest NC.
    "J3": {
        "1": "CLK", "3": "OTR", "5": "STBY", "7": "J3_7_NC", "9": "GND", "11": "3V3",
        "2": "J3_2_NC", "4": "J3_4_NC", "6": "J3_6_NC", "8": "J3_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "SIG_IN", "2": "GND"},
    "J4": {"1": "SIG_IN", "2": "GND"},
    "JP3": {"1": "SIG_IN", "2": "VIN"},
    "JP4": {"1": "REF_DIV", "2": "REFSENSE", "3": "VREF"},
    "R1": {"1": "SIG_IN", "2": "VIN"},
    "R2": {"1": "VIN", "2": "GND"},
    "R3": {"1": "VREF", "2": "REF_DIV"},
    "R4": {"1": "REF_DIV", "2": "GND"},
    "R5": {"1": "3V3", "2": "AVDD_F"},
    "R6": {"1": "STBY_S", "2": "GND"},
    "R7": {"1": "ADC_D0", "2": "D0"},
    "R8": {"1": "ADC_D1", "2": "D1"},
    "R9": {"1": "ADC_D2", "2": "D2"},
    "R10": {"1": "ADC_D3", "2": "D3"},
    "R11": {"1": "ADC_D4", "2": "D4"},
    "R12": {"1": "ADC_D5", "2": "D5"},
    "R13": {"1": "ADC_D6", "2": "D6"},
    "R14": {"1": "ADC_D7", "2": "D7"},
    "R15": {"1": "ADC_OTR", "2": "OTR"},
    "R16": {"1": "STBY_S", "2": "STBY"},
    "D1": {"1": "GND", "2": "3V3", "3": "VIN"},
    "U2": {"1": "U2_1_NC", "2": "AIN", "3": "VIN", "4": "GND",
           "5": "U2_5_NC", "6": "AIN", "7": "3V3", "8": "U2_8_NC"},
    "C3": {"1": "REFTF", "2": "GND"},
    "C4": {"1": "REFBF", "2": "GND"},
    "C5": {"1": "REFTF", "2": "REFBF"},
    "C6": {"1": "VREF", "2": "GND"},
    "C7": {"1": "AVDD_F", "2": "GND"},
    "C8": {"1": "AVDD_F", "2": "GND"},
    "C9": {"1": "3V3", "2": "GND"},
    "C10": {"1": "3V3", "2": "GND"},
    "C11": {"1": "3V3", "2": "GND"},
    "U1": {
        "1": "GND", "2": "3V3",
        "5": "ADC_D0", "6": "ADC_D1", "7": "ADC_D2", "8": "ADC_D3",
        "9": "ADC_D4", "10": "ADC_D5", "11": "ADC_D6", "12": "ADC_D7",
        "13": "ADC_OTR", "14": "GND", "15": "CLK", "16": "GND", "17": "STBY_S",
        "18": "REFSENSE", "19": "GND", "20": "GND", "21": "VREF", "22": "REFTF",
        "23": "AVDD_F", "24": "REFBF", "25": "GND", "26": "VREF", "27": "AIN",
        "28": "AVDD_F",
    },
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# ===========================================================================
# Routing
# ===========================================================================
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def xy(ref, pad):
    return pcb.pad_xy(ref, pad)


def gstitch(ref, pad, vx, vy, w=0.3):
    """Tie an SMD-only GND pad to the pours through a short track + stitch via."""
    pcb.connect_pad("GND", ref, pad, [pcb.via("GND", vx, vy)], w)


# --- ADC parallel data: R.1 (ADC_Dx) straight into the U1 left column -------
ADC_MAP = [("R7", "5"), ("R8", "6"), ("R9", "7"), ("R10", "8"),
           ("R11", "9"), ("R12", "10"), ("R13", "11"), ("R14", "12")]
for i, (r, upin) in enumerate(ADC_MAP):
    net = f"ADC_D{i}"
    pcb.track(net, [xy(r, "1"), xy("U1", upin)], 0.2)

# --- Data bus D0-D3 -> J1 front row (F escape + via + B descent) ------------
FRONT = [("R7", "D0", 120.0, "1"), ("R8", "D1", 117.46, "3"),
         ("R9", "D2", 114.92, "5"), ("R10", "D3", 112.38, "7")]
for r, net, lane, jpad in FRONT:
    sx, sy = xy(r, "2")
    v = pcb.via(net, lane, sy)
    pcb.track(net, [xy(r, "2"), (lane, sy)], 0.2)          # F escape
    pcb.track(net, [(lane, sy), xy("J1", jpad)], 0.2, B)   # B descent to THT pad

# --- Data bus D4-D7 -> J1 back row (B descent + bottom strip) ---------------
# descent x lanes ordered so the lowest bottom lane gets the rightmost descent.
BACK = [("R11", "D4", 122.0, 155.0, 120.0, "2"),
        ("R12", "D5", 123.0, 155.6, 117.46, "4"),
        ("R13", "D6", 124.0, 156.2, 114.92, "6"),
        ("R14", "D7", 125.0, 156.8, 112.38, "8")]
for r, net, dx, by, upx, jpad in BACK:
    sx, sy = xy(r, "2")
    pcb.track(net, [xy(r, "2"), (dx, sy)], 0.2)            # F escape
    pcb.via(net, dx, sy)
    pcb.track(net, [(dx, sy), (dx, by), (upx, by), xy("J1", jpad)], 0.2, B)

# --- 3V3 : B.Cu trunk along y=120 with taps --------------------------------
TRUNK_Y = 120.0
pcb.track("3V3", [(107.3, TRUNK_Y), (166.0, TRUNK_Y)], 0.4, B)
# PMOD 3V3 pins (THT, both layers).
pcb.track("3V3", [xy("J1", "11"), (107.3, TRUNK_Y)], 0.4, B)
pcb.track("3V3", [xy("J1", "11"), xy("J1", "12")], 0.3, B)
pcb.track("3V3", [xy("J3", "11"), (130.16, TRUNK_Y)], 0.4, B)
pcb.track("3V3", [xy("J3", "11"), xy("J3", "12")], 0.3, B)
# C11 bulk.
pcb.track("3V3", [xy("C11", "1"), (121.05, 144.5)], 0.3)
pcb.via("3V3", 121.05, 144.5)
pcb.track("3V3", [(121.05, 144.5), (121.05, TRUNK_Y)], 0.3, B)
# U1 DRVDD pin 2.
pcb.track("3V3", [xy("U1", "2"), (133.8, 126.425)], 0.3)
pcb.via("3V3", 133.8, 126.425)
pcb.track("3V3", [(133.8, 126.425), (133.8, TRUNK_Y)], 0.3, B)
# D1 clamp cathode.
pcb.track("3V3", [xy("D1", "2"), (137.6, 112.95)], 0.3)
pcb.via("3V3", 137.6, 112.95)
pcb.track("3V3", [(137.6, 112.95), (137.6, TRUNK_Y)], 0.3, B)
# R5 AVDD filter feed.
pcb.track("3V3", [xy("R5", "1"), (149.175, 121.0)], 0.3)
pcb.via("3V3", 149.175, 121.0)
pcb.track("3V3", [(149.175, 121.0), (149.175, TRUNK_Y)], 0.3, B)
# U2 op-amp V+.
pcb.track("3V3", [xy("U2", "7"), (154.5, 112.365)], 0.3)
pcb.via("3V3", 154.5, 112.365)
pcb.track("3V3", [(154.5, 112.365), (154.5, TRUNK_Y)], 0.3, B)
# C10 U2 decoupling.
pcb.track("3V3", [xy("C10", "1"), (158.0, 116.0)], 0.3)
pcb.via("3V3", 158.0, 116.0)
pcb.track("3V3", [(158.0, 116.0), (158.0, TRUNK_Y)], 0.3, B)
# C9 DRVDD decoupling (sits on the trunk latitude).
pcb.via("3V3", 164.5, TRUNK_Y)
pcb.track("3V3", [(164.5, TRUNK_Y), xy("C9", "1")], 0.3)

# --- AFE input : SIG_IN and VIN (F.Cu, top region) --------------------------
# SIG_IN spine at y=109 links BNC, header, R1.1 and JP3.1.
pcb.track("SIG_IN", [xy("J4", "1"), (111.0, 109.0), (127.175, 109.0)], 0.25)
pcb.track("SIG_IN", [xy("R1", "1"), (127.175, 109.0)], 0.25)
pcb.track("SIG_IN", [xy("J2", "1"), (125.0, 108.0), (125.0, 109.0)], 0.25)
pcb.track("SIG_IN", [(127.175, 109.0), (133.35, 109.0), xy("JP3", "1")], 0.25)
# VIN: R1.2 - JP3.2 - D1.3 - U2.3, with the R2 bleed tap.
pcb.track("VIN", [xy("R1", "2"), (128.825, 113.0), (134.65, 113.0), xy("JP3", "2")], 0.25)
pcb.track("VIN", [xy("R2", "1"), (126.5, 116.825), (126.5, 113.0), (128.825, 113.0)], 0.25)
pcb.track("VIN", [(134.65, 113.0), (140.938, 113.0), xy("D1", "3")], 0.25)
pcb.track("VIN", [(140.938, 113.0), xy("U2", "3")], 0.25)

# --- AIN : U1.27 -> U2 out / feedback --------------------------------------
pcb.track("AIN", [xy("U2", "2"), (145.5, 112.365), (145.5, 109.5),
                  (154.5, 109.5), (154.5, 113.635), xy("U2", "6")], 0.25)
ain_v = pcb.via("AIN", 146.2, 126.425)
pcb.track("AIN", [xy("U1", "27"), (146.2, 126.425)], 0.2)
pcb.track("AIN", [(146.2, 126.425), (146.2, 117.5), (145.5, 111.5)], 0.2, B)
pcb.via("AIN", 145.5, 111.5)
pcb.track("AIN", [(145.5, 111.5), (145.5, 112.365)], 0.2)

# --- reference network ------------------------------------------------------
# AVDD_F internal + escapes from U1.28/U1.23.
pcb.track("AVDD_F", [xy("R5", "2"), xy("C7", "1")], 0.3)
pcb.track("AVDD_F", [xy("C7", "1"), (155.05, 120.5), (161.225, 120.5), xy("C8", "1")], 0.3)
for upin, vx in (("28", 145.0), ("23", 146.2)):
    px, py = xy("U1", upin)
    pcb.track("AVDD_F", [(px, py), (vx, py)], 0.2)
    pcb.via("AVDD_F", vx, py)
    pcb.track("AVDD_F", [(vx, py), (150.825, 123.5)], 0.2, B)
pcb.via("AVDD_F", 150.825, 123.5)
pcb.track("AVDD_F", [(150.825, 123.5), xy("R5", "2")], 0.2)

# VREF internal + escapes from U1.26/U1.21.
pcb.track("VREF", [xy("R3", "1"), (149.175, 125.5), (157.3, 125.5), xy("JP4", "3")], 0.25)
pcb.track("VREF", [xy("JP4", "3"), (161.225, 129.0), xy("C6", "1")], 0.25)
for upin, vx in (("26", 145.0), ("21", 146.2)):
    px, py = xy("U1", upin)
    pcb.track("VREF", [(px, py), (vx, py)], 0.2)
    pcb.via("VREF", vx, py)
    pcb.track("VREF", [(vx, py), (148.0, 127.0)], 0.2, B)
pcb.via("VREF", 148.0, 127.0)
pcb.track("VREF", [(148.0, 127.0), xy("R3", "1")], 0.2)

# REFTF: U1.22 -> C3.1 -> C5.1.
pcb.track("REFTF", [xy("C3", "1"), (149.225, 133.5), (156.05, 133.5), xy("C5", "1")], 0.25)
px, py = xy("U1", "22")
pcb.track("REFTF", [(px, py), (145.0, py)], 0.2)
pcb.via("REFTF", 145.0, py)
pcb.track("REFTF", [(145.0, py), (146.8, py), (146.8, 135.0), (148.0, 135.0)], 0.2, B)
pcb.via("REFTF", 148.0, 135.0)
pcb.track("REFTF", [(148.0, 135.0), xy("C3", "1")], 0.2)

# REFBF: U1.24 -> C4.1 -> C5.2.
pcb.track("REFBF", [xy("C4", "1"), (149.225, 140.5), (157.95, 140.5), xy("C5", "2")], 0.25)
px, py = xy("U1", "24")
pcb.track("REFBF", [(px, py), (145.0, py)], 0.2)
pcb.via("REFBF", 145.0, py)
pcb.track("REFBF", [(145.0, py), (147.6, py), (147.6, 139.0), (148.5, 139.0)], 0.2, B)
pcb.via("REFBF", 148.5, 139.0)
pcb.track("REFBF", [(148.5, 139.0), xy("C4", "1")], 0.2)

# REFSENSE: U1.18 -> JP4.2.
px, py = xy("U1", "18")
pcb.track("REFSENSE", [(px, py), (145.0, py)], 0.2)
pcb.via("REFSENSE", 145.0, py)
pcb.track("REFSENSE", [(145.0, py), (147.4, py), (147.4, 129.0), (154.5, 129.0)], 0.2, B)
pcb.via("REFSENSE", 154.5, 129.0)
pcb.track("REFSENSE", [(154.5, 129.0), xy("JP4", "2")], 0.2)

# REF_DIV internal only: R3.2 - JP4.1 - R4.1.
pcb.track("REF_DIV", [xy("R3", "2"), (150.825, 124.5), (154.7, 124.5), xy("JP4", "1")], 0.25)
pcb.track("REF_DIV", [xy("R4", "1"), (148.0, 131.0), (148.0, 133.0), (154.7, 133.0), xy("JP4", "1")], 0.25)

# --- control : CLK / OTR / STBY / STBY_S / ADC_OTR --------------------------
# CLK : U1.15 escape -> B down to J3.1.
px, py = xy("U1", "15")
pcb.track("CLK", [(px, py), (146.2, py)], 0.2)
pcb.via("CLK", 146.2, py)
pcb.track("CLK", [(146.2, py), (146.2, 150.0), xy("J3", "1")], 0.25, B)

# STBY : J3.5 -> R16.2 (F escape + short B hop over the OTR stub).
pcb.track("STBY", [xy("J3", "5"), (137.78, 149.0)], 0.25)
pcb.via("STBY", 137.78, 149.0)
pcb.track("STBY", [(137.78, 149.0), (143.825, 148.5)], 0.25, B)
pcb.via("STBY", 143.825, 148.5)
pcb.track("STBY", [(143.825, 148.5), xy("R16", "2")], 0.25)

# OTR : J3.3 -> R15.2 (F.Cu).
pcb.track("OTR", [xy("J3", "3"), (140.32, 148.0), (139.825, 146.5), xy("R15", "2")], 0.25)

# STBY_S : U1.17 - R6.1 - R16.1 (B.Cu spine).
px, py = xy("U1", "17")
pcb.track("STBY_S", [(px, py), (146.2, py)], 0.2)
pcb.via("STBY_S", 146.2, py)
pcb.track("STBY_S", [(146.2, py), (146.2, 139.5)], 0.2, B)     # spine
pcb.track("STBY_S", [xy("R6", "1"), (148.0, 140.825)], 0.2)
pcb.via("STBY_S", 148.0, 140.825)
pcb.track("STBY_S", [(148.0, 140.825), (146.2, 139.5)], 0.2, B)
pcb.track("STBY_S", [xy("R16", "1"), (142.175, 142.5)], 0.2)
pcb.via("STBY_S", 142.175, 142.5)
pcb.track("STBY_S", [(142.175, 142.5), (142.175, 138.0), (146.2, 136.0)], 0.2, B)

# ADC_OTR : R15.1 -> U1.13 (B.Cu, clears the ADC_D fan and pin 14).
pcb.track("ADC_OTR", [xy("R15", "1"), (136.5, 144.0)], 0.2)
pcb.via("ADC_OTR", 136.5, 144.0)
pcb.track("ADC_OTR", [(136.5, 144.0), (134.2, 142.0), (134.2, 134.0), (135.6, 133.575)], 0.2, B)
pcb.via("ADC_OTR", 135.6, 133.575)
pcb.track("ADC_OTR", [(135.6, 133.575), xy("U1", "13")], 0.2)

# ===========================================================================
# GND stitching : SMD-only GND pads tie to both pours through a via.
# (THT GND pads J1.9/10, J3.9/10, J2.2, J4.2 hit the pours directly.)
# ===========================================================================
gstitch("U1", "1", 134.6, 124.7)
gstitch("U1", "14", 134.6, 135.2)
gstitch("U1", "25", 146.2, 127.725)
gstitch("U1", "20", 145.0, 130.975)
gstitch("U1", "19", 146.2, 131.625)
gstitch("U1", "16", 145.0, 133.575)
gstitch("C3", "2", 150.775, 133.4)
gstitch("C4", "2", 150.775, 141.0)
gstitch("C6", "2", 163.9, 127.8)
gstitch("C7", "2", 156.95, 123.9)
gstitch("C8", "2", 162.775, 123.9)
gstitch("C9", "2", 167.8, 120.0)
gstitch("C10", "2", 158.0, 110.8)
gstitch("C11", "2", 120.4, 147.2)
gstitch("D1", "1", 139.062, 109.8)
gstitch("R2", "2", 126.6, 115.175)
gstitch("R4", "2", 152.2, 131.0)
gstitch("R6", "2", 148.4, 138.2)
gstitch("U2", "4", 146.0, 116.2)

# --- silkscreen -------------------------------------------------------------
pcb.silk("AXL-002 SCOPE FRONT END", 141.0, 120.5, 1.0)
pcb.silk("SIG IN 0-2V/0-20V  NOT ISOLATED", 122.0, 105.0, 0.9)
pcb.silk("J1 DATA D0-D7", 113.5, 149.0, 0.8)
pcb.silk("J3 CLK/OTR/STBY", 137.0, 149.0, 0.8)
pcb.silk("AXL-002 rev0.1", 160.0, 150.0, 0.9)

pcb.save()
