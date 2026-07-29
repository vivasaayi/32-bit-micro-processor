#!/usr/bin/env python3
"""Generate the AXO-009 buzzer-pack module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Two sound sources side by side on a wide board: BZ1 (active magnetic
  buzzer, Kobitone SMD) top-left, BZ2 (passive 12 mm piezo, THT) top-right.
- Each has its own AO3400A low-side N-FET (Q1/Q2) below its buzzer with a
  gate series R (R1/R3) and gate pull-down (R2/R4) so the host must drive
  the line to make sound. D1 flyback-clamps the inductive magnetic buzzer;
  R5 bleeds the capacitive piezo.
- PMOD plug J1 on the bottom edge (rot 270); only 3.3 V logic on J1
  (BUZZ_ACT, BUZZ_PWM, GND, 3V3). GND pours on both layers; SMD-only GND
  pads stitch to the pour with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axo-009-buzzer"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXO-009 Buzzer Pack (Active + Passive) PMOD Module",
    rev="0.1-layout",
    size=(46.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "BUZZ_ACT": "/BUZZ_ACT",
    "BUZZ_PWM": "/BUZZ_PWM",
    "BUZZ_ACT_G": "/BUZZ_ACT_G",
    "BUZZ_PWM_G": "/BUZZ_PWM_G",
    "ACT_SW": "/ACT_SW",
    "PZ_SW": "/PZ_SW",
    # PMOD pins with no schematic net (no_connect -> auto unconnected nets).
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 123.0, 137.5, 270, hide_reference=False,
        silk_to_fab=True)

# Active magnetic buzzer (SMD) top-left, its FET below it.
pcb.add("Buzzer_Beeper", "MagneticBuzzer_Kobitone_254-EMB84Q-RO",
        "BZ1", "ACTIVE 3.3V", 111.0, 113.0)
pcb.add("Diode_SMD", "D_SOD-323", "D1", "1N4148WS", 120.5, 113.0, 90)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q1", "AO3400A", 111.0, 126.0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "1k", 118.0, 124.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 118.0, 128.0, 90)

# Passive piezo (THT) top-right, its FET below it.
pcb.add("Buzzer_Beeper", "Buzzer_12x9.5RM7.6",
        "BZ2", "PIEZO PASSIVE", 127.5, 113.0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "1k", 138.5, 120.0, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q2", "AO3400A", 133.0, 128.0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "1k", 140.0, 126.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 140.0, 130.0, 90)

# Rail decoupling near the connector power pins.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R",
        104.0, 133.0, 90)

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "BZ1": {"Manufacturer": "TBD",
            "MPN": "TBD: 3.3 V active magnetic buzzer (Kobitone 254-EMB84Q-RO footprint)",
            "Description": "Active magnetic buzzer: built-in oscillator, fixed pitch"},
    "BZ2": {"Manufacturer": "TBD",
            "MPN": "TBD: 12 mm passive piezo buzzer, 7.6 mm pin pitch",
            "Description": "Passive piezo disc: no oscillator, host PWM sets the pitch"},
    "D1": {"Manufacturer": "Nexperia", "MPN": "1N4148WS,115",
           "Datasheet": "https://assets.nexperia.com/documents/data-sheet/1N4148WS.pdf",
           "Description": "Flyback clamp across the magnetic buzzer coil (cathode to 3V3)"},
    "Q1": {"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3400A",
           "Datasheet": "http://www.aosmd.com/pdfs/datasheet/AO3400A.pdf",
           "Description": "Active-buzzer low-side switch"},
    "Q2": {"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3400A",
           "Datasheet": "http://www.aosmd.com/pdfs/datasheet/AO3400A.pdf",
           "Description": "Piezo low-side switch (PWM-driven)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Q1 gate series resistor from PMOD pin 1"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Q1 gate pull-down: buzzer silent until the host drives BUZZ_ACT"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Q2 gate series resistor from PMOD pin 2"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Q2 gate pull-down: piezo silent until the host drives BUZZ_PWM"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
           "Description": "Bleed resistor in parallel with the piezo (capacitive load: discharge path, no flyback)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Rail decoupling"},
})

# --- pad nets ------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "BUZZ_ACT", "3": "BUZZ_PWM", "5": "J1_5_NC",
        "7": "J1_4_NC", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_8_NC", "6": "J1_6_NC",
        "8": "J1_7_NC", "10": "GND", "12": "3V3",
    },
    # Buzzer symbol pin 1 = "+", pin 2 = "-"; footprint pad 3 (Kobitone) has
    # no schematic pin and stays netless.
    "BZ1": {"1": "3V3", "2": "ACT_SW"},
    "BZ2": {"1": "3V3", "2": "PZ_SW"},
    "D1": {"1": "3V3", "2": "ACT_SW"},
    "Q1": {"1": "BUZZ_ACT_G", "2": "GND", "3": "ACT_SW"},
    "Q2": {"1": "BUZZ_PWM_G", "2": "GND", "3": "PZ_SW"},
    "R1": {"1": "BUZZ_ACT", "2": "BUZZ_ACT_G"},
    "R2": {"1": "BUZZ_ACT_G", "2": "GND"},
    "R3": {"1": "BUZZ_PWM", "2": "BUZZ_PWM_G"},
    "R4": {"1": "BUZZ_PWM_G", "2": "GND"},
    "R5": {"1": "3V3", "2": "PZ_SW"},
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

# 3V3: left spine (x=102) up from the connector, a top rail (y=106) feeding
# both buzzers and the flyback diode, and a down-tap to the piezo bleed R5.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.0, 137.5), (102.0, 106.0),
                  (137.675, 106.0)], 0.35)
pcb.track("3V3", [(102.0, 133.775), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(107.3, 106.0), pcb.pad_xy("BZ1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("D1", "1"), (123.0, 114.05), (123.0, 106.0)], 0.3)
pcb.track("3V3", [(127.5, 106.0), pcb.pad_xy("BZ2", "1")], 0.35)
pcb.track("3V3", [(137.675, 106.0), pcb.pad_xy("R5", "1")], 0.3)

# BUZZ_ACT: PMOD pin 1 straight up to the active-buzzer gate series R1.
pcb.track("BUZZ_ACT", [pcb.pad_xy("J1", "1"), (123.0, 124.825),
                       pcb.pad_xy("R1", "1")], 0.3)

# BUZZ_ACT_G: R1 series -> R2 pull-down, with a tap over to Q1 gate.
pcb.track("BUZZ_ACT_G", [pcb.pad_xy("R1", "2"), (115.0, 123.175),
                         (115.0, 128.825), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("BUZZ_ACT_G", [(115.0, 125.05), pcb.pad_xy("Q1", "1")], 0.25)

# ACT_SW: buzzer minus, flyback anode and Q1 drain. BZ1 side on F.Cu; the
# D1 side ducks under BUZZ_ACT on B.Cu to reach the Q1.3 hub.
pcb.track("ACT_SW", [pcb.pad_xy("BZ1", "2"), (105.0, 116.7), (105.0, 126.0),
                     pcb.pad_xy("Q1", "3")], 0.25)
av1 = pcb.via("ACT_SW", 117.0, 111.95)
av2 = pcb.via("ACT_SW", 114.0, 126.0)
pcb.track("ACT_SW", [pcb.pad_xy("D1", "2"), av1], 0.25)
pcb.track("ACT_SW", [av1, (117.0, 126.0), av2], 0.25, B)
pcb.track("ACT_SW", [av2, pcb.pad_xy("Q1", "3")], 0.25)

# BUZZ_PWM: PMOD pin 2 hops to B.Cu to cross under BUZZ_ACT, then runs along
# the bottom-right up to the piezo gate series R3.
pv1 = pcb.via("BUZZ_PWM", 120.46, 135.5)
pv2 = pcb.via("BUZZ_PWM", 126.0, 135.5)
pcb.track("BUZZ_PWM", [pcb.pad_xy("J1", "3"), (120.46, 135.5)], 0.3)
pcb.track("BUZZ_PWM", [pv1, pv2], 0.3, B)
pcb.track("BUZZ_PWM", [pv2, (143.0, 135.5), (143.0, 126.825),
                       pcb.pad_xy("R3", "1")], 0.3)

# BUZZ_PWM_G: R3 series -> R4 pull-down (left-side spine), tap to Q2 gate.
pcb.track("BUZZ_PWM_G", [pcb.pad_xy("R3", "2"), (137.5, 125.175),
                         (137.5, 130.825), pcb.pad_xy("R4", "1")], 0.25)
pcb.track("BUZZ_PWM_G", [(137.5, 127.05), pcb.pad_xy("Q2", "1")], 0.25)

# PZ_SW: piezo minus, bleed R5 and Q2 drain. Carried on B.Cu (the piezo pad
# is through-hole) so it clears the BUZZ_PWM_G gate tap.
zv1 = pcb.via("PZ_SW", 135.0, 127.8)
zv2 = pcb.via("PZ_SW", 139.325, 118.0)
pcb.track("PZ_SW", [pcb.pad_xy("Q2", "3"), (135.0, 127.8)], 0.25)
pcb.track("PZ_SW", [zv1, (135.0, 118.0), (135.0, 113.0),
                    pcb.pad_xy("BZ2", "2")], 0.25, B)
pcb.track("PZ_SW", [(135.0, 118.0), zv2], 0.25, B)
pcb.track("PZ_SW", [zv2, pcb.pad_xy("R5", "2")], 0.25)

# GND: pours carry the plane; stitch the SMD-only GND pads through vias.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.5, 131.0)], 0.3)
pcb.connect_pad("GND", "Q1", "2", [pcb.via("GND", 109.0, 128.0)], 0.3)
pcb.connect_pad("GND", "R2", "2", [(116.3, 126.3), pcb.via("GND", 116.3, 125.3)], 0.3)
pcb.connect_pad("GND", "Q2", "2", [pcb.via("GND", 131.0, 130.0)], 0.3)
pcb.connect_pad("GND", "R4", "2", [pcb.via("GND", 141.5, 130.0)], 0.3)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXO-009 BUZZER PACK", 123.0, 103.0, 0.9)
pcb.silk("ACTIVE", 111.0, 121.5, 0.8)
pcb.silk("PASSIVE", 131.0, 123.5, 0.8)
pcb.silk("PIN1", 125.5, 136.0, 0.8)
pcb.silk("AXO-009 rev0.1", 123.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1:ACT 2:PWM 5/11:GND 6/12:3V3", 123.0, 112.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
