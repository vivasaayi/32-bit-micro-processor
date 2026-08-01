#!/usr/bin/env python3
"""Generate the AXO-015 potentiometer + slider bank PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(178,162). PMOD plug J1 on the bottom edge at rotation
  270, body face flush to the edge, mating pins overhanging toward the host.
- The three analog controls line the top/left so a user's fingers stay clear of
  the electronics: slide pot RV3 spans the top edge, thumb pots RV1/RV2 stack on
  the left. Every wiper drops straight into its RC filter (1k + 10nF) then into
  the MCP3008 analog channel that faces it.
- U1 (MCP3008 SOIC-16) sits centre-right, vertical: the eight channel pins face
  left toward the pot filters, the SPI/power pins face right/down toward the PMOD
  plug and the decoupling caps.
- CH3 spare + GND return on J3 at the right edge. CH4-CH7 tie to the GND pour.
- Support parts (CS pull-up R4, DOUT series R5, VDD/VREF/bulk caps C4/C5/C6) hug
  U1. GND pours on both layers carry the plane; SMD-only GND pads stitch to the
  pour with a via; the THT pot GND pads land straight in the copper.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-015-pots"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-015 Potentiometer + Slider Bank PMOD Module",
    rev="0.1-layout",
    size=(78.0, 62.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_DOUT": "/ADC_DOUT",
    "POT1": "/POT1",
    "POT2": "/POT2",
    "SLIDE": "/SLIDE",
    "CH3": "/CH3",
    "POT1_W": "/POT1_W",
    "POT2_W": "/POT2_W",
    "SLIDE_W": "/SLIDE_W",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 134.0, 155.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm",
        "U1", "MCP3008", 146.0, 133.0, 0)
pcb.add("Potentiometer_THT", "Potentiometer_Bourns_PTA2043_Single_Slide",
        "RV3", "10k SLIDE", 110.0, 105.0, 0)
pcb.add("Potentiometer_THT", "Potentiometer_Piher_PT-10-V10_Vertical",
        "RV1", "10k ROTARY", 106.0, 123.0, 0)
pcb.add("Potentiometer_THT", "Potentiometer_Piher_PT-10-V10_Vertical",
        "RV2", "10k ROTARY", 106.0, 137.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "1k", 126.0, 118.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "10nF 50V X7R", 131.0, 118.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1k", 126.0, 125.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "10nF 50V X7R", 131.0, 125.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "1k", 126.0, 132.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "10nF 50V X7R", 131.0, 132.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 154.0, 131.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 152.0, 140.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 157.0, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "100nF 16V X7R", 160.0, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "1uF 10V X7R", 163.0, 128.0, 90)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J3", "CH3 SPARE", 108.0, 150.0, 0, hide_reference=False,
        silk_to_fab=True)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP3008-I/SL",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/21295d.pdf",
           "Description": "8-channel 10-bit SAR ADC, SPI, 200 ksps"},
    "RV1": {"Manufacturer": "Piher", "MPN": "PT10MV10-103A2020-S",
            "Datasheet": "https://www.piher.net/wp-content/uploads/PT10.pdf",
            "Description": "Rotary thumb pot 1: full-rail, wiper to CH0"},
    "RV2": {"Manufacturer": "Piher", "MPN": "PT10MV10-103A2020-S",
            "Datasheet": "https://www.piher.net/wp-content/uploads/PT10.pdf",
            "Description": "Rotary thumb pot 2: full-rail, wiper to CH1"},
    "RV3": {"Manufacturer": "Bourns", "MPN": "PTA2043-2015CPB103",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/pta.pdf",
            "Description": "Slide pot (20 mm travel): full-rail, wiper to CH2"},
    "J3": {"Manufacturer": "generic", "MPN": "TBD: 1x2 pin header 2.54 mm",
           "Description": "Spare analog input: CH3 + GND return"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "RC series element on the pot 1 wiper"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "RC series element on the pot 2 wiper"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "RC series element on the slider wiper"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot start a conversion"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven DOUT line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "RC shunt on the pot 1 wiper: fc ~ 16 kHz"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "RC shunt on the pot 2 wiper: fc ~ 16 kHz"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "RC shunt on the slider wiper: fc ~ 16 kHz"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VREF decoupling"},
    "C6": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Supply bulk decoupling"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "POT1", "2": "POT2", "3": "SLIDE", "4": "CH3", "5": "GND", "6": "GND",
        "7": "GND", "8": "GND", "9": "GND", "10": "CS_N", "11": "MOSI",
        "12": "ADC_DOUT", "13": "SCK", "14": "GND", "15": "3V3", "16": "3V3",
    },
    "RV1": {"1": "3V3", "2": "POT1_W", "3": "GND"},
    "RV2": {"1": "3V3", "2": "POT2_W", "3": "GND"},
    "RV3": {"1": "3V3", "2": "SLIDE_W", "3": "GND", "MP": "GND"},
    "R1": {"1": "POT1_W", "2": "POT1"},
    "R2": {"1": "POT2_W", "2": "POT2"},
    "R3": {"1": "SLIDE_W", "2": "SLIDE"},
    "R4": {"1": "3V3", "2": "CS_N"},
    "R5": {"1": "ADC_DOUT", "2": "MISO"},
    "C1": {"1": "POT1", "2": "GND"},
    "C2": {"1": "POT2", "2": "GND"},
    "C3": {"1": "SLIDE", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
    "C5": {"1": "3V3", "2": "GND"},
    "C6": {"1": "3V3", "2": "GND"},
    "J3": {"1": "CH3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def P(ref, pad):
    return pcb.pad_xy(ref, pad)


# === Analog wiper -> RC filter -> MCP3008 channel ============================
# POT1: RV1 wiper -> R1 -> (C1 shunt) -> U1 CH0 (pin 1). All F.Cu. The wiper
# lane approaches R1 pad 1 from the south so it never crosses R1 pad 2 (POT1).
pcb.track("POT1_W", [P("RV1", "2"), (122.0, 120.5), (122.0, 126.8), P("R1", "1")], 0.25)
pcb.track("POT1", [P("R1", "2"), P("C1", "1")], 0.25)
pcb.track("POT1", [P("C1", "1"), (135.0, 125.775), P("U1", "1")], 0.25)

# POT2: RV2 wiper -> R2 -> (C2 shunt) -> U1 CH1 (pin 2). All F.Cu.
pcb.track("POT2_W", [P("RV2", "2"), (126.0, 134.5), P("R2", "1")], 0.25)
pcb.track("POT2", [P("R2", "2"), P("C2", "1")], 0.25)
pcb.track("POT2", [P("C2", "1"), (136.0, 132.775), (140.0, 129.825), P("U1", "2")], 0.25)

# SLIDE: RV3 wiper drops out from under the slide body, along the gap between
# RV3 and RV1, into R3 -> (C3 shunt); the filtered node hops to B.Cu to reach
# CH2 (pin 3) without crossing the POT1/POT2 F.Cu lanes.
pcb.track("SLIDE_W", [P("RV3", "2"), (110.0, 113.9), (122.0, 113.9), P("R3", "1")], 0.25)
pcb.track("SLIDE", [P("R3", "2"), P("C3", "1")], 0.25)
v_slide_a = pcb.via("SLIDE", 133.0, 118.775)
v_slide_b = pcb.via("SLIDE", 141.5, 131.095)
pcb.track("SLIDE", [P("C3", "1"), v_slide_a], 0.25)
pcb.track("SLIDE", [v_slide_a, v_slide_b], 0.25, B)
pcb.track("SLIDE", [v_slide_b, P("U1", "3")], 0.25)

# === CH3 spare: U1 pin 4 out to the left, down and across to J3 (F.Cu) ========
pcb.track("CH3", [P("U1", "4"), (140.0, 132.365), (140.0, 144.0),
                  (112.0, 144.0), (108.0, 148.0), P("J3", "1")], 0.25)

# === SPI: MCP3008 -> PMOD plug J1 ===========================================
# DOUT: F.Cu, out east past the SPI vias (keeping above the MOSI/CS stubs) then
# south to the series resistor R5.
pcb.track("ADC_DOUT", [P("U1", "12"), (151.5, 133.635), (151.5, 140.0), P("R5", "1")], 0.25)

# MISO: R5 out east then down the far-right lane and across at y=152 to PMOD
# pin 5 (F.Cu, so it clears the B.Cu SPI lanes it crosses).
pcb.track("MISO", [P("R5", "2"), (156.0, 140.0), (156.0, 152.0),
                   (128.92, 152.0), P("J1", "5")], 0.25)

# SCK / MOSI / CS_N: each drops through a via just east of its U1 pin, then a
# B.Cu diagonal fans down to its PMOD pad (monotonic: no mutual crossings).
v_sck = pcb.via("SCK", 150.5, 132.365)
pcb.track("SCK", [P("U1", "13"), v_sck], 0.25)
pcb.track("SCK", [v_sck, (126.38, 153.0), P("J1", "7")], 0.25, B)

v_mosi = pcb.via("MOSI", 150.5, 134.905)
pcb.track("MOSI", [P("U1", "11"), v_mosi], 0.25)
pcb.track("MOSI", [v_mosi, (131.46, 153.0), P("J1", "3")], 0.25, B)

v_cs = pcb.via("CS_N", 150.5, 136.175)
pcb.track("CS_N", [P("U1", "10"), v_cs], 0.25)
pcb.track("CS_N", [v_cs, (134.0, 153.0), P("J1", "1")], 0.25, B)
# CS pull-up R4 joins the CS net on B.Cu (same net -> merge is legal).
v_cs2 = pcb.via("CS_N", 154.825, 132.0)
pcb.track("CS_N", [P("R4", "2"), v_cs2], 0.25)
pcb.track("CS_N", [v_cs2, (154.825, 150.0), (140.0, 152.0), (134.0, 153.0)], 0.25, B)

# === 3V3 network ============================================================
# Link the two PMOD 3V3 pins.
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], 0.5)
# Left B.Cu spine from the PMOD 3V3 pin up to the three pot top pads (THT, so
# they take the B.Cu connection directly).
pcb.track("3V3", [P("J1", "11"), (103.0, 155.0), (103.0, 105.0)], 0.4, B)
pcb.track("3V3", [(103.0, 105.0), P("RV3", "1")], 0.35, B)
pcb.track("3V3", [(103.0, 123.0), P("RV1", "1")], 0.35, B)
pcb.track("3V3", [(103.0, 137.0), P("RV2", "1")], 0.35, B)
# Right-hand island (F.Cu): U1 VDD/VREF + decoupling caps + CS pull-up top pad.
pcb.track("3V3", [P("U1", "16"), P("U1", "15")], 0.35)
pcb.track("3V3", [P("U1", "16"), P("C4", "1")], 0.35)
pcb.track("3V3", [P("C4", "1"), P("C5", "1")], 0.35)
pcb.track("3V3", [P("C5", "1"), P("C6", "1")], 0.35)
pcb.track("3V3", [P("R4", "1"), (153.175, 128.775)], 0.35)
# Island down the far-right margin (x=166) then along the bottom (y=159, below
# the PMOD pads and the MISO lane) to the second PMOD 3V3 pin.
pcb.track("3V3", [P("C6", "1"), (166.0, 128.775), (166.0, 160.5),
                  (121.3, 160.5), P("J1", "12")], 0.35)

# === GND: pours on both layers carry the plane. THT GND pads land straight in
# the copper; SMD-only GND pads stitch to the pour with a via. =================
# U1 left GND pins 5-8 are collinear (same net) -> one link, one stitch via.
pcb.track("GND", [P("U1", "5"), P("U1", "8")], 0.3)
pcb.connect_pad("GND", "U1", "8", [pcb.via("GND", 143.525, 139.2)], 0.3)
pcb.connect_pad("GND", "U1", "9", [(150.0, 137.445), pcb.via("GND", 150.0, 139.0)], 0.3)
pcb.connect_pad("GND", "U1", "14", [(146.0, 131.095), pcb.via("GND", 146.0, 131.095)], 0.3)
# Cap GND pads stitch sideways (never through the paired 3V3/signal pad).
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 132.8, 124.225)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 132.8, 131.225)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 129.2, 117.225)], 0.3)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 155.0, 127.225)], 0.3)
pcb.connect_pad("GND", "C5", "2", [pcb.via("GND", 158.5, 127.225)], 0.3)
pcb.connect_pad("GND", "C6", "2", [pcb.via("GND", 165.0, 127.225)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-015 POT + SLIDER BANK", 138.0, 118.0, 0.9)
pcb.silk("PIN1", 135.5, 154.0, 0.8)
pcb.silk("SLIDE CH2", 122.0, 101.5, 0.8)
pcb.silk("POT1 CH0", 108.0, 129.5, 0.7)
pcb.silk("POT2 CH1", 108.0, 143.5, 0.7)
pcb.silk("CH3", 108.0, 147.0, 0.7)
pcb.silk("AXO-015 rev0.1  SPI ADC bank", 138.0, 120.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
