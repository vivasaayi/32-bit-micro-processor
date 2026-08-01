#!/usr/bin/env python3
"""Generate the AXO-008 ST7735 SPI TFT carrier PCB (20 x 40 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,140); PMOD plug J1 on the bottom edge at rotation
  270 with its body face flush to the edge and the 6 mm mating pins overhanging
  toward the host socket, exactly like axs-007/axs-021.
- J2 is a 1x8 vertical pin socket down the left edge; the common 1.8" ST7735 SPI
  breakout plugs in upright. Socket order (top->bottom) is the usual breakout
  silk: VCC(3V3) GND CS RESET A0(DC) SDA(MOSI) SCK LED.
- R1/R2 (10k) idle-pull ~RESET and ~CS high; JP1 selects the backlight source
  (3V3 vs PMOD-9 PWM) into R3 (100R) and out to the breakout LED pin. C1 (100nF)
  + C2 (10uF) decouple / buffer the display+backlight current at the socket.
- All PMOD J1 lines are 3.3 V host-driven logic (write-only display, no MISO).
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-008-tft"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-008 ST7735 1.8in SPI TFT Carrier PMOD Module",
    rev="0.1-layout",
    size=(24.0, 32.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "MOSI": "/MOSI",
    "SCK": "/SCK",
    "TFT_CS": "/TFT_CS",
    "TFT_RST": "/TFT_RST",
    "TFT_DC": "/TFT_DC",
    "BL_PWM": "/BL_PWM",
    "BL_SRC": "/BL_SRC",
    "LED_PIN": "/LED_PIN",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.35, 125.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical",
        "J2", "ST7735 SOCKET (1x8)", 103.11, 104.0, 90, hide_reference=False)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 107.5, 116.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 107.5, 119.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "BL: 3V3 / PWM", 112.5, 121.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 118.0, 116.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 103.0, 116.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 103.0, 120.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x8 pin socket 2.54 mm",
           "PlugIn": "1.8in 128x160 ST7735 SPI TFT breakout (3.3 V logic)",
           "Description": "Socket for the common 1.8in ST7735 SPI TFT breakout"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~RESET pull-up: display out of reset until the host drives it low"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot clock in garbage"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Backlight LED series resistor (~20 mA into the breakout's LED pin)"},
    "JP1": {"Description": "Backlight source select: 1-2 (default) always-on 3V3, 2-3 PWM from PMOD 9"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for display + backlight at the socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "TFT_CS", "3": "MOSI", "5": "J1_5_NC", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "TFT_DC", "4": "TFT_RST", "6": "BL_PWM", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "GND", "3": "TFT_CS", "4": "TFT_RST",
           "5": "TFT_DC", "6": "MOSI", "7": "SCK", "8": "LED_PIN"},
    "R1": {"1": "3V3", "2": "TFT_RST"},
    "R2": {"1": "3V3", "2": "TFT_CS"},
    "R3": {"1": "BL_SRC", "2": "LED_PIN"},
    "JP1": {"1": "3V3", "2": "BL_SRC", "3": "BL_PWM"},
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

# Routing strategy: J2 (display socket) sits along the top edge, J1 (PMOD plug)
# along the bottom edge, so the six control/SPI lines must fan between two
# opposing pin rows. Vertical risers run on B.Cu (the near-empty layer: only
# THT pins + vias live there, all passives are SMD on F.Cu); short horizontal
# "jog" lanes sit on F.Cu in the clear top band (y 105-109, between the socket
# row at y=104 and the passive band at y>=115). Each riser<->lane transition is
# a 0.6/0.3 via. GND is carried by the pours; SMD-only GND pads stitch through.

# --- 3V3 tree (F.Cu, left side, away from the signal fan) -------------------
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.0, 124.0), pcb.pad_xy("C2", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), pcb.pad_xy("C1", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (102.225, 106.0), pcb.pad_xy("J2", "1")], 0.4)
# taps to the pull-up resistors and the backlight jumper
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (102.225, 114.5), (106.675, 114.5),
                  pcb.pad_xy("R2", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("R2", "1"), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), (106.675, 121.0), pcb.pad_xy("JP1", "1")], 0.3)

# --- GND: pours carry the plane; stitch the SMD-only GND pads through vias ---
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 103.775, 116.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 103.95, 120.0)], 0.3)

# --- MOSI: J1.3 and J2.6 share column x=115.81 -> straight riser on B.Cu -----
pcb.track("MOSI", [pcb.pad_xy("J2", "6"), pcb.pad_xy("J1", "3")], 0.25, B)

# --- CS: J1.1 -> B riser -> F lane y=108.5 -> B col x=108.19 -> J2.3 + R2.2 --
cs_v1 = pcb.via("TFT_CS", 118.35, 108.5)
cs_v2 = pcb.via("TFT_CS", 108.19, 108.5)
cs_v3 = pcb.via("TFT_CS", 108.19, 114.8)
pcb.track("TFT_CS", [pcb.pad_xy("J1", "1"), cs_v1], 0.25, B)
pcb.track("TFT_CS", [cs_v1, cs_v2], 0.25)               # F lane
pcb.track("TFT_CS", [cs_v2, pcb.pad_xy("J2", "3")], 0.25, B)
pcb.track("TFT_CS", [cs_v2, cs_v3], 0.25, B)            # B column down to R2 tap
pcb.track("TFT_CS", [cs_v3, pcb.pad_xy("R2", "2")], 0.25)

# --- DC: J1.2 -> B jog right of the pads -> B riser -> F lane y=106.2 -> J2.5 -
#     (jog on B keeps clear of the CS riser that shares J1 column x=118.35).
dc_v1 = pcb.via("TFT_DC", 119.5, 106.2)
dc_v2 = pcb.via("TFT_DC", 113.27, 106.2)
pcb.track("TFT_DC", [pcb.pad_xy("J1", "2"), (119.5, 127.96), dc_v1], 0.25, B)  # B jog+riser
pcb.track("TFT_DC", [dc_v1, dc_v2], 0.25)                      # F lane
pcb.track("TFT_DC", [dc_v2, pcb.pad_xy("J2", "5")], 0.25, B)

# --- RST: J1.4 -> B jog to x=114.5 -> B riser -> F lane y=105.5 -> J2.4 ------
#     plus a tap on the B riser out to the 10k pull-up R1.2.
rst_v1 = pcb.via("TFT_RST", 114.5, 105.5)
rst_v2 = pcb.via("TFT_RST", 110.73, 105.5)
rst_v3 = pcb.via("TFT_RST", 114.5, 119.0)
pcb.track("TFT_RST", [pcb.pad_xy("J1", "4"), (114.5, 127.96), rst_v1], 0.25, B)  # B jog+riser
pcb.track("TFT_RST", [rst_v1, rst_v2], 0.25)                  # F lane
pcb.track("TFT_RST", [rst_v2, pcb.pad_xy("J2", "4")], 0.25, B)
pcb.track("TFT_RST", [rst_v3, pcb.pad_xy("R1", "2")], 0.25)   # F tap to R1
# rst_v3 sits on the B riser (x=114.5); the riser already covers y=119.

# --- SCK: J1.7 -> B riser -> F lane y=107.0 -> B col x=118.35 -> J2.7 --------
sck_v1 = pcb.via("SCK", 110.73, 107.0)
sck_v2 = pcb.via("SCK", 118.35, 107.0)
pcb.track("SCK", [pcb.pad_xy("J1", "7"), sck_v1], 0.25, B)
pcb.track("SCK", [sck_v1, sck_v2], 0.25)                       # F lane
pcb.track("SCK", [sck_v2, pcb.pad_xy("J2", "7")], 0.25, B)

# --- BL_PWM: J1.6 -> B, detour left of the NC pin J1.5 -> via -> F -> JP1.3 --
bl_via = pcb.via("BL_PWM", 113.8, 122.5)
pcb.track("BL_PWM", [pcb.pad_xy("J1", "6"), (112.0, 127.96), (112.0, 122.5), bl_via], 0.25, B)
pcb.track("BL_PWM", [bl_via, pcb.pad_xy("JP1", "3")], 0.25)

# --- BL_SRC: JP1.2 -> R3.1, ducking below the jumper row (all F.Cu) ----------
pcb.track("BL_SRC", [pcb.pad_xy("JP1", "2"), (112.5, 123.5), (116.675, 123.5),
                     pcb.pad_xy("R3", "1")], 0.25)

# --- LED_PIN: R3.2 -> J2.8, staying right of the F jog lanes (all F.Cu) ------
pcb.track("LED_PIN", [pcb.pad_xy("R3", "2"), (120.5, 121.0), (120.5, 104.5),
                      pcb.pad_xy("J2", "8")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-008 ST7735 TFT", 112.0, 111.0, 0.9)
pcb.silk("VCC GND CS RST DC SDA SCK LED", 112.0, 107.5, 0.7)
pcb.silk("PIN1", 120.6, 124.0, 0.8)
pcb.silk("AXO-008 rev0.1", 112.0, 113.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1: 1-2 3V3 / 2-3 PWM", 112.0, 114.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
