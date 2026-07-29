#!/usr/bin/env python3
"""Generate the AXA-005 8-channel RC servo bank PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Actuator-line rule: the servo rail VSERVO (5-6 V) enters on its own screw
terminal J3 and NEVER through the PMOD. VSERVO feeds the servo headers and
U2, an AP2204K-5.0 LDO that regulates it down to V5BUF (5 V). The 74HCT541
(U1) runs from V5BUF, not VSERVO, because the HCT part is only rated
4.5-5.5 V recommended supply; its TTL-threshold inputs accept the host's
3.3 V PWM (the level-shift lesson) and its outputs swing to 5 V, fanned out
through series resistors R1-R8 to eight SIG/V+/GND servo headers J4-J11.

Layout intent:
- PMOD plug J1 on the bottom edge (rotation 270), pins overhanging toward the
  host socket. It brings in the eight host PWM lines plus 3V3/GND logic only.
- U1 (SOIC-20W) sits above the PMOD, inputs A0-A7 facing down to the PMOD PWM
  lines, outputs Y0-Y7 facing up toward the servo headers.
- Eight servo headers J4-J11 across the top edge, channel 1..8 left to right.
- VSERVO is a wide horizontal copper bus feeding every servo header V+ pin,
  the bulk caps and U2's input. V5BUF (U2 output) feeds U1's VCC, its
  decoupling C1, the output cap C6 and the enable pull-up R17. GND is poured
  on both layers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-005-servo-bank"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-005 8-Channel RC Servo Bank PMOD Module",
    rev="0.1-layout",
    size=(100.0, 70.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "VSERVO": "/VSERVO",
    "V5BUF": "/V5BUF",
    "OE_N": "/OE_N",
    "PWM1": "/PWM1", "PWM2": "/PWM2", "PWM3": "/PWM3", "PWM4": "/PWM4",
    "PWM5": "/PWM5", "PWM6": "/PWM6", "PWM7": "/PWM7", "PWM8": "/PWM8",
    "BUF1": "/BUF1", "BUF2": "/BUF2", "BUF3": "/BUF3", "BUF4": "/BUF4",
    "BUF5": "/BUF5", "BUF6": "/BUF6", "BUF7": "/BUF7", "BUF8": "/BUF8",
    "SRV1": "/SRV1", "SRV2": "/SRV2", "SRV3": "/SRV3", "SRV4": "/SRV4",
    "SRV5": "/SRV5", "SRV6": "/SRV6", "SRV7": "/SRV7", "SRV8": "/SRV8",
})

# --- placement -----------------------------------------------------------
# Eight servo headers across the top, channel 1..8 left to right.
SERVO_X = [112.0 + 10.0 * n for n in range(8)]
SERVO_Y = 105.0
for n in range(8):
    ref = f"J{4 + n}"
    pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical",
            ref, f"SERVO {n + 1}", SERVO_X[n], SERVO_Y, 90,
            hide_reference=False)

# Servo supply screw terminal, bottom-right corner (wires exit the board edge).
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "VSERVO IN 5-6V", 184.0, 158.0, 0, hide_reference=False)

# 74HCT541 buffer, centred; rot 90 so outputs Y face up (servos), inputs A down.
pcb.add("Package_SO", "SOIC-20W_7.5x12.8mm_P1.27mm",
        "U1", "74HCT541", 148.0, 138.0, 90, hide_reference=False)

# Series resistors above U1 outputs (one per channel).
RES_X = [113.0 + 10.0 * n for n in range(8)]
for n in range(8):
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{n + 1}", "100R",
            RES_X[n], 120.0, 0)

# Enable pull-up + output-enable jumper, lower-left, clear of the PMOD columns.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R17", "10k", 113.0, 146.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "OUTPUT ENABLE", 113.0, 152.0, 0)

# U2: 5 V LDO for the buffer rail. Sits between the VSERVO drop (x=139) and the
# U1/R17 cluster, rot 270 so VIN/EN face right (toward VSERVO) and VOUT faces
# left (toward C6, R17) with the V5BUF lane running up to U1/C1.
pcb.add("Package_TO_SOT_SMD", "SOT-23-5", "U2", "AP2204K-5.0",
        128.0, 138.0, 270, hide_reference=False)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "1uF 25V X7R",
        133.0, 143.0, 90)   # LDO input cap, on the VSERVO feed
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "1uF 25V X7R",
        124.0, 136.0, 90)   # LDO output cap, close to VOUT

# V5BUF decoupling next to U1's VCC pin; bulk reservoir along the right trunk.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R",
        137.0, 137.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 25V X5R",
        190.0, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 25V X5R",
        190.0, 136.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C4", "10uF 25V X5R",
        190.0, 144.0, 90)

# PMOD plug on the bottom edge, pins overhanging toward the host socket.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 140.0, 163.42, 270, hide_reference=False,
        silk_to_fab=True)

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
fields = {
    "U1": {"Manufacturer": "Texas Instruments", "MPN": "SN74HCT541DW",
           "Datasheet": "https://www.ti.com/lit/ds/symlink/sn74hct541.pdf",
           "Description": "Octal buffer/driver, 3-state, TTL-threshold inputs"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Servo supply input: 1 VSERVO (5-6 V), 2 GND (joins PMOD GND here)"},
    "JP1": {"Description": "Bridged: ~OE1/~OE2 grounded, outputs enabled. Cut: R17 pulls enables high, outputs hi-Z"},
    "R17": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "Enable pull-up: with JP1 cut, ~OE1/~OE2 rise to V5BUF and outputs go hi-Z"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "74HCT541 supply decoupling"},
    "U2": {"Manufacturer": "Diodes Incorporated", "MPN": "AP2204K-5.0TRG1",
           "Datasheet": "https://www.diodes.com/assets/Datasheets/AP2204.pdf",
           "Description": "5 V 150 mA LDO: regulates VSERVO down to the 74HCT541 logic rail"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM188R71E105KA12D",
           "Description": "AP2204K input capacitor (datasheet minimum 1 uF ceramic)"},
    "C6": {"Manufacturer": "Murata", "MPN": "GRM188R71E105KA12D",
           "Description": "AP2204K output capacitor (datasheet minimum 1 uF ceramic for stability)"},
}
for n in range(8):
    fields[f"R{n + 1}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL",
                           "Datasheet": YAGEO,
                           "Description": f"Series damping/protection on servo channel {n + 1} signal"}
    fields[f"J{4 + n}"] = {"Manufacturer": "generic",
                           "MPN": "TBD: 1x3 2.54 mm pin header",
                           "Description": f"Servo channel {n + 1}: 1 SIG, 2 VSERVO, 3 GND (standard servo order)"}
for n in range(3):
    fields[f"C{n + 2}"] = {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
                           "Description": "VSERVO bulk reservoir for servo stall/step transients"}
pcb.set_fields(fields)

# --- pad nets ------------------------------------------------------------
conn = {
    "J1": {
        "1": "PWM1", "3": "PWM2", "5": "PWM3", "7": "PWM4", "9": "GND", "11": "3V3",
        "2": "PWM5", "4": "PWM6", "6": "PWM7", "8": "PWM8", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "OE_N", "2": "PWM1", "3": "PWM2", "4": "PWM3", "5": "PWM4",
        "6": "PWM5", "7": "PWM6", "8": "PWM7", "9": "PWM8", "10": "GND",
        "11": "BUF8", "12": "BUF7", "13": "BUF6", "14": "BUF5", "15": "BUF4",
        "16": "BUF3", "17": "BUF2", "18": "BUF1", "19": "OE_N", "20": "V5BUF",
    },
    "J3": {"1": "VSERVO", "2": "GND"},
    "U2": {"1": "VSERVO", "2": "GND", "3": "VSERVO", "5": "V5BUF"},
    "R17": {"1": "V5BUF", "2": "OE_N"},
    "JP1": {"1": "OE_N", "2": "GND"},
    "C1": {"1": "V5BUF", "2": "GND"},
    "C5": {"1": "VSERVO", "2": "GND"},
    "C6": {"1": "V5BUF", "2": "GND"},
    "C2": {"1": "VSERVO", "2": "GND"},
    "C3": {"1": "VSERVO", "2": "GND"},
    "C4": {"1": "VSERVO", "2": "GND"},
}
for n in range(8):
    conn[f"R{n + 1}"] = {"1": f"BUF{n + 1}", "2": f"SRV{n + 1}"}
    conn[f"J{4 + n}"] = {"1": f"SRV{n + 1}", "2": "VSERVO", "3": "GND"}
pcb.connect(conn)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

F = pcbnew.F_Cu
B = pcbnew.B_Cu

# Pad-coordinate helpers -----------------------------------------------------
def px(ref, num):
    return pcb.pad_xy(ref, num)

# --- VSERVO: wide copper bus to every servo header, caps, U1, C1, R17, J3 ----
VW = 0.9  # servo-rail track width (wide copper)

# Top rail near the board top edge feeding the eight servo V+ pins (Jn.2).
srv_vplus = [px(f"J{4 + n}", "2") for n in range(8)]  # (x, 105)
rail_y = 102.0
rail_l = srv_vplus[0][0]
rail_r = 194.0
pcb.track("VSERVO", [(rail_l, rail_y), (rail_r, rail_y)], VW)
for vx, vy in srv_vplus:
    pcb.track("VSERVO", [(vx, rail_y), (vx, vy)], VW)

# Right trunk: top rail -> down the right edge -> J3 screw terminal, tapping
# the bulk reservoir caps C2/C3/C4 on the way. Approach J3.1 from above/left so
# the trunk never runs over the J3.2 GND pad.
pcb.track("VSERVO", [(rail_r, rail_y), (rail_r, 152.0)], VW)
pcb.track("VSERVO", [(rail_r, 152.0), (184.0, 152.0), px("J3", "1")], VW)
for ref in ("C2", "C3", "C4"):
    cx, cy = px(ref, "1")
    pcb.track("VSERVO", [(rail_r, cy), (cx, cy)], VW)

# B.Cu drop from the top rail ducks under the F.Cu servo-signal fan and feeds
# U2's input (the LDO), plus its input cap C5. U1 no longer sits on VSERVO.
DROP = 139.0
pcb.via("VSERVO", DROP, rail_y)
pcb.track("VSERVO", [(DROP, rail_y), (DROP, 146.5)], 0.5, B)
pcb.via("VSERVO", DROP, 146.5)
# F trunk left along the bottom of the U2 cluster, up into VIN.
pcb.track("VSERVO", [(DROP, 146.5), (130.5, 146.5), (130.5, 136.863),
                     px("U2", "1")], 0.4)
# C5 input cap: tap the trunk, approach pad 1 from below (pad 2 is GND, above).
pcb.track("VSERVO", [(133.0, 146.5), px("C5", "1")], 0.4)
# EN tied to VIN: loop over the top of the part so we clear the GND pad 2
# sitting between them on the same row.
pcb.track("VSERVO", [px("U2", "1"), (128.95, 135.6), (127.05, 135.6),
                     px("U2", "3")], 0.3)

# --- V5BUF: U2 output -> U1 VCC, C1, C6, R17 --------------------------------
# Leaves pad 5 downward (pad 4 blocks the leftward exit on that row), runs a
# lane under the part to C6 and R17, and crosses to the U1/C1 side on B.Cu so
# it never fights the VSERVO trunk on F.
pcb.track("V5BUF", [px("U2", "5"), (128.95, 142.5), (124.0, 142.5),
                    px("C6", "1")], 0.4)
pcb.track("V5BUF", [(124.0, 142.5), (111.0, 142.5), (111.0, 146.0),
                    px("R17", "1")], 0.4)
pcb.via("V5BUF", 120.0, 142.5)
pcb.track("V5BUF", [(120.0, 142.5), (120.0, 139.5), (135.5, 139.5)], 0.4, B)
pcb.via("V5BUF", 135.5, 139.5)
# C1 decoupling: approach pad 1 from below (pad 2 is GND, above it).
pcb.track("V5BUF", [(135.5, 139.5), (137.0, 139.5), px("C1", "1")], 0.4)
# U1 VCC (pin 20): climb clear of C1 and enter the top row from the left, where
# nothing else lands.
pcb.track("V5BUF", [(137.0, 139.5), (138.5, 139.5), (138.5, 133.35),
                    px("U1", "20")], 0.4)

# --- BUF fan-out: U1 outputs Y0..Y7 up to the series resistors --------------
# Both endpoints are in ascending x order, so straight risers (to y=130) then
# diagonals to the resistor BUF pads form a planar fan with no crossings; the
# 130..133.35 band stays a set of clean columns for the OE_N escape.
buf_pin = {1: "18", 2: "17", 3: "16", 4: "15", 5: "14", 6: "13", 7: "12", 8: "11"}
# Turn (column-bottom) heights form a V: within each fan half the outer nets
# turn lower so a sweeping diagonal always passes BELOW the columns of the nets
# it crosses -- keeps the whole fan planar and clear on a single layer.
buf_turn = {1: 127.0, 2: 126.0, 3: 125.0, 4: 124.0,
            5: 124.0, 6: 125.0, 7: 126.0, 8: 127.0}
for n in range(1, 9):
    bx, by = px("U1", buf_pin[n])          # top row, y=133.35
    tx, ty = px(f"R{n}", "1")              # resistor BUF pad, y=120
    # End the diagonal above R.1 then drop straight in, clear of the SRV pad.
    pcb.track(f"BUF{n}", [(bx, by), (bx, buf_turn[n]), (tx, 122.0), (tx, ty)], 0.25)

# --- SRV: series resistor -> servo header SIG pin ---------------------------
for n in range(1, 9):
    rx, ry = px(f"R{n}", "2")
    sx, sy = px(f"J{3 + n}", "1")
    pcb.track(f"SRV{n}", [(rx, ry), (sx, sy)], 0.25)

# --- PWM crossbar: reversed U1-input <-> PMOD map -----------------------------
# U1 inputs PWM1..8 run L->R; the PMOD targets reverse within each row. Each
# net drops from its U1 pin onto a dedicated B.Cu lane, crosses to the target
# column, then rises to the (through-hole) PMOD pad. Top-row nets finish on
# F.Cu, bottom-row nets finish on B.Cu, so the two nets sharing a column never
# collide. Bottom lanes are ordered by ascending target-x with y so a bottom
# riser never crosses another lane at its column.
# Top-row pads (y=163.42, inner) finish on F.Cu, straight down the column.
# Bottom-row pads (y=165.96, outer) can't be reached by a straight riser (it
# would run over the top-row pad in the same column), so they descend on B.Cu
# through the inter-column gap to a board-edge channel and enter the pad from
# the outer side. gapx is picked toward an empty gap; lanes are ordered so a
# descent never re-crosses another net's lane.
EDGE_Y = 167.5
# n: (U1 pin, target x, PMOD pad, lane y, gap x, row)
pwm = {
    1: ("2", 140.00, "1", 151.0, None, "top"),
    2: ("3", 137.46, "3", 152.0, None, "top"),
    3: ("4", 134.92, "5", 153.0, None, "top"),
    4: ("5", 132.38, "7", 154.0, None, "top"),
    8: ("9", 132.38, "8", 155.0, 131.11, "bot"),
    7: ("8", 134.92, "6", 156.0, 133.65, "bot"),
    6: ("7", 137.46, "4", 157.0, 136.19, "bot"),
    5: ("6", 140.00, "2", 158.0, 141.27, "bot"),
}
for n, (pin, tx, pad, ly, gapx, row) in pwm.items():
    sx, sy = px("U1", pin)                 # bottom row, y=142.65
    dx, dy = px("J1", pad)
    pcb.track(f"PWM{n}", [(sx, sy), (sx, ly)], 0.25)       # F stub from U1
    pcb.via(f"PWM{n}", sx, ly)
    if row == "top":
        pcb.track(f"PWM{n}", [(sx, ly), (tx, ly)], 0.25, B)   # B lane across
        pcb.via(f"PWM{n}", tx, ly)
        pcb.track(f"PWM{n}", [(tx, ly), (dx, dy)], 0.25)      # F riser to pad
    else:
        pcb.track(f"PWM{n}", [(sx, ly), (gapx, ly)], 0.25, B)  # B lane to gap
        pcb.track(f"PWM{n}", [(gapx, ly), (gapx, EDGE_Y),
                              (dx, EDGE_Y), (dx, dy)], 0.25, B)  # edge approach

# --- OE_N: U1 pins 1 & 19 tied, hauled to R17.2 / JP1.1 ----------------------
u1_1 = px("U1", "1")     # (142.285, 142.65)  bottom-left
u1_19 = px("U1", "19")   # (143.555, 133.35)  top row
# pin 19 escapes up between BUF1 (right) and VCC (left), ducks to B.Cu.
pcb.track("OE_N", [u1_19, (143.555, 131.5)], 0.25)
pcb.via("OE_N", 143.555, 131.5)
pcb.track("OE_N", [(143.555, 131.5), (140.5, 131.5)], 0.25, B)
# pin 1 escapes down-left onto the B.Cu spine at x=140.5.
pcb.track("OE_N", [u1_1, (140.5, 143.5)], 0.25)
pcb.via("OE_N", 140.5, 143.5)
pcb.track("OE_N", [(140.5, 131.5), (140.5, 149.0)], 0.25, B)
# Haul left to R17.2 and JP1.1 below the U1 pad row.
pcb.track("OE_N", [(140.5, 149.0), (112.35, 149.0)], 0.25, B)
pcb.via("OE_N", 113.825, 149.0)
pcb.track("OE_N", [(113.825, 149.0), px("R17", "2")], 0.25)
pcb.via("OE_N", 112.35, 149.0)
pcb.track("OE_N", [(112.35, 149.0), px("JP1", "1")], 0.25)

# --- 3V3: PMOD pins 11 & 12 only (no other consumer) ------------------------
pcb.track("3V3", [px("J1", "11"), px("J1", "12")], 0.3)

# --- GND stitching for SMD-only pads (TH pads tie to the pours directly) -----
for ref, num, vx, vy in [
    ("U1", "10", 155.5, 142.65),
    ("C1", "2", 135.3, 136.05),
    ("JP1", "2", 115.3, 152.0),
    ("C2", "2", 187.0, 127.05),
    ("C3", "2", 187.0, 135.05),
    ("C4", "2", 187.0, 143.05),
    ("U2", "2", 128.0, 141.0),
    ("C5", "2", 135.0, 142.225),
    ("C6", "2", 121.5, 135.225),
]:
    pcb.connect_pad("GND", ref, num, [pcb.via("GND", vx, vy)], 0.3)

# --- silkscreen -------------------------------------------------------------
pcb.silk("AXA-005 8CH RC SERVO BANK", 148.0, 158.0, 1.0)
pcb.silk("VSERVO 5-6V ONLY - NOT FROM PMOD", 150.0, 116.0, 1.0)
pcb.silk("U2 5V LDO -> BUFFER RAIL", 124.0, 131.0, 0.8)
pcb.silk("SIG V+ GND", 112.0, 112.5, 0.8)
pcb.silk("74HCT541 rev0.1", 148.0, 138.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
