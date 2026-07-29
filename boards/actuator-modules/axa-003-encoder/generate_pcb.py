#!/usr/bin/env python3
"""Generate the AXA-003 motor encoder interface PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Logic buffer board: six conditioned encoder/hall inputs (2x quadrature
  sockets + 2 spare) through 10k pull-up, 1k+10nF RC filter, 74HC14 Schmitt
  inverter and 100R series to the PMOD plug. No motor power on this module.
- U1 (SOIC-14 hex Schmitt) sits centre. Left gates (pins 1-6) serve channels
  E1A/E1B/E2A; right gates (pins 8-13) serve E2B/H1/H2, so each channel's RC
  chain lives on its own side of the chip and F/INV hops stay short.
- Encoder sockets J2/J3 (1x04) and spare header J4 (1x03) line the top edge;
  PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge.
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
  3V3 is an explicit routed bus; per-channel signals route on F.Cu with short
  B.Cu hops where a lane must cross the 3V3 bus.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-003-encoder"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-003 Motor Encoder Interface PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(58.0, 52.0),
)

# --- nets ------------------------------------------------------------------
CHANNELS = ["E1A", "E1B", "E2A", "E2B", "H1", "H2"]
net_map = {"3V3": "/3V3", "GND": "/GND"}
for ch in CHANNELS:
    net_map[ch] = f"/{ch}"
    net_map[f"{ch}_RAW"] = f"/{ch}_RAW"
    net_map[f"{ch}_F"] = f"/{ch}_F"
    net_map[f"{ch}_INV"] = f"/{ch}_INV"
net_map["J1_6_NC"] = "unconnected-(J1-Pin_6-Pad6)"
net_map["J1_8_NC"] = "unconnected-(J1-Pin_8-Pad8)"
pcb.add_nets(net_map)

# --- placement -------------------------------------------------------------
# Passive refs per channel.
PU = {"E1A": "R1", "E1B": "R2", "E2A": "R3", "E2B": "R4", "H1": "R5", "H2": "R6"}
FLT = {"E1A": "R7", "E1B": "R8", "E2A": "R9", "E2B": "R10", "H1": "R11", "H2": "R12"}
CAP = {"E1A": "C1", "E1B": "C2", "E2A": "C3", "E2B": "C4", "H1": "C5", "H2": "C6"}
SER = {"E1A": "R13", "E1B": "R14", "E2A": "R15", "E2B": "R16", "H1": "R17", "H2": "R18"}

# Encoder sockets + spare header along the top edge.
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J2", "ENC1 3V3/GND/A/B", 109.0, 104.0, 0)
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical",
        "J3", "ENC2 3V3/GND/A/B", 128.0, 104.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical",
        "J4", "SPARE H1/H2/GND", 148.0, 104.0, 0)

# Hex Schmitt inverter, centre. Left gates (pins 1-6): E1A/E1B/E2A.
# Right gates (pins 8-13): E2B/H1/H2. Filter caps hug each input pin.
pcb.add("Package_SO", "SOIC-14_3.9x8.7mm_P1.27mm", "U1", "74HC14", 128.0, 119.0, 0)

# Left-bank rows aligned to U1 input pins 1/3/5 (y 115.19/117.73/120.27).
# pull-up (x=112) -> 1k filter (x=118) -> cap (x=122, F pad faces U1).
L_ROW = {"E1A": 115.19, "E1B": 117.73, "E2A": 120.27}
for ch, y in L_ROW.items():
    pcb.add("Resistor_SMD", "R_0603_1608Metric", PU[ch], "10k", 112.0, y, 0)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", FLT[ch], "1k", 118.0, y, 0)
    pcb.add("Capacitor_SMD", "C_0603_1608Metric", CAP[ch], "10nF 50V X7R", 121.0, y, 0)

# Right-bank rows aligned to U1 input pins 9/11/13 (y 121.54/119.0/116.46).
# cap (x=134, F pad faces U1) -> 1k filter (x=139) -> pull-up (x=145).
R_ROW = {"E2B": 121.54, "H1": 119.0, "H2": 116.46}
for ch, y in R_ROW.items():
    pcb.add("Capacitor_SMD", "C_0603_1608Metric", CAP[ch], "10nF 50V X7R", 135.0, y, 0)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", FLT[ch], "1k", 139.0, y, 180)
    pcb.add("Resistor_SMD", "R_0603_1608Metric", PU[ch], "10k", 145.0, y, 180)

# Series 100R resistors (rotation 270: pad 1 INV on top toward U1, pad 2 on
# the bottom toward the PMOD). Two vertical sub-rows keep each INV lane short
# and on the same side of U1 as its gate output, so the six INV nets fan out
# without crossing: E1A/E1B/E2A sit under the left gate outputs, E2B/H1/H2
# under the right gate outputs. Horizontal placement left only 0.09 mm between
# adjacent pads, hence the vertical orientation at 2.5 mm pitch.
SER_X = {"E1A": 126.5, "E1B": 124.0, "E2A": 121.5,
         "E2B": 131.0, "H1": 133.5, "H2": 136.0}
for ch, x in SER_X.items():
    pcb.add("Resistor_SMD", "R_0603_1608Metric", SER[ch], "100R", x, 134.0, 270)

# 74HC14 decoupling on the 3V3 top rail near pin 14.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C7", "100nF 16V X7R", 137.0, 113.0, 0)

# PMOD plug on the bottom edge (body flush, pins overhang toward the host).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 128.0, 145.42, 270,
        hide_reference=False, silk_to_fab=True)

# --- procurement fields (mirror schematic for parity) ----------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
HC14_DS = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf"
fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin socket",
           "Description": "Motor 1 encoder socket: 1 3V3, 2 GND, 3 phase A, 4 phase B"},
    "J3": {"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin socket",
           "Description": "Motor 2 encoder socket: 1 3V3, 2 GND, 3 phase A, 4 phase B"},
    "J4": {"Manufacturer": "generic", "MPN": "TBD: 1x3 2.54 mm pin header",
           "Description": "Spare conditioned inputs: 1 H1, 2 H2, 3 GND (hall, limit switch, index)"},
    "U1": {"Manufacturer": "Nexperia", "MPN": "74HC14D,653", "Datasheet": HC14_DS,
           "Description": "Hex inverting Schmitt trigger"},
    "C7": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "74HC14 supply decoupling"},
}
for ch in CHANNELS:
    fields[PU[ch]] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
                      "Description": f"{ch} pull-up (open-collector encoder output)"}
    fields[FLT[ch]] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-071KL", "Datasheet": YAGEO,
                       "Description": f"{ch} RC filter series element"}
    fields[CAP[ch]] = {"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D",
                       "Description": f"{ch} RC filter capacitor (with 1k: fc ~16 kHz)"}
    fields[SER[ch]] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
                       "Description": f"Series protection on the module-driven {ch} line"}
pcb.set_fields(fields)

# --- pad nets --------------------------------------------------------------
conn = {
    "J1": {"1": "E1A", "3": "E1B", "5": "E2A", "7": "E2B", "2": "H1", "4": "H2",
           "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
           "6": "J1_6_NC", "8": "J1_8_NC"},
    "J2": {"1": "3V3", "2": "GND", "3": "E1A_RAW", "4": "E1B_RAW"},
    "J3": {"1": "3V3", "2": "GND", "3": "E2A_RAW", "4": "E2B_RAW"},
    "J4": {"1": "H1_RAW", "2": "H2_RAW", "3": "GND"},
    "U1": {"1": "E1A_F", "2": "E1A_INV", "3": "E1B_F", "4": "E1B_INV",
           "5": "E2A_F", "6": "E2A_INV", "7": "GND", "8": "E2B_INV",
           "9": "E2B_F", "10": "H1_INV", "11": "H1_F", "12": "H2_INV",
           "13": "H2_F", "14": "3V3"},
    "C7": {"1": "3V3", "2": "GND"},
}
for ch in CHANNELS:
    conn[PU[ch]] = {"1": "3V3", "2": f"{ch}_RAW"}
    conn[FLT[ch]] = {"1": f"{ch}_RAW", "2": f"{ch}_F"}
    conn[CAP[ch]] = {"1": f"{ch}_F", "2": "GND"}
    conn[SER[ch]] = {"1": f"{ch}_INV", "2": ch}
pcb.connect(conn)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
p = pcb.pad_xy

# ===== 3V3 (F.Cu spine + pull-up buses + PMOD riser) =====
# Spine runs just below the connector pad rows; stops at C7.1 so it never
# crosses C7's GND pad. It jogs up over C7 to feed the right pull-up bus.
pcb.track("3V3", [(111.175, 112.8), (136.225, 112.8), p("C7", "1")], 0.35)
pcb.track("3V3", [(136.225, 112.8), (136.225, 111.4), (145.825, 111.4)], 0.35)
# Left pull-up bus (R1.1/R2.1/R3.1 all at x=111.175).
pcb.track("3V3", [(111.175, 112.8), (111.175, 120.27)], 0.35)
# Right pull-up bus (R4.1/R5.1/R6.1 all at x=145.825).
pcb.track("3V3", [(145.825, 111.4), (145.825, 121.54)], 0.35)
# Encoder-socket 3V3 feeds (dogleg clear of the other socket pads).
pcb.track("3V3", [p("J2", "1"), (106.0, 104.0), (106.0, 112.8), (111.175, 112.8)], 0.3)
pcb.track("3V3", [p("J3", "1"), (133.0, 104.0), (133.0, 112.8)], 0.3)
# U1 VCC tap.
pcb.track("3V3", [(130.475, 112.8), p("U1", "14")], 0.3)
# PMOD 3V3 in, up the left margin from the left pull-up bus.
pcb.track("3V3", [(111.175, 120.27), (107.0, 124.0), (107.0, 142.5),
                  (115.3, 142.5), p("J1", "11")], 0.35)
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], 0.35)

# ===== GND: pours on both layers carry it. The connector GND pads are
# plated through-holes that tie to the pours directly; the filter-cap GND
# pads sit in open F.Cu and take their thermal spokes from the pour. Only the
# two SMD GND pads that could get pinched off get an explicit stitch via. =====
def gnd_stitch(ref, pad, via_xy):
    pcb.track("GND", [p(ref, pad), via_xy], 0.3)
    pcb.via("GND", *via_xy)

gnd_stitch("C7", "2", (138.8, 113.0))
gnd_stitch("U1", "7", (126.5, 124.0))

# ===== RAW: bank links on F.Cu, connector->bank hops on B.Cu =====
# Links (pull-up.2 -- 1k.1) at each channel row.
pcb.track("E1A_RAW", [p("R1", "2"), p("R7", "1")], 0.25)
pcb.track("E1B_RAW", [p("R2", "2"), p("R8", "1")], 0.25)
pcb.track("E2A_RAW", [p("R3", "2"), p("R9", "1")], 0.25)
pcb.track("E2B_RAW", [p("R10", "1"), p("R4", "2")], 0.25)
pcb.track("H1_RAW", [p("R11", "1"), p("R5", "2")], 0.25)
pcb.track("H2_RAW", [p("R12", "1"), p("R6", "2")], 0.25)

# Each connector RAW pad is above the 3V3 spine; drop to B.Cu clear of the
# socket pads, cross under the spine, resurface on the bank link.
# E1A_RAW: J2.3 -> R1.2. Escape well clear of the (through-hole) socket pads.
pcb.track("E1A_RAW", [p("J2", "3"), (110.6, 109.5)], 0.25)
pcb.via("E1A_RAW", 110.6, 109.5)
pcb.track("E1A_RAW", [(110.6, 109.5), (112.825, 114.0)], 0.25, B)
pcb.via("E1A_RAW", 112.825, 114.0)
pcb.track("E1A_RAW", [(112.825, 114.0), p("R1", "2")], 0.25)
# E1B_RAW: J2.4 -> R2.2.
pcb.track("E1B_RAW", [p("J2", "4"), (110.6, 111.62)], 0.25)
pcb.via("E1B_RAW", 110.6, 111.62)
pcb.track("E1B_RAW", [(110.6, 111.62), (112.825, 116.6)], 0.25, B)
pcb.via("E1B_RAW", 112.825, 116.6)
pcb.track("E1B_RAW", [(112.825, 116.6), p("R2", "2")], 0.25)
# E2A_RAW: J3.3 -> left bank link (long B.Cu run below the spine).
pcb.track("E2A_RAW", [p("J3", "3"), (126.5, 110.0)], 0.25)
pcb.via("E2A_RAW", 126.5, 110.0)
pcb.track("E2A_RAW", [(126.5, 110.0), (115.5, 112.0), (115.5, 120.27)], 0.25, B)
pcb.via("E2A_RAW", 115.5, 120.27)
# E2B_RAW: J3.4 -> right bank link, landing at x=142 (clear of the H1/H2 vias).
pcb.track("E2B_RAW", [p("J3", "4"), (129.0, 111.0)], 0.25)
pcb.via("E2B_RAW", 129.0, 111.0)
pcb.track("E2B_RAW", [(129.0, 111.0), (138.0, 121.54), (142.0, 121.54)], 0.25, B)
pcb.via("E2B_RAW", 142.0, 121.54)
# H1_RAW: J4.1 -> right bank link. Its descent lane is the outer one (x=152)
# so the H2 descent (x=150) and H1's y=119 cross-over never collide.
pcb.track("H1_RAW", [p("J4", "1"), (152.0, 104.0)], 0.25)
pcb.via("H1_RAW", 152.0, 104.0)
pcb.track("H1_RAW", [(152.0, 104.0), (152.0, 119.0), (142.0, 119.0)], 0.25, B)
pcb.via("H1_RAW", 142.0, 119.0)
# H2_RAW: J4.2 -> right bank link (inner descent lane x=150).
pcb.track("H2_RAW", [p("J4", "2"), (150.0, 106.54)], 0.25)
pcb.via("H2_RAW", 150.0, 106.54)
pcb.track("H2_RAW", [(150.0, 106.54), (150.0, 116.46), (142.0, 116.46)], 0.25, B)
pcb.via("H2_RAW", 142.0, 116.46)

# ===== F nets (filter out -> cap -> U1 input) =====
# The (horizontal) filter cap has its F pad toward the filter and its GND pad
# between the cap and U1 (left bank) / between the cap and the filter (right
# bank). The lane runs straight into the cap F pad; the segment continuing past
# the cap's GND pad dips 0.8 mm to skirt it, then resurfaces to the U1 pin.
# Left rows (cap F pad on the filter side @120.225, GND @121.775).
def fnet_left(net, filt2, u1_pad, row):
    cf, u1x = 120.225, 125.525
    pcb.track(net, [filt2, (cf, row)], 0.25)            # filter -> cap F pad
    pcb.track(net, [(cf, row), (cf, row + 0.8), (122.6, row + 0.8),
                    (122.6, row), p("U1", u1_pad)], 0.25)

fnet_left("E1A_F", p("R7", "2"), "1", 115.19)
fnet_left("E1B_F", p("R8", "2"), "3", 117.73)
fnet_left("E2A_F", p("R9", "2"), "5", 120.27)
# Right rows (cap F pad on the U1 side @134.225, GND @135.775).
def fnet_right(net, u1_pad, filt2, row):
    cf, u1x = 134.225, 130.475
    pcb.track(net, [p("U1", u1_pad), (cf, row)], 0.25)  # U1 -> cap F pad
    pcb.track(net, [(cf, row), (cf, row + 0.8), (136.6, row + 0.8),
                    (136.6, row), filt2], 0.25)

fnet_right("E2B_F", "9", p("R10", "2"), 121.54)
fnet_right("H1_F", "11", p("R11", "2"), 119.0)
fnet_right("H2_F", "13", p("R12", "2"), 116.46)

# ===== INV nets (U1 output -> series 100R input) =====
# Fan the outputs out of the SOIC pads with a short F.Cu escape stub (a via on
# the 1.27 mm pad pitch would clear its neighbours by <0.15 mm), then drop to
# B.Cu just outside the footprint and run to the series resistor input.
def inv_left(net, u1_pad, ex, ey, sx):
    x0, y0 = p("U1", u1_pad)
    pcb.track(net, [(x0, y0), (ex, ey)], 0.25)   # escape left/below U1
    pcb.via(net, ex, ey)
    pcb.track(net, [(ex, ey), (sx, 133.175)], 0.25, B)
    pcb.via(net, sx, 133.175)

# Escape point staggered so the three fanning B.Cu lanes never graze a
# neighbour via or an F-net dip. E2A's escape drops into the open band below U1.
inv_left("E1A_INV", "2", 124.0, 116.46, 126.5)
inv_left("E1B_INV", "4", 123.0, 119.00, 124.0)
inv_left("E2A_INV", "6", 122.2, 123.80, 121.5)

def inv_right(net, u1_pad, ex, sx):
    x0, y0 = p("U1", u1_pad)
    pcb.track(net, [(x0, y0), (ex, y0)], 0.25)   # escape right of U1
    pcb.via(net, ex, y0)
    pcb.track(net, [(ex, y0), (sx, 133.175)], 0.25, B)
    pcb.via(net, sx, 133.175)

inv_right("E2B_INV", "8", 131.8, 131.0)
inv_right("H1_INV", "10", 132.9, 133.5)
inv_right("H2_INV", "12", 133.0, 136.0)

# ===== channel nets (series 100R output -> PMOD) =====
# E1A/E1B/E2A: short F.Cu drops to the odd (front) PMOD row.
pcb.track("E1A", [p("R13", "2"), p("J1", "1")], 0.25)
pcb.track("E1B", [p("R14", "2"), p("J1", "3")], 0.25)
pcb.track("E2A", [p("R15", "2"), p("J1", "5")], 0.25)
# E2B: crosses to the far-left front pin; route on B.Cu under the E drops.
pcb.via("E2B", *p("R16", "2"))
pcb.track("E2B", [p("R16", "2"), (120.38, 143.0), p("J1", "7")], 0.25, B)
# H1: to back-row pin 2, approached from the right of the PMOD on F.Cu.
pcb.track("H1", [p("R17", "2"), (133.5, 144.0), (130.0, 144.0), (130.0, 147.96),
                 p("J1", "2")], 0.25)
# H2: to back-row pin 4, on B.Cu via the lane between the 122.92/125.46 columns.
pcb.via("H2", *p("R18", "2"))
pcb.track("H2", [p("R18", "2"), (124.19, 142.0), (124.19, 147.96), p("J1", "4")], 0.25, B)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXA-003 ENCODER IF", 128.0, 128.0, 1.0)
pcb.silk("74HC14 x6 (INVERTED)", 128.0, 130.2, 0.8)
pcb.silk("PIN1", 131.6, 145.0, 0.8)
pcb.silk("ENC1", 109.0, 101.5, 0.8)
pcb.silk("ENC2", 128.0, 101.5, 0.8)
pcb.silk("SPARE", 148.0, 101.5, 0.8)
pcb.silk("AXA-003 rev0.1  3V3/GND/A/B", 128.0, 129.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
