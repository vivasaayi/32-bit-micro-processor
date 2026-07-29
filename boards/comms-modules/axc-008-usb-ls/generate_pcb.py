#!/usr/bin/env python3
"""Generate the AXC-008 USB low-speed soft-host lab PCB (55 x 35 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Larger 55 x 35 mm frame (100,100)-(155,135): the horizontal USB-A receptacle
  and the 5.08 mm terminal block do not fit the 20x25 module default.
- PMOD plug J1 on the bottom edge (rotation 270, body flush) carries 3.3 V
  logic only: DM_HOST/DP_HOST (post-68R), GND and 3V3. No USB power crosses it.
- USB-A receptacle J2 on the top edge, opening facing out. The device data
  pins drop straight down: USB_DM/USB_DP hop to the ESD array U1, the 15k host
  pull-downs (R3/R4) and the 68R series elements (R1/R2), then to the PMOD.
- D+/D- kept as a short, length-matched pair from J2 through U1 to R1/R2.
- VBUS island lives on the left/top: J2 VBUS -> C1/C2 -> U1 VBUS clamp, fed
  from the external 5 V terminal J3 (right edge) through the R5 0R link. The
  5 V / VBUS copper never touches the PMOD side.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-008-usb-ls"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-008 USB Low-Speed Soft-Host Lab PMOD Module",
    rev="0.1-layout",
    size=(60.0, 48.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "DM_HOST": "/DM_HOST",
    "DP_HOST": "/DP_HOST",
    "USB_DM": "/USB_DM",
    "USB_DP": "/USB_DP",
    "EXT_5V": "/EXT_5V",
    "VBUS": "/VBUS",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
# Frame (100,100)-(160,148). USB-A cage flush to the top edge (rot 180, opening
# facing out); PMOD plug flush to the bottom edge (rot 270); external-5V block
# on the right edge; data path and VBUS island in the middle band.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 128.0, 141.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_USB", "USB_A_Molex_67643_Horizontal",
        "J2", "USB-A", 131.0, 115.95, 180, hide_reference=False, silk_to_fab=True)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U1", "USBLC6-2SC6", 126.5, 124.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "15k", 130.5, 127.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "15k", 121.5, 127.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "68R", 129.0, 133.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "68R", 123.0, 133.0, 270)
# VBUS island: caps as vertical stubs (VBUS pin up to the bus, GND pin down to
# the pour); R5 0R link feeds the bus from the external-5V terminal J3.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 133.0, 120.7, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 136.5, 120.3, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "0R", 140.0, 119.0, 180)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 5V IN", 153.0, 124.0, 180, silk_to_fab=True)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Molex", "MPN": "67643-2910",
           "Datasheet": "https://www.molex.com/en-us/products/part-detail/676432910",
           "Description": "USB-A receptacle, THT horizontal, for the low-speed device under test"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for device VBUS: 1 +5V, 2 GND (common with PMOD GND)"},
    "U1": {"Manufacturer": "STMicroelectronics", "MPN": "USBLC6-2SC6",
           "Datasheet": "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
           "Description": "USB ESD protection array on D+/D-"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0768RL", "Datasheet": YAGEO,
           "Description": "D- series element (bidirectional; sets source impedance both ways)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0768RL", "Datasheet": YAGEO,
           "Description": "D+ series element"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0715KL", "Datasheet": YAGEO,
           "Description": "Host-side D- idle pull-down (USB LS: device's 1.5k on D- wins at attach)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0715KL", "Datasheet": YAGEO,
           "Description": "Host-side D+ idle pull-down"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603JR-070RL", "Datasheet": YAGEO,
           "Description": "VBUS link (placeholder for a 200 mA polyfuse - none verified in stock libs)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VBUS HF decoupling at the socket"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "VBUS bulk for device inrush"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header pad numbers (extracted from the exported netlist):
# PMOD 1->pad1, 2->pad3, 5->pad9, 6->pad11, 11->pad10, 12->pad12.
pcb.connect({
    "J1": {
        "1": "DM_HOST", "3": "DP_HOST", "9": "GND", "11": "3V3",
        "10": "GND", "12": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "5": "J1_5_NC",
        "6": "J1_6_NC", "7": "J1_7_NC", "8": "J1_8_NC",
    },
    "J2": {"1": "VBUS", "2": "USB_DM", "3": "USB_DP", "4": "GND", "SH": "GND"},
    "U1": {"1": "USB_DM", "2": "GND", "3": "USB_DP", "4": "USB_DP", "5": "VBUS", "6": "USB_DM"},
    "J3": {"1": "EXT_5V", "2": "GND"},
    "R1": {"1": "USB_DM", "2": "DM_HOST"},
    "R2": {"1": "USB_DP", "2": "DP_HOST"},
    "R3": {"1": "USB_DM", "2": "GND"},
    "R4": {"1": "USB_DP", "2": "GND"},
    "R5": {"1": "EXT_5V", "2": "VBUS"},
    "C1": {"1": "VBUS", "2": "GND"},
    "C2": {"1": "VBUS", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: PMOD only (logic rail). Bridge the two connector pads.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# USB_DM (right channel): J2 D- -> U1 IO1 (pins 6 & 1) -> 15k pull-down (R3)
# -> 68R series (R1). The two U1 IO1 pins bridge on B.Cu under the package.
pcb.track("USB_DM", [pcb.pad_xy("J2", "2"), (128.5, 119.0), (129.0, 120.5),
                     (129.0, 123.05), pcb.pad_xy("U1", "6")], 0.3)
dm_l = pcb.via("USB_DM", 125.362, 122.1)
dm_r = pcb.via("USB_DM", 127.638, 122.1)
pcb.track("USB_DM", [pcb.pad_xy("U1", "1"), dm_l], 0.25)
pcb.track("USB_DM", [pcb.pad_xy("U1", "6"), dm_r], 0.25)
pcb.track("USB_DM", [dm_l, dm_r], 0.25, B)
pcb.track("USB_DM", [pcb.pad_xy("U1", "6"), (129.0, 123.05), (129.0, 132.175),
                     pcb.pad_xy("R1", "1")], 0.3)
pcb.track("USB_DM", [(129.0, 127.825), pcb.pad_xy("R3", "1")], 0.25)

# USB_DP (left channel): J2 D+ -> left spine -> U1 IO2 (pins 3 & 4) -> 15k (R4)
# -> 68R series (R2). U1 IO2 pins bridge on B.Cu under the package.
pcb.track("USB_DP", [pcb.pad_xy("J2", "3"), (126.5, 118.0), (123.0, 120.0),
                     (123.0, 132.175), pcb.pad_xy("R2", "1")], 0.3)
pcb.track("USB_DP", [(123.0, 124.95), pcb.pad_xy("U1", "3")], 0.25)
pcb.track("USB_DP", [(123.0, 127.825), pcb.pad_xy("R4", "1")], 0.25)
dp_l = pcb.via("USB_DP", 125.362, 125.9)
dp_r = pcb.via("USB_DP", 127.638, 125.9)
pcb.track("USB_DP", [pcb.pad_xy("U1", "3"), dp_l], 0.25)
pcb.track("USB_DP", [pcb.pad_xy("U1", "4"), dp_r], 0.25)
pcb.track("USB_DP", [dp_l, dp_r], 0.25, B)

# DM_HOST / DP_HOST: post-68R logic to the PMOD (3.3 V side only).
pcb.track("DM_HOST", [pcb.pad_xy("R1", "2"), (129.0, 138.0), (128.0, 139.5),
                      pcb.pad_xy("J1", "1")], 0.3)
pcb.track("DP_HOST", [pcb.pad_xy("R2", "2"), (123.0, 138.0), (125.46, 139.5),
                      pcb.pad_xy("J1", "3")], 0.3)

# VBUS island (right, isolated from the PMOD). A short F.Cu bus at y=118 runs
# east from the J2 VBUS pin across the open copper under the receptacle shell;
# C1 and C2 hang down off it as stubs (VBUS pin up, GND pin down to the pour)
# and the R5 0R link feeds the bus from the external-5V terminal J3. The U1
# VBUS clamp taps in on a B.Cu duck that slips east of the USB_DM trunk
# (x=129) and rises back to the bus, so no VBUS copper meets the DM channel or
# a GND pad.
BUS_Y = 118.0
pcb.track("VBUS", [pcb.pad_xy("J2", "1"), (131.0, BUS_Y), (139.175, BUS_Y)], 0.5)
pcb.track("VBUS", [(133.0, BUS_Y), pcb.pad_xy("C1", "1")], 0.4)
pcb.track("VBUS", [(136.5, BUS_Y), pcb.pad_xy("C2", "1")], 0.4)
pcb.track("VBUS", [pcb.pad_xy("R5", "2"), (139.175, BUS_Y)], 0.4)
vb_u = pcb.via("VBUS", 128.3, 124.0)
vb_bus = pcb.via("VBUS", 132.0, BUS_Y + 0.6)
pcb.track("VBUS", [pcb.pad_xy("U1", "5"), vb_u], 0.3)
pcb.track("VBUS", [vb_u, (132.0, 124.0), vb_bus], 0.3, B)
pcb.track("VBUS", [vb_bus, (132.0, BUS_Y)], 0.3)

# EXT_5V: terminal block J3.1 -> R5. Runs along y=119, east of the VBUS bus and
# clear of the J3 GND pad (x=147.92).
pcb.track("EXT_5V", [pcb.pad_xy("R5", "1"), (153.0, 119.0), pcb.pad_xy("J3", "1")], 0.5)

# GND: pours on both layers carry the plane; stitch SMD-only pads with vias.
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 124.4, 124.0)], 0.3)
pcb.connect_pad("GND", "R3", "2", [pcb.via("GND", 130.5, 125.2)], 0.3)
pcb.connect_pad("GND", "R4", "2", [pcb.via("GND", 121.5, 125.2)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 133.0, 122.5)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 136.5, 122.2)], 0.3)

# Extra stitch vias tie the two GND pours together across open copper.
for sx, sy in [(106.0, 106.0), (106.0, 124.0), (106.0, 144.0),
               (114.0, 106.0), (156.0, 106.0), (157.0, 130.0),
               (140.0, 145.0), (118.0, 124.0)]:
    pcb.via("GND", sx, sy)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXC-008 USB LS SOFT-HOST", 130.0, 137.5, 1.0)
pcb.silk("D-  D+  (68R series)", 126.0, 130.0, 0.8)
pcb.silk("EXT 5V -> VBUS ONLY", 145.0, 118.0, 0.8)
pcb.silk("PMOD: 3V3 LOGIC ONLY", 118.0, 138.0, 0.8)
pcb.silk("AXC-008 rev0.1", 130.0, 108.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
