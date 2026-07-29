#!/usr/bin/env python3
"""Generate the AXS-029 stereo ICS-43434 I2S microphone-pair PCB (20 x 80 mm).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Tall 20 x 80 mm frame so the two microphones sit far apart for stereo
  separation: U1 (left slot, WS-low) near the top edge, U2 (right slot,
  WS-high) two thirds of the way down; ~40 mm acoustic baseline.
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge
  exactly like axs-007.
- Shared I2S bus (WS/SCK) runs as a vertical spine from the connector up to
  both mics; both SD pins meet on MIC_SD into R1, then SD/R2 pull-down near
  the plug. GND pours on both layers carry GND; SMD-only pads stitch via vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-029-stereo-mics"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-029 Stereo ICS-43434 I2S Microphone-Pair PMOD Module",
    rev="0.1-layout",
    size=(20.0, 80.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "WS": "/WS",
    "SCK": "/SCK",
    "SD": "/SD",
    "MIC_SD": "/MIC_SD",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
ICS = "https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf"

pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 173.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Sensor_Audio", "InvenSense_ICS-43434-6_3.5x2.65mm",
        "U1", "ICS-43434", 110.0, 112.0, 180)
pcb.add("Sensor_Audio", "InvenSense_ICS-43434-6_3.5x2.65mm",
        "U2", "ICS-43434", 110.0, 150.0, 180)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 105.0, 118.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 105.0, 156.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 108.5, 164.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100k", 113.0, 164.0, 0)

YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434", "Datasheet": ICS,
           "Description": "24-bit I2S digital MEMS microphone, left slot (LR=GND)"},
    "U2": {"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434", "Datasheet": ICS,
           "Description": "24-bit I2S digital MEMS microphone, right slot (LR=VDD)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the shared microphone-driven data line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
           "Description": "SD idle pull-down: the tri-stated bus reads 0 outside both slots"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling close to U1"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD decoupling close to U2"},
})

# --- pad nets --------------------------------------------------------------
# ICS-43434 pads: 1 WS, 2 LR, 3 GND(EP), 4 SCK, 5 VDD, 6 SD.
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "WS", "5": "SD", "7": "SCK", "9": "GND", "11": "3V3",
        "10": "GND", "12": "3V3",
        "2": "J1_2_NC", "3": "J1_3_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
    },
    "U1": {"1": "WS", "2": "GND", "3": "GND", "4": "SCK", "5": "3V3", "6": "MIC_SD"},
    "U2": {"1": "WS", "2": "3V3", "3": "GND", "4": "SCK", "5": "3V3", "6": "MIC_SD"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "MIC_SD", "2": "SD"},
    "R2": {"1": "SD", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Both mics share one orientation, so every bus pad sits at the same x on U1
# and U2. U2 (bottom) pads face the connector and are tapped from below on
# F.Cu; the runs continuing up to U1 (top) ride B.Cu to duck under the mic
# bodies, resurfacing with short F.Cu stubs at U1's pads.
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# ---- SD: J1.5 -> R2 -> R1 (short, bottom) ----
pcb.track("SD", [pcb.pad_xy("J1", "5"), (111.27, 167.5), (112.175, 167.5),
                 pcb.pad_xy("R2", "1")], 0.25)
pcb.track("SD", [pcb.pad_xy("R1", "2"), pcb.pad_xy("R2", "1")], 0.25)

# ---- 3V3: left corridor feeds the plug, both caps, and both mics ----
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.5, 171.0), (102.5, 119.0)], 0.4)
pcb.track("3V3", [(102.5, 156.775), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(102.5, 118.775), pcb.pad_xy("C1", "1")], 0.35)
# U2 3V3: pin5 from below, pin2 (LR) via a short B.Cu jumper off pin5.
pcb.track("3V3", [(102.5, 153.5), (109.1, 153.5), pcb.pad_xy("U2", "5")], 0.3)
v_u2_5 = pcb.via("3V3", 109.1, 151.364)
v_u2_2 = pcb.via("3V3", 110.9, 150.542)
pcb.track("3V3", [v_u2_5, v_u2_2], 0.3, B)
# U1 3V3: pin5 from the corridor, approached from below-left.
pcb.track("3V3", [(102.5, 119.0), (104.0, 116.5), (107.0, 114.2),
                  pcb.pad_xy("U1", "5")], 0.35)

# ---- WS: right corridor -> U2.1 (below) and B.Cu up to U1.1 ----
pcb.track("WS", [pcb.pad_xy("J1", "1"), (116.35, 168.0)], 0.25)
pcb.track("WS", [(116.35, 168.0), (114.0, 158.0), (111.6, 153.5), (110.9, 153.5),
                 pcb.pad_xy("U2", "1")], 0.25)
ws_via_lo = pcb.via("WS", 116.35, 168.0)
ws_via_hi = pcb.via("WS", 112.0, 116.0)
pcb.track("WS", [ws_via_lo, (117.0, 158.0), (117.0, 120.0), (112.0, 116.0)], 0.25, B)
pcb.track("WS", [ws_via_hi, (110.9, 114.6), pcb.pad_xy("U1", "1")], 0.25)

# ---- SCK: J1.7 -> around R1 to U2.4 (left) and B.Cu up to U1.4 ----
pcb.track("SCK", [pcb.pad_xy("J1", "7"), (108.73, 169.0)], 0.25)
sck_via_lo = pcb.via("SCK", 108.73, 169.0)
sck_via_hi = pcb.via("SCK", 106.5, 113.0)
sck_via_u2 = pcb.via("SCK", 106.5, 150.542)
# B.Cu trunk from the plug up the left of both bodies to U1's stub.
pcb.track("SCK", [sck_via_lo, (103.3, 167.0), (103.3, 118.0), (106.5, 113.0)], 0.25, B)
# B.Cu branch across to U2.4, then resurface on F.Cu.
pcb.track("SCK", [(103.3, 150.542), (106.5, 150.542)], 0.25, B)
pcb.track("SCK", [sck_via_u2, pcb.pad_xy("U2", "4")], 0.25)
pcb.track("SCK", [sck_via_hi, (107.5, 112.542), pcb.pad_xy("U1", "4")], 0.25)

# ---- MIC_SD: R1.1 -> U2.6 (below) and B.Cu up to U1.6 ----
pcb.track("MIC_SD", [pcb.pad_xy("R1", "1"), (108.5, 160.0), (110.0, 157.0),
                     pcb.pad_xy("U2", "6")], 0.25)
msd_via_lo = pcb.via("MIC_SD", 108.5, 160.0)
msd_via_hi = pcb.via("MIC_SD", 108.5, 116.0)
pcb.track("MIC_SD", [msd_via_lo, (108.5, 116.0)], 0.25, B)
pcb.track("MIC_SD", [msd_via_hi, (109.4, 114.6), pcb.pad_xy("U1", "6")], 0.25)

# ---- GND stitching (SMD pads to the pours) ----
pcb.connect_pad("GND", "U1", "3", [(107.5, 111.290), pcb.via("GND", 107.5, 111.290)], 0.25)
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 110.9, 112.542)], 0.25)
pcb.connect_pad("GND", "U2", "3", [(107.5, 149.290), pcb.via("GND", 107.5, 149.290)], 0.25)
pcb.connect_pad("GND", "C1", "2", [(106.3, 117.225), pcb.via("GND", 106.3, 117.225)], 0.25)
pcb.connect_pad("GND", "C2", "2", [(104.0, 155.225), pcb.via("GND", 104.0, 155.225)], 0.25)
pcb.connect_pad("GND", "R2", "2", [(113.825, 167.5), pcb.via("GND", 113.825, 167.5)], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-029 STEREO MICS", 110.0, 133.0, 0.9)
pcb.silk("L", 110.0, 106.5, 1.2)
pcb.silk("R", 110.0, 145.0, 1.2)
pcb.silk("PIN1", 118.6, 171.0, 0.8)
pcb.silk("AXS-029 rev0.1 I2S", 110.0, 128.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("1WS 3SD 4SCK 6+12 3V3", 110.0, 130.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
