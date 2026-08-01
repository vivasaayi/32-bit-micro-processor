#!/usr/bin/env python3
"""Generate the AXA-012 e-stop / power gate module PCB (46 x 44 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator-line power-gate rules):
- Motor/load power NEVER flows through the PMOD plug. Three Phoenix MKDS screw
  terminals on the TOP edge carry the switched rail: J2 VIN (5-24 V), J3 VOUT
  (gated), J4 the normally-closed e-stop loop. Wire entry faces off the top edge.
- The high-side P-FET Q1 sits centred between VIN and VOUT; the full-rail path
  J2.VIN -> Q1.S -> Q1.D -> J3.VOUT is poured in WIDE copper (>=1 mm) on F.Cu.
- Gate network (R1/R2/D1) clusters at Q1's gate; Q2 (EN low-side) + R3 sit near
  the PMOD; the STATUS divider R4/R5/R6 sits by VOUT. PMOD plug J1 on the bottom
  edge (rot 270) carries 3V3 logic only: EN in, STATUS out, GND.
- GND pours on both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-012-estop"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-012 E-Stop / Power Gate PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(46.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "EN": "/EN",
    "STATUS": "/STATUS",
    "PGATE": "/PGATE",
    "VIN": "/VIN",
    "VOUT": "/VOUT",
    "LOOP_A": "/LOOP_A",
    "LOOP_B": "/LOOP_B",
    "ST_DIV": "/ST_DIV",
    "NC2": "unconnected-(J1-Pin_2-Pad2)",
    "NC4": "unconnected-(J1-Pin_4-Pad4)",
    "NC5": "unconnected-(J1-Pin_5-Pad5)",
    "NC6": "unconnected-(J1-Pin_6-Pad6)",
    "NC7": "unconnected-(J1-Pin_7-Pad7)",
    "NC8": "unconnected-(J1-Pin_8-Pad8)",
})

TERM = ("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")

# --- placement -----------------------------------------------------------
# Top-edge screw terminals: footprint origin = pad1; pad2 at +5.08 x.
pcb.add(*TERM, "J2", "VIN 5-24V", 107.46, 107.0, 0)          # pad1 VIN, pad2 GND
pcb.add(*TERM, "J4", "E-STOP LOOP (NC)", 120.46, 107.0, 0)   # pad1 LOOP_A, pad2 LOOP_B
pcb.add(*TERM, "J3", "VOUT (GATED)", 133.46, 107.0, 0)       # pad1 VOUT, pad2 GND

# High-side P-FET, centred; S=VIN (pad2), D=VOUT (pad3), G=PGATE (pad1).
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q1", "AO3401A", 123.0, 117.0, 0)

# Gate network in a clean left column (PGATE = R1.2/R2.1/D1.2/Q1.1).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 112.0, 115.0, 0)   # VIN-PGATE
pcb.add("Diode_SMD", "D_SOD-123", "D1", "10V zener", 112.0, 120.0, 0)        # K=VIN, A=PGATE
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 112.0, 125.0, 180) # pad1 PGATE(right), pad2 LOOP_A(left)

# EN low-side switch + pull-down near the PMOD plug.
pcb.add("Package_TO_SOT_SMD", "SOT-23", "Q2", "2N7002", 120.0, 130.0, 0)     # G=EN,S=GND,D=LOOP_B
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 125.0, 129.0, 0)   # pad1 EN(left), pad2 GND(right)

# STATUS divider by VOUT (right side).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100k", 136.0, 118.0, 90) # VOUT-ST_DIV
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 136.0, 122.0, 90)  # ST_DIV-GND
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "100R", 136.0, 126.0, 90) # ST_DIV-STATUS

# PMOD plug on the bottom edge (mirrors axs-007 orientation).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.0, 137.0, 270, hide_reference=False,
        silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MKDS_MPN = "TBD: MKDS 1,5/2-5,08 or equivalent"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "Q1": {"Manufacturer": "Alpha & Omega", "MPN": "AO3401A",
           "Datasheet": "https://aosmd.com/res/data_sheets/AO3401A.pdf",
           "Description": "P-channel MOSFET -30 V -4 A, SOT-23, high-side power switch"},
    "Q2": {"Manufacturer": "onsemi", "MPN": "2N7002LT1G",
           "Datasheet": "https://www.onsemi.com/pdf/datasheet/2n7002-d.pdf",
           "Description": "N-channel MOSFET 60 V 115 mA, SOT-23, EN gate switch"},
    "J2": {"Manufacturer": "Phoenix Contact", "MPN": MKDS_MPN,
           "Description": "Gated supply input: 1 VIN (5-24 V), 2 GND (joins PMOD GND here)"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": MKDS_MPN,
           "Description": "Gated supply output: 1 VOUT, 2 GND"},
    "J4": {"Manufacturer": "Phoenix Contact", "MPN": MKDS_MPN,
           "Description": "Normally-closed e-stop loop: wire a NC mushroom button (or a wire link) across 1-2; opening the loop kills VOUT"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Gate pull-up: P-FET OFF unless the pull-down chain conducts"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Gate series/divider resistor: with R1 sets Vsg = VIN/2 before the zener clamp"},
    "D1": {"Manufacturer": "Diodes Inc.", "MPN": "TBD: BZT52C10-7-F",
           "Datasheet": "https://www.diodes.com/assets/Datasheets/ds30084.pdf",
           "Description": "Gate-source zener clamp: Vsg <= 10 V at any VIN in range"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "EN pull-down: unpowered/unconfigured host = OUTPUT OFF"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
           "Description": "STATUS divider top (sized for 24 V; repopulate for lower VIN - see README)"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "STATUS divider bottom: 24 V -> 2.18 V at the tap"},
    "R6": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven STATUS line"},
})

# --- pad nets ------------------------------------------------------------
pcb.connect({
    "J1": {"1": "EN", "2": "NC2", "3": "STATUS", "4": "NC4", "5": "NC5",
           "6": "NC6", "7": "NC7", "8": "NC8", "9": "GND", "10": "GND",
           "11": "3V3", "12": "3V3"},
    "Q1": {"1": "PGATE", "2": "VIN", "3": "VOUT"},
    "Q2": {"1": "EN", "2": "GND", "3": "LOOP_B"},
    "J2": {"1": "VIN", "2": "GND"},
    "J3": {"1": "VOUT", "2": "GND"},
    "J4": {"1": "LOOP_A", "2": "LOOP_B"},
    "R1": {"1": "VIN", "2": "PGATE"},
    "R2": {"1": "PGATE", "2": "LOOP_A"},
    "D1": {"1": "VIN", "2": "PGATE"},
    "R3": {"1": "EN", "2": "GND"},
    "R4": {"1": "VOUT", "2": "ST_DIV"},
    "R5": {"1": "ST_DIV", "2": "GND"},
    "R6": {"1": "ST_DIV", "2": "STATUS"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
WIDE = 1.2   # full-rail high-side switch path (>= 1 mm per line rule)
PWR = 0.4
SIG = 0.25

# VIN: wide copper J2 -> Q1.S, wrapping below the gate cluster so it never
# crosses the PGATE spine on F.Cu. Gate-network taps (R1.1, D1.1) drop off it.
pcb.track("VIN", [pcb.pad_xy("J2", "1"), (107.46, 113.0), (118.0, 113.0),
                  (118.0, 122.0), (122.062, 122.0), pcb.pad_xy("Q1", "2")], WIDE)
pcb.track("VIN", [(111.175, 113.0), pcb.pad_xy("R1", "1")], PWR)
pcb.track("VIN", [(110.35, 113.0), pcb.pad_xy("D1", "1")], PWR)

# VOUT: wide copper Q1.D -> J3, plus the STATUS-divider top tap (R4.1).
pcb.track("VOUT", [pcb.pad_xy("Q1", "3"), (133.46, 117.0), pcb.pad_xy("J3", "1")], WIDE)
pcb.track("VOUT", [(133.46, 117.0), (133.46, 118.825), pcb.pad_xy("R4", "1")], PWR)

# PGATE: F.Cu spine down the gate column; Q1.G reached via a short B.Cu hop
# so it clears the VIN bus.
pcb.track("PGATE", [(114.3, 115.0), (114.3, 125.0)], SIG)
pcb.track("PGATE", [pcb.pad_xy("R1", "2"), (114.3, 115.0)], SIG)
pcb.track("PGATE", [pcb.pad_xy("D1", "2"), (114.3, 120.0)], SIG)
pcb.track("PGATE", [pcb.pad_xy("R2", "1"), (114.3, 125.0)], SIG)
pg1 = pcb.via("PGATE", 114.3, 116.0)
pg2 = pcb.via("PGATE", 121.0, 116.0)
pcb.track("PGATE", [pg1, pg2], SIG, B)
pcb.track("PGATE", [pg2, pcb.pad_xy("Q1", "1")], SIG)

# LOOP_A: R2 -> J4.1 up the free left margin on B.Cu.
la1 = pcb.via("LOOP_A", 108.5, 125.0)
la2 = pcb.via("LOOP_A", 120.46, 110.0)
pcb.track("LOOP_A", [pcb.pad_xy("R2", "2"), la1], SIG)
pcb.track("LOOP_A", [la1, (108.5, 110.0), la2], SIG, B)
pcb.track("LOOP_A", [la2, pcb.pad_xy("J4", "1")], SIG)

# LOOP_B: Q2.D -> J4.2 up a B.Cu corridor right of Q2/R3.
lb1 = pcb.via("LOOP_B", 127.0, 130.0)
lb2 = pcb.via("LOOP_B", 125.54, 109.0)
pcb.track("LOOP_B", [pcb.pad_xy("Q2", "3"), lb1], SIG)
pcb.track("LOOP_B", [lb1, (127.0, 109.0), lb2], SIG, B)
pcb.track("LOOP_B", [lb2, pcb.pad_xy("J4", "2")], SIG)

# EN: PMOD pin 1 -> Q2.G -> R3 pull-down, compact on F.Cu.
pcb.track("EN", [pcb.pad_xy("J1", "1"), (116.0, 129.05), pcb.pad_xy("Q2", "1")], SIG)
pcb.track("EN", [pcb.pad_xy("Q2", "1"), pcb.pad_xy("R3", "1")], SIG)

# STATUS: divider tap R6 -> PMOD pin 3, along the bottom on B.Cu.
st1 = pcb.via("STATUS", 134.0, 125.175)
st2 = pcb.via("STATUS", 113.46, 134.0)
pcb.track("STATUS", [pcb.pad_xy("R6", "2"), st1], SIG)
pcb.track("STATUS", [st1, (134.0, 134.0), st2], SIG, B)
pcb.track("STATUS", [st2, pcb.pad_xy("J1", "3")], SIG)

# ST_DIV: divider mid-node R4.2 / R5.1 / R6.1 tied on a right-margin F spine.
pcb.track("ST_DIV", [(142.0, 117.175), (142.0, 126.825)], SIG)
pcb.track("ST_DIV", [pcb.pad_xy("R4", "2"), (142.0, 117.175)], SIG)
pcb.track("ST_DIV", [pcb.pad_xy("R5", "1"), (142.0, 122.825)], SIG)
pcb.track("ST_DIV", [pcb.pad_xy("R6", "1"), (142.0, 126.825)], SIG)

# 3V3: only the two PMOD pins carry it (logic rail, no local load).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], PWR)

# GND: pours on both layers carry the plane; stitch the SMD-only GND pads
# (TH terminal/header GND pads tie to the pour directly).
pcb.connect_pad("GND", "Q2", "2", [pcb.via("GND", 119.062, 132.5)], SIG)
pcb.connect_pad("GND", "R3", "2", [pcb.via("GND", 125.825, 127.5)], SIG)
pcb.connect_pad("GND", "R5", "2", [pcb.via("GND", 138.0, 121.175)], SIG)
pcb.via("GND", 112.54, 110.0)   # tie J2 GND terminal into both pours
pcb.via("GND", 138.54, 110.0)   # tie J3 GND terminal into both pours

# --- silkscreen ----------------------------------------------------------
pcb.silk("AXA-012 E-STOP / POWER GATE", 123.0, 103.0, 0.9)
pcb.silk("VIN 5-24V", 110.0, 111.0, 0.8)
pcb.silk("LOOP(NC)", 123.0, 111.0, 0.8)
pcb.silk("VOUT", 136.0, 111.0, 0.8)
pcb.silk("NOT A SAFETY DEVICE", 123.0, 134.0, 0.8)
pcb.silk("EN=1 & LOOP CLOSED -> ON", 122.0, 106.0, 0.7, layer=pcbnew.B_SilkS)
pcb.silk("PIN1", 118.7, 135.6, 0.7)

pcb.save()
