#!/usr/bin/env python3
"""Generate the AXO-014 IR remote link PMOD module PCB (24 x 34 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(124,134); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge, the 6 mm mating pins overhanging
  toward the host socket. PMOD J1 carries 3.3 V logic only.
- Two optical parts on the top edge, facing off-board: U1 (TSDP34138 RX,
  3-pin MOLD through-hole) on the left, D1 (TSAL6400 emitter, 5 mm THT LED)
  on the right.
- RX chain (left): 47R+10uF+100nF supply RC (R1/C1/C2) feeding U1 Vs, the
  100R output series R2 dropping into PMOD pin 1.
- TX chain (right): 33R ballast R3 from 3V3 to the LED anode, AO3400A
  low-side Q1 pulling the cathode, gate resistors R4 (1k series) and R5
  (10k pull-down) from PMOD pin 2.
- GND pours on both layers; SMD-only GND pads stitch to the pour with vias.
  Board is 24 x 34 mm (larger than the 20 x 25 default) to seat the two
  through-hole optical parts with connector clearance.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-014-ir"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-014 IR Remote Link PMOD Module",
    rev="0.1-layout",
    size=(24.0, 34.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "IR_RX": "/IR_RX",
    "IR_TX": "/IR_TX",
    "IR_OUT": "/IR_OUT",
    "IR_VS": "/IR_VS",
    "LED_A": "/LED_A",
    "LED_K": "/LED_K",
    "IR_TX_G": "/IR_TX_G",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
# PMOD plug centred on the bottom edge (pad span 105.65..118.35, inside the
# 100..124 frame). Body face flush to the edge (y=134), pins overhang down.
# Odd pads run right (pad1 IR_RX @118.35) to left (pad11 3V3 @105.65).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.35, 127.42, 270, hide_reference=False,
        silk_to_fab=True)

# RX module on the right, near IR_RX (pad 1): TSDP34138, supply RC, output R.
pcb.add("OptoDevice", "Vishay_MOLD-3Pin", "U1", "TSDP34138", 114.5, 104.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 117.04, 110.5, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C1", "10uF 10V X5R", 119.5, 112.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "47R", 121.5, 108.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 114.5, 110.5, 90)

# TX module on the left, near 3V3/GND: emitter, ballast, low-side switch, gate R.
pcb.add("LED_THT", "LED_D5.0mm_IRBlack", "D1", "TSAL6400", 105.0, 105.0, 0)
pcb.add("Resistor_SMD", "R_0805_2012Metric", "R3", "33R", 102.0, 113.0, 90)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q1", "AO3400A", 108.0, 112.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 110.0, 117.5, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "1k", 112.5, 117.5, 90)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Vishay", "MPN": "TSDP34138",
           "Datasheet": "https://www.vishay.com/docs/82486/tsdp341.pdf",
           "Description": "IR receiver for data links, 38 kHz carrier, 940 nm, push-pull output"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0747RL", "Datasheet": YAGEO,
           "Description": "Receiver supply RC filter series element (datasheet app circuit)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Receiver supply RC filter bulk (datasheet recommends >= 4.7uF)"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Receiver Vs pin decoupling"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the receiver-driven (push-pull) output line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0805FR-0733RL", "Datasheet": YAGEO,
           "Description": "Emitter ballast: (3.3 - 1.35 - Rds*I)/33 ~ 57 mA peak; 0805 for I^2R"},
    "D1": {"Manufacturer": "Vishay", "MPN": "TSAL6400",
           "Datasheet": "https://www.vishay.com/docs/81011/tsal6400.pdf",
           "Description": "940 nm 5 mm IR emitter, 100 mA continuous / 200 mA pulse"},
    "Q1": {"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3400A",
           "Datasheet": "http://www.aosmd.com/pdfs/datasheet/AO3400A.pdf",
           "Description": "Emitter low-side switch (N-channel, 5.7 A, ~30 mOhm at 2.5 Vgs)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Gate series resistor from PMOD 2"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Gate pull-down: emitter OFF while the host pin is unconfigured"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "IR_RX", "3": "IR_TX", "5": "J1_5_NC", "7": "J1_7_NC",
        "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {"1": "IR_OUT", "2": "GND", "3": "IR_VS"},
    "R1": {"1": "3V3", "2": "IR_VS"},
    "C1": {"1": "IR_VS", "2": "GND"},
    "C2": {"1": "IR_VS", "2": "GND"},
    "R2": {"1": "IR_OUT", "2": "IR_RX"},
    "R3": {"1": "3V3", "2": "LED_A"},
    "D1": {"1": "LED_K", "2": "LED_A"},
    "Q1": {"1": "IR_TX_G", "2": "GND", "3": "LED_K"},
    "R4": {"1": "IR_TX", "2": "IR_TX_G"},
    "R5": {"1": "IR_TX_G", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# IR_OUT: TSDP34138 output down, then around the right of R2 into its top pad
# (R2.1), keeping clear of the IR_RX pad R2.2 directly below U1.1.
pcb.track("IR_OUT", [pcb.pad_xy("U1", "1"), (114.5, 108.5), (115.9, 108.5),
                     (115.9, pcb.pad_xy("R2", "1")[1]), pcb.pad_xy("R2", "1")], 0.25)

# IR_VS: RC-filtered supply node. Left-hand spine off U1 Vs, feeding R1 (47R
# from 3V3), C2 (100nF), and C1 (10uF bulk).
pcb.track("IR_VS", [pcb.pad_xy("U1", "3"), (119.58, 105.5), (118.0, 105.5),
                    (118.0, 113.45), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("IR_VS", [(118.0, 107.675), pcb.pad_xy("R1", "2")], 0.3)
pcb.track("IR_VS", [(118.0, pcb.pad_xy("C2", "1")[1]), pcb.pad_xy("C2", "1")], 0.3)

# IR_RX: R2 output ducks left of R2.1, drops down the right-centre lane to the
# connector's PMOD pin 1.
pcb.track("IR_RX", [pcb.pad_xy("R2", "2"), (113.3, 109.675), (113.3, 115.0),
                    (118.35, 115.0), pcb.pad_xy("J1", "1")], 0.25)

# IR_TX: PMOD pin 2 up into the 1k gate series resistor R4.
pcb.track("IR_TX", [pcb.pad_xy("R4", "1"), (112.5, 121.0), (115.81, 123.0),
                    pcb.pad_xy("J1", "3")], 0.25)

# IR_TX_G: gate node - R4 (series), R5 (pull-down), Q1 gate.
pcb.track("IR_TX_G", [pcb.pad_xy("R4", "2"), pcb.pad_xy("R5", "1")], 0.25)
pcb.track("IR_TX_G", [pcb.pad_xy("R5", "1"), (110.0, 120.5), (105.2, 120.5),
                      (105.2, 111.05), pcb.pad_xy("Q1", "1")], 0.25)

# LED anode: 3V3 through R3 ballast, over the top of the LED body to D1 pin 2.
pcb.track("LED_A", [pcb.pad_xy("R3", "2"), (102.0, 103.5), (107.54, 103.5),
                    pcb.pad_xy("D1", "2")], 0.35)
# LED cathode: D1 pin 1 down to the AO3400A drain.
pcb.track("LED_K", [pcb.pad_xy("D1", "1"), (105.0, 109.5), (108.938, 109.5),
                    pcb.pad_xy("Q1", "3")], 0.35)

# 3V3: PMOD 3V3 pins tied, spine up the left edge to R3 ballast; a B.Cu run
# below/right feeds R1 (47R RX supply) on the far side of the board.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (103.3, 127.42), (103.3, 113.912),
                  pcb.pad_xy("R3", "1")], 0.35)
v3v3_j = pcb.via("3V3", 105.65, 131.6)
v3v3_r1 = pcb.via("3V3", 122.5, 109.325)
pcb.track("3V3", [pcb.pad_xy("J1", "12"), v3v3_j], 0.35)
pcb.track("3V3", [v3v3_j, (122.5, 131.6), v3v3_r1], 0.35, B)
pcb.track("3V3", [v3v3_r1, pcb.pad_xy("R1", "1")], 0.35)

# GND: both pours carry the plane. Stitch the SMD-only GND pads through vias;
# the THT pads (U1 pin 2, J1 pins 9/10) tie the planes directly.
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 117.04, 108.9)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 120.7, 110.7)], 0.3)
pcb.connect_pad("GND", "Q1", "2", [pcb.via("GND", 105.9, 113.6)], 0.3)
pcb.connect_pad("GND", "R5", "2", [pcb.via("GND", 108.8, 116.0)], 0.3)
# Extra plane stitch near board centre.
pcb.via("GND", 112.0, 124.0)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXO-014 IR LINK", 111.0, 122.5, 0.9)
pcb.silk("RX", 117.0, 101.5, 0.9)
pcb.silk("TX", 106.0, 101.5, 0.9)
pcb.silk("PIN1", 121.0, 125.6, 0.8)
pcb.silk("AXO-014 rev0.1", 112.0, 106.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:RX 2:TX(carrier)", 112.0, 108.2, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("5/11:GND 6/12:3V3", 112.0, 109.9, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
