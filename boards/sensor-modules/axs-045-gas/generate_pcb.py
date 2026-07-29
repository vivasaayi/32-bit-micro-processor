#!/usr/bin/env python3
"""Generate the AXS-045 MQ-series combustible-gas carrier PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- 40 x 42 mm board. PMOD plug J1 on the bottom edge (rotation 270, body flush
  to the edge) as on every AXS module.
- Two power domains kept physically apart: the PMOD 3V3 signal/ADC domain
  (U1 ADS7042, decoupling, DO clamp, SPI series R) sits on the left half near
  J1; the external 5 V heater domain (J3 screw terminal, J2 MQ-2 socket, bulk
  caps C4/C5, the 10k/18k AO divider) sits on the right half. Only GND (the
  pours) and the two divided/clamped signals cross between them, so the noisy
  150 mA heater supply never shares copper with the 3V3 rail.
- The 5 V feed uses wide 0.6 mm copper (J3 -> J2 VCC, plus C5 bulk) for the
  heater current; GND is carried by the pours on both layers with via stitches.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-045-gas"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-045 MQ-Series Combustible Gas Carrier PMOD Module",
    rev="0.1-layout",
    origin=(99.5, 100.0),
    size=(40.5, 42.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ADC_CS_N": "/ADC_CS_N",
    "GAS_DO": "/GAS_DO",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "ADC_SDO": "/ADC_SDO",
    "GAS_FILT": "/GAS_FILT",
    "EXT_5V": "/EXT_5V",
    "GAS_DO_RAW": "/GAS_DO_RAW",
    "GAS_AO": "/GAS_AO",
    "GAS_DIV": "/GAS_DIV",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 114.0, 135.42, 270, hide_reference=False,
        silk_to_fab=True)

# 3V3 / ADC domain (left half)
pcb.add("Package_SO", "VSSOP-8_2.3x2mm_P0.5mm", "U1", "ADS7042", 112.0, 122.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 106.0, 118.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "1uF 16V X5R", 117.5, 118.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 108.0, 126.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "1k", 120.0, 124.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "10nF 50V C0G", 116.5, 127.0, 90)

# DO rail clamp (near the PMOD side) + DO series limiter
pcb.add("Package_TO_SOT_SMD", "SOT-23", "D1", "BAT54S", 119.5, 130.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 126.0, 129.0, 180)

# AO divider (kept in the 5 V domain; only the divided GAS_DIV crosses out)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 130.0, 125.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "18k", 130.825, 129.0, 270)

# External 5 V heater domain (right half)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J2", "MQ-2 BREAKOUT SOCKET", 135.0, 121.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 5V IN", 129.0, 106.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 126.0, 113.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF 10V X5R", 132.0, 113.0, 0)

pcb.connect({
    "J1": {
        "1": "ADC_CS_N", "3": "GAS_DO", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "ADC_CS_N",
           "5": "GND", "6": "GAS_FILT", "7": "3V3", "8": "GND"},
    "J2": {"1": "EXT_5V", "2": "GND", "3": "GAS_DO_RAW", "4": "GAS_AO"},
    "J3": {"1": "EXT_5V", "2": "GND"},
    "D1": {"1": "GND", "2": "3V3", "3": "GAS_DO"},
    "R1": {"1": "GAS_AO", "2": "GAS_DIV"},
    "R2": {"1": "GAS_DIV", "2": "GND"},
    "R3": {"1": "GAS_DIV", "2": "GAS_FILT"},
    "C3": {"1": "GAS_FILT", "2": "GND"},
    "R4": {"1": "GAS_DO_RAW", "2": "GAS_DO"},
    "R5": {"1": "ADC_SDO", "2": "MISO"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C4": {"1": "EXT_5V", "2": "GND"},
    "C5": {"1": "EXT_5V", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# Mirror the schematic procurement fields for the schematic-parity check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
ADS_DS = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
BAT_DS = "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR", "Datasheet": ADS_DS,
           "Description": "12-bit 1 MSPS SAR ADC, SPI, AVDD as reference"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x4 pin socket 2.54 mm",
           "PlugIn": "MQ-2 comparator breakout (5 V heater, 0-5 V AO)",
           "Description": "Socket for a common MQ-2 breakout: 1 VCC(5V), 2 GND, 3 DO, 4 AO"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the MQ heater: 1 +5V, 2 GND (common with PMOD GND)"},
    "D1": {"Manufacturer": "Nexperia", "MPN": "BAT54S,215", "Datasheet": BAT_DS,
           "Description": "Series Schottky pair clamping GAS_DO between GND-0.3 V and 3V3+0.3 V"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "AO divider top: 10k/18k scales 5 V full-scale to 3.21 V"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0718KL", "Datasheet": YAGEO,
           "Description": "AO divider bottom (5 V x 18/28 = 3.21 V < 3.3 V AVDD)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "RC anti-alias / charge-bucket source resistor into the SAR input"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "DO series limiter into the BAT54S clamp (5 V pull-up on cheap breakouts)"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the ADC-driven data line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "ADS7042 AVDD/DVDD decoupling (place at the pins)"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R61C105KA93D",
           "Description": "ADS7042 reference/bulk decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "RC filter / charge reservoir at the ADC input"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MQ socket supply decoupling"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Heater bulk reservoir on the 5 V feed"},
})

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: PMOD -> top decoupling bus -> ADC + DO-clamp anode.
pcb.track("3V3", [(101.3, 135.42), (101.3, 137.96)], 0.5)               # link J1.11/J1.12
pcb.track("3V3", [(101.3, 135.42), (101.3, 119.0), (105.225, 119.0), (105.225, 118.0)], 0.35)
# Bus jogs to y=117 to clear the GND pads of C1/C2 (both caps lie on y=118).
pcb.track("3V3", [(105.225, 118.0), (105.225, 117.0), (116.725, 117.0), (116.725, 118.0)], 0.35)
pcb.track("3V3", [(110.6, 117.0), (110.6, 121.25)], 0.3)                    # -> U1.1 DVDD
pcb.track("3V3", [(113.4, 121.75), (115.9, 121.75), (115.9, 117.0)], 0.3)   # U1.7 AVDD -> bus
# 3V3 to the BAT54S cathode dives to B.Cu to clear the mid-board signals.
pcb.track("3V3", [(116.725, 118.0), (117.0, 119.3)], 0.3)
pcb.via("3V3", 117.0, 119.3)
pcb.track("3V3", [(117.0, 119.3), (118.562, 130.0)], 0.3, B)
pcb.via("3V3", 118.562, 130.0)
pcb.track("3V3", [(118.562, 130.0), (118.562, 130.95)], 0.3)           # -> D1.2 K

# GND: both pours carry the plane; stitch SMD-only pads through vias.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 106.775, 119.6)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 118.275, 119.6)], 0.3)
pcb.connect_pad("GND", "C3", "2", [(116.5, 125.0), pcb.via("GND", 116.5, 125.0)], 0.3)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 126.775, 114.2)], 0.3)
pcb.connect_pad("GND", "C5", "2", [pcb.via("GND", 132.95, 114.3)], 0.3)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 130.825, 131.0)], 0.3)
pcb.connect_pad("GND", "D1", "1", [(117.4, 129.05), pcb.via("GND", 117.4, 129.05)], 0.3)
pcb.connect_pad("GND", "J2", "2", [(133.4, 123.54), pcb.via("GND", 133.4, 123.54)], 0.3)
pcb.connect_pad("GND", "J3", "2", [(134.08, 108.0), pcb.via("GND", 134.08, 108.0)], 0.3)
pcb.connect_pad("GND", "U1", "8", [(114.0, 121.25), (114.0, 120.6), pcb.via("GND", 114.0, 120.6)], 0.2)
pcb.connect_pad("GND", "U1", "5", [(114.4, 122.75), (114.4, 123.6), pcb.via("GND", 114.4, 123.6)], 0.2)

# SCK: U1 SCLK -> B.Cu -> PMOD pin 4 (header pad 7).
pcb.track("SCK", [(110.6, 121.75), (109.3, 121.75)], 0.2)
pcb.via("SCK", 109.3, 121.75)
pcb.track("SCK", [(109.3, 121.75), (106.0, 125.0), (106.0, 133.5), (106.38, 135.42)], 0.25, B)

# ADC_SDO: U1 SDO -> series R5 (all on F.Cu, below the pad field).
pcb.track("ADC_SDO", [(110.6, 122.25), (109.7, 122.25), (109.7, 124.0),
                      (107.175, 124.0), (107.175, 126.5)], 0.25)
# MISO: R5 -> PMOD pin 3 (header pad 5).
pcb.track("MISO", [(108.825, 126.5), (108.92, 135.42)], 0.25)

# ADC_CS_N: U1 ~CS -> B.Cu -> PMOD pin 1 (header pad 1).
# ~CS escapes downward (pad 4 is the bottom-left pad) so it never crosses SDO.
pcb.track("ADC_CS_N", [(110.6, 122.75), (110.6, 123.5)], 0.2)
pcb.via("ADC_CS_N", 110.6, 123.5)
pcb.track("ADC_CS_N", [(110.6, 123.5), (112.0, 131.0), (114.0, 135.42)], 0.25, B)

# GAS_FILT: U1 AINP <- filter cap C3 <- series R3 (right of U1, all F.Cu).
pcb.track("GAS_FILT", [(113.4, 122.25), (115.7, 122.25), (115.7, 128.3),
                       (116.5, 128.3), (116.5, 127.775)], 0.25)         # U1.6 -> C3.1
pcb.track("GAS_FILT", [(116.5, 127.775), (122.0, 127.775), (122.0, 124.0),
                       (120.825, 124.0)], 0.25)                          # C3.1 -> R3.2

# GAS_AO: MQ-2 AO (J2 pin 4) -> divider top R1, routed over the top of R1/R2.
pcb.track("GAS_AO", [(135.0, 128.62), (132.5, 128.62), (132.5, 124.5),
                     (129.175, 124.5), (129.175, 125.5)], 0.25)

# GAS_DIV: divider mid-node -> B.Cu -> R3 (the divided 3.3 V-range signal
# is the only AO-path net that crosses out of the 5 V domain).
pcb.track("GAS_DIV", [(130.825, 125.5), (130.825, 128.175)], 0.25)      # R1.2 -> R2.1
pcb.track("GAS_DIV", [(130.825, 125.5), (131.8, 126.3)], 0.2)
pcb.via("GAS_DIV", 131.8, 126.3)
pcb.track("GAS_DIV", [(131.8, 126.3), (119.175, 122.7)], 0.25, B)
pcb.via("GAS_DIV", 119.175, 122.7)
pcb.track("GAS_DIV", [(119.175, 122.7), (119.175, 124.0)], 0.25)        # -> R3.1

# GAS_DO_RAW: MQ-2 DO (J2 pin 3) -> B.Cu (clears GAS_AO) -> series R4.
pcb.track("GAS_DO_RAW", [(135.0, 126.08), (133.8, 126.08)], 0.2)
pcb.via("GAS_DO_RAW", 133.8, 126.08)
pcb.track("GAS_DO_RAW", [(133.8, 126.08), (127.8, 129.0)], 0.25, B)
pcb.via("GAS_DO_RAW", 127.8, 129.0)
pcb.track("GAS_DO_RAW", [(127.8, 129.0), (126.825, 129.0)], 0.25)       # -> R4.1

# GAS_DO: series R4 -> BAT54S clamp COM -> PMOD pin 2 (header pad 3).
pcb.track("GAS_DO", [(125.175, 129.0), (120.438, 129.0), (120.438, 130.0)], 0.25)  # R4.2 -> D1.3
pcb.track("GAS_DO", [(120.438, 130.0), (120.438, 132.8), (111.46, 132.8),
                     (111.46, 135.42)], 0.25)                            # D1.3 -> J1.3

# EXT_5V: external heater 5 V (wide copper, kept on the right, separate rail).
pcb.track("EXT_5V", [(129.0, 106.0), (129.0, 110.0)], 0.6)             # J3.1 down
pcb.track("EXT_5V", [(129.0, 110.0), (124.0, 110.0), (124.0, 113.0), (125.225, 113.0)], 0.6)  # -> C4.1
pcb.track("EXT_5V", [(129.0, 110.0), (131.05, 110.0), (131.05, 113.0)], 0.6)                  # -> C5.1
pcb.track("EXT_5V", [(129.0, 110.0), (137.0, 110.0), (137.0, 121.0), (135.0, 121.0)], 0.6)    # -> J2.1

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-045 GAS", 112.0, 113.0, 1.0)
pcb.silk("MQ-2 CARRIER", 112.0, 115.0, 0.8)
pcb.silk("EXT 5V", 129.0, 103.0, 0.8)
pcb.silk("PIN1", 116.0, 133.6, 0.7)
pcb.silk("AXS-045 rev0.1  5V HEATER ON J3", 118.0, 109.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
