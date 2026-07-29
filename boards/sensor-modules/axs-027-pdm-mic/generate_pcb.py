#!/usr/bin/env python3
"""Generate the AXS-027 SPH0641LU4H-1 PDM microphone module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Signal chain: the host drives CLK into the mic U1; U1 returns a 1-bit PDM
stream on its DATA pin, which passes through the series-protection resistor R1
(net MIC_DATA -> DATA) out to PMOD pin 1. JP1 straps the mic SELECT pin to GND
(default, drive on clock-low half) or VDD (drive on clock-high half). C1
decouples VDD close to the mic. GND pours on both layers carry the plane; SMD
GND pads stitch to the pour through vias.

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body flush to the edge and the mating pins overhanging.
- U1 sits at the top center away from the connector; its bottom acoustic port
  is kept clear of the pour and paste.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-027-pdm-mic"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-027 SPH0641LU4H-1 PDM Microphone PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "DATA": "/DATA",
    "CLK": "/CLK",
    "MIC_DATA": "/MIC_DATA",
    "SEL": "/SEL",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor_Audio", "Knowles_LGA-5_3.5x2.65mm", "U1", "SPH0641LU4H-1",
        110.0, 105.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.5, 105.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 114.7, 108.5, 270)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "SELECT L/R", 106.5, 111.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Knowles", "MPN": "SPH0641LU4H-1",
           "Datasheet": "https://www.knowles.com/docs/default-source/model-downloads/sph0641lu4h-1-revb.pdf",
           "Description": "Digital PDM MEMS microphone, bottom port, -26 dBFS, 64.3 dB SNR, multi-mode"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling close to the microphone"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the microphone-driven PDM data line"},
    "JP1": {"Description": "PDM slot select: 1-2 SELECT to GND drive on clock-low half (default), 2-3 SELECT to VDD drive on clock-high half"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "DATA", "5": "CLK", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC", "6": "J1_6_NC",
        "7": "J1_7_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "MIC_DATA", "2": "SEL", "3": "GND", "4": "CLK", "5": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "MIC_DATA", "2": "DATA"},
    "JP1": {"1": "GND", "2": "SEL", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Layer discipline: 3V3 is an F.Cu tree (left-edge spine + top rail + drops);
# GND is the poured plane on both layers; the two short signals stay on F.Cu
# except MIC_DATA, which ducks onto B.Cu to clear the 3V3 rail and the U1
# 3V3/SEL escapes on its way to the series resistor R1.
F = pcbnew.F_Cu
B = pcbnew.B_Cu


def px(ref, pad):
    return pcb.pad_xy(ref, pad)


# === 3V3 tree (F.Cu): left spine up from the plug, a top rail, and drops =====
pcb.track("3V3", [px("J1", "11"), px("J1", "12")], 0.5)
pcb.track("3V3", [px("J1", "11"), (102.0, 117.0), (102.0, 102.0)], 0.35)
pcb.track("3V3", [(102.0, 102.0), (112.0, 102.0)], 0.35)          # top rail
pcb.track("3V3", [(104.5, 102.0), px("C1", "1")], 0.3)            # C1 VDD
pcb.track("3V3", [(110.838, 102.0), px("U1", "5")], 0.3)          # U1 VDD
pcb.track("3V3", [(102.0, 113.5), (107.8, 113.5), px("JP1", "3")], 0.3)  # JP1

# === CLK (F.Cu): plug pin 5 straight up into U1.4 ===========================
pcb.track("CLK", [px("J1", "5"), (111.27, 106.0), (110.838, 105.2), px("U1", "4")], 0.25)

# === DATA (F.Cu): series resistor R1.2 down to plug pin 1 ====================
pcb.track("DATA", [px("R1", "2"), (114.7, 116.5), px("J1", "1")], 0.25)

# === SEL (F.Cu): U1.2 escapes left of the U1.3 GND pad, then to the jumper ==
pcb.track("SEL", [px("U1", "2"), (108.4, 105.2), (108.4, 109.8), (106.5, 109.8), px("JP1", "2")], 0.25)

# === MIC_DATA (B.Cu): U1.1 -> R1.1, hopping the 3V3 rail on the far layer ====
v_mda = pcb.via("MIC_DATA", 108.4, 103.696)
v_mdb = pcb.via("MIC_DATA", 115.6, 107.0)
pcb.track("MIC_DATA", [px("U1", "1"), (108.4, 103.696)], 0.25)
pcb.track("MIC_DATA", [v_mda, (108.4, 101.3), (115.6, 101.3), v_mdb], 0.25, B)
pcb.track("MIC_DATA", [v_mdb, px("R1", "1")], 0.25)

# === GND: stitch the SMD-only pads to the pours =============================
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 110.0, 109.5)], 0.3)
pcb.connect_pad("GND", "C1", "2", [(103.4, 105.775), pcb.via("GND", 103.4, 105.775)], 0.3)
pcb.connect_pad("GND", "JP1", "1", [pcb.via("GND", 105.2, 109.8)], 0.3)
pcb.track("GND", [px("J1", "9"), px("J1", "10")], 0.5)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-027 PDM MIC", 110.0, 114.5, 0.9)
pcb.silk("SPH0641LU4H-1", 110.0, 116.3, 0.8)
pcb.silk("PIN1", 118.5, 116.6, 0.8)
pcb.silk("AXS-027 rev0.1", 110.0, 108.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("1:DATA 3:CLK 5/11:GND 6/12:3V3", 110.0, 110.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
