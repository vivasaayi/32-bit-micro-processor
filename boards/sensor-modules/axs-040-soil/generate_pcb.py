#!/usr/bin/env python3
"""Generate the AXS-040 capacitive soil-moisture carrier PCB (20 x 36 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,136); PMOD plug on the bottom edge at rotation 270
  with its body face flush to the edge and the mating pins overhanging toward
  the host socket.
- SPI signals live on the lower half near the connector: ADS7042 (U1) sits just
  above the plug so ~CS/SCK/SDO reach their columns with short hops. The SDO
  series resistor R2 turns the ADC output into MISO right at the plug.
- The analog front end is on the upper half: soil-probe socket J2 at the top
  edge, the RC filter (R1 + C3) feeding U1 AINP, and the socket decoupling
  (C4/C5). ADC decoupling C1/C2 hug U1's rails.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour with
  a via. A couple of signals hop to B.Cu to resolve crossings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-040-soil"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-040 Capacitive Soil Moisture Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 36.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ADC_CS_N": "/ADC_CS_N",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_SDO": "/ADC_SDO",
    "SOIL_AOUT": "/SOIL_AOUT",
    "SOIL_FILT": "/SOIL_FILT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 129.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "VSSOP-8_2.3x2mm_P0.5mm", "U1", "ADS7042", 110.0, 119.0, 180)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x03_P2.54mm_Vertical",
        "J2", "SOIL PROBE SOCKET", 108.0, 104.0, 0, hide_reference=False)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 103.0, 122.5, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF 10V X5R", 103.5, 125.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1k", 104.0, 111.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "10nF 50V C0G", 106.5, 113.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 16V X5R", 104.0, 116.5, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 115.0, 119.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 114.0, 124.0, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
TI = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR",
           "Datasheet": TI,
           "Description": "12-bit 1 MSPS SAR ADC, SPI, AVDD as reference"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x3 pin socket 2.54 mm",
           "Description": "Socket for a 3.3 V analog capacitive soil probe: 1 VCC, 2 GND, 3 AOUT",
           "PlugIn": "Capacitive soil moisture probe v1.2 (3.3 V analog out)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "RC anti-alias / charge-bucket source resistor into the SAR input"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven data line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "ADS7042 AVDD/DVDD decoupling (place at the pins)"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R61C105KA93D",
           "Description": "ADS7042 reference/bulk decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "RC filter / charge reservoir at the ADC input"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Probe socket decoupling"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Probe socket bulk reservoir"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "ADC_CS_N", "3": "J1_2_NC", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_3_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "ADC_CS_N",
           "5": "GND", "6": "SOIL_FILT", "7": "3V3", "8": "GND"},
    "J2": {"1": "3V3", "2": "GND", "3": "SOIL_AOUT"},
    "R1": {"1": "SOIL_AOUT", "2": "SOIL_FILT"},
    "R2": {"1": "ADC_SDO", "2": "MISO"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "SOIL_FILT", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
    "C5": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: one tree from the PMOD plug (left) up a left spine, across the top rail
# to J2 and the probe decoupling C4/C5, and a right-edge riser that ties the
# U1/C1 cluster back into the same net.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.5, 127.5), (101.5, 103.0)], 0.4)
# left spine feeds U1 pin7 and C2, and continues to the top rail.
pcb.track("3V3", [(101.5, 119.25), (108.6, 119.25)], 0.3)       # -> U1 pin7
pcb.track("3V3", [(104.0, 119.25), pcb.pad_xy("C2", "1")], 0.3)  # -> C2 (up)
# probe decoupling C4/C5 live in the open lower-left, tapped off the spine.
pcb.track("3V3", [(101.5, 122.5), pcb.pad_xy("C4", "1")], 0.3)  # -> C4
pcb.track("3V3", [(101.5, 125.5), pcb.pad_xy("C5", "1")], 0.3)  # -> C5
# top rail across to J2 and the right riser.
pcb.track("3V3", [(101.5, 103.0), (116.0, 103.0)], 0.35)
pcb.track("3V3", [(108.0, 103.0), pcb.pad_xy("J2", "1")], 0.3)  # -> J2 pin1
# right cluster: U1 pin1 -> C1 -> right riser up to the top rail.
pcb.track("3V3", [pcb.pad_xy("U1", "1"), (113.5, 119.75), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (116.0, 119.0), (116.0, 103.0)], 0.3)

# GND: pours carry the plane; stitch every SMD-only GND pad through a via.
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 107.0, 117.0)], 0.25)
pcb.connect_pad("GND", "U1", "8", [pcb.via("GND", 107.0, 121.0)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 115.0, 116.8)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 102.5, 115.725)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 108.5, 113.5)], 0.3)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 104.8, 122.5)], 0.3)
pcb.connect_pad("GND", "C5", "2", [pcb.via("GND", 105.6, 125.5)], 0.3)

# SOIL_AOUT: probe socket -> filter series resistor R1.
pcb.track("SOIL_AOUT", [pcb.pad_xy("J2", "3"), (103.175, 109.08), pcb.pad_xy("R1", "1")], 0.25)

# SOIL_FILT: R1 -> filter cap C3 -> ADC AINP (U1 pin6), approached horizontally.
pcb.track("SOIL_FILT", [pcb.pad_xy("R1", "2"), pcb.pad_xy("C3", "1")], 0.25)
pcb.track("SOIL_FILT", [pcb.pad_xy("C3", "1"), (105.725, 117.5), (106.6, 118.75),
                        (108.6, 118.75)], 0.25)  # U1 pin6

# SCK: U1 pin2 exits left through the pad-column gap, straight down to PMOD
# pin4 (J1 pad7).
pcb.track("SCK", [pcb.pad_xy("U1", "2"), (110.0, 119.25), (110.0, 124.0),
                  (108.73, 127.0), pcb.pad_xy("J1", "7")], 0.25)

# ADC_CS_N: U1 pin4 drops to B.Cu and runs the right margin to PMOD pin1.
cs_via = pcb.via("ADC_CS_N", 112.6, 117.3)
pcb.track("ADC_CS_N", [pcb.pad_xy("U1", "4"), cs_via], 0.25)
pcb.track("ADC_CS_N", [cs_via, (114.0, 118.5), (116.8, 118.5), (116.8, 128.5),
                       pcb.pad_xy("J1", "1")], 0.25, B)

# ADC_SDO: U1 pin3 hops to B.Cu to duck under the 3V3 pin1 exit, then runs
# down the right margin (F.Cu) to R2 pad1, approached from below.
sdo_v1 = pcb.via("ADC_SDO", 113.0, 118.75)
sdo_v2 = pcb.via("ADC_SDO", 113.0, 121.0)
pcb.track("ADC_SDO", [pcb.pad_xy("U1", "3"), sdo_v1], 0.25)
pcb.track("ADC_SDO", [sdo_v1, sdo_v2], 0.25, B)
pcb.track("ADC_SDO", [sdo_v2, (116.5, 121.0), (116.5, 126.0), (114.0, 126.0),
                      pcb.pad_xy("R2", "1")], 0.25)

# MISO: R2 pad2 -> PMOD pin3 (J1 pad5).
pcb.track("MISO", [pcb.pad_xy("R2", "2"), (112.0, 123.175), (112.0, 127.0),
                   pcb.pad_xy("J1", "5")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-040 SOIL ADC", 110.0, 121.6, 0.8)
pcb.silk("PIN1", 118.7, 128.0, 0.7)
pcb.silk("PROBE VCC/GND/AOUT", 108.0, 101.0, 0.7)
pcb.silk("AXS-040 rev0.1", 110.0, 116.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI: ~CS SCK MISO", 110.0, 124.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
