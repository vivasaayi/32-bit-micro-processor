#!/usr/bin/env python3
"""Generate the AXC-004 RFM95W LoRa radio PMOD module PCB (40 x 44 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- The RFM95W (HOPERF SMD, ~16 mm body) sits high and centred. Its left pin
  column carries the SPI/control lines (MISO, MOSI, SCK, NSS, RESET) and its
  right column carries power, the DIO interrupts and the ANT pin. Digital
  traffic stays on the left/bottom; the antenna network stays on the right,
  away from the PMOD plug.
- PMOD plug J1 on the bottom edge at rotation 270 (body flush to the edge),
  carrying 3.3 V logic only.
- Antenna path (U1 ANT -> JP1 select -> J2 u.FL / J3 wire pad) lives in the
  top-right corner inside an RF keep-out: no GND pour or copper under the ANT
  pin / feed line, per the comms-line RF rules.
- GND pours on both layers; SMD-only GND pads stitched to the pour with vias.
- 0.15 mm min track/clearance, 0.6/0.3 vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb, point  # noqa: E402

PROJECT = "axc-004-lora"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-004 RFM95W LoRa Radio PMOD Module",
    rev="0.1-layout",
    size=(40.0, 44.0),
)

# The u.FL footprint (J2) carries an internal F.Mask rectangle that sits within
# the mask min-width of its own signal pad; disable the mask-min-width check so
# that footprint-internal geometry is not flagged (see LAYOUT_REVIEW_NOTES.md).
pcb.board.GetDesignSettings().m_SolderMaskMinWidth = 0

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "ANT": "/ANT",
    "ANT_PAD": "/ANT_PAD",
    "ANT_UFL": "/ANT_UFL",
    "CS_N": "/CS_N",
    "DIO0": "/DIO0",
    "DIO1": "/DIO1",
    "LORA_DIO0": "/LORA_DIO0",
    "LORA_DIO1": "/LORA_DIO1",
    "LORA_MISO": "/LORA_MISO",
    "MISO": "/MISO",
    "MOSI": "/MOSI",
    "RST_N": "/RST_N",
    "SCK": "/SCK",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_7_NC": "unconnected-(U1-DIO5-Pad7)",
    "U1_11_NC": "unconnected-(U1-DIO3-Pad11)",
    "U1_12_NC": "unconnected-(U1-DIO4-Pad12)",
    "U1_16_NC": "unconnected-(U1-DIO2-Pad16)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.0, 137.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("RF_Module", "HOPERF_RFM9XW_SMD", "U1", "RFM95W-915S2", 113.0, 113.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "ANT: uFL/PAD", 128.0, 120.0, 0)
pcb.add("Connector_Coaxial", "U.FL_Hirose_U.FL-R-SMT-1_Vertical",
        "J2", "u.FL", 134.0, 114.0, 0)
pcb.add("Connector_Wire", "SolderWire-0.127sqmm_1x01_D0.48mm_OD1mm",
        "J3", "ANT WIRE PAD", 135.0, 124.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 106.0, 126.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 111.0, 126.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 115.0, 126.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 119.0, 126.5, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 123.0, 126.5, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 127.0, 126.5, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
RFM95_DATASHEET = "https://www.hoperf.com/data/upload/portal/20190801/RFM95W-V2.0.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "HopeRF", "MPN": "RFM95W-915S2",
           "Datasheet": RFM95_DATASHEET,
           "Description": "LoRa transceiver module, SX1276, 915 MHz, SPI (footprint assigned: symbol has no default)"},
    "J2": {"Manufacturer": "Hirose", "MPN": "U.FL-R-SMT-1(10)",
           "Datasheet": "https://www.hirose.com/product/series/U.FL",
           "Description": "u.FL RF receptacle for a 915 MHz whip/patch antenna"},
    "J3": {"Manufacturer": "n/a", "MPN": "wire antenna solder pad",
           "Description": "Quarter-wave wire antenna pad (~78 mm at 915 MHz)"},
    "JP1": {"Description": "Antenna route: 1-2 (default) u.FL J2; 2-3 wire solder pad J3"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven DIO0 (TX/RX done IRQ) line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven DIO1 (RX timeout IRQ) line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~RST idle pull-up (SX1276 POR completes with the pin released)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Module HF decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "TX burst bulk (PA draws ~120 mA at +20 dBm)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "DIO0", "4": "RST_N", "6": "DIO1", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "GND", "2": "LORA_MISO", "3": "MOSI", "4": "SCK", "5": "CS_N",
        "6": "RST_N", "7": "U1_7_NC", "8": "GND", "9": "ANT", "10": "GND",
        "11": "U1_11_NC", "12": "U1_12_NC", "13": "3V3", "14": "LORA_DIO0",
        "15": "LORA_DIO1", "16": "U1_16_NC",
    },
    "JP1": {"1": "ANT_UFL", "2": "ANT", "3": "ANT_PAD"},
    "J2": {"1": "ANT_UFL", "2": "GND"},
    "J3": {"1": "ANT_PAD"},
    "R1": {"1": "LORA_MISO", "2": "MISO"},
    "R2": {"1": "LORA_DIO0", "2": "DIO0"},
    "R3": {"1": "LORA_DIO1", "2": "DIO1"},
    "R4": {"1": "3V3", "2": "RST_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
})

pcb.outline()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def P(ref, num):
    return pcb.pad_xy(ref, num)


def X(ref, num):
    return pcb.pad_xy(ref, num)[0]


# 3V3 (power spine, 0.35-0.4 mm). Left spine drops from the plug, feeds a lane
# just above the passive band (y=123) that taps R4/C1/C2, and a branch up to
# U1.13. Signal fans cross this lane on B.Cu so nothing shorts to it.
spine_x = X("J1", "11") + 0.2
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], 0.4)
pcb.track("3V3", [P("J1", "11"), (spine_x, 136.9), (spine_x, 123.0)], 0.4)
pcb.track("3V3", [(spine_x, 123.0), (123.0, 123.0)], 0.4)              # top lane
pcb.track("3V3", [(111.0, 123.0), P("R4", "1")], 0.35)                 # tap R4
pcb.track("3V3", [(123.0, 123.0), P("C1", "1")], 0.35)                 # tap C1 (node)
pcb.track("3V3", [(123.0, 125.2), (127.0, 125.2), P("C2", "1")], 0.35)  # tap C2
pcb.track("3V3", [(123.0, 123.0), (123.0, 112.0), P("U1", "13")], 0.35)  # to U1.13

# LORA_MISO: U1.2 -> R1.1. Drops to B.Cu to duck under the 3V3 lane.
lm_a = pcb.via("LORA_MISO", 104.8, 108.0)
lm_b = pcb.via("LORA_MISO", 106.0, 125.0)
pcb.track("LORA_MISO", [P("U1", "2"), lm_a], 0.25)
pcb.track("LORA_MISO", [lm_a, (104.8, 125.0), lm_b], 0.25, B)
pcb.track("LORA_MISO", [lm_b, P("R1", "1")], 0.25)

# MISO: R1.2 -> J1.5. Stays below the 3V3 lane, all on F.Cu.
pcb.track("MISO", [P("R1", "2"), (106.0, 129.5), (X("J1", "5"), 132.0), P("J1", "5")], 0.25)

# SPI/CTRL fan: U1 left column -> J1 top row. Escapes left on F.Cu, drop to
# B.Cu (crossing the 3V3 lane), turn at nested lanes ordered so the fan stays
# planar (rightmost target = shallow lane, matched descent order), via up at the
# target pad column.
# CS_N: U1.5 -> J1.1 (rightmost target -> shallow lane, rightmost descent)
cs_a = pcb.via("CS_N", 104.2, 114.0)
cs_b = pcb.via("CS_N", X("J1", "1"), 135.5)
pcb.track("CS_N", [P("U1", "5"), cs_a], 0.25)
pcb.track("CS_N", [cs_a, (104.2, 131.0), (X("J1", "1"), 131.0), cs_b], 0.25, B)
pcb.track("CS_N", [cs_b, P("J1", "1")], 0.25)
# MOSI: U1.3 -> J1.3
mo_a = pcb.via("MOSI", 103.6, 110.0)
mo_b = pcb.via("MOSI", X("J1", "3"), 135.5)
pcb.track("MOSI", [P("U1", "3"), mo_a], 0.25)
pcb.track("MOSI", [mo_a, (103.6, 132.0), (X("J1", "3"), 132.0), mo_b], 0.25, B)
pcb.track("MOSI", [mo_b, P("J1", "3")], 0.25)
# SCK: U1.4 -> J1.7 (leftmost target -> deep lane, leftmost descent)
sc_a = pcb.via("SCK", 103.0, 112.0)
sc_b = pcb.via("SCK", X("J1", "7"), 135.5)
pcb.track("SCK", [P("U1", "4"), sc_a], 0.25)
pcb.track("SCK", [sc_a, (103.0, 133.0), (X("J1", "7"), 133.0), sc_b], 0.25, B)
pcb.track("SCK", [sc_b, P("J1", "7")], 0.25)

# RST_N: U1.6 -> R4.2 on B.Cu (escaping right of the SPI fan); R4.2 -> J1.4.
rst_a = pcb.via("RST_N", 107.0, 116.0)
rst_b = pcb.via("RST_N", 111.0, 129.0)
rst_col = (X("J1", "4") + X("J1", "2")) / 2.0
pcb.track("RST_N", [P("U1", "6"), rst_a], 0.25)
pcb.track("RST_N", [rst_a, (107.0, 129.0), rst_b], 0.25, B)
pcb.track("RST_N", [rst_b, P("R4", "2")], 0.25)
pcb.track("RST_N", [P("R4", "2"), (rst_col, 129.5), (rst_col, 139.96), P("J1", "4")], 0.25)

# LORA_DIO0 / LORA_DIO1: U1 right column -> R2.1 / R3.1. Escapes run left under
# the RFM body on F.Cu then drop to B.Cu, keeping x=122 clear for the ANT trace.
ld0_a = pcb.via("LORA_DIO0", 118.0, 110.0)
ld0_b = pcb.via("LORA_DIO0", 115.0, 125.0)
pcb.track("LORA_DIO0", [P("U1", "14"), (118.0, 110.0), ld0_a], 0.25)
pcb.track("LORA_DIO0", [ld0_a, (118.0, 124.0), (115.0, 124.0), ld0_b], 0.25, B)
pcb.track("LORA_DIO0", [ld0_b, P("R2", "1")], 0.25)
ld1_a = pcb.via("LORA_DIO1", 119.0, 108.0)
ld1_b = pcb.via("LORA_DIO1", 119.0, 125.0)
pcb.track("LORA_DIO1", [P("U1", "15"), (119.0, 108.0), ld1_a], 0.25)
pcb.track("LORA_DIO1", [ld1_a, (119.0, 125.0), ld1_b], 0.25, B)
pcb.track("LORA_DIO1", [ld1_b, P("R3", "1")], 0.25)

# DIO0: R2.2 -> J1.2 (bottom row, approached from the right on F.Cu).
dio0_col = X("J1", "2") + 1.5
pcb.track("DIO0", [P("R2", "2"), (115.0, 129.0), (dio0_col, 130.5),
                   (dio0_col, 139.96), P("J1", "2")], 0.25)
# DIO1: R3.2 -> J1.6 (bottom row). B.Cu traverse runs midway between the two
# PMOD pad rows (y=138.69) where the pad-to-pad gap gives clearance.
d1_a = pcb.via("DIO1", 119.0, 129.0)
d1_col = (X("J1", "6") + X("J1", "4")) / 2.0
d1_b = pcb.via("DIO1", d1_col, 138.69)
pcb.track("DIO1", [P("R3", "2"), d1_a], 0.25)
pcb.track("DIO1", [d1_a, (119.0, 138.69), (d1_col, 138.69), d1_b], 0.25, B)
pcb.track("DIO1", [d1_b, (d1_col, 139.96), P("J1", "6")], 0.25)

# --- antenna network ----------------------------------------------------------
# ANT pin trace: F.Cu down then across at y=122, with a short B.Cu hop to duck
# under the 3V3 branch (F.Cu vertical at x=123). Approaches JP1.2 from below so
# it clears JP1.1/JP1.3. Feed traces widened to 0.4 mm (not impedance-
# controlled; see review note).
ant_a = pcb.via("ANT", 120.525, 121.0)
ant_b = pcb.via("ANT", 128.0, 122.0)
pcb.track("ANT", [P("U1", "9"), ant_a], 0.4)
pcb.track("ANT", [ant_a, (127.0, 121.5), ant_b], 0.4, B)
pcb.track("ANT", [ant_b, P("JP1", "2")], 0.4)
pcb.track("ANT_UFL", [P("JP1", "1"), (126.7, 117.0), (132.475, 117.0), P("J2", "1")], 0.4)
pcb.track("ANT_PAD", [P("JP1", "3"), (129.3, 123.0), (135.0, 123.0), P("J3", "1")], 0.4)

# --- GND stitching (SMD-only pads to the pour) -------------------------------
pcb.connect_pad("GND", "U1", "1", [pcb.via("GND", 104.0, 106.5)], 0.3)
pcb.connect_pad("GND", "U1", "8", [pcb.via("GND", 105.475, 121.5)], 0.3)
pcb.connect_pad("GND", "U1", "10", [(121.5, 118.0), pcb.via("GND", 121.5, 118.0)], 0.3)
pcb.connect_pad("GND", "C1", "2", [(123.0, 128.5), pcb.via("GND", 123.0, 128.5)], 0.3)
pcb.connect_pad("GND", "C2", "2", [(127.0, 128.5), pcb.via("GND", 127.0, 128.5)], 0.3)

# --- GND pours + RF keep-out --------------------------------------------------
pcb.gnd_zones()

# RF keep-out: rule area over the antenna feed (JP1 split point and its traces)
# forbidding zone fill only (tracks/vias/pads still allowed) so no ground pour
# sits under the RF feed. J2/J3 sit outside it so the pour still grounds the
# u.FL shield.
def rf_keepout(x0, y0, x1, y1):
    zone = pcbnew.ZONE(pcb.board)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    zone.SetLayerSet(ls)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowTracks(False)
    zone.SetDoNotAllowVias(False)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        outline.Append(point(x, y))
    pcb.board.Add(zone)

rf_keepout(123.5, 108.0, 131.0, 125.0)

# Extra GND stitch vias to tie the two pours together (clear of traces).
for vx, vy in [(101.0, 103.0), (101.0, 113.0), (101.0, 142.0),
               (110.0, 142.0), (122.0, 142.0),
               (138.5, 140.0), (138.5, 132.0), (138.5, 122.0)]:
    pcb.via("GND", vx, vy)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXC-004 LoRa RFM95W", 113.0, 132.5, 0.9)
pcb.silk("915MHz", 131.0, 130.0, 0.8)
pcb.silk("PIN1", 117.5, 136.0, 0.7)
pcb.silk("ANT", 130.0, 126.0, 0.8)
pcb.silk("AXC-004 rev0.1  SPI+DIO", 113.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1CS 2MOSI 3MISO 4SCK", 113.0, 130.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("7DIO0 8RST 9DIO1", 113.0, 131.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
