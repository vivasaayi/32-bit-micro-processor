#!/usr/bin/env python3
"""Generate the AXA-001 TB6612FNG dual DC motor driver PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator-line power-separation rules):
- Board frame (100,100)-(160,150), 60 x 50 mm.
- MOTOR POWER NEVER TOUCHES THE PMOD. The PMOD plug J1 (bottom edge, rot 270)
  carries 3V3 logic + GND only. VM (2.5-13.5 V) enters on its own screw
  terminal J3 (top edge) and fans out to the TB6612FNG VMOT pins in wide
  copper (>=0.6 mm) that never approaches the 3V3 net.
- U1 TB6612FNG (SSOP-24) centred: outputs AO1/AO2/BO1/BO2 on the left column
  drop into the Motor A / Motor B screw terminals J4/J5 (top-left) in wide
  copper; the logic column (right) faces the PMOD descent.
- Flyback: the TB6612FNG's integrated H-bridge body diodes clamp the motor
  kickback (documented in the schematic); C1/C2 (10 uF) + C3 (100 nF) bulk +
  HF reservoir on VM absorb the switching current close to the driver.
- STBY idles LOW through R1 (10k pull-down) so both bridges stay disabled
  until the host FPGA drives PMOD pin 9 high.
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-001-dc-motor"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-001 TB6612FNG Dual DC Motor Driver PMOD Module",
    rev="0.1-layout",
    size=(60.0, 50.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "VMOT": "/VMOT",
    "PWMA": "/PWMA",
    "PWMB": "/PWMB",
    "AIN1": "/AIN1",
    "AIN2": "/AIN2",
    "BIN1": "/BIN1",
    "BIN2": "/BIN2",
    "STBY": "/STBY",
    "AO1": "/AO1",
    "AO2": "/AO2",
    "BO1": "/BO1",
    "BO2": "/BO2",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
# PMOD plug on the bottom edge (rot 270), body flush to the edge.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 120.0, 143.42, 270, hide_reference=False,
        silk_to_fab=True)
# TB6612FNG driver, centred. Outputs (pads 1-12) face left toward the motor
# terminals; the control/VM column (pads 13-24) faces right.
pcb.add("Package_SO", "SSOP-24_5.3x8.2mm_P0.65mm", "U1", "TB6612FNG", 130.0, 126.0, 0)
# Motor output terminals (top-left) and VM input (top-right); wire funnels
# face up, off the top edge.
# J4 rot180 so pad2 (AO2) lands on the left and pad1 (AO1) on the right; this
# makes the AO1/AO2 fan planar on F.Cu (upper source -> right dest).
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J4", "MOTOR A", 109.08, 108.0, 180, hide_reference=False)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J5", "MOTOR B", 117.0, 108.0, 0, hide_reference=False)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "VM IN 2.5-13.5V", 145.0, 108.0, 0, hide_reference=False)
# VM reservoir/decoupling: bulk caps rot270 (VMOT pad up, GND pad down) so the
# VMOT trunk taps the top pads and never crosses a GND pad; C3 HF at the driver.
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C1", "10uF 25V X5R", 148.0, 123.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 25V X5R", 152.0, 123.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 139.0, 123.0, 0)
# 3V3 logic decoupling (rot270, 3V3 pad up) on the far-left 3V3 F.Cu descent.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 109.0, 135.0, 270)
# STBY pull-down tapped off the STBY descent, right of the back-row corridor.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 144.0, 138.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MURATA_C104 = "GRM188R71C104KA01D"
TERM_MPN = "TBD: MKDS 1,5/2-5,08 or equivalent"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Toshiba", "MPN": "TB6612FNG,C,8",
           "Datasheet": "https://toshiba.semicon-storage.com/info/TB6612FNG_datasheet_en_20141001.pdf",
           "Description": "Dual DC motor driver H-bridge, 1.2 A per channel, VM 2.5-13.5 V"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": TERM_MPN,
           "Description": "Motor supply input: 1 VM (2.5-13.5 V), 2 GND (joins PMOD GND here)"},
    "J4": {"Manufacturer": "Phoenix Contact", "MPN": TERM_MPN,
           "Description": "Motor A output: 1 AO1, 2 AO2"},
    "J5": {"Manufacturer": "Phoenix Contact", "MPN": TERM_MPN,
           "Description": "Motor B output: 1 BO1, 2 BO2"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "VM bulk reservoir for motor switching current"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "VM bulk reservoir for motor switching current"},
    "C3": {"Manufacturer": "Murata", "MPN": MURATA_C104,
           "Description": "VM high-frequency decoupling at the driver"},
    "C4": {"Manufacturer": "Murata", "MPN": MURATA_C104,
           "Description": "VCC logic decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "STBY pull-down: both bridges disabled until the host drives STBY high"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers == schematic J1 pin numbers (odd = PMOD 1-6, even = 7-12).
pcb.connect({
    "J1": {
        "1": "PWMA", "3": "AIN1", "5": "AIN2", "7": "PWMB", "9": "GND", "11": "3V3",
        "2": "BIN1", "4": "BIN2", "6": "STBY", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "AO1", "2": "AO1", "3": "GND", "4": "GND", "5": "AO2", "6": "AO2",
        "7": "BO2", "8": "BO2", "9": "GND", "10": "GND", "11": "BO1", "12": "BO1",
        "13": "VMOT", "14": "VMOT", "15": "PWMB", "16": "BIN2", "17": "BIN1",
        "18": "GND", "19": "STBY", "20": "3V3", "21": "AIN1", "22": "AIN2",
        "23": "PWMA", "24": "VMOT",
    },
    "J3": {"1": "VMOT", "2": "GND"},
    "J4": {"1": "AO1", "2": "AO2"},
    "J5": {"1": "BO1", "2": "BO2"},
    "C1": {"1": "VMOT", "2": "GND"},
    "C2": {"1": "VMOT", "2": "GND"},
    "C3": {"1": "VMOT", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
    "R1": {"1": "STBY", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def p(ref, num):
    return pcb.pad_xy(ref, num)


WIDE = 0.6   # motor supply / motor output rails
SIG = 0.25   # logic signals
PWR = 0.4    # 3V3 logic power
TIE = 0.3    # tie between the 0.65 mm-pitch doubled pins (narrow to clear neighbours)

# --- MOTOR OUTPUT RAILS ----------------------------------------------------
# Each TB6612FNG output is doubled on two adjacent pads (tied narrow to fit the
# 0.65 mm pitch). The A-channel outputs fan up to J4 on F.Cu; the B-channel
# outputs fan up to J5 on B.Cu, so the two channels never share a layer over
# the terminal approach and never cross. J4 is rot180 (AO2 left, AO1 right).
pcb.track("AO1", [p("U1", "1"), p("U1", "2")], TIE)
pcb.track("AO1", [p("U1", "1"), (125.0, 122.425), (125.0, 115.7),
                  (109.08, 115.7), p("J4", "1")], WIDE)
pcb.track("AO2", [p("U1", "5"), p("U1", "6")], TIE)
pcb.track("AO2", [p("U1", "5"), (123.0, 125.025), (123.0, 117.0),
                  (104.0, 117.0), p("J4", "2")], WIDE)
pcb.track("BO2", [p("U1", "7"), p("U1", "8")], TIE)
bo2_via = pcb.via("BO2", 124.0, 126.325)
pcb.track("BO2", [p("U1", "7"), bo2_via], WIDE)
pcb.track("BO2", [bo2_via, (124.0, 118.5), (122.08, 118.5), p("J5", "2")], WIDE, B)
pcb.track("BO1", [p("U1", "11"), p("U1", "12")], TIE)
bo1_via = pcb.via("BO1", 122.0, 128.0)
pcb.track("BO1", [p("U1", "12"), bo1_via], WIDE)
pcb.track("BO1", [bo1_via, (122.0, 120.0), (117.0, 120.0), p("J5", "1")], WIDE, B)

# --- MOTOR SUPPLY VMOT (F.Cu, wide) ----------------------------------------
# Top VMOT pin (24) rises to a wide F.Cu trunk at y=121 that taps C3, the bulk
# caps C1/C2 (top VMOT pads) and the J3 screw terminal. The two bottom VMOT
# pins (13,14) join the trunk up a riser at x=146. Nowhere near the 3V3 net.
pcb.track("VMOT", [p("U1", "13"), p("U1", "14")], TIE)
pcb.track("VMOT", [p("U1", "24"), (133.5, 121.0), (154.0, 121.0)], WIDE)
pcb.track("VMOT", [(138.225, 121.0), p("C3", "1")], WIDE)
pcb.track("VMOT", [(148.0, 121.0), p("C1", "1")], WIDE)
pcb.track("VMOT", [(152.0, 121.0), p("C2", "1")], WIDE)
pcb.track("VMOT", [(145.0, 121.0), p("J3", "1")], WIDE)
pcb.track("VMOT", [p("U1", "13"), (146.0, 129.575), (146.0, 121.0)], WIDE)

# --- LOGIC SIGNALS ---------------------------------------------------------
# All seven control lines escape the right column on F.Cu (short horizontal
# stubs at each pad's y, so the stubs never cross each other) and drop to B.Cu
# at a via, then fan to the PMOD plug. Front-row PMOD pads (y=143.42) are
# reached from above via nested B.Cu lanes ordered by destination x (leftmost
# destination = topmost lane, so no lane crosses another's drop). Back-row PMOD
# pads (y=145.96) sit directly behind front pads, so they are reached from
# below through a far-right corridor (vias ordered so their B.Cu paths nest).

def logic_route(net, pad, via_x, lane_y, dest):
    v = pcb.via(net, via_x, pcb.pad_xy("U1", pad)[1])
    pcb.track(net, [p("U1", pad), v], SIG)
    dx = pcb.pad_xy("J1", dest)[0]
    pcb.track(net, [v, (via_x, lane_y), (dx, lane_y), pcb.pad_xy("J1", dest)], SIG, B)

# Front row (approach from above).
logic_route("PWMB", "15", 135.2, 130.5, "7")
logic_route("AIN2", "22", 135.9, 131.0, "5")
logic_route("AIN1", "21", 136.6, 131.5, "3")
logic_route("PWMA", "23", 137.3, 132.0, "1")
# Back row (approach from below; vias STBY>BIN2>BIN1 so lanes nest cleanly).
logic_route("STBY", "19", 143.0, 149.0, "6")
logic_route("BIN2", "16", 142.0, 148.5, "4")
logic_route("BIN1", "17", 141.0, 148.0, "2")

# STBY pull-down R1: the STBY descent runs B.Cu at x=143; drop a via at y=138
# and hop to R1.1 on F.Cu. R1 sits right of the corridor. R1.2 -> GND pour.
pcb.via("STBY", 143.0, 138.0)
pcb.track("STBY", [(143.0, 138.0), p("R1", "1")], SIG)

# --- 3V3 (logic only) ------------------------------------------------------
# U1.20 escapes right on F.Cu, then drops through the clear x=139 gap between
# the front logic vias and the back corridor: a short B.Cu segment ducks under
# the VMOT riser, then it resurfaces to an F.Cu lane at y=133 (below the whole
# logic fan) to the far-left margin through C4 into the PMOD 3V3 pair. It
# crosses VMOT/logic only on the opposite layer and never joins them.
pcb.track("3V3", [p("U1", "20"), (139.0, 125.025)], SIG)
v3a = pcb.via("3V3", 139.0, 125.025)
pcb.track("3V3", [v3a, (139.0, 131.5)], SIG, B)
v3b = pcb.via("3V3", 139.0, 131.5)
pcb.track("3V3", [v3b, (139.0, 133.0), (109.0, 133.0), p("C4", "1")], PWR)
pcb.track("3V3", [p("C4", "1"), (107.3, 134.225), p("J1", "11")], PWR)
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], PWR)

# --- GND: pours carry it; stitch SMD-only pads through vias ----------------
# Left-column GND pin pairs are tied then dropped through one via just left of
# the pads (clear of the B-output vias).
pcb.track("GND", [p("U1", "3"), p("U1", "4")], TIE)
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 125.0, 124.05)], SIG)
pcb.connect_pad("GND", "U1", "4", [(125.0, 124.05)], SIG)
pcb.track("GND", [p("U1", "9"), p("U1", "10")], TIE)
pcb.connect_pad("GND", "U1", "9", [pcb.via("GND", 125.0, 127.95)], SIG)
pcb.connect_pad("GND", "U1", "10", [(125.0, 127.95)], SIG)
pcb.connect_pad("GND", "U1", "18", [pcb.via("GND", 135.0, 126.325)], SIG)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 148.0, 125.5)], SIG)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 152.0, 125.5)], SIG)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 139.775, 124.5)], SIG)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 110.5, 136.5)], SIG)
pcb.connect_pad("GND", "R1", "2", [pcb.via("GND", 145.5, 139.5)], SIG)
# Open-area F/B pour stitches.
for gx, gy in [(103.0, 104.0), (157.0, 104.0), (103.0, 148.0), (157.0, 133.0),
               (103.0, 133.0), (130.0, 113.0), (116.0, 112.0)]:
    pcb.via("GND", gx, gy)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXA-001 TB6612FNG DUAL DC MOTOR", 130.0, 104.5, 0.9)
pcb.silk("MOTOR A", 106.5, 118.0, 0.7)
pcb.silk("MOTOR B", 119.5, 118.0, 0.7)
pcb.silk("VM 2.5-13.5V", 148.0, 116.5, 0.7)
pcb.silk("PIN1", 122.0, 141.0, 0.7)
pcb.silk("AXA-001 rev0.1  TB6612FNG", 130.0, 111.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("PMOD 1:PWMA 3:AIN1 5:AIN2 7:PWMB 9:GND 11:3V3", 128.0, 108.0, 0.7, layer=pcbnew.B_SilkS)
pcb.silk("2:BIN1 4:BIN2 6:STBY 8:NC 10:GND 12:3V3", 128.0, 110.0, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
