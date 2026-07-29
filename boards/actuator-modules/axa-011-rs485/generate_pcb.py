#!/usr/bin/env python3
"""Generate the AXA-011 RS-485 node PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Half-duplex RS-485 node. MAX3485 (U1) transceiver sits centrally; its A/B
  bus pins (6/7) face the right where the termination (JP3+R3) and failsafe
  bias (JP4/R4, JP5/R5) jumper network taps them, then continue as a matched
  A/B pair up to the Phoenix screw terminal J2 on the top edge.
- The driver-enable control (JP1 RE=DE bridged default, JP2 RE=PMOD4, R2 10k
  DE pull-down) and the RO->RXD series resistor R1 sit on the U1 left side,
  between the transceiver and the PMOD plug.
- PMOD plug J1 on the bottom edge (rotation 270). GND pours on both layers;
  SMD-only GND pads are stitched to the pour with vias.
- Motor/bus power never crosses the PMOD: the bus terminal carries only the
  A/B differential pair plus a GND reference; 3V3 logic comes from the PMOD.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-011-rs485"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-011 RS-485 Node PMOD Module",
    rev="0.1-layout",
    size=(30.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "A": "/A",
    "B": "/B",
    "A_BIAS": "/A_BIAS",
    "B_BIAS": "/B_BIAS",
    "TERM_A": "/TERM_A",
    "DE": "/DE",
    "RE_N": "/RE_N",
    "RE_HOST": "/RE_HOST",
    "RS_RO": "/RS_RO",
    "RXD": "/RXD",
    "TXD": "/TXD",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 114.5, 136.5, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
        "J2", "RS-485 BUS", 115.0, 106.0, 180, silk_to_fab=True)
pcb.add("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "MAX3485",
        112.0, 118.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R",
        112.0, 114.5, 0)
# Driver-enable control (left of U1).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 107.0, 120.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 108.0, 126.0, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "RE=DE", 105.5, 125.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP2", "RE=PMOD4", 105.5, 128.5, 0)
# Termination + failsafe bias (right of U1, tapping the A/B pair). A-bus runs
# vertically at x=117, B-bus at x=126; each chain spans A-bus..B-bus so the
# taps drop straight in without crossing.
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP3", "TERM 120R", 119.0, 121.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "120R 1%", 122.5, 121.5, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP4", "BIAS A", 119.0, 125.5, 180)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "560R", 122.5, 125.5, 180)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP5", "BIAS B", 123.0, 129.5, 180)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "560R", 119.5, 129.5, 180)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent",
           "Description": "RS-485 bus: 1 A (non-inverting), 2 B (inverting), 3 GND reference"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "MAX3485ESA+",
           "Datasheet": "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX3483-MAX3491.pdf",
           "Description": "3.3 V half-duplex RS-485/RS-422 transceiver, 10 Mbps"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VCC decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the transceiver-driven RXD line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "DE pull-down: node idles as receiver until the host drives DE high"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07120RL", "Datasheet": YAGEO,
           "Description": "Bus termination (behind JP3)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07560RL", "Datasheet": YAGEO,
           "Description": "Failsafe bias: A to 3V3 (behind JP4)"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07560RL", "Datasheet": YAGEO,
           "Description": "Failsafe bias: B to GND (behind JP5)"},
    "JP1": {"Description": "Bridged default: DE drives ~RE (transmit mutes the receiver)"},
    "JP2": {"Description": "Open default: bridge (and cut JP1) to control ~RE from PMOD pin 4"},
    "JP3": {"Description": "Open default: bridge at the two physical bus ends only"},
    "JP4": {"Description": "Open default: bridge (with JP5) at exactly one node for failsafe bias"},
    "JP5": {"Description": "Open default: bridge (with JP4) at exactly one node for failsafe bias"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "DE", "3": "TXD", "5": "RXD", "7": "RE_HOST", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {"1": "RS_RO", "2": "RE_N", "3": "DE", "4": "TXD",
           "5": "GND", "6": "A", "7": "B", "8": "3V3"},
    "J2": {"1": "A", "2": "B", "3": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "RS_RO", "2": "RXD"},
    "R2": {"1": "DE", "2": "GND"},
    "R3": {"1": "TERM_A", "2": "B"},
    "R4": {"1": "3V3", "2": "A_BIAS"},
    "R5": {"1": "B_BIAS", "2": "GND"},
    "JP1": {"1": "DE", "2": "RE_N"},
    "JP2": {"1": "RE_HOST", "2": "RE_N"},
    "JP3": {"1": "A", "2": "TERM_A"},
    "JP4": {"1": "A_BIAS", "2": "A"},
    "JP5": {"1": "B", "2": "B_BIAS"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# ---- 3V3: left spine from the PMOD up to the decoupling cap and U1, then a
# B.Cu feed across to the right-side failsafe-bias resistor R4. ---------------
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (101.3, 135.0), (101.3, 114.5),
                  pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (111.225, 116.0),
                  pcb.pad_xy("U1", "8")], 0.35)
v3 = pcb.via("3V3", 116.0, 115.3)
pcb.track("3V3", [pcb.pad_xy("U1", "8"), v3], 0.35)
v3b = pcb.via("3V3", 123.325, 127.0)
pcb.track("3V3", [v3, (126.0, 115.3), (126.0, 127.0), v3b], 0.35, B)
pcb.track("3V3", [v3b, pcb.pad_xy("R4", "1")], 0.35)

# ---- GND: both pours carry the plane; stitch the SMD-only pads with a via.
# THT pads (J1.9/10, J2.3) tie to the pour directly.
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 112.775, 113.0)], 0.3)
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 115.8, 121.5)], 0.3)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 108.0, 127.9)], 0.3)
pcb.connect_pad("GND", "R5", "2", [pcb.via("GND", 118.675, 131.2)], 0.3)

# ---- A/B: matched differential pair from U1 up to the bus terminal J2, with
# the A rail feeding the termination/bias taps on the right. -----------------
# A (non-inverting): U1.6 -> right lane -> J2.1, and down to JP3/JP4 taps.
pcb.track("A", [pcb.pad_xy("U1", "6"), (117.0, 119.135), (117.0, 108.0),
                (115.0, 106.6), pcb.pad_xy("J2", "1")], 0.3)
pcb.track("A", [(117.0, 119.135), (117.8, 120.5), pcb.pad_xy("JP3", "1")], 0.3)
pcb.track("A", [pcb.pad_xy("JP3", "1"), pcb.pad_xy("JP4", "2")], 0.3)
# B (inverting): B.Cu from U1.7, one branch up to J2.2, one across to R3/JP5.
vb = pcb.via("B", 115.0, 117.865)
pcb.track("B", [pcb.pad_xy("U1", "7"), vb], 0.3)
pcb.track("B", [vb, (112.0, 116.0), (109.92, 110.0), pcb.pad_xy("J2", "2")], 0.3, B)
vbr = pcb.via("B", 123.325, 120.5)
pcb.track("B", [vb, (118.0, 118.5), (122.0, 119.5), vbr], 0.3, B)
pcb.track("B", [vbr, pcb.pad_xy("R3", "2")], 0.3)
pcb.track("B", [pcb.pad_xy("R3", "2"), (124.8, 121.5), (124.8, 129.5),
                pcb.pad_xy("JP5", "1")], 0.3)

# ---- termination / failsafe-bias resistor chains (short F.Cu links) --------
pcb.track("TERM_A", [pcb.pad_xy("JP3", "2"), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("A_BIAS", [pcb.pad_xy("JP4", "1"), pcb.pad_xy("R4", "2")], 0.3)
pcb.track("B_BIAS", [pcb.pad_xy("R5", "1"), pcb.pad_xy("JP5", "2")], 0.3)

# ---- RS_RO: U1 RO -> series R1; a B.Cu hop dodges the RE_N rail. -----------
vro = pcb.via("RS_RO", 109.525, 115.5)
pcb.track("RS_RO", [pcb.pad_xy("U1", "1"), vro], 0.25)
vro2 = pcb.via("RS_RO", 107.7, 119.675)
pcb.track("RS_RO", [vro, (107.7, 117.0), vro2], 0.25, B)
pcb.track("RS_RO", [vro2, pcb.pad_xy("R1", "1")], 0.25)

# ---- RE_N: transceiver ~RE to the JP1/JP2 select rail (F.Cu). --------------
pcb.track("RE_N", [pcb.pad_xy("U1", "2"), (107.0, 118.3), (106.15, 119.0),
                   pcb.pad_xy("JP1", "2"), pcb.pad_xy("JP2", "2")], 0.25)

# ---- RE_HOST: PMOD-4 override jumper down to the connector (F.Cu). ---------
pcb.track("RE_HOST", [pcb.pad_xy("JP2", "1"), (104.85, 131.5), (106.88, 133.5),
                      pcb.pad_xy("J1", "7")], 0.25)

# ---- RXD: series R1 -> B.Cu lane -> PMOD-3. --------------------------------
vrx = pcb.via("RXD", 107.0, 122.2)
pcb.track("RXD", [pcb.pad_xy("R1", "2"), vrx], 0.25)
pcb.track("RXD", [vrx, (109.42, 123.0), pcb.pad_xy("J1", "5")], 0.25, B)

# ---- TXD: U1 DI -> B.Cu lane -> PMOD-2. ------------------------------------
vtx = pcb.via("TXD", 111.96, 121.2)
pcb.track("TXD", [pcb.pad_xy("U1", "4"), vtx], 0.25)
pcb.track("TXD", [vtx, pcb.pad_xy("J1", "3")], 0.25, B)

# ---- DE: F.Cu junction feeding the connector, the 10k pull-down and JP1;
# a short B.Cu jog reaches JP1.1 under the RE_N rail. ------------------------
pcb.track("DE", [pcb.pad_xy("U1", "3"), (108.3, 119.6), (108.0, 122.0)], 0.25)
pcb.track("DE", [(108.0, 122.0), (114.5, 122.5), pcb.pad_xy("J1", "1")], 0.25)
pcb.track("DE", [(108.0, 122.0), pcb.pad_xy("R2", "1")], 0.25)
vdj = pcb.via("DE", 108.0, 123.5)
vj1 = pcb.via("DE", 104.85, 124.0)
pcb.track("DE", [vdj, (105.0, 123.5), vj1], 0.25, B)
pcb.track("DE", [vj1, pcb.pad_xy("JP1", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXA-011 RS-485", 108.5, 133.0, 0.9)
pcb.silk("A/B BUS", 121.0, 112.5, 0.8)
pcb.silk("PIN1", 117.5, 134.9, 0.8)
pcb.silk("AXA-011 rev0.1", 112.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP1:RE=DE JP2:PMOD4", 112.0, 132.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("JP3:TERM JP4/5:BIAS", 112.0, 133.7, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
