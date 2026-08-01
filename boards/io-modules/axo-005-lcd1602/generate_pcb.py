#!/usr/bin/env python3
"""Generate the AXO-005 LCD1602 character-LCD PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
- The board is an 84 x 80 mm carrier for a real WC1602A 16x2 character LCD
  (its 80.5 x 40 mm module footprint dominates the top of the board), so this
  deviates from the family default 20 x 25 outline. There is no socket carrier.
- U1 (LCD) sits across the top with its 1x16 pin header facing DOWN (rotation
  180) toward the support strip so the 5 V level-shifted signals have a short
  hop up from U2.
- Support strip along the bottom third: U2 74AHCT541 level shifter, the
  contrast trimmer RV1, the external-5 V terminal J2, backlight jumper JP1 +
  ballast R1, and the three decoupling caps.
- The PMOD plug J1 (host 3.3 V logic only) is on the bottom edge at rotation
  270, body flush to the edge exactly like the axs-007 template.
- GND is poured on both layers; every other net is routed explicitly. The
  5 V rail (EXT_5V) is confined to the support strip / LCD and never reaches
  the PMOD plug.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-005-lcd1602"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-005 LCD1602 Character LCD PMOD Module",
    rev="0.1-layout",
    size=(84.0, 80.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "EXT_5V": "/EXT_5V",
    "VO": "/VO",
    "BL_A": "/BL_A",
    "BL_R": "/BL_R",
    "RS": "/RS", "E": "/E", "D4": "/D4", "D5": "/D5", "D6": "/D6", "D7": "/D7",
    "RS_5V": "/RS_5V", "E_5V": "/E_5V",
    "D4_5V": "/D4_5V", "D5_5V": "/D5_5V", "D6_5V": "/D6_5V", "D7_5V": "/D7_5V",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U2_Y6_NC": "unconnected-(U2-Y6-Pad12)",
    "U2_Y7_NC": "unconnected-(U2-Y7-Pad11)",
})

# --- placement -----------------------------------------------------------
pcb.add("Display", "WC1602A", "U1", "WC1602A", 174.0, 138.0, 180,
        lib_path=Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Display.pretty"))
pcb.add("Package_SO", "SOIC-20W_7.5x12.8mm_P1.27mm", "U2", "74AHCT541",
        124.0, 156.0, 90)
pcb.add("Potentiometer_SMD", "Potentiometer_Bourns_TC33X_Vertical", "RV1",
        "10k", 157.0, 148.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J2",
        "EXT 5V IN", 177.0, 148.0, 180)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm", "JP1",
        "BACKLIGHT", 156.0, 153.0, 0)
pcb.add("Resistor_SMD", "R_1206_3216Metric", "R1", "6.8R", 166.0, 153.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.0, 145.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 105.0, 150.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 105.0, 156.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal", "J1",
        "PMOD PLUG 2x6", 120.0, 173.42, 270, hide_reference=False,
        silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) -----------------
AHCT541_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74ahct541.pdf"
WC1602A_DATASHEET = "https://www.winstar.com.tw/products/character-lcd-display-module/wc1602a.html"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for LCD logic and backlight: 1 +5V, 2 GND (common with PMOD GND)"},
    "U1": {"Manufacturer": "Winstar",
           "MPN": "TBD: WC1602A0-SFH-NT or stocked WC1602A variant",
           "Datasheet": WC1602A_DATASHEET,
           "Description": "16x2 character LCD module, HD44780-class controller, 5 V logic"},
    "U2": {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT541DW",
           "Datasheet": AHCT541_DATASHEET,
           "Description": "Octal 3-state buffer, TTL-threshold inputs (3.3 V -> 5 V level shift)"},
    "RV1": {"Manufacturer": "Bourns", "MPN": "TC33X-2-103E",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
            "Description": "Contrast trimmer: ends across EXT_5V/GND, wiper to VO"},
    "JP1": {"Description": "Backlight enable, bridged by default; cut to kill the backlight (saves ~120 mA)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC1206FR-076R8L", "Datasheet": YAGEO,
           "Description": "Backlight ballast: (5.0-4.2 V)/120 mA = 6.7 -> 6.8R, ~0.1 W (1206, 0.25 W)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "74AHCT541 supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "LCD VDD decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir on the external 5 V feed (backlight step load)"},
})

# --- pad nets -------------------------------------------------------------
# J1 header pad numbers; PMOD 1-6 -> odd pads, 7-12 -> even pads.
# PMOD map: 1 RS, 2 E, 3 D4, 4 D5, 5 GND, 6 3V3, 7 D6, 8 D7, 9 NC, 10 NC,
#           11 GND, 12 3V3.
pcb.connect({
    "J1": {
        "1": "RS", "3": "E", "5": "D4", "7": "D5", "9": "GND", "11": "3V3",
        "2": "D6", "4": "D7", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U2": {
        "1": "GND",       # G1
        "2": "RS", "3": "E", "4": "D4", "5": "D5", "6": "D6", "7": "D7",
        "8": "GND", "9": "GND",   # A6, A7
        "10": "GND",      # GND
        "11": "U2_Y7_NC", "12": "U2_Y6_NC",  # Y7, Y6
        "13": "D7_5V", "14": "D6_5V", "15": "D5_5V", "16": "D4_5V",
        "17": "E_5V", "18": "RS_5V",
        "19": "GND",      # G2
        "20": "EXT_5V",   # VCC
    },
    "U1": {
        "1": "GND", "2": "EXT_5V", "3": "VO", "4": "RS_5V", "5": "GND",
        "6": "E_5V", "7": "GND", "8": "GND", "9": "GND", "10": "GND",
        "11": "D4_5V", "12": "D5_5V", "13": "D6_5V", "14": "D7_5V",
        "15": "BL_A", "16": "GND",
    },
    "RV1": {"1": "EXT_5V", "2": "VO", "3": "GND"},
    "J2": {"1": "EXT_5V", "2": "GND"},
    "JP1": {"1": "EXT_5V", "2": "BL_R"},
    "R1": {"1": "BL_R", "2": "BL_A"},
    "C1": {"1": "EXT_5V", "2": "GND"},
    "C2": {"1": "EXT_5V", "2": "GND"},
    "C3": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def hv(net, src, dst, lane, w=0.25):
    """Route src->dst as F.Cu-vertical / B.Cu-horizontal / F.Cu-vertical.

    Verticals live on F.Cu (so they land straight on the SMD pads at both
    ends); the single horizontal hop lives on B.Cu at a per-net lane y. With
    every net's verticals at distinct x and every horizontal at a distinct
    lane, no two same-layer segments can cross.
    """
    xs, ys = src
    xd, yd = dst
    pcb.track(net, [src, (xs, lane)], w, F)
    pcb.via(net, xs, lane)
    pcb.track(net, [(xs, lane), (xd, lane)], w, B)
    pcb.via(net, xd, lane)
    pcb.track(net, [(xd, lane), dst], w, F)


# 3V3: PMOD carries 3.3 V only on pins 6/12 (header pads 11/12); tie them.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# --- Fan A: host 3.3 V signals from the PMOD plug up to the U2 A-side inputs.
# RS is a near-straight drop (HV would stack two vias on top of each other).
pcb.track("RS", [pcb.pad_xy("J1", "1"), pcb.pad_xy("U2", "2")], 0.25)
hv("E",  pcb.pad_xy("J1", "3"), pcb.pad_xy("U2", "3"), 170.0)
hv("D4", pcb.pad_xy("J1", "5"), pcb.pad_xy("U2", "4"), 168.5)
hv("D5", pcb.pad_xy("J1", "7"), pcb.pad_xy("U2", "5"), 167.0)
# D6/D7 sit on the PMOD even row (y=175.96) directly below odd-row pads, so
# they escape sideways on B.Cu into the clear x>120 zone before climbing.
pcb.track("D6", [pcb.pad_xy("J1", "2"), (124.635, 175.96)], 0.25, B)
pcb.via("D6", 124.635, 175.96)
pcb.track("D6", [(124.635, 175.96), pcb.pad_xy("U2", "6")], 0.25, F)
pcb.track("D7", [pcb.pad_xy("J1", "4"), (117.46, 177.6), (125.905, 177.6),
                 (125.905, 161.9)], 0.25, B)
pcb.via("D7", 125.905, 161.9)
pcb.track("D7", [(125.905, 161.9), pcb.pad_xy("U2", "7")], 0.25, F)

# --- Fan B: level-shifted 5 V outputs from U2 Y-side up to the LCD. The pin
# order is a full reversal, so the HV channel (distinct lanes) is mandatory.
hv("RS_5V", pcb.pad_xy("U2", "18"), pcb.pad_xy("U1", "4"), 149.0)
hv("E_5V",  pcb.pad_xy("U2", "17"), pcb.pad_xy("U1", "6"), 148.0)
hv("D4_5V", pcb.pad_xy("U2", "16"), pcb.pad_xy("U1", "11"), 147.0)
hv("D5_5V", pcb.pad_xy("U2", "15"), pcb.pad_xy("U1", "12"), 146.0)
hv("D6_5V", pcb.pad_xy("U2", "14"), pcb.pad_xy("U1", "13"), 145.0)
hv("D7_5V", pcb.pad_xy("U2", "13"), pcb.pad_xy("U1", "14"), 144.0)

# --- EXT_5V rail. Never reaches the PMOD plug. Left island (decoupling +
# U2 VCC) bridges to a right-side bus over a single B.Cu hop that ducks under
# the fan-B F.Cu verticals; the right bus lives in the clear gaps between the
# fan-B destination columns.
# Left decoupling column C1/C2/C3 (EXT pads).
pcb.track("EXT_5V", [pcb.pad_xy("C1", "1"), pcb.pad_xy("C2", "1"),
                     pcb.pad_xy("C3", "1")], 0.4)
# Column -> U2 VCC (pad 20).
pcb.track("EXT_5V", [(104.225, 148.0), (118.285, 148.0)], 0.4)
pcb.track("EXT_5V", [(118.285, 142.0), pcb.pad_xy("U2", "20")], 0.4)
# B.Cu bridge across the fan-B wall (y=142, above the B.Cu signal lanes).
pcb.via("EXT_5V", 118.285, 142.0)
pcb.track("EXT_5V", [(118.285, 142.0), (153.0, 142.0)], 0.4, B)
pcb.via("EXT_5V", 153.0, 142.0)
pcb.track("EXT_5V", [(153.0, 142.0), (153.0, 151.0)], 0.4)
# Right bus at y=151 across to J2.
pcb.track("EXT_5V", [(153.0, 151.0), (177.0, 151.0)], 0.4)
pcb.track("EXT_5V", [(177.0, 151.0), pcb.pad_xy("J2", "1")], 0.4)
# RV1 top end (routed clear of its own GND pad directly below it).
pcb.track("EXT_5V", [(153.5, 151.0), (153.5, 147.0), pcb.pad_xy("RV1", "1")], 0.35)
# Backlight jumper feed.
pcb.track("EXT_5V", [(155.35, 151.0), pcb.pad_xy("JP1", "1")], 0.35)
# J2 -> LCD VDD (pad 2).
pcb.track("EXT_5V", [pcb.pad_xy("J2", "1"), (177.0, 145.0),
                     (171.46, 145.0), pcb.pad_xy("U1", "2")], 0.4)

# --- Contrast wiper VO: RV1 wiper -> LCD VO (pad 3), up the clear x>167 gap.
pcb.track("VO", [pcb.pad_xy("RV1", "2"), (158.45, 150.0), (168.92, 150.0),
                 pcb.pad_xy("U1", "3")], 0.3)

# --- Backlight: JP1 -> ballast R1 -> LCD LED(+) (pad 15), up the x<141 gap.
pcb.track("BL_R", [pcb.pad_xy("JP1", "2"), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("BL_A", [pcb.pad_xy("R1", "2"), (167.463, 155.0), (138.44, 155.0),
                   pcb.pad_xy("U1", "15")], 0.35)

# --- GND: poured on both layers; stitch the planes together in the open
# copper above the connector strip (the LCD region is trace-free pour).
for x, y in [(110.0, 118.0), (135.0, 118.0), (160.0, 118.0), (178.0, 118.0),
             (110.0, 130.0), (160.0, 130.0), (103.0, 150.0), (181.0, 145.0),
             (103.0, 165.0), (133.0, 168.0)]:
    pcb.via("GND", x, y)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXO-005 LCD1602", 142.0, 168.0, 1.2)
pcb.silk("5V EXTERNAL REQUIRED ON J2 - NEVER FEED 5V INTO PMOD", 142.0, 171.0, 1.0)
pcb.silk("PIN1", 122.5, 172.0, 0.8)
pcb.silk("EXT 5V", 177.0, 145.0, 0.8)
pcb.silk("AXO-005 rev0.1  HD44780 4-bit, write-only", 142.0, 105.0, 1.0,
         layer=pcbnew.B_SilkS)

pcb.save()
