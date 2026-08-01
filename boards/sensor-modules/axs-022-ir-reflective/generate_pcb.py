#!/usr/bin/env python3
"""Generate the AXS-022 dual IR-reflective (QRE1113GR) module PCB (20 x 34 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,134); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge, the 6 mm mating pins overhanging
  toward the host socket. J1 pad columns: 3V3 x=103.65, GND x=106.19,
  NC x=108.73/111.27, IR2 x=113.81, IR1 x=116.35.
- Two QRE1113GR reflective pairs sit along the top (leading) edge, spaced for
  left/right line sensing: U2 (IR2) left, U1 (IR1) right, so each sensor's
  signal drops straight into its connector column.
- Middle band carries the LED ballasts (100R), phototransistor collector
  loads (10k), and series-protection resistors (100R) plus the 100nF bulk cap.
  3V3 runs up the left margin; GND pours on both layers carry the returns.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-022-ir-reflective"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-022 Dual IR Reflective Sensor PMOD Module",
    rev="0.1-layout",
    size=(20.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "IR1": "/IR1",
    "IR2": "/IR2",
    "IR1_LED": "/IR1_LED",
    "IR2_LED": "/IR2_LED",
    "IR1_SENSE": "/IR1_SENSE",
    "IR2_SENSE": "/IR2_SENSE",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 127.42, 270, hide_reference=False,
        silk_to_fab=True)
# Reflective sensor pairs along the top (leading) edge, spaced for L/R sensing.
pcb.add("OptoDevice", "OnSemi_CASE100CY", "U2", "QRE1113GR", 107.0, 104.6, 0)
pcb.add("OptoDevice", "OnSemi_CASE100CY", "U1", "QRE1113GR", 114.5, 104.6, 0)
# IR2 chain (left/center).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 105.0, 112.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 109.0, 112.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 110.8, 116.5, 270)
# IR1 chain (right).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 113.0, 112.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 116.3, 112.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 117.5, 116.5, 270)
# Bulk decoupling near the 3V3 entry.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.0, 122.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
ONSEMI = "https://www.onsemi.com/pdf/datasheet/qre1113-d.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "onsemi", "MPN": "QRE1113GR", "Datasheet": ONSEMI,
           "Description": "Reflective object sensor, IR LED + phototransistor, SMD"},
    "U2": {"Manufacturer": "onsemi", "MPN": "QRE1113GR", "Datasheet": ONSEMI,
           "Description": "Reflective object sensor, IR LED + phototransistor, SMD"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "IR1 LED ballast, ~28 mA from 3.3 V"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "IR1 phototransistor collector load"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven IR1 line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "IR2 LED ballast, ~28 mA from 3.3 V"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "IR2 phototransistor collector load"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven IR2 line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Local decoupling for the switched LED currents"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "IR1", "3": "IR2", "9": "GND", "11": "3V3",
        "5": "J1_5_NC", "7": "J1_7_NC",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {"1": "IR1_LED", "2": "GND", "3": "IR1_SENSE", "4": "GND"},
    "U2": {"1": "IR2_LED", "2": "GND", "3": "IR2_SENSE", "4": "GND"},
    "R1": {"1": "3V3", "2": "IR1_LED"},
    "R2": {"1": "3V3", "2": "IR1_SENSE"},
    "R3": {"1": "IR1_SENSE", "2": "IR1"},
    "R4": {"1": "3V3", "2": "IR2_LED"},
    "R5": {"1": "3V3", "2": "IR2_SENSE"},
    "R6": {"1": "IR2_SENSE", "2": "IR2"},
    "C1": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: enter at the connector, drop to B.Cu, run a horizontal bus under the
# sensors, and tap up (via) to each resistor's top pad. Keeping the bus on
# B.Cu lets the four F.Cu sensor->resistor drops cross it freely.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
v3_entry = pcb.via("3V3", 103.65, 124.0)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), v3_entry], 0.35)
pcb.track("3V3", [v3_entry, (103.65, 110.5)], 0.35, B)      # left riser on B.Cu
pcb.track("3V3", [(103.65, 110.5), (116.3, 110.5)], 0.35, B)  # horizontal bus
# C1 bulk-cap 3V3 tap off the riser.
v3_c1 = pcb.via("3V3", 103.65, 122.0)
pcb.track("3V3", [v3_c1, pcb.pad_xy("C1", "1")], 0.3)
# Resistor top-pad taps (B bus -> via -> F top pad).
for ref, x in (("R4", 105.0), ("R5", 109.0), ("R1", 113.0), ("R2", 116.3)):
    v = pcb.via("3V3", x, 110.5)
    pcb.track("3V3", [v, pcb.pad_xy(ref, "1")], 0.3)

# IR2_LED: U2 LED anode (pad1, above its own GND pad2) must dodge left, then
# drop and approach ballast R4.2 from below.
pcb.track("IR2_LED", [pcb.pad_xy("U2", "1"), (104.0, 104.7), (104.0, 113.6),
                      (105.0, 113.6), pcb.pad_xy("R4", "2")], 0.25)
# IR2_SENSE: U2 collector -> load R5 -> series R6 (all one net); approach from below.
pcb.track("IR2_SENSE", [pcb.pad_xy("U2", "3"), (107.9, 113.8), (109.0, 113.8),
                        pcb.pad_xy("R5", "2")], 0.25)
pcb.track("IR2_SENSE", [pcb.pad_xy("R5", "2"), (109.0, 115.675), pcb.pad_xy("R6", "1")], 0.25)
# IR2 output: series R6 down to connector pin 3.
pcb.track("IR2", [pcb.pad_xy("R6", "2"), (110.8, 122.0), (113.81, 125.5), pcb.pad_xy("J1", "3")], 0.25)

# IR1_LED: U1 LED anode dodges left of its GND pad, then approaches R1.2 from below.
pcb.track("IR1_LED", [pcb.pad_xy("U1", "1"), (112.0, 104.7), (112.0, 113.6),
                      (113.0, 113.6), pcb.pad_xy("R1", "2")], 0.25)
# IR1_SENSE: U1 collector -> load R2 -> series R3; approach R2.2 from below.
pcb.track("IR1_SENSE", [pcb.pad_xy("U1", "3"), (115.4, 113.8), (116.3, 113.8),
                        pcb.pad_xy("R2", "2")], 0.25)
pcb.track("IR1_SENSE", [pcb.pad_xy("R2", "2"), (116.3, 115.675), pcb.pad_xy("R3", "1")], 0.25)
# IR1 output: series R3 down to connector pin 1.
pcb.track("IR1", [pcb.pad_xy("R3", "2"), (117.5, 122.0), pcb.pad_xy("J1", "1")], 0.25)

# GND: both copper pours carry the plane; the SMD sensor/cap GND pads connect
# through the zone fill (thermal spokes) with no hand routing.

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-022 IR REFLECT", 110.0, 100.9, 0.8)
pcb.silk("IR2", 107.0, 108.9, 0.8)
pcb.silk("IR1", 114.5, 108.9, 0.8)
pcb.silk("PIN1", 118.6, 125.7, 0.8)
pcb.silk("AXS-022 rev0.1", 110.0, 121.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PMOD1:IR1 PMOD2:IR2", 110.0, 123.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("idle high, low on reflect", 110.0, 125.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
