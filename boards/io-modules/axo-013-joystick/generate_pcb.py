#!/usr/bin/env python3
"""Generate the AXO-013 analog joystick carrier PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(140,142). PMOD plug J1 on the bottom edge at rotation
  270, body face flush to the edge, mating pins overhanging toward the host.
- J2 (1x5 vertical socket for the KY-023 thumbstick breakout) on the top edge:
  field wiring plugs in away from the PMOD plug. Its two analog wipers drop into
  the per-axis RC filters (R1/C1 for X, R2/C2 for Y) that feed U1.
- U1 (MCP3202 SOIC-8) sits centre: the two analog channels (pins 2/3) face the
  RC filters at the top, the SPI/power pins face the PMOD plug at the bottom.
- Button conditioning (R3 pull-up + R4 series) on the left, SPI support (R5 DOUT
  series, R6 ~CS pull-up) and decoupling C3/C4 on the right/bottom.
- GND pours on both copper layers carry the plane; SMD-only GND pads stitch to
  the pour with a via. J1 carries 3.3 V logic only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-013-joystick"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-013 Analog Joystick Carrier PMOD Module",
    rev="0.1-layout",
    size=(44.0, 42.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_DOUT": "/ADC_DOUT",
    "JOY_X": "/JOY_X",
    "JOY_Y": "/JOY_Y",
    "JOY_SW": "/JOY_SW",
    "SW_RAW": "/SW_RAW",
    "VRX_W": "/VRX_W",
    "VRY_W": "/VRY_W",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 120.0, 135.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x05_P2.54mm_Vertical",
        "J2", "JOYSTICK SOCKET (1x5)", 114.92, 106.0, 90, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm",
        "U1", "MCP3202", 121.0, 120.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1k", 112.0, 111.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "10nF 50V X7R", 107.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "1k", 112.0, 114.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "10nF 50V X7R", 107.0, 114.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 138.0, 107.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 142.0, 107.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 129.0, 124.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 127.0, 116.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 131.0, 119.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "1uF 10V X7R", 110.0, 131.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x5 pin socket 2.54 mm",
           "PlugIn": "KY-023-class XY thumbstick breakout (VCC GND VRx VRy SW)",
           "Description": "Socket for the common 5-pin XY thumbstick breakout"},
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP3202-BI/SN",
           "Datasheet": "https://ww1.microchip.com/downloads/en/DeviceDoc/21034F.pdf",
           "Description": "Dual-channel 12-bit SPI SAR ADC, 100 ksps"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "X-axis RC series element (anti-alias + SAR source impedance)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Y-axis RC series element (anti-alias + SAR source impedance)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Stick-click pull-up (switch closes to GND; idle high)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven button line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven DOUT line"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot start a conversion"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "X-axis RC shunt: fc = 1/(2*pi*1k*10nF) ~ 16 kHz"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
           "Description": "Y-axis RC shunt: fc = 1/(2*pi*1k*10nF) ~ 16 kHz"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MCP3202 VDD/VREF decoupling"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Supply bulk decoupling at the socket"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "JOY_SW", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "J2": {"1": "3V3", "2": "GND", "3": "VRX_W", "4": "VRY_W", "5": "SW_RAW"},
    "U1": {"1": "CS_N", "2": "JOY_X", "3": "JOY_Y", "4": "GND",
           "5": "MOSI", "6": "ADC_DOUT", "7": "SCK", "8": "3V3"},
    "R1": {"1": "VRX_W", "2": "JOY_X"},
    "R2": {"1": "VRY_W", "2": "JOY_Y"},
    "C1": {"1": "JOY_X", "2": "GND"},
    "C2": {"1": "JOY_Y", "2": "GND"},
    "R3": {"1": "3V3", "2": "SW_RAW"},
    "R4": {"1": "SW_RAW", "2": "JOY_SW"},
    "R5": {"1": "ADC_DOUT", "2": "MISO"},
    "R6": {"1": "3V3", "2": "CS_N"},
    "C3": {"1": "3V3", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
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


# === Analog wipers J2 -> per-axis series R (short F.Cu diagonals) =============
# R1/R2 sit centre-left, so VRX/VRY stay clear of the shunt caps (far left) and
# of U1; the two diagonals never cross (VRX runs above VRY throughout).
pcb.track("VRX_W", [P("J2", "3"), P("R1", "1")], 0.25)
pcb.track("VRY_W", [P("J2", "4"), P("R2", "1")], 0.25)

# === Analog nodes JOY_X / JOY_Y (B.Cu; each ties series-R, shunt-C, U1 pin) ===
# Route below the R1/VRX row so the JOY nodes never touch the VRX pad at y=111.
jx_a = pcb.via("JOY_X", 112.825, 112.0)   # under R1.2
jx_b = pcb.via("JOY_X", 106.225, 112.0)   # under C1.1
jx_c = pcb.via("JOY_X", 116.4, 119.365)   # left of U1.2
pcb.track("JOY_X", [P("R1", "2"), jx_a], 0.25)
pcb.track("JOY_X", [P("C1", "1"), jx_b], 0.25)
pcb.track("JOY_X", [P("U1", "2"), jx_c], 0.25)
pcb.track("JOY_X", [jx_b, jx_a], 0.25, B)
pcb.track("JOY_X", [jx_a, jx_c], 0.25, B)

jy_a = pcb.via("JOY_Y", 112.825, 115.0)   # under R2.2
jy_b = pcb.via("JOY_Y", 106.225, 115.0)   # under C2.1
jy_c = pcb.via("JOY_Y", 116.4, 120.635)   # left of U1.3
pcb.track("JOY_Y", [P("R2", "2"), jy_a], 0.25)
pcb.track("JOY_Y", [P("C2", "1"), jy_b], 0.25)
pcb.track("JOY_Y", [P("U1", "3"), jy_c], 0.25)
pcb.track("JOY_Y", [jy_b, jy_a], 0.25, B)
pcb.track("JOY_Y", [jy_a, jy_c], 0.25, B)

# === Button: SW_RAW (J2.5 + pull-up R3 + series R4), JOY_SW to PMOD pin 8 ======
# Dip below R3 so the run reaches R4.1 without touching the R3.1 (3V3) pad.
pcb.track("SW_RAW", [P("J2", "5"), (133.0, 110.0), (141.175, 108.5), P("R4", "1")], 0.25)
pcb.track("SW_RAW", [P("R4", "1"), P("R3", "2")], 0.25)
pcb.track("JOY_SW", [P("R4", "2"), (143.0, 108.0)], 0.25)
jsw = pcb.via("JOY_SW", 143.0, 108.0)
pcb.track("JOY_SW", [jsw, (143.0, 139.0), (117.46, 140.0), P("J1", "4")], 0.25, B)

# === SPI SCK / MOSI: parallel B.Cu diagonals down to the PMOD plug ============
pcb.track("SCK", [P("U1", "7"), (124.2, 119.5)], 0.25)
sck_v = pcb.via("SCK", 124.2, 119.5)
pcb.track("SCK", [sck_v, (124.2, 124.0), (113.0, 130.0),
                  (112.38, 135.42)], 0.25, B)  # -> J1.7 (THT)
pcb.track("MOSI", [P("U1", "5"), (125.6, 122.3)], 0.25)
mosi_v = pcb.via("MOSI", 125.6, 122.3)
pcb.track("MOSI", [mosi_v, (125.6, 125.0), (117.46, 131.0),
                   (117.46, 135.42)], 0.25, B)  # -> J1.3 (THT)

# === ADC_DOUT internal hop; MISO series resistor R5 down to the plug (F.Cu) ===
pcb.track("ADC_DOUT", [P("U1", "6"), (126.0, 121.0), P("R5", "1")], 0.25)
pcb.track("MISO", [P("R5", "2"), (129.825, 128.0), (114.92, 133.0),
                   (114.92, 135.42)], 0.25)  # -> J1.5 (THT)

# === CS_N: U1.1 + pull-up R6, then B.Cu down the right margin to PMOD pin 1 ===
pcb.track("CS_N", [P("U1", "1"), (118.525, 116.6), (127.825, 114.0), P("R6", "2")], 0.25)
pcb.track("CS_N", [P("R6", "2"), (132.0, 116.5)], 0.25)
cs_v = pcb.via("CS_N", 132.0, 116.5)
pcb.track("CS_N", [cs_v, (132.0, 128.0), (120.0, 134.0), P("J1", "1")], 0.25, B)

# === 3V3 network =============================================================
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], 0.5)
# Left riser (B.Cu) from the PMOD 3V3 pin up to the socket 3V3 pin.
pcb.track("3V3", [P("J1", "11"), (104.0, 133.0), (104.0, 106.0),
                  (110.0, 105.0), P("J2", "1")], 0.4, B)
# Bulk cap C4 taps the riser near the bottom-left.
pcb.track("3V3", [P("C4", "1"), (104.0, 131.0)], 0.35)
c4_v = pcb.via("3V3", 104.0, 131.0)
# Top link (B.Cu) from the riser across to the top-right button pull-up R3.
pcb.track("3V3", [(110.0, 105.0), (110.0, 103.5), (137.175, 103.5),
                  (137.175, 106.0)], 0.35, B)
r3_v = pcb.via("3V3", 137.175, 106.0)
pcb.track("3V3", [r3_v, P("R3", "1")], 0.3)
# Branch off the top link, drop into the ADC support cluster (C3/U1/R6).
pcb.track("3V3", [(134.0, 103.5), (134.0, 118.0)], 0.35, B)
c3_v = pcb.via("3V3", 134.0, 118.0)
pcb.track("3V3", [c3_v, (133.0, 119.0), P("C3", "1")], 0.3)
pcb.track("3V3", [P("C3", "1"), (127.0, 119.0), P("U1", "8")], 0.3)
pcb.track("3V3", [P("U1", "8"), (125.0, 117.0), P("R6", "1")], 0.3)

# === GND: pours carry the plane; stitch SMD-only GND pads with a via ==========
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 118.5, 123.2)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 108.5, 109.5)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 108.5, 116.0)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 129.5, 118.0)], 0.3)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 112.0, 132.0)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-013 JOYSTICK", 120.0, 128.5, 0.9)
pcb.silk("PIN1", 121.5, 137.0, 0.8)
pcb.silk("VCC GND VRx VRy SW", 120.0, 101.0, 0.7)
pcb.silk("MCP3202 SPI ADC", 120.0, 126.7, 0.7)
pcb.silk("AXO-013 rev0.1  joystick", 120.0, 130.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
