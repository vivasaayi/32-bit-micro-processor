#!/usr/bin/env python3
"""Generate the AXA-002 DRV8871 high-current DC motor driver PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator-line rules, boards/actuator-modules/README.md):
- Motor power NEVER flows through the PMOD. VM (6.5-45 V) enters on the J2
  screw terminal only; the PMOD plug J1 carries 3.3 V logic (IN1/IN2) + GND.
- The two motor rails (VMOT bulk, OUT1/OUT2 to J3) are the high-current nets
  (DRV8871 = 3.6 A peak): routed in wide copper (>=0.8 mm) on the top layer,
  well away from the PMOD signals, with generous thermal copper under U1's
  power-pad (HTSOP-8 EP) stitched to the GND pours with a via field.
- Flyback: the DRV8871 H-bridge integrates the body diodes; C1/C2 (10 uF 1210)
  bulk + C3 (100 nF) HF sit right on VMOT at the driver to absorb kickback.
- Current-limit R1 (30.9k) on ILIM back at the driver. The DRV8871 has no
  fault pin (documented line exception); the current chop is internal.
- GND pours on both layers; SMD/EP GND pads stitched to the plane with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-002-hc-motor"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-002 DRV8871 High-Current DC Motor Driver PMOD Module",
    rev="0.1-layout",
    size=(52.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ILIM": "/ILIM",
    "IN1": "/IN1",
    "IN2": "/IN2",
    "OUT1": "/OUT1",
    "OUT2": "/OUT2",
    "VMOT": "/VMOT",
    "NC2": "unconnected-(J1-Pin_2-Pad2)",
    "NC4": "unconnected-(J1-Pin_4-Pad4)",
    "NC5": "unconnected-(J1-Pin_5-Pad5)",
    "NC6": "unconnected-(J1-Pin_6-Pad6)",
    "NC7": "unconnected-(J1-Pin_7-Pad7)",
    "NC8": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -------------------------------------------------------------
# PMOD plug on the bottom edge (rot 270), body flush to the edge like axs-007.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 123.0, 133.42, 270, hide_reference=False,
        silk_to_fab=True)

# DRV8871 driver, rotated so the logic inputs (IN1/IN2, bottom row) face the
# PMOD and the power pins (VM/OUT1/OUT2, top row) face the screw terminals.
# HTSOP-8 rot90 -> bottom row: GND(1) IN2(2) IN1(3) ILIM(4); top row:
# OUT2(8) GND(7) OUT1(6) VM(5); pin 9 = thermal EP under the body.
pcb.add("Package_SO",
        "Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",
        "U1", "DRV8871DDA", 123.0, 118.0, 90)

# Current-limit resistor at ILIM (U1 pin 4).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "30.9k 1%", 129.0, 122.0, 0)

# VM decoupling: HF 0603 right at the driver VM pin, two 1210 bulk below the
# screw terminal (kept clear of J2's tall body). The 1210s are rotated so
# their VMOT (pad 1) sits on top and GND (pad 2) on the bottom -> the VMOT
# trunk runs pad-to-pad along the top without ever touching a GND pad.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 50V", 128.0, 115.0, 0)
pcb.add("Capacitor_SMD", "C_1210_3225Metric", "C1", "10uF 50V", 130.0, 118.5, 90)
pcb.add("Capacitor_SMD", "C_1210_3225Metric", "C2", "10uF 50V", 134.0, 118.5, 90)

# Screw terminals along the top edge, wire entry facing off the top edge.
# J3 (MOTOR) rot180 so pad 1 (OUT1) sits on the right, above U1's OUT1 pin.
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "VM IN 6.5-45V", 133.0, 107.5, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "MOTOR", 118.0, 107.5, 180)

# --- procurement fields (mirror the schematic for parity DRC) --------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "DRV8871DDA",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/drv8871.pdf",
           "Description": "Brushed DC motor driver, 3.6 A peak, 6.5-45 V, resistor-set current limit"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor supply input: 1 VM (6.5-45 V), 2 GND (joins PMOD GND here)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor output: 1 OUT1, 2 OUT2"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0730K9L", "Datasheet": YAGEO,
           "Description": "Current-limit set: I_TRIP = 64 V / R_ILIM(kOhm) = 2.07 A"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM31CR71H106KA12L",
           "Description": "VM bulk reservoir for motor switching current"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM31CR71H106KA12L",
           "Description": "VM bulk reservoir for motor switching current"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D",
           "Description": "VM high-frequency decoupling at the driver (50 V rated for the 45 V rail)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD pin p (1-6) -> odd pad 2p-1,
# PMOD pin p (7-12) -> even pad 2(p-6). Match the schematic J1 net map.
pcb.connect({
    "J1": {
        "1": "IN1", "3": "IN2", "9": "GND", "11": "3V3", "10": "GND", "12": "3V3",
        "2": "NC2", "4": "NC4", "5": "NC5", "6": "NC6", "7": "NC7", "8": "NC8",
    },
    "U1": {"1": "GND", "2": "IN2", "3": "IN1", "4": "ILIM",
           "5": "VMOT", "6": "OUT1", "7": "GND", "8": "OUT2", "9": "GND"},
    "R1": {"1": "ILIM", "2": "GND"},
    "C1": {"1": "VMOT", "2": "GND"},
    "C2": {"1": "VMOT", "2": "GND"},
    "C3": {"1": "VMOT", "2": "GND"},
    "J2": {"1": "VMOT", "2": "GND"},
    "J3": {"1": "OUT1", "2": "OUT2"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# Logic inputs: PMOD -> driver, top layer, kept on the left (away from the
# motor rails on the right).
pcb.track("IN1", [pcb.pad_xy("J1", "1"), (123.635, 131.0),
                  pcb.pad_xy("U1", "3")], 0.3)
pcb.track("IN2", [pcb.pad_xy("J1", "3"), (120.46, 125.0), (122.365, 123.0),
                  pcb.pad_xy("U1", "2")], 0.3)

# 3V3 only bridges the two PMOD 3V3 pads (no on-board 3.3 V load).
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.35)

# Current-limit resistor to the ILIM pin.
pcb.track("ILIM", [pcb.pad_xy("U1", "4"), pcb.pad_xy("R1", "1")], 0.3)

# VMOT high-current bus (>=0.8 mm): driver VM pin -> HF cap -> bulk caps ->
# screw terminal. The 1210 VMOT (pad 1) pads sit on the bottom row, so the
# trunk runs along the bottom; the J2 riser goes up in the gap between the
# two cap GND pads. No GND pad is crossed.
VW = 0.9
pcb.track("VMOT", [pcb.pad_xy("U1", "5"), pcb.pad_xy("C3", "1")], VW)
pcb.track("VMOT", [pcb.pad_xy("C3", "1"), (127.225, 119.975),
                   pcb.pad_xy("C1", "1"), pcb.pad_xy("C2", "1")], VW)
pcb.track("VMOT", [(132.0, 119.975), (132.0, 107.5), pcb.pad_xy("J2", "1")], VW)

# OUT1 / OUT2 high-current rails (>=0.8 mm): driver -> motor terminal J3.
# Both leave the driver straight up to clear the flanking GND pin, then run
# parallel to J3 (OUT1 on the right, OUT2 on the left) without crossing.
pcb.track("OUT1", [pcb.pad_xy("U1", "6"), (123.635, 113.0),
                   pcb.pad_xy("J3", "1")], VW)
pcb.track("OUT2", [pcb.pad_xy("U1", "8"), (121.095, 113.0),
                   pcb.pad_xy("J3", "2")], VW)

# GND: both-layer pours carry the return. The F.Cu pour connects every F.Cu
# SMD GND pad; the B.Cu pour joins through the J1/J2 through-holes and the
# footprint's EP thermal vias. Tie U1's two SMD GND pins into the thermal EP
# (pin 9) and stitch the plane with a few vias for a low-impedance return.
pcb.track("GND", [pcb.pad_xy("U1", "1"), (121.7, 118.65)], 0.4)   # -> EP pad
pcb.track("GND", [pcb.pad_xy("U1", "7"), (122.365, 117.35)], 0.4)  # -> EP pad
for vx, vy in [(108.0, 120.0), (108.0, 128.0), (117.0, 128.0),
               (145.0, 120.0), (145.0, 110.0)]:
    pcb.via("GND", vx, vy)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXA-002 DRV8871 3.6A", 123.0, 128.0, 0.9)
pcb.silk("VM 6.5-45V", 133.0, 103.5, 0.8)
pcb.silk("MOTOR", 115.4, 103.5, 0.8)
pcb.silk("PIN1", 125.5, 131.6, 0.7)
pcb.silk("IN1/IN2 PWM  ILIM=2.07A", 123.0, 125.5, 0.7)
pcb.silk("AXA-002 rev0.1", 123.0, 118.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
