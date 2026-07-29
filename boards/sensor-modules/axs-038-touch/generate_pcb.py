#!/usr/bin/env python3
"""Generate the AXS-038 TTP223 capacitive-touch module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug J1 on the bottom edge at rotation
  270 with its body flush to the edge and the mating pins overhanging the host.
- U1 (TTP223, SOT-23-6) sits in the middle. The sense chain (I input, C2 trim,
  J2 electrode attachment) is kept short and pushed to the top-left corner,
  away from the PMOD bus. The GND pours are pulled back from the J2 electrode
  pad and its TOUCH_PAD trace so the plane does not load the touch sensor.
- Mode straps JP1 (AHLB) / JP2 (TOG) on the right, series R1 into PMOD pin 1.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb, point  # noqa: E402

PROJECT = "axs-038-touch"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-038 TTP223 Capacitive Touch PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "TOUCH": "/TOUCH",
    "TOUCH_Q": "/TOUCH_Q",
    "TOUCH_PAD": "/TOUCH_PAD",
    "AHLB": "/AHLB",
    "TOG": "/TOG",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_3_NC": "unconnected-(J1-Pin_3-Pad3)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U1", "TTP223-BA6", 110.5, 108.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 108.0, 111.6, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "10pF C0G (DNP)", 107.6, 105.6, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 113.6, 113.0, 270)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP1", "AHLB MODE", 115.3, 109.5, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
        "JP2", "TOG MODE", 115.3, 106.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_1x01_P2.54mm_Vertical",
        "J2", "TOUCH PAD", 105.0, 103.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
TTP_DS = "https://www.tontek.com.tw/uploads/product/106/TTP223-BA6_V1.0_EN.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Tontek", "MPN": "TTP223-BA6", "Datasheet": TTP_DS,
           "Description": "Single-key capacitive touch detector, SOT-23-6"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM1885C1H100JA01D",
           "Description": "Sensitivity trim capacitor, 0-50 pF range; fit/adjust to tune (larger C = less sensitive)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven output line"},
    "JP1": {"Description": "Open (default) = output active-high; bridge to 3V3 = active-low"},
    "JP2": {"Description": "Open (default) = momentary output; bridge to 3V3 = toggle (latch) mode"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 1x1 2.54 mm pin header",
           "Description": "Touch-electrode attachment point (wire, foil, or PCB pad)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
# TTP223 SOT-23-6: 1=Q, 2=VSS(GND), 3=I(TOUCH_PAD), 4=AHLB, 5=VDD(3V3), 6=TOG.
pcb.connect({
    "J1": {
        "1": "TOUCH", "3": "J1_3_NC", "5": "J1_5_NC", "7": "J1_7_NC",
        "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "U1": {"1": "TOUCH_Q", "2": "GND", "3": "TOUCH_PAD", "4": "AHLB",
           "5": "3V3", "6": "TOG"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "TOUCH_PAD", "2": "GND"},
    "R1": {"1": "TOUCH_Q", "2": "TOUCH"},
    "JP1": {"1": "AHLB", "2": "3V3"},
    "JP2": {"1": "TOG", "2": "3V3"},
    "J2": {"1": "TOUCH_PAD"},
})

pcb.outline()
pcb.gnd_zones()

# Keep the GND pours clear of the J2 touch electrode (both layers) so the
# ground plane does not load / desensitise the capacitive sense node.
keepout = pcbnew.ZONE(pcb.board)
keepout.SetIsRuleArea(True)
keepout.SetDoNotAllowZoneFills(True)
keepout.SetDoNotAllowTracks(False)
keepout.SetDoNotAllowVias(False)
keepout.SetDoNotAllowPads(False)
_ls = pcbnew.LSET()
_ls.AddLayer(pcbnew.F_Cu)
_ls.AddLayer(pcbnew.B_Cu)
keepout.SetLayerSet(_ls)
_ko = keepout.Outline()
_ko.NewOutline()
for _x, _y in [(100.4, 100.4), (107.0, 100.4), (107.0, 104.7), (100.4, 104.7)]:
    _ko.Append(point(_x, _y))
pcb.board.Add(keepout)

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# TOUCH_PAD sense node (F.Cu, short): electrode J2 -> trim C2 -> U1 I input.
pcb.track("TOUCH_PAD", [pcb.pad_xy("J2", "1"), pcb.pad_xy("C2", "1"),
                        (107.6, 109.4), pcb.pad_xy("U1", "3")], 0.25)

# Mode straps on the right: TOG high, AHLB low - no crossing.
pcb.track("TOG", [pcb.pad_xy("U1", "6"), pcb.pad_xy("JP2", "1")], 0.25)
pcb.track("AHLB", [pcb.pad_xy("U1", "4"), pcb.pad_xy("JP1", "1")], 0.25)

# 3V3: spine on the right ties the two jumper 3V3 pads and U1 VDD; a B.Cu
# perimeter jump brings the PMOD 3V3 / C1 group across without crossing
# the TOUCH_Q link.
pcb.track("3V3", [pcb.pad_xy("JP2", "2"), pcb.pad_xy("JP1", "2"), (115.95, 110.5)], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "5"), (115.95, 108.0)], 0.3)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (103.65, 113.0), (107.225, 113.0),
                  pcb.pad_xy("C1", "1")], 0.35)
v3_a = pcb.via("3V3", 107.225, 111.6)
v3_b = pcb.via("3V3", 116.5, 110.5)
pcb.track("3V3", [v3_a, (107.225, 116.0), (116.5, 116.0), v3_b], 0.35, B)
pcb.track("3V3", [v3_b, (115.95, 110.5)], 0.3)

# TOUCH_Q feedback (B.Cu): U1 Q -> series R1, clear of the right-side straps.
qv_a = pcb.via("TOUCH_Q", pcb.pad_xy("U1", "1")[0], pcb.pad_xy("U1", "1")[1])
qv_b = pcb.via("TOUCH_Q", pcb.pad_xy("R1", "1")[0], pcb.pad_xy("R1", "1")[1])
pcb.track("TOUCH_Q", [qv_a, qv_b], 0.25, B)

# TOUCH: series R1 -> PMOD pin 1.
pcb.track("TOUCH", [pcb.pad_xy("R1", "2"), pcb.pad_xy("J1", "1")], 0.25)

# GND: pours carry the plane; stitch the SMD-only GND pads through vias.
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 108.6, 108.0)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 108.775, 110.6)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 107.6, 104.1)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-038 TOUCH", 110.0, 116.0, 0.8)
pcb.silk("PIN1", 118.4, 116.6, 0.8)
pcb.silk("PAD", 105.0, 105.6, 0.8)
pcb.silk("AXS-038 rev0.1", 110.0, 108.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("TTP223 touch", 110.0, 110.2, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
