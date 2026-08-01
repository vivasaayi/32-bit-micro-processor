#!/usr/bin/env python3
"""Generate the AXS-031 MCP3008 8-channel ADC module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(148,146). PMOD plug J1 on the bottom edge at rotation
  270, body face flush to the edge, mating pins overhanging toward the host.
- U1 (MCP3008 SOIC-16) sits centre-right, vertical: the eight analog channels
  face left toward the onboard loads and the breadboard header, the SPI/power
  pins face right/down toward the PMOD plug.
- Onboard teaching loads at the top: thumb pot RV1 -> CH0, GL5528 LDR divider
  (R1 up, R2 down) -> CH1. CH2-CH7 plus the rails land on the vertical header
  J2 on the left edge for breadboard experiments.
- Support parts (CS pull-up R3, DOUT series R4, VDD/VREF/bulk caps C1/C2/C3)
  hug U1. GND pours on both layers carry the plane; SMD-only GND pads stitch to
  the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-031-mcp3008"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-031 MCP3008 8-Channel ADC PMOD Module",
    rev="0.1-layout",
    size=(48.0, 46.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_DOUT": "/ADC_DOUT",
    "CH0": "/CH0",
    "CH1": "/CH1",
    "CH2": "/CH2",
    "CH3": "/CH3",
    "CH4": "/CH4",
    "CH5": "/CH5",
    "CH6": "/CH6",
    "CH7": "/CH7",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 130.0, 139.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm",
        "U1", "MCP3008", 124.0, 118.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical",
        "J2", "CH2-CH7 + RAILS", 106.0, 110.0, 0, hide_reference=False,
        silk_to_fab=True)
pcb.add("Potentiometer_SMD", "Potentiometer_Bourns_TC33X_Vertical",
        "RV1", "10k THUMB POT", 110.0, 104.0, 0)
pcb.add("OptoDevice", "R_LDR_D6.4mm_P3.4mm_Vertical",
        "R1", "GL5528 LDR", 117.0, 106.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 124.5, 105.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 131.0, 121.175, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 131.0, 118.635, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 134.0, 114.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 136.5, 114.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "1uF 10V X7R", 139.0, 114.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP3008-I/SL",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/21295d.pdf",
           "Description": "8-channel 10-bit SAR ADC, SPI, 200 ksps"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x8 pin header 2.54 mm",
           "Description": "Breadboard header: CH2-CH7, GND, 3V3"},
    "RV1": {"Manufacturer": "Bourns", "MPN": "TC33X-2-103E",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
            "Description": "Onboard load: full-rail pot, wiper to CH0"},
    "R1": {"Manufacturer": "generic", "MPN": "TBD: GL5528",
           "Description": "Light-dependent resistor, ~10k at 10 lux"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "LDR divider lower leg"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot start a conversion"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven DOUT line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VREF decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Supply bulk decoupling"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "CH0", "2": "CH1", "3": "CH2", "4": "CH3", "5": "CH4", "6": "CH5",
        "7": "CH6", "8": "CH7", "9": "GND", "10": "CS_N", "11": "MOSI",
        "12": "ADC_DOUT", "13": "SCK", "14": "GND", "15": "3V3", "16": "3V3",
    },
    "J2": {
        "1": "CH2", "2": "CH3", "3": "CH4", "4": "CH5", "5": "CH6", "6": "CH7",
        "7": "GND", "8": "3V3",
    },
    "RV1": {"1": "3V3", "2": "CH0", "3": "GND"},
    "R1": {"1": "3V3", "2": "CH1"},
    "R2": {"1": "CH1", "2": "GND"},
    "R3": {"1": "3V3", "2": "CS_N"},
    "R4": {"1": "ADC_DOUT", "2": "MISO"},
    "C1": {"1": "3V3", "2": "GND"},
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


def P(ref, pad):
    return pcb.pad_xy(ref, pad)


# === Analog channels CH2-CH7: U1 left pins straight out to header J2 =========
# Monotonic fan, all F.Cu, no crossings.
pcb.track("CH2", [P("U1", "3"), P("J2", "1")], 0.25)
pcb.track("CH3", [P("U1", "4"), P("J2", "2")], 0.25)
pcb.track("CH4", [P("U1", "5"), P("J2", "3")], 0.25)
pcb.track("CH5", [P("U1", "6"), P("J2", "4")], 0.25)
pcb.track("CH6", [P("U1", "7"), P("J2", "5")], 0.25)
pcb.track("CH7", [P("U1", "8"), P("J2", "6")], 0.25)

# === CH0: U1 pin1 up-left to the pot wiper ===================================
pcb.track("CH0", [P("U1", "1"), (117.0, 110.0), (112.5, 105.5), P("RV1", "2")], 0.25)

# === CH1: U1 pin2 hops between the pad rows up to the LDR/R2 divider node ====
pcb.track("CH1", [P("U1", "2"), (123.0, 114.825), (123.0, 107.0), P("R2", "1")], 0.25)
pcb.track("CH1", [(123.0, 107.0), P("R1", "2")], 0.25)

# === 3V3 network ============================================================
# Bottom link between the two PMOD 3V3 pins.
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], 0.5)
# B.Cu trunk up the left margin from the PMOD 3V3 pin (dodges the F.Cu fan).
pcb.track("3V3", [P("J1", "11"), (117.3, 130.0), (117.3, 111.0), (117.3, 108.0)], 0.4, B)
# Branch to the breadboard header 3V3 pin.
pcb.track("3V3", [(117.3, 130.0), (108.5, 130.0), (106.0, 128.6), P("J2", "8")], 0.35, B)
# Top via up to the pot/LDR 3V3 pads.
v_3v3_top = pcb.via("3V3", 117.3, 108.0)
pcb.track("3V3", [v_3v3_top, P("R1", "1")], 0.3)
pcb.track("3V3", [P("R1", "1"), (117.0, 102.0), (108.2, 102.0), P("RV1", "1")], 0.3)
# Bridge across the top of U1 to the right-hand 3V3 island.
pcb.track("3V3", [(117.3, 111.0), (124.0, 111.0)], 0.35, B)
v_3v3_br = pcb.via("3V3", 124.0, 111.0)
pcb.track("3V3", [v_3v3_br, P("U1", "16")], 0.3)
# Right-hand island: U1 VDD/VREF -> decoupling caps.
pcb.track("3V3", [P("U1", "16"), P("U1", "15")], 0.35)
pcb.track("3V3", [P("U1", "15"), (133.0, 114.8), P("C1", "1")], 0.35)
pcb.track("3V3", [P("C1", "1"), P("C2", "1")], 0.35)
pcb.track("3V3", [P("C2", "1"), P("C3", "1")], 0.35)
# CS pull-up top pad taps the 3V3 island (routes between the R4 pads).
pcb.track("3V3", [P("R3", "1"), (131.0, 120.0), (131.0, 116.0), (133.0, 115.2),
                  P("C1", "1")], 0.3)

# === SPI signals: PMOD plug up to U1 / support resistors ====================
# DOUT is a short internal hop from U1 to the series resistor R4.
pcb.track("ADC_DOUT", [P("U1", "12"), P("R4", "1")], 0.25)

# SCK: F.Cu jog to a via, then a B.Cu lane down to PMOD pin 7.
v_sck = pcb.via("SCK", 126.9, 117.365)
pcb.track("SCK", [P("U1", "13"), v_sck], 0.25)
pcb.track("SCK", [v_sck, (122.38, 135.0), P("J1", "7")], 0.25, B)

# MOSI: F.Cu jog to a via, B.Cu lane down to PMOD pin 3.
v_mosi = pcb.via("MOSI", 127.3, 119.905)
pcb.track("MOSI", [P("U1", "11"), v_mosi], 0.25)
pcb.track("MOSI", [v_mosi, (127.46, 135.0), P("J1", "3")], 0.25, B)

# CS_N: U1 pin10 and the pull-up R3 both reach PMOD pin 1 on B.Cu.
v_cs = pcb.via("CS_N", 128.0, 121.175)
pcb.track("CS_N", [P("U1", "10"), v_cs], 0.25)
pcb.track("CS_N", [v_cs, (130.0, 132.0), P("J1", "1")], 0.25, B)
v_cs2 = pcb.via("CS_N", 131.825, 122.6)
pcb.track("CS_N", [P("R3", "2"), v_cs2], 0.25)
pcb.track("CS_N", [v_cs2, (130.6, 130.0), P("J1", "1")], 0.25, B)

# MISO: R4 series resistor down the far-right lane to PMOD pin 5 (F.Cu only,
# so it clears the B.Cu SPI lanes it crosses).
pcb.track("MISO", [P("R4", "2"), (132.6, 120.0), (132.6, 136.0),
                   (124.92, 138.0), P("J1", "5")], 0.25)

# === GND: pours carry the plane; stitch every SMD-only GND pad with a via ====
pcb.connect_pad("GND", "U1", "9", [pcb.via("GND", 126.475, 123.8)], 0.3)
pcb.connect_pad("GND", "U1", "14", [(124.8, 116.095), pcb.via("GND", 124.8, 116.095)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 134.0, 112.2)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 136.5, 112.2)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 139.0, 112.2)], 0.3)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 124.5, 103.2)], 0.3)
pcb.connect_pad("GND", "RV1", "3", [pcb.via("GND", 107.4, 105.6)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-031 MCP3008 8CH ADC", 124.0, 128.0, 0.9)
pcb.silk("PIN1", 131.5, 137.0, 0.8)
pcb.silk("POT CH0", 110.0, 100.9, 0.7)
pcb.silk("LDR CH1", 118.7, 100.9, 0.7)
pcb.silk("CH2..CH7 GND 3V3", 101.5, 108.5, 0.7, angle=90)
pcb.silk("AXS-031 rev0.1  SPI ADC", 124.0, 130.5, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
