#!/usr/bin/env python3
"""Generate the AXL-005 5V Arduino-kit module adapter PCB (84 x 66 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
-------------
This is a classroom adapter, not a tiny sensor tile, so it uses a larger frame
(84 x 66 mm) than the family default. Two power domains are deliberately kept on
opposite sides of the board:

  * 3V3 / PMOD-logic domain on the LEFT: the PMOD plug J1 sits on the bottom
    edge (rotation 270) shifted left so its 3V3/GND/CH pads land under the left
    half; a left vertical 3V3 rail feeds the LVC receive gates and their pull-ups.
  * 5V / kit-module domain on the RIGHT: the EXT_5V screw terminal J6, the four
    S/V/G sockets J2-J5, the AHCT drive gates and their supply all live on the
    right, fed by a right-side EXT_5V rail. 5V never touches the PMOD plug.

Four identical channel bands stack vertically (baselines y = 110/123/136/149).
Each band flows: PMOD CHn (left) -> AHCT drive gate Un + LVC receive gate U(n+4)
in the middle -> S/V/G socket J(n+1) on the right, with the direction jumper JPn
selecting exactly one active gate. GND is poured on both layers; every SMD ground
pad is stitched to the pour through a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-005-arduino"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-005 5V Arduino-Kit Module Adapter PMOD",
    rev="0.1-layout",
    size=(84.0, 66.0),
)

# --- nets -----------------------------------------------------------------
nets = {
    "3V3": "/3V3",
    "GND": "/GND",
    "EXT_5V": "/EXT_5V",
}
for ch in range(1, 5):
    nets[f"CH{ch}"] = f"/CH{ch}"
    nets[f"CH{ch}_RX"] = f"/CH{ch}_RX"
    nets[f"S{ch}"] = f"/S{ch}"
    nets[f"DIR{ch}_TX"] = f"/DIR{ch}_TX"
    nets[f"DIR{ch}_RX"] = f"/DIR{ch}_RX"
for pad in (2, 4, 6, 8):
    nets[f"J1_{pad}_NC"] = f"unconnected-(J1-Pin_{pad}-Pad{pad})"
pcb.add_nets(nets)

# --- placement ------------------------------------------------------------
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
C0805 = ("Capacitor_SMD", "C_0805_2012Metric")
SOT = ("Package_TO_SOT_SMD", "SOT-23-5")
SJ3 = ("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm")

# PMOD plug: bottom edge, rotation 270, shifted left (3V3/GND land far-left).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.0, 159.42, 270, hide_reference=False,
        silk_to_fab=True)

# 5V entry (top-right corner) + bulk caps.
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J6", "EXT 5V IN", 163.0, 105.0, 0)
pcb.add(*C0805, "C9", "10uF 10V X5R", 157.0, 112.0, 0)
pcb.add(*C0805, "C10", "10uF 10V X5R", 108.0, 154.0, 90)

BASE_Y = {1: 108.0, 2: 121.0, 3: 134.0, 4: 147.0}
for ch, y in BASE_Y.items():
    # AHCT drive gate (3.3->5): in(2) left = CHn, out(4) right = Sn, VCC(5)=EXT_5V.
    pcb.add(*SOT, f"U{ch}", "74AHCT1G125", 136.0, y, 0)
    # LVC receive gate (5->3.3), rotated 180 so in(2)=Sn faces the AHCT/socket
    # (right) and out(4)=CHn_RX faces the 100R/PMOD (left).
    pcb.add(*SOT, f"U{ch + 4}", "SN74LVC1G125", 121.0, y, 180)
    # Direction jumper below the gate pair.
    pcb.add(*SJ3, f"JP{ch}", f"CH{ch} DIR", 128.0, y + 6.0, 0,
            hide_reference=False)
    # S/V/G socket at the right edge (5V domain).
    pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x03_P2.54mm_Vertical",
            f"J{ch + 1}", f"CH{ch} S/V/G", 150.0, y - 2.54, 0)
    # 100R series on the module-driven receive path (CHn_RX -> CHn).
    pcb.add(*R0603, f"R{ch}", "100R", 114.0, y, 0)
    # 10k AHCT ~OE pull-up to EXT_5V.
    pcb.add(*R0603, f"R{ch + 4}", "10k", 141.0, y + 6.0, 0)
    # 10k LVC ~OE pull-up to 3V3.
    pcb.add(*R0603, f"R{ch + 8}", "10k", 116.0, y + 6.0, 0)
    # 100k socket idle pull-down (Sn -> GND).
    pcb.add(*R0603, f"R{ch + 12}", "100k", 155.0, y, 0)
    # AHCT decoupling (EXT_5V).
    pcb.add(*C0603, f"C{ch}", "100nF 16V X7R", 141.0, y - 4.5, 0)
    # LVC decoupling (3V3).
    pcb.add(*C0603, f"C{ch + 4}", "100nF 16V X7R", 116.0, y - 4.5, 0)

# --- procurement fields (mirror the schematic for parity) -----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AHCT_DS = "https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf"
LVC_DS = "https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf"

fields = {
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J6": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 5 V for the kit modules and AHCT gates: 1 +5V, 2 GND"},
    "C9": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "EXT_5V bulk at the screw terminal"},
    "C10": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
            "Description": "3V3 bulk at the PMOD plug"},
}
for ch in range(1, 5):
    fields[f"U{ch}"] = {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT1G125DBVR",
                        "Datasheet": AHCT_DS,
                        "Description": f"CH{ch} drive gate 3.3->5 V (VCC 5 V, TTL-compatible input)"}
    fields[f"U{ch + 4}"] = {"Manufacturer": "Texas Instruments", "MPN": "SN74LVC1G125DBVR",
                            "Datasheet": LVC_DS,
                            "Description": f"CH{ch} receive gate 5->3.3 V (VCC 3.3 V, 5 V-tolerant input)"}
    fields[f"J{ch + 1}"] = {"Manufacturer": "generic", "MPN": "TBD: 1x3 female socket 2.54 mm",
                            "Description": f"Arduino-kit module socket CH{ch}: 1 S(ignal), 2 V(+5V), 3 G(round)"}
    fields[f"JP{ch}"] = {"Description": f"CH{ch} direction: 1-2 (default) input 5->3.3, 2-3 output 3.3->5"}
    fields[f"R{ch}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
                        "Description": f"Series protection on the module-driven CH{ch} receive path"}
    fields[f"R{ch + 4}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
                            "Description": f"CH{ch} AHCT ~OE pull-up: drive gate disabled unless JP{ch} bridges 2-3"}
    fields[f"R{ch + 8}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
                            "Description": f"CH{ch} LVC ~OE pull-up: receive gate disabled unless JP{ch} bridges 1-2"}
    fields[f"R{ch + 12}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
                             "Description": f"CH{ch} socket idle pull-down (defined level with no module fitted)"}
    fields[f"C{ch}"] = {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
                        "Description": f"U{ch} (AHCT) decoupling"}
    fields[f"C{ch + 4}"] = {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
                            "Description": f"U{ch + 4} (LVC) decoupling"}
pcb.set_fields(fields)

# --- pad nets -------------------------------------------------------------
conn = {
    "J1": {
        "1": "CH1", "3": "CH2", "5": "CH3", "7": "CH4", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "J6": {"1": "EXT_5V", "2": "GND"},
    "C9": {"1": "EXT_5V", "2": "GND"},
    "C10": {"1": "3V3", "2": "GND"},
}
for ch in range(1, 5):
    conn[f"U{ch}"] = {"1": f"DIR{ch}_TX", "2": f"CH{ch}", "3": "GND",
                      "4": f"S{ch}", "5": "EXT_5V"}
    conn[f"U{ch + 4}"] = {"1": f"DIR{ch}_RX", "2": f"S{ch}", "3": "GND",
                          "4": f"CH{ch}_RX", "5": "3V3"}
    conn[f"JP{ch}"] = {"1": f"DIR{ch}_RX", "2": "GND", "3": f"DIR{ch}_TX"}
    conn[f"J{ch + 1}"] = {"1": f"S{ch}", "2": "EXT_5V", "3": "GND"}
    conn[f"R{ch}"] = {"1": f"CH{ch}_RX", "2": f"CH{ch}"}
    conn[f"R{ch + 4}"] = {"1": "EXT_5V", "2": f"DIR{ch}_TX"}
    conn[f"R{ch + 8}"] = {"1": "3V3", "2": f"DIR{ch}_RX"}
    conn[f"R{ch + 12}"] = {"1": f"S{ch}", "2": "GND"}
    conn[f"C{ch}"] = {"1": "EXT_5V", "2": "GND"}
    conn[f"C{ch + 4}"] = {"1": "3V3", "2": "GND"}
pcb.connect(conn)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.save()
