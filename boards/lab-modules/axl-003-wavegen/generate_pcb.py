#!/usr/bin/env python3
"""Generate the AXL-003 fast waveform generator PCB (60 x 46 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
-------------
- Non-default 60 x 46 mm outline: this board carries a 17-resistor R-2R
  ladder, an OPA356 buffer, and two output connectors (2.54 header + a
  panel BNC that overhangs the right edge), so it needs more room than the
  20 x 25 mm sensor default. Noted in LAYOUT_REVIEW_NOTES.md.
- PMOD plug J1 on the bottom edge (rot 270), body/mating pins overhanging
  toward the host socket. J1 carries 3.3 V logic only (8 host-driven data
  bits D0-D7 + power/ground).
- The 8 ladder bit-legs are split into two groups placed directly above
  their PMOD source pads: odd-row bits D0-D3 route straight up on F.Cu; the
  even-row bits D4-D7 fan out on B.Cu as parallel (non-crossing) diagonals.
  This avoids the D0-D7 cross-bar entirely. The chain is contiguous within
  each group; R12 bridges the two halves (LAD3 -> LAD4).
- Analog output path kept compact on the right: ladder MSB node LAD7 ->
  OPA356 +in -> unity buffer -> 100R (R17) -> WAVE_OUT -> header J2 + BNC J3.
- GND pours on both layers; SMD-only GND pads stitched to the pour by vias.
- 0.15 mm min track/clearance, 0.6/0.3 mm vias (library defaults).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-003-wavegen"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-003 Fast Waveform Generator PMOD Module",
    rev="0.1-layout",
    size=(60.0, 46.0),
)

# --- nets ------------------------------------------------------------------
nets = {
    "3V3": "/3V3",
    "GND": "/GND",
    "WAVE_BUF": "/WAVE_BUF",
    "WAVE_OUT": "/WAVE_OUT",
    "NC1": "unconnected-(U1-NC-Pad1)",
    "NC5": "unconnected-(U1-NC-Pad5)",
    "NC8": "unconnected-(U1-NC-Pad8)",
}
for i in range(8):
    nets[f"D{i}"] = f"/D{i}"
    nets[f"LAD{i}"] = f"/LAD{i}"
pcb.add_nets(nets)

R0603 = "Resistor_SMD"
R0603N = "R_0603_1608Metric"

# --- placement -------------------------------------------------------------
# PMOD plug: pin1(D0)=x117, descending 2.54 to pin11(3V3)=x104.3; odd row
# y=141, even row y=143.54.  Body overhangs the bottom edge (y1=146).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.0, 141.0, 270, hide_reference=False,
        silk_to_fab=True)

# Ladder bit-legs (2R = 2k), one row at y=125 (rot90: pad1=D at the bottom
# toward the PMOD, pad2=LAD at the top toward the chain).  Left group D0-D3
# sits directly above the odd PMOD pads so those data lines are straight F.Cu
# verticals.  Right group D4-D7 is placed in the SAME left->right order as the
# even PMOD pads (D7,D6,D5,D4) so the B.Cu fan-out never crosses.
LEG_Y = 125.0
leg_x = {
    "R1": 117.0, "R2": 114.46, "R3": 111.92, "R4": 109.38,   # D0..D3
    "R5": 143.0, "R6": 138.0,  "R7": 133.0,  "R8": 128.0,     # D4..D7
}
for ref, x in leg_x.items():
    pcb.add(R0603, R0603N, ref, "2k 1%", x, LEG_Y, 90)  # pad1 (D) toward PMOD

# Ladder chain (R = 1k), horizontal at y=121, one resistor between each pair
# of adjacent leg tops.  rot 180 so pad1 (lower LAD index) sits on the higher-x
# side, aligned to its node.
CHAIN_Y = 121.0
# The left group's legs are only 2.54 mm apart, so R10 is staggered up to
# y=118.5 to keep the three chain courtyards from overlapping.
pcb.add(R0603, R0603N, "R9",  "1k 1%", 115.73, CHAIN_Y, 180)  # LAD0-LAD1
pcb.add(R0603, R0603N, "R10", "1k 1%", 113.19, 118.5,   180)  # LAD1-LAD2
pcb.add(R0603, R0603N, "R11", "1k 1%", 110.65, CHAIN_Y, 180)  # LAD2-LAD3
pcb.add(R0603, R0603N, "R13", "1k 1%", 140.50, CHAIN_Y, 180)  # LAD4-LAD5
pcb.add(R0603, R0603N, "R14", "1k 1%", 135.50, CHAIN_Y, 180)  # LAD5-LAD6
pcb.add(R0603, R0603N, "R15", "1k 1%", 130.50, CHAIN_Y, 180)  # LAD6-LAD7
# LSB terminator (2R) LAD0 -> GND, just right of the LAD0 node.
pcb.add(R0603, R0603N, "R16", "2k 1%", 119.5, CHAIN_Y, 0)
# Bridge (R = 1k) LAD3 -> LAD4 spans the two leg groups on B.Cu, placed in the
# open band (y=116) between the chain (y=121) and the buffer (y=108).
pcb.add(R0603, R0603N, "R12", "1k 1%", 126.0, 116.0, 0)      # LAD3-LAD4 bridge

# Analog output cluster, kept compact in the open top-right band.
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "OPA356", 135.0, 108.0, 0)
pcb.add(R0603, R0603N, "R17", "100R", 144.0, 108.0, 0)      # WAVE_BUF->WAVE_OUT
# Decoupling above U1, rot 270 so the 3V3 pad faces the top rail, GND faces down.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 140.0, 104.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 144.0, 104.0, 270)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical",
        "J2", "WAVE OUT", 150.0, 130.0, 0)
pcb.add("Connector_Coaxial", "BNC_Amphenol_B6252HB-NPP3G-50_Horizontal",
        "J3", "BNC", 150.0, 112.0, 270, hide_reference=False, silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
OPA_DS = "https://www.ti.com/lit/ds/symlink/opa356.pdf"
fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "OPA356AIDR",
           "Datasheet": OPA_DS,
           "Description": "200 MHz CMOS rail-to-rail op-amp, unity buffer on the ladder output"},
    "R17": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
            "Description": "Series back-termination / short-circuit protection on the output"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 op-amp decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "U1 bulk decoupling (fast edges into capacitive loads)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 1x2 vertical 2.54 mm male pin header",
           "Description": "Waveform output header: 1 signal, 2 GND (parallel with the BNC)"},
    "J3": {"Manufacturer": "Amphenol RF", "MPN": "B6252HB-NPP3G-50",
           "Datasheet": "https://www.amphenolrf.com/b6252hb-npp3g-50.html",
           "Description": "BNC output, parallel with J2 (stock footprint verified)"},
}
_leg_mpn = "RC0603FR-072KL"
_chain_mpn = "RC0603FR-071KL"
_leg_desc = {
    "R1": "R-2R bit leg for D0 (2R)", "R2": "R-2R bit leg for D1 (2R)",
    "R3": "R-2R bit leg for D2 (2R)", "R4": "R-2R bit leg for D3 (2R)",
    "R5": "R-2R bit leg for D4 (2R)", "R6": "R-2R bit leg for D5 (2R)",
    "R7": "R-2R bit leg for D6 (2R)", "R8": "R-2R bit leg for D7 (2R)",
    "R16": "R-2R LSB terminator (2R to GND)",
}
_chain_desc = {
    "R9": "R-2R chain resistor LAD0 -> LAD1 (R)",
    "R10": "R-2R chain resistor LAD1 -> LAD2 (R)",
    "R11": "R-2R chain resistor LAD2 -> LAD3 (R)",
    "R12": "R-2R chain resistor LAD3 -> LAD4 (R)",
    "R13": "R-2R chain resistor LAD4 -> LAD5 (R)",
    "R14": "R-2R chain resistor LAD5 -> LAD6 (R)",
    "R15": "R-2R chain resistor LAD6 -> LAD7 (R)",
}
for ref, desc in _leg_desc.items():
    fields[ref] = {"Manufacturer": "Yageo", "MPN": _leg_mpn, "Datasheet": YAGEO,
                   "Description": desc}
for ref, desc in _chain_desc.items():
    fields[ref] = {"Manufacturer": "Yageo", "MPN": _chain_mpn, "Datasheet": YAGEO,
                   "Description": desc}
pcb.set_fields(fields)

# --- pad nets --------------------------------------------------------------
connections = {
    "J1": {"1": "D0", "3": "D1", "5": "D2", "7": "D3", "9": "GND", "11": "3V3",
           "2": "D4", "4": "D5", "6": "D6", "8": "D7", "10": "GND", "12": "3V3"},
    "R16": {"1": "LAD0", "2": "GND"},
    "R17": {"1": "WAVE_BUF", "2": "WAVE_OUT"},
    "U1": {"1": "NC1", "2": "WAVE_BUF", "3": "LAD7", "4": "GND",
           "5": "NC5", "6": "WAVE_BUF", "7": "3V3", "8": "NC8"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "J2": {"1": "WAVE_OUT", "2": "GND"},
    "J3": {"1": "WAVE_OUT", "2": "GND"},
}
# Bit-legs R1..R8: pad1 = D(i), pad2 = LAD(i).
for i in range(8):
    connections[f"R{i + 1}"] = {"1": f"D{i}", "2": f"LAD{i}"}
# Chain R9..R15: LAD(i) -> LAD(i+1).
for i in range(7):
    connections[f"R{i + 9}"] = {"1": f"LAD{i}", "2": f"LAD{i + 1}"}
pcb.connect(connections)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# D0-D3: straight F.Cu verticals from the odd PMOD pads up to the leg D pads.
pcb.track("D0", [pcb.pad_xy("J1", "1"), pcb.pad_xy("R1", "1")], 0.25)
pcb.track("D1", [pcb.pad_xy("J1", "3"), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("D2", [pcb.pad_xy("J1", "5"), pcb.pad_xy("R3", "1")], 0.25)
pcb.track("D3", [pcb.pad_xy("J1", "7"), pcb.pad_xy("R4", "1")], 0.25)

# D4-D7: from the even PMOD pads, step into the gap between the odd-pad columns
# and rise on B.Cu (clearing the odd through-hole pads), then fan out as
# parallel non-crossing diagonals to a via just below each right-group leg pad.
for net, jp, gap, leg, lx in (("D4", "2", 118.27, "R5", 143.0),
                              ("D5", "4", 115.73, "R6", 138.0),
                              ("D6", "6", 113.19, "R7", 133.0),
                              ("D7", "8", 110.65, "R8", 128.0)):
    v = pcb.via(net, lx, 127.5)
    pcb.track(net, [pcb.pad_xy("J1", jp), (gap, 143.54), (gap, 138.0), v], 0.25, B)
    pcb.track(net, [v, pcb.pad_xy(leg, "1")], 0.25)

# --- ladder nodes (F.Cu, local) -------------------------------------------
pcb.track("LAD0", [pcb.pad_xy("R1", "2"), pcb.pad_xy("R9", "1")], 0.25)
pcb.track("LAD0", [pcb.pad_xy("R9", "1"), pcb.pad_xy("R16", "1")], 0.25)
pcb.track("LAD1", [pcb.pad_xy("R9", "2"), pcb.pad_xy("R10", "1")], 0.25)
pcb.track("LAD1", [pcb.pad_xy("R2", "2"), pcb.pad_xy("R9", "2")], 0.25)
pcb.track("LAD2", [pcb.pad_xy("R10", "2"), pcb.pad_xy("R11", "1")], 0.25)
pcb.track("LAD2", [pcb.pad_xy("R3", "2"), pcb.pad_xy("R10", "2")], 0.25)
pcb.track("LAD3", [pcb.pad_xy("R4", "2"), pcb.pad_xy("R11", "2")], 0.25)
pcb.track("LAD4", [pcb.pad_xy("R13", "1"), pcb.pad_xy("R5", "2")], 0.25)
pcb.track("LAD5", [pcb.pad_xy("R13", "2"), pcb.pad_xy("R14", "1")], 0.25)
pcb.track("LAD5", [pcb.pad_xy("R6", "2"), pcb.pad_xy("R13", "2")], 0.25)
pcb.track("LAD6", [pcb.pad_xy("R14", "2"), pcb.pad_xy("R15", "1")], 0.25)
pcb.track("LAD6", [pcb.pad_xy("R7", "2"), pcb.pad_xy("R14", "2")], 0.25)
pcb.track("LAD7", [pcb.pad_xy("R8", "2"), pcb.pad_xy("R15", "2")], 0.25)

# LAD7 -> OPA356 +in: up the clear channel left of U1, then into pin 3.
pcb.track("LAD7", [pcb.pad_xy("R15", "2"), (129.675, 108.635),
                   pcb.pad_xy("U1", "3")], 0.25)

# --- LAD3 -> R12 -> LAD4 bridge across the two leg groups (B.Cu) -----------
bl1 = pcb.via("LAD3", 110.5, 118.5)
bl2 = pcb.via("LAD3", 125.175, 117.0)
pcb.track("LAD3", [pcb.pad_xy("R11", "2"), bl1], 0.25)
pcb.track("LAD3", [bl1, bl2], 0.25, B)
pcb.track("LAD3", [bl2, pcb.pad_xy("R12", "1")], 0.25)
br1 = pcb.via("LAD4", 126.825, 117.0)
br2 = pcb.via("LAD4", 141.325, 118.0)
pcb.track("LAD4", [pcb.pad_xy("R12", "2"), br1], 0.25)
pcb.track("LAD4", [br1, br2], 0.25, B)
pcb.track("LAD4", [br2, pcb.pad_xy("R13", "1")], 0.25)

# --- buffer output + feedback (WAVE_BUF) ----------------------------------
pcb.track("WAVE_BUF", [pcb.pad_xy("U1", "6"), pcb.pad_xy("R17", "1")], 0.25)
fb1 = pcb.via("WAVE_BUF", 131.0, 107.365)
fb2 = pcb.via("WAVE_BUF", 139.0, 108.635)
pcb.track("WAVE_BUF", [pcb.pad_xy("U1", "2"), fb1], 0.25)
pcb.track("WAVE_BUF", [fb1, fb2], 0.25, B)
pcb.track("WAVE_BUF", [fb2, pcb.pad_xy("U1", "6")], 0.25)

# --- output net: R17 -> BNC -> header (F.Cu, compact on the right) --------
pcb.track("WAVE_OUT", [pcb.pad_xy("R17", "2"), (147.0, 108.0), (147.0, 112.0),
                       pcb.pad_xy("J3", "1")], 0.3)
pcb.track("WAVE_OUT", [pcb.pad_xy("J3", "1"), pcb.pad_xy("J2", "1")], 0.3)

# --- 3V3 rail: left riser from the PMOD, top lane, taps to caps + U1 -------
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.3, 106.0), (104.3, 102.0),
                  (144.0, 102.0)], 0.4)
pcb.track("3V3", [(140.0, 102.0), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(144.0, 102.0), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(139.0, 102.0), (139.0, 107.365), pcb.pad_xy("U1", "7")], 0.35)

# --- GND: pours carry the plane; stitch the SMD-only GND pads through vias --
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 140.0, 106.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 144.0, 106.5)], 0.3)
pcb.connect_pad("GND", "R16", "2", [pcb.via("GND", 120.325, 123.0)], 0.3)
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 132.525, 111.5)], 0.3)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXL-003 WAVEGEN", 120.0, 112.0, 1.0)
pcb.silk("8-BIT R-2R DAC + OPA356 BUFFER", 120.0, 133.0, 0.9)
pcb.silk("WAVE OUT", 150.0, 126.5, 0.8)
pcb.silk("AXL-003 rev0.1", 120.0, 130.5, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
