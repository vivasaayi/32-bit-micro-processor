#!/usr/bin/env python3
"""Generate the AXS-035 MAX31855K thermocouple front-end PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Read-only SPI front end. The MAX31855 (U1) sits centrally with its
  thermocouple inputs (pins 2/3) facing the screw terminal J2 so J2 and U1
  stay close and isothermal for cold-junction accuracy.
- J2 is a 5.08 mm Phoenix-style 2-pos terminal block at the top edge, wires
  entering off the top of the board.
- C2 is the datasheet differential filter directly across the TC inputs; C1
  decouples VCC. R1 is the 100R series element on the sensor-driven SO line,
  R2 the 10k idle pull-up on ~CS.
- PMOD plug J1 on the bottom edge (rotation 270). GND pours on both layers;
  SMD-only GND pads are stitched to the pour with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-035-max31855"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-035 MAX31855K Thermocouple Front End PMOD Module",
    rev="0.1-layout",
    size=(30.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "TC_M": "/TC_M",
    "TC_P": "/TC_P",
    "TC_SO": "/TC_SO",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_8_NC": "unconnected-(U1-NC-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 114.5, 126.5, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "TYPE-K TC", 109.5, 107.5, 180, silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "MAX31855K",
        113.0, 116.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "10nF 50V C0G",
        106.5, 116.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R",
        113.0, 122.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R",
        119.0, 114.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k",
        119.0, 118.5, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Description": "Thermocouple terminal: 1 = T+ (yellow, K), 2 = T- (red, K)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "MAX31855KASA+",
           "Datasheet": "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31855.pdf",
           "Description": "Type-K thermocouple to digital converter with cold-junction compensation"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "Differential filter across the thermocouple inputs (datasheet recommendation)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven data line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so the output stays released until the host selects it"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "J1_2_NC", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "J1_3_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {"1": "GND", "2": "TC_M", "3": "TC_P", "4": "3V3",
           "5": "SCK", "6": "CS_N", "7": "TC_SO", "8": "U1_8_NC"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "TC_P", "2": "TC_M"},
    "R1": {"1": "TC_SO", "2": "MISO"},
    "R2": {"1": "3V3", "2": "CS_N"},
    "J2": {"1": "TC_P", "2": "TC_M"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# Thermocouple differential pair: U1 left pins -> C2 (datasheet filter) -> J2.
# Kept short and parallel for cold-junction accuracy. TC_M on F.Cu, TC_P ducks
# to B.Cu for the run up to the terminal so the pair does not cross.
pcb.track("TC_M", [pcb.pad_xy("U1", "2"), pcb.pad_xy("C2", "2")], 0.3)
pcb.track("TC_M", [pcb.pad_xy("C2", "2"), (104.42, 113.0),
                   pcb.pad_xy("J2", "2")], 0.3)
pcb.track("TC_P", [pcb.pad_xy("U1", "3"), pcb.pad_xy("C2", "1")], 0.3)
tcp_via = pcb.via("TC_P", 106.5, 118.5)
pcb.track("TC_P", [pcb.pad_xy("C2", "1"), tcp_via], 0.3)
pcb.track("TC_P", [tcp_via, (109.5, 118.5), pcb.pad_xy("J2", "1")], 0.3, B)

# 3V3: PMOD -> C1 bulk -> U1 VCC; a B.Cu spur reaches the ~CS pull-up R2.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.8, 123.0), (112.225, 123.0),
                  pcb.pad_xy("C1", "1")], 0.4)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (112.225, 120.0), (110.525, 120.0),
                  pcb.pad_xy("U1", "4")], 0.35)
v3_via_a = pcb.via("3V3", 112.225, 122.0)
v3_via_b = pcb.via("3V3", 120.3, 119.325)
pcb.track("3V3", [v3_via_a, (112.225, 124.5), (120.0, 124.5),
                  (120.3, 120.0), v3_via_b], 0.35, B)
pcb.track("3V3", [v3_via_b, pcb.pad_xy("R2", "1")], 0.35)

# GND: pours on both layers carry the plane; stitch SMD-only pads via vias.
pcb.connect_pad("GND", "U1", "1", [pcb.via("GND", 110.525, 112.8)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 115.0, 122.0)], 0.3)

# SCK: PMOD pin 4 -> U1 SCK. B.Cu vertical + horizontal, short F.Cu into pad.
sck_via_a = pcb.via("SCK", 106.88, 124.0)
sck_via_b = pcb.via("SCK", 114.8, 120.0)
pcb.track("SCK", [pcb.pad_xy("J1", "7"), sck_via_a], 0.25)
pcb.track("SCK", [sck_via_a, (106.88, 120.0), sck_via_b], 0.25, B)
pcb.track("SCK", [sck_via_b, pcb.pad_xy("U1", "5")], 0.25)

# MISO: sensor-driven data return. PMOD pin 3 -> R1 (100R series) on B.Cu.
miso_via_a = pcb.via("MISO", 109.42, 124.0)
miso_via_b = pcb.via("MISO", 119.0, 112.8)
pcb.track("MISO", [pcb.pad_xy("J1", "5"), miso_via_a], 0.25)
pcb.track("MISO", [miso_via_a, (109.42, 121.0), (117.5, 121.0),
                   (117.5, 112.8), miso_via_b], 0.25, B)
pcb.track("MISO", [miso_via_b, pcb.pad_xy("R1", "2")], 0.25)

# TC_SO: sensor output pin -> series R1 (F.Cu, straight across).
pcb.track("TC_SO", [pcb.pad_xy("U1", "7"), pcb.pad_xy("R1", "1")], 0.25)

# ~CS: PMOD pin 1 -> R2.2 and U1 ~CS. F.Cu down the right side.
pcb.track("CS_N", [pcb.pad_xy("J1", "1"), (114.5, 124.8), (117.5, 124.8),
                   (117.5, 117.675), pcb.pad_xy("R2", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("U1", "6"), (119.0, 116.635),
                   pcb.pad_xy("R2", "2")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-035 MAX31855K", 113.0, 111.5, 0.8)
pcb.silk("TYPE-K TC", 106.9, 111.5, 0.8)
pcb.silk("PIN1", 116.0, 124.5, 0.7)
pcb.silk("AXS-035 rev0.1", 113.0, 109.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("SPI read-only", 113.0, 108.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
