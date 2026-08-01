#!/usr/bin/env python3
"""Generate the AXA-004 discrete H-bridge lab PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Actuator-line rule (see actuator-modules/README.md): motor power NEVER flows
through the PMOD connector. The 3V3 logic reaches the board only on J1; the
motor rail VMOT arrives on its own screw terminal J2 and leaves as OUT1/OUT2
on J3. Flyback is the FET body diodes (no external clamp on this teaching
board). The VMOT / OUT1 / OUT2 legs of the four-FET bridge are routed in wide
(0.8 mm) copper; the gate-drive small-signal network is kept on thin (0.25 mm)
tracks in a separate band.

Layout intent:
- Board frame (100,100)-(166,154), 66 x 54 mm (power connectors + 6 FETs +
  12 resistors + 3 bulk caps need the room).
- TOP band (y 103..120): the power stage. Two half-bridges Q1/Q2 (ch1) and
  Q4/Q5 (ch2), VMOT bulk reservoir C1/C2/C3, VM-in terminal J2 and motor-out
  terminal J3 on the right edge. VMOT/OUT1/OUT2 wide copper here.
- BOTTOM band (y 126..142): gate drive. Each channel's 100R gate resistors,
  10k/10k high-side divider, idle pull-downs and the level-inverter N-FET
  (Q3/Q6). All active-high, no interlock silicon - dead time is the FPGA's job.
- PMOD plug J1 on the bottom edge (rotation 270, body flush to the edge),
  carrying HS1/LS1/HS2/LS2 logic + 3V3/GND only.
- GND pours on both layers carry GND; SMD-only GND pads stitch to the pour
  with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-004-hbridge-lab"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-004 Discrete H-Bridge Lab PMOD Module",
    rev="0.1-layout",
    size=(82.0, 64.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "VMOT": "/VMOT",
    "OUT1": "/OUT1",
    "OUT2": "/OUT2",
    "HS1": "/HS1",
    "LS1": "/LS1",
    "HS2": "/HS2",
    "LS2": "/LS2",
    "IG1": "/IG1",
    "IG2": "/IG2",
    "LG1": "/LG1",
    "LG2": "/LG2",
    "HG1": "/HG1",
    "HG2": "/HG2",
    "HG1_PD": "/HG1_PD",
    "HG2_PD": "/HG2_PD",
    "J1_7_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_8_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_9_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_10_NC": "unconnected-(J1-Pin_8-Pad8)",
})

SOT23 = ("Package_TO_SOT_SMD", "SOT-23")
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0805 = ("Capacitor_SMD", "C_0805_2012Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
MKDS = ("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")

# --- placement -----------------------------------------------------------
# Power stage: the four bridge FETs are a single vertical column on the right
# (x=150). Each half-bridge is a high-side FET stacked above a low-side FET
# sharing an OUTx node (their drains, pad3, on the right toward J3). The FET
# gates (pad1) and sources (pad2) sit on the LEFT of the column, facing the
# gate-drive cluster; VMOT drops down a left-side spine at x=147, OUTx escapes
# to the right into the motor terminal J3. This keeps the wide motor-current
# copper (VMOT/OUT1/OUT2) on the right third of the board, physically apart
# from the small-signal gate-drive band on the left -- the star-ground and
# rail-separation lesson made literal.
pcb.add(*SOT23, "Q1", "AO3401A", 150.0, 114.0, 0)   # ch1 high-side P-FET
pcb.add(*SOT23, "Q2", "AO3400A", 150.0, 122.0, 0)   # ch1 low-side N-FET
pcb.add(*SOT23, "Q4", "AO3401A", 150.0, 138.0, 0)   # ch2 high-side P-FET
pcb.add(*SOT23, "Q5", "AO3400A", 150.0, 146.0, 0)   # ch2 low-side N-FET

# VMOT bulk reservoir + HF decoupling along the top. Rotated 90 so pad1 (VMOT)
# sits above pad2 (GND): VMOT buses across the top pads, GND drops to the pour.
pcb.add(*C0805, "C1", "10uF 25V X5R", 152.0, 107.5, 90)
pcb.add(*C0603, "C3", "100nF 50V X7R", 158.0, 107.5, 90)
pcb.add(*C0805, "C2", "10uF 25V X5R", 164.0, 107.5, 90)

# Screw terminals on the right edge: VM in (top), motor out (below).
pcb.add(*MKDS, "J2", "VM IN 5-12V", 170.0, 114.0, 0)   # pad1 VMOT, pad2 GND
pcb.add(*MKDS, "J3", "MOTOR", 170.0, 134.0, 0)         # pad1 OUT1, pad2 OUT2

# Gate drive -- channel 1 cluster (upper-left). Resistors horizontal (ang0):
# pad1 left, pad2 right. The level-inverter Q3 sits at the left edge.
pcb.add(*SOT23, "Q3", "AO3400A", 112.0, 119.0, 0)  # ch1 level inverter
pcb.add(*R0603, "R1", "100R", 120.0, 116.0, 0)    # HS1 -> IG1
pcb.add(*R0603, "R5", "10k", 120.0, 122.0, 0)     # HS1 -> GND
pcb.add(*R0603, "R2", "100R", 128.0, 116.0, 0)    # LS1 -> LG1
pcb.add(*R0603, "R6", "10k", 128.0, 122.0, 0)     # LS1 -> GND
pcb.add(*R0603, "R3", "10k", 136.0, 116.0, 0)     # VMOT -> HG1
pcb.add(*R0603, "R4", "10k", 136.0, 122.0, 0)     # HG1 -> HG1_PD

# Gate drive -- channel 2 cluster (lower-left).
pcb.add(*SOT23, "Q6", "AO3400A", 112.0, 137.0, 0)  # ch2 level inverter
pcb.add(*R0603, "R7", "100R", 120.0, 134.0, 0)    # HS2 -> IG2
pcb.add(*R0603, "R11", "10k", 120.0, 140.0, 0)    # HS2 -> GND
pcb.add(*R0603, "R8", "100R", 128.0, 134.0, 0)    # LS2 -> LG2
pcb.add(*R0603, "R12", "10k", 128.0, 140.0, 0)    # LS2 -> GND
pcb.add(*R0603, "R9", "10k", 136.0, 134.0, 0)     # VMOT -> HG2
pcb.add(*R0603, "R10", "10k", 136.0, 140.0, 0)    # HG2 -> HG2_PD

# PMOD plug on the bottom edge, body flush, pins overhanging toward the host.
# pad1 = J1.x, pad11 = J1.x - 12.7 (odd row); even row +2.54 mm in y.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 140.0, 157.42, 270, hide_reference=False,
        silk_to_fab=True)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AO3400A_DS = "https://aosmd.com/res/data_sheets/AO3400A.pdf"
AO3401A_DS = "https://aosmd.com/res/data_sheets/AO3401A.pdf"
R100 = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO}
R10K = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO}
PFET = {"Manufacturer": "Alpha & Omega", "MPN": "AO3401A", "Datasheet": AO3401A_DS}
NFET = {"Manufacturer": "Alpha & Omega", "MPN": "AO3400A", "Datasheet": AO3400A_DS}
CBULK = {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"}

pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor supply input: 1 VM (5-12 V - AO3401A gate divider limit), 2 GND"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Bridge output: 1 OUT1, 2 OUT2"},
    "Q1": dict(PFET, Description="Channel 1 high-side P-FET (-30 V -4 A)"),
    "Q2": dict(NFET, Description="Channel 1 low-side N-FET (30 V 5.7 A, logic level)"),
    "Q3": dict(NFET, Description="Channel 1 high-side gate level inverter (cancels to active-high)"),
    "Q4": dict(PFET, Description="Channel 2 high-side P-FET (-30 V -4 A)"),
    "Q5": dict(NFET, Description="Channel 2 low-side N-FET (30 V 5.7 A, logic level)"),
    "Q6": dict(NFET, Description="Channel 2 high-side gate level inverter (cancels to active-high)"),
    "R1": dict(R100, Description="HS1 inverter gate resistor"),
    "R2": dict(R100, Description="LS1 gate resistor (damps gate ringing)"),
    "R3": dict(R10K, Description="HG1 pull-up to VM: high side OFF until the inverter conducts"),
    "R4": dict(R10K, Description="HG1 series half of the divider: Vsg = VM/2, gate rating safe to 12 V"),
    "R5": dict(R10K, Description="HS1 idle pull-down: unpowered host = bridge off"),
    "R6": dict(R10K, Description="LS1 idle pull-down: unpowered host = bridge off"),
    "R7": dict(R100, Description="HS2 inverter gate resistor"),
    "R8": dict(R100, Description="LS2 gate resistor (damps gate ringing)"),
    "R9": dict(R10K, Description="HG2 pull-up to VM: high side OFF until the inverter conducts"),
    "R10": dict(R10K, Description="HG2 series half of the divider: Vsg = VM/2, gate rating safe to 12 V"),
    "R11": dict(R10K, Description="HS2 idle pull-down: unpowered host = bridge off"),
    "R12": dict(R10K, Description="LS2 idle pull-down: unpowered host = bridge off"),
    "C1": dict(CBULK, Description="VM bulk reservoir for bridge switching current"),
    "C2": dict(CBULK, Description="VM bulk reservoir for bridge switching current"),
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D",
           "Description": "VM high-frequency decoupling at the bridge"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "HS1", "3": "LS1", "5": "HS2", "7": "LS2", "9": "GND", "11": "3V3",
        "2": "J1_7_NC", "4": "J1_8_NC", "6": "J1_9_NC", "8": "J1_10_NC",
        "10": "GND", "12": "3V3",
    },
    # SOT-23: pad1=G, pad2=S, pad3=D.
    "Q1": {"1": "HG1", "2": "VMOT", "3": "OUT1"},
    "Q2": {"1": "LG1", "2": "GND", "3": "OUT1"},
    "Q3": {"1": "IG1", "2": "GND", "3": "HG1_PD"},
    "Q4": {"1": "HG2", "2": "VMOT", "3": "OUT2"},
    "Q5": {"1": "LG2", "2": "GND", "3": "OUT2"},
    "Q6": {"1": "IG2", "2": "GND", "3": "HG2_PD"},
    "R1": {"1": "HS1", "2": "IG1"},
    "R2": {"1": "LS1", "2": "LG1"},
    "R3": {"1": "VMOT", "2": "HG1"},
    "R4": {"1": "HG1", "2": "HG1_PD"},
    "R5": {"1": "HS1", "2": "GND"},
    "R6": {"1": "LS1", "2": "GND"},
    "R7": {"1": "HS2", "2": "IG2"},
    "R8": {"1": "LS2", "2": "LG2"},
    "R9": {"1": "VMOT", "2": "HG2"},
    "R10": {"1": "HG2", "2": "HG2_PD"},
    "R11": {"1": "HS2", "2": "GND"},
    "R12": {"1": "LS2", "2": "GND"},
    "J2": {"1": "VMOT", "2": "GND"},
    "J3": {"1": "OUT1", "2": "OUT2"},
    "C1": {"1": "VMOT", "2": "GND"},
    "C2": {"1": "VMOT", "2": "GND"},
    "C3": {"1": "VMOT", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
PW = 0.6    # motor-current copper (VMOT / OUT1 / OUT2)
HL = 0.3    # host gate signals HSx/LSx from the PMOD
SG = 0.25   # small-signal gate-drive nets

# VMOT: left-side power spine (x=147) feeding both high-side sources, the bulk
# caps + J2 across the top, and the two high-side gate pull-ups R3/R9. Wide
# copper, kept on the right third of the board apart from the gate band.
pcb.track("VMOT", [(147, 108), (147, 139)], PW)                       # spine
pcb.track("VMOT", [(147, 108), (152.0, 108.45), (158.0, 108.275),
                   (164.0, 108.45), (170.0, 108.45), (170.0, 114.0)], PW)  # caps + J2.1
pcb.track("VMOT", [(147, 114.95), (149.062, 114.95)], PW)            # -> Q1.2
pcb.track("VMOT", [(147, 138.95), (149.062, 138.95)], PW)            # -> Q4.2
pcb.track("VMOT", [(135.175, 116.0), (135.175, 112.0), (147, 112.0)], PW)  # -> R3.1
pcb.track("VMOT", [(135.175, 134.0), (135.175, 130.0), (147, 130.0)], PW)  # -> R9.1

# OUT1 / OUT2: each half-bridge's shared drains escape right into the motor
# terminal J3. Wide copper, no gate traffic underneath.
pcb.track("OUT1", [(150.938, 114.0), (150.938, 122.0)], PW)          # drain join
pcb.track("OUT1", [(150.938, 122.0), (150.938, 127.0), (170.0, 127.0),
                   (170.0, 134.0)], PW)                               # -> J3.1
pcb.track("OUT2", [(150.938, 138.0), (150.938, 146.0)], PW)          # drain join
pcb.track("OUT2", [(150.938, 146.0), (175.08, 146.0), (175.08, 134.0)], PW)  # -> J3.2

# 3V3 (logic only, PMOD side) and the redundant GND header pins.
pcb.track("3V3", [(127.3, 157.42), (127.3, 159.96)], 0.4)
pcb.track("GND", [(129.84, 157.42), (129.84, 159.96)], 0.4)

# GND: both pours carry it; stitch every SMD-only GND pad through a via.
for ref, num, vx, vy in [
    ("C1", "2", 152.0, 105.2), ("C3", "2", 158.0, 105.2), ("C2", "2", 164.0, 105.2),
    ("Q2", "2", 149.062, 124.0), ("Q5", "2", 149.062, 148.2),
    ("Q3", "2", 109.5, 121.5), ("Q6", "2", 109.5, 139.5),
    ("R5", "2", 120.825, 124.0), ("R6", "2", 128.825, 124.0),
    ("R11", "2", 120.825, 142.0), ("R12", "2", 128.825, 142.0),
]:
    pcb.connect_pad("GND", ref, num, [pcb.via("GND", vx, vy)], 0.3)

# HSx / LSx from the PMOD up to the gate resistors. Each drops on F.Cu, crosses
# the fan-out on its own B.Cu lane, then rises in a clear corridor on F.Cu into
# its resistor column (HS -> x119.175, LS -> x127.175; ch1 upper, ch2 lower).
def host_signal(net, jx, lane, corridor, entry_y, col_lo, col_hi):
    pcb.track(net, [(jx, 157.42), (jx, lane)], HL)                    # F.Cu drop
    pcb.via(net, jx, lane)
    pcb.track(net, [(jx, lane), (corridor, lane)], HL, B)             # B.Cu lane
    pcb.via(net, corridor, lane)
    pcb.track(net, [(corridor, lane), (corridor, entry_y),
                    (col_lo[0], entry_y), col_lo, col_hi], HL)        # F.Cu rise + column

host_signal("HS1", 140.0, 152.0, 116.0, 119.0, (119.175, 116.0), (119.175, 122.0))
host_signal("LS1", 137.46, 150.0, 124.0, 119.0, (127.175, 116.0), (127.175, 122.0))
host_signal("HS2", 134.92, 148.0, 117.0, 137.0, (119.175, 134.0), (119.175, 140.0))
host_signal("LS2", 132.38, 146.0, 125.0, 137.0, (127.175, 134.0), (127.175, 140.0))

# IG1 / IG2: gate resistor R1/R7 -> level-inverter Q3/Q6 gate, routed over the
# top of the inverter on a clear lane.
pcb.track("IG1", [(120.825, 116.0), (120.825, 114.0), (111.062, 114.0),
                  (111.062, 118.05)], SG)
# IG2 must cross the HS1 fan-out corridor (F.Cu at x116), so hop on B.Cu.
pcb.track("IG2", [(120.825, 134.0), (120.825, 132.0)], SG)
pcb.via("IG2", 120.825, 132.0)
pcb.track("IG2", [(120.825, 132.0), (111.062, 132.0)], SG, B)
pcb.via("IG2", 111.062, 132.0)
pcb.track("IG2", [(111.062, 132.0), (111.062, 136.05)], SG)

# LG1 / LG2: LS gate resistor R2/R8 -> low-side FET gate. Runs below the divider
# resistors then crosses to the FET column.
pcb.track("LG1", [(128.825, 116.0), (131.0, 116.0), (131.0, 126.0), (146.0, 126.0)], SG)
pcb.via("LG1", 146.0, 126.0)
pcb.track("LG1", [(146.0, 126.0), (148.0, 126.0), (148.0, 121.05)], SG, B)
pcb.via("LG1", 148.0, 121.05)
pcb.track("LG1", [(148.0, 121.05), (149.062, 121.05)], SG)
pcb.track("LG2", [(128.825, 134.0), (131.0, 134.0), (131.0, 143.0), (147.5, 143.0),
                  (147.5, 145.05), (149.062, 145.05)], SG)  # spine ends at y139

# HG1 / HG2: pull-up R3 + series R4 node -> high-side FET gate. Node joined in
# the cluster; a short B.Cu hop clears the VMOT spine on the way to the FET.
pcb.track("HG1", [(136.825, 116.0), (136.825, 119.0), (135.175, 119.0),
                  (135.175, 122.0)], SG)                              # R3.2 <-> R4.1
pcb.track("HG1", [(136.825, 116.0), (136.825, 113.05), (145.0, 113.05)], SG)
pcb.via("HG1", 145.0, 113.05)
pcb.track("HG1", [(145.0, 113.05), (148.0, 113.05)], SG, B)
pcb.via("HG1", 148.0, 113.05)
pcb.track("HG1", [(148.0, 113.05), (149.062, 113.05)], SG)
pcb.track("HG2", [(136.825, 134.0), (136.825, 137.0), (135.175, 137.0),
                  (135.175, 140.0)], SG)                              # R9.2 <-> R10.1
pcb.track("HG2", [(136.825, 134.0), (136.825, 137.05), (145.0, 137.05)], SG)
pcb.via("HG2", 145.0, 137.05)
pcb.track("HG2", [(145.0, 137.05), (148.0, 137.05)], SG, B)
pcb.via("HG2", 148.0, 137.05)
pcb.track("HG2", [(148.0, 137.05), (149.062, 137.05)], SG)

# HGx_PD: series-divider node R4/R10 -> inverter drain Q3/Q6. Crosses the host
# fan-out corridors on B.Cu, threading the gap between the two resistor rows.
pcb.track("HG1_PD", [(136.825, 122.0), (136.825, 120.0)], SG)
pcb.via("HG1_PD", 136.825, 120.0)
pcb.track("HG1_PD", [(136.825, 120.0), (112.938, 120.0)], SG, B)
pcb.via("HG1_PD", 112.938, 120.0)
pcb.track("HG1_PD", [(112.938, 120.0), (112.938, 119.0)], SG)
pcb.track("HG2_PD", [(136.825, 140.0), (136.825, 138.0)], SG)
pcb.via("HG2_PD", 136.825, 138.0)
pcb.track("HG2_PD", [(136.825, 138.0), (112.938, 138.0)], SG, B)
pcb.via("HG2_PD", 112.938, 138.0)
pcb.track("HG2_PD", [(112.938, 138.0), (112.938, 137.0)], SG)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXA-004 DISCRETE H-BRIDGE LAB", 140.0, 151.5, 1.0)
pcb.silk("NO INTERLOCK - FABRIC OWNS DEAD TIME", 140.0, 153.6, 0.8)
pcb.silk("VM 5-12V", 172.0, 110.0, 0.9)
pcb.silk("MOTOR", 174.0, 130.0, 0.9)
pcb.silk("CH1", 143.0, 118.0, 0.9)
pcb.silk("CH2", 143.0, 142.0, 0.9)
pcb.silk("PIN1", 141.8, 156.0, 0.7)
pcb.silk("AXA-004 rev0.1 - VM NEVER ON PMOD", 140.0, 120.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
