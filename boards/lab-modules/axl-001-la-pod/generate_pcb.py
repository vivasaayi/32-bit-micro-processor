#!/usr/bin/env python3
"""Generate the AXL-001 8-channel logic-analyzer pod PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (larger 44 x 66 mm frame -- noted as a non-default board size):
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge; the
  eight buffered CH outputs plus GND/3V3 (3.3 V logic only) hang over toward the
  host socket.
- U1 (SN74LVC245APW, TSSOP-20) sits in the centre rotated 90 deg so its eight
  5 V-tolerant B inputs form the TOP row (facing the probe conditioning) and the
  eight A outputs form the BOTTOM row (facing the PMOD). Channel order CH0..CH7
  is monotonic left-to-right on both rows, so the resistor fans never self-cross.
- Signal chain, top to bottom: probe pod J2 -> 100k idle pull-down bank
  (R1..R8) -> 1k series bank (R9..R16) -> U1 B inputs; U1 A outputs -> 100R
  series bank (R17..R24) -> PMOD. The three resistor banks share the same eight
  2.2 mm-pitch columns centred on U1.
- GND pours on both layers carry the plane; every SMD-only GND pad stitches to
  the pour with a via. 3V3 is an explicit spine. 0.15 mm min track/clearance,
  0.6/0.3 vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-001-la-pod"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-001 8-Channel Logic Analyzer Pod PMOD Module",
    rev="0.1-layout",
    size=(44.0, 66.0),
)

R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")

# --- nets (exact schematic net names for parity) --------------------------
nets = {
    "3V3": "/3V3",
    "GND": "/GND",
}
for i in range(8):
    nets[f"CH{i}"] = f"/CH{i}"
    nets[f"CH{i}_BUF"] = f"/CH{i}_BUF"
    nets[f"CH{i}_IN"] = f"/CH{i}_IN"
    nets[f"PROBE{i}"] = f"/PROBE{i}"
pcb.add_nets(nets)

# --- placement ------------------------------------------------------------
# Eight shared columns, 2.2 mm pitch, centred on U1's signal-pin cluster.
COL = [114.95 + 2.2 * i for i in range(8)]

# U1 in the centre, rotated 90 (B inputs top row, A outputs bottom row).
pcb.add("Package_SO", "TSSOP-20_4.4x6.5mm_P0.65mm", "U1", "SN74LVC245APW",
        122.0, 126.0, 90)

# Probe pod J2 across the top, rotated 90 so the eight probe pins spread in x.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical",
        "J2", "PROBE POD (2x5)", 117.5, 105.5, 90, hide_reference=False,
        silk_to_fab=True)

# PMOD plug on the bottom edge (rot 270, body flush; pins overhang).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 126.0, 159.42, 270, hide_reference=False,
        silk_to_fab=True)

# 100k idle pull-down bank R1..R8 (pad1 bottom = PROBEi, pad2 top = GND).
for i in range(8):
    pcb.add(*R0603, f"R{1 + i}", "100k", COL[i], 111.0, 90)
# 1k series bank R9..R16 (pad1 top = PROBEi, pad2 bottom = CHi_IN).
for i in range(8):
    pcb.add(*R0603, f"R{9 + i}", "1k", COL[i], 118.0, 270)
# 100R output bank R17..R24 (pad1 top = CHi_BUF, pad2 bottom = CHi).
for i in range(8):
    pcb.add(*R0603, f"R{17 + i}", "100R", COL[i], 134.0, 270)

# Decoupling: C1 (100nF) at U1 VCC, C2 (1uF) bulk near the PMOD 3V3.
pcb.add(*C0603, "C1", "100nF 16V X7R", 116.0, 123.5, 0)
pcb.add(*C0603, "C2", "1uF 10V X7R", 134.0, 123.5, 0)

# --- procurement fields (mirror the schematic for parity) -----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
LVC245_DS = "https://www.ti.com/lit/ds/symlink/sn74lvc245a.pdf"

fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 2x5 vertical 2.54 mm male pin header (shrouded preferred)",
           "Description": "Logic-analyzer probe header: pins 1-8 = CH0-CH7, pins 9/10 = GND"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "SN74LVC245APWR",
           "Datasheet": LVC245_DS,
           "Description": "Octal bus transceiver, VCC 3.3 V, inputs 5 V-tolerant"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 supply decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Module bulk decoupling at the PMOD plug"},
}
for i in range(8):
    fields[f"R{1 + i}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL",
                           "Datasheet": YAGEO,
                           "Description": f"Probe {i} idle pull-down (defined level when floating)"}
    fields[f"R{9 + i}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL",
                           "Datasheet": YAGEO,
                           "Description": f"Probe {i} series fault-current limit into the 5 V-tolerant buffer input"}
    fields[f"R{17 + i}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL",
                            "Datasheet": YAGEO,
                            "Description": f"Series protection on the module-driven CH{i} output"}
pcb.set_fields(fields)

# --- pad nets -------------------------------------------------------------
# J1 header pad numbers: PMOD 1-6 -> odd pads 1,3,5,7,9,11; PMOD 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CH0", "3": "CH1", "5": "CH2", "7": "CH3", "9": "GND", "11": "3V3",
        "2": "CH4", "4": "CH5", "6": "CH6", "8": "CH7", "10": "GND", "12": "3V3",
    },
    # U1 TSSOP-20: A1..A8 = pins 2..9 (outputs); B1..B8 = pins 18..11 (inputs).
    "U1": {
        "1": "GND", "2": "CH0_BUF", "3": "CH1_BUF", "4": "CH2_BUF", "5": "CH3_BUF",
        "6": "CH4_BUF", "7": "CH5_BUF", "8": "CH6_BUF", "9": "CH7_BUF", "10": "GND",
        "11": "CH7_IN", "12": "CH6_IN", "13": "CH5_IN", "14": "CH4_IN", "15": "CH3_IN",
        "16": "CH2_IN", "17": "CH1_IN", "18": "CH0_IN", "19": "GND", "20": "3V3",
    },
    "J2": {
        "1": "PROBE0", "2": "PROBE1", "3": "PROBE2", "4": "PROBE3", "5": "PROBE4",
        "6": "PROBE5", "7": "PROBE6", "8": "PROBE7", "9": "GND", "10": "GND",
    },
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})
for i in range(8):
    pcb.connect({
        f"R{1 + i}": {"1": f"PROBE{i}", "2": "GND"},
        f"R{9 + i}": {"1": f"PROBE{i}", "2": f"CH{i}_IN"},
        f"R{17 + i}": {"1": f"CH{i}_BUF", "2": f"CH{i}"},
    })

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.save()
