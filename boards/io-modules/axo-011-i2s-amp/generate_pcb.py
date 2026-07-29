#!/usr/bin/env python3
"""Generate the AXO-011 MAX98357A I2S class-D amplifier PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (io-line + audio power-separation rules):
- Board frame (100,100)-(148,138), 48 x 38 mm, 2-layer.
- The PMOD plug J1 (bottom edge, rot 270) carries 3V3 logic + GND + the three
  I2S clocks/data (LRCLK, DIN, BCLK) ONLY. No speaker current on the PMOD.
- The class-D BRIDGE output (SPK_P/SPK_N, both terminals hot) leaves the board
  on a dedicated 2-pin screw terminal J2 on the LEFT edge - never grounded,
  never shared with the PMOD or another module.
- U1 MAX98357A (TQFN-16, rot 180) centred: the I2S clock/data pins face the
  PMOD descent on the bottom; the bridge outputs (left side) fan straight out
  to J2; VDD (top side) taps the decoupling caps; the strap pins (right side)
  reach the jumpers. GND pours on both layers carry the return; SMD-only GND
  pads + exposed pad stitch to the pour with vias.
- SD_MODE strap JP1 and GAIN strap JP2 on the right column; R1 sets the
  SD_MODE divider against the amp's internal 100k pull-down.
- 0.15 mm min track/clearance, 0.6/0.3 vias, per the module design standard.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-011-i2s-amp"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-011 MAX98357A I2S Class-D Amplifier PMOD Module",
    rev="0.1-layout",
    size=(48.0, 38.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "BCLK": "/BCLK",
    "DIN": "/DIN",
    "GAIN": "/GAIN",
    "LRCLK": "/LRCLK",
    "SD_MODE": "/SD_MODE",
    "SD_SEL": "/SD_SEL",
    "SPK_N": "/SPK_N",
    "SPK_P": "/SPK_P",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_5_NC": "unconnected-(U1-NC-Pad5)",
    "U1_6_NC": "unconnected-(U1-NC-Pad6)",
    "U1_12_NC": "unconnected-(U1-NC-Pad12)",
    "U1_13_NC": "unconnected-(U1-NC-Pad13)",
})

# --- placement -----------------------------------------------------------
UX, UY = 122.0, 118.0   # amplifier centre
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.0, 131.42, 270, hide_reference=False,
        silk_to_fab=True)
# MAX98357A, rot 180: I2S pins face the PMOD (bottom), bridge out faces J2 on
# the left, VDD faces the caps on top, straps face the jumpers on the right.
pcb.add("Package_DFN_QFN", "TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
        "U1", "MAX98357A", UX, UY, 180)
# Speaker screw terminal on the LEFT edge, pads stacked vertically (rot 90) so
# OUT+/OUT- align with the amp's left-side bridge pins; funnel faces off-edge.
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "SPEAKER 4-8R", 108.0, 115.5, 90, hide_reference=False)
# VDD decoupling just above U1 (VDD pins face up in this orientation).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 120.0, 111.5, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 124.5, 111.5, 0)
# Strap column on the right: SD_MODE select divider + jumper, GAIN jumper.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1M", 131.5, 113.5, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "SD_MODE", 131.5, 117.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP2", "GAIN 12/9/6dB", 131.5, 120.5, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MAX_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Analog Devices (Maxim)", "MPN": "MAX98357AETE+T",
           "Datasheet": MAX_DS,
           "Description": "PCM-input class-D mono amplifier, I2S, 3.2 W at 5 V / ~1.4 W at 3.3 V into 4R"},
    "J2": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Speaker output: 1 OUT+ 2 OUT- (bridge-tied load - do NOT ground either terminal)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071ML", "Datasheet": YAGEO,
           "Description": "SD_MODE select: 1M vs internal 100k pull-down = 0.30 V = (L+R)/2; 220k = RIGHT, 100k = LEFT"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling at U1"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "VDD bulk for class-D switching/audio peaks"},
    "JP1": {"Description": "1-2 (default): SD_MODE via R1 to 3V3 = (L+R)/2 mono; 2-3: GND = shutdown"},
    "JP2": {"Description": "Open (default): GAIN floats = 9 dB; bridge 1-2 GND = 12 dB; bridge 2-3 3V3 = 6 dB"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers == schematic J1 pin numbers (odd = PMOD 1-6, even = 7-12).
pcb.connect({
    "J1": {
        "1": "LRCLK", "3": "DIN", "5": "J1_5_NC", "7": "BCLK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "DIN", "2": "GAIN", "3": "GND", "4": "SD_MODE",
        "5": "U1_5_NC", "6": "U1_6_NC", "7": "3V3", "8": "3V3",
        "9": "SPK_P", "10": "SPK_N", "11": "GND", "12": "U1_12_NC",
        "13": "U1_13_NC", "14": "LRCLK", "15": "GND", "16": "BCLK",
        "17": "GND", "": "GND",
    },
    "J2": {"1": "SPK_P", "2": "SPK_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SD_SEL"},
    "JP1": {"1": "SD_SEL", "2": "SD_MODE", "3": "GND"},
    "JP2": {"1": "GND", "2": "GAIN", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

SIG = 0.25    # logic signals
PWR = 0.4     # 3V3 logic power
SPK = 0.5     # class-D bridge output
TIE = 0.3     # short tie between doubled/EP pads
GT = 0.3      # GND stitch stub


def p(ref, num):
    return pcb.pad_xy(ref, num)


# --- I2S CLOCK/DATA to the PMOD (bottom) -----------------------------------
# LRCLK drops almost straight down on F.Cu to J1.1.
pcb.track("LRCLK", [p("U1", "14"), (121.75, 122.0), (118.0, 125.0),
                    p("J1", "1")], SIG)
# BCLK and DIN share nested B.Cu lanes (source order == dest order, no cross)
# and land on the through-hole PMOD pads directly. Their drop vias are spread
# in x so they clear each other.
bclk_via = pcb.via("BCLK", 122.75, 120.6)
pcb.track("BCLK", [p("U1", "16"), bclk_via], SIG)
pcb.track("BCLK", [bclk_via, (122.75, 123.0), (110.38, 125.0), p("J1", "7")], SIG, B)
din_via = pcb.via("DIN", 124.3, 120.6)
pcb.track("DIN", [p("U1", "1"), (124.3, 119.6), din_via], SIG)
pcb.track("DIN", [din_via, (124.3, 123.8), (115.46, 125.5), p("J1", "3")], SIG, B)

# --- SPEAKER BRIDGE OUTPUT to the left terminal ----------------------------
# The three left-side pins (SPK_P/SPK_N/GND) are on a 0.5 mm pitch, so they
# escape on thin (0.2 mm) stubs and only widen once clear of the pin field.
# SPK_P stays on F.Cu (leftmost point x=108, so it never blocks the 3V3 riser
# at x=104). SPK_N drops to B.Cu and crosses under SPK_P to the lower terminal
# pad; both J2 pads are through-hole so B.Cu lands directly.
pcb.track("SPK_P", [p("U1", "9"), (118.8, 117.1)], 0.2)
pcb.track("SPK_P", [(118.8, 117.1), (112.0, 116.0), p("J2", "1")], SPK)
spkn_via = pcb.via("SPK_N", 118.8, 117.9)
pcb.track("SPK_N", [p("U1", "10"), spkn_via], 0.2)
pcb.track("SPK_N", [spkn_via, (113.0, 113.5), p("J2", "2")], SPK, B)

# --- 3V3 (logic only) ------------------------------------------------------
# Spine at y=113.5 feeds the caps, the amp VDD and the right strap column. It
# crosses the J2 column (x=108) through the gap BETWEEN the two big screw-
# terminal pads. A far-left riser (x=104, left of every SPK trace) brings 3V3
# up from the PMOD 3V3 pair.
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], PWR)
pcb.track("3V3", [p("J1", "11"), (104.0, 129.0), (104.0, 113.5),
                  (130.675, 113.5)], PWR)
# Cap taps (caps sit just above the spine; GND pads face away, see below).
pcb.track("3V3", [(119.225, 113.5), p("C1", "1")], PWR)
pcb.track("3V3", [(123.55, 113.5), p("C2", "1")], PWR)
# Amp VDD (pins 7+8) up to the spine.
pcb.track("3V3", [p("U1", "7"), p("U1", "8")], TIE)
pcb.track("3V3", [p("U1", "8"), (121.25, 113.5)], PWR)
# Right column: spine end into R1, then over the top and down the right margin
# to JP2 (clears R1.2/JP1 pads).
pcb.track("3V3", [(130.675, 113.5), p("R1", "1")], PWR)
pcb.track("3V3", [p("R1", "1"), (130.675, 112.0), (136.0, 112.0),
                  (136.0, 120.5), p("JP2", "3")], SIG)

# --- SD_MODE / GAIN / SD_SEL straps ----------------------------------------
# SD_MODE approaches JP1.2 from above (clears JP1.1); GAIN runs a lower lane to
# JP2.2. SD_SEL hops onto B.Cu so it can cross under SD_MODE from JP1.1 to R1.2.
pcb.track("SD_MODE", [p("U1", "4"), (126.5, 117.25), (128.0, 115.8),
                      (131.5, 115.8), p("JP1", "2")], SIG)
pcb.track("GAIN", [p("U1", "2"), (126.5, 118.25), (129.0, 119.3),
                   (131.5, 119.3), p("JP2", "2")], SIG)
sel_v1 = pcb.via("SD_SEL", 130.2, 116.4)
sel_v2 = pcb.via("SD_SEL", 132.325, 114.6)
pcb.track("SD_SEL", [p("JP1", "1"), sel_v1], SIG)
pcb.track("SD_SEL", [sel_v1, sel_v2], SIG, B)
pcb.track("SD_SEL", [sel_v2, p("R1", "2")], SIG)

# --- GND: pours carry it; stitch F/B and anchor SMD-only pads with vias -----
# Exposed pad centre via ties the amp thermal/GND to both pours; the side GND
# pins (U1.3/11/15) and TH PMOD GND pins connect straight to the pour.
pcb.via("GND", 122.0, 118.0)
# Cap GND pads: short stub UP (away from the 3V3 spine) into a stitch via.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 120.775, 110.2)], GT)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 125.45, 110.2)], GT)
# Strap GND pads anchored to nearby stitch vias.
pcb.connect_pad("GND", "JP1", "3", [pcb.via("GND", 134.0, 117.3)], GT)
pcb.connect_pad("GND", "JP2", "1", [pcb.via("GND", 128.8, 121.3)], GT)
# Open-area pour stitches (F/B tie).
for gx, gy in [(103.0, 104.0), (145.0, 104.0), (103.0, 124.0),
               (145.0, 132.0), (126.0, 129.0), (114.0, 122.5)]:
    pcb.via("GND", gx, gy)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXO-011 MAX98357A I2S AMP", 121.0, 103.0, 0.9)
pcb.silk("SPK 4-8R", 106.0, 121.5, 0.7)
pcb.silk("PIN1", 120.5, 129.0, 0.7)
pcb.silk("AXO-011 rev0.1  MAX98357A", 121.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PMOD 1:LRCLK 3:DIN 7:BCLK 9:GND 11:3V3", 120.0, 126.0, 0.7, layer=pcbnew.B_SilkS)
pcb.silk("JP1 SD_MODE  JP2 GAIN  J2=SPK BRIDGE", 121.0, 110.0, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
