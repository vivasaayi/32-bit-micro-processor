#!/usr/bin/env python3
"""Generate the AXC-007 CP2102N USB-UART console PMOD module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (comms line rules; the PMOD plug carries 3.3 V logic only, the
USB-C receptacle and its VBUS live on their own top-edge corner and never touch
the PMOD 3V3 rail):
- Frame 100,100..144,152 (44 x 52 mm). PMOD plug J1 on the bottom edge at
  rotation 270, body flush to the edge (like axs-007), mating pins overhanging.
- USB-C receptacle J2 on the top edge (rotation 180 so the plug inserts from
  the -y board edge). CP2102N U1 (QFN-28) sits in the middle rotated 180 so its
  UART pins (23-26) fan straight south to the PMOD while D+/D-/VBUS/VDD escape
  the top and right edges toward the USB-C connector.
- U2 (USBLC6 ESD array) sits between the USB-C D+/D- pads and U1. VBUS bulk /
  HF caps on the right, VDD caps by U1 pin 6, CC pull-downs under the connector,
  the two 100R series resistors between U1 and the PMOD.
- GND pours on both layers carry GND; every SMD-only GND pad stitches to the
  pour through a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-007-console"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-007 CP2102N USB-UART Console PMOD Module",
    rev="0.1-layout",
    size=(44.0, 52.0),
)

# --- nets ------------------------------------------------------------------
pcb.add_nets({
    "V3V3": "/3V3",
    "GND": "/GND",
    "CC1": "/CC1",
    "CC2": "/CC2",
    "CP_RST_N": "/CP_RST_N",
    "CP_RTS": "/CP_RTS",
    "CP_TXD": "/CP_TXD",
    "CP_VDD": "/CP_VDD",
    "CTS": "/CTS",
    "RTS": "/RTS",
    "RXD": "/RXD",
    "TXD": "/TXD",
    "USB_DM": "/USB_DM",
    "USB_DP": "/USB_DP",
    "VBUS": "/VBUS",
    # single-node no-connect nets (kept so schematic parity is exact)
    "J1_2": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8": "unconnected-(J1-Pin_8-Pad8)",
    "J2_A8": "unconnected-(J2-SBU1-PadA8)",
    "J2_B8": "unconnected-(J2-SBU2-PadB8)",
    "U1_1": "unconnected-(U1-~{DCD}-Pad1)",
    "U1_2": "unconnected-(U1-~{RI}{slash}CLK-Pad2)",
    "U1_10": "unconnected-(U1-NC-Pad10)",
    "U1_11": "unconnected-(U1-~{SUSPEND}-Pad11)",
    "U1_12": "unconnected-(U1-SUSPEND-Pad12)",
    "U1_13": "unconnected-(U1-CHREN-Pad13)",
    "U1_14": "unconnected-(U1-CHR1-Pad14)",
    "U1_15": "unconnected-(U1-CHR0-Pad15)",
    "U1_16": "unconnected-(U1-~{WAKEUP}{slash}GPIO.3-Pad16)",
    "U1_17": "unconnected-(U1-RS485{slash}GPIO.2-Pad17)",
    "U1_18": "unconnected-(U1-~{RXT}{slash}GPIO.1-Pad18)",
    "U1_19": "unconnected-(U1-~{TXT}{slash}GPIO.0-Pad19)",
    "U1_20": "unconnected-(U1-GPIO.6-Pad20)",
    "U1_21": "unconnected-(U1-GPIO.5-Pad21)",
    "U1_22": "unconnected-(U1-GPIO.4-Pad22)",
    "U1_27": "unconnected-(U1-~{DSR}-Pad27)",
    "U1_28": "unconnected-(U1-~{DTR}-Pad28)",
})

# --- placement -------------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 124.35, 145.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Connector_USB",
        "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        "J2", "USB4105-GF-A-120", 122.0, 103.675, 180, silk_to_fab=True)
pcb.add("Package_DFN_QFN", "QFN-28-1EP_5x5mm_P0.5mm_EP3.35x3.35mm",
        "U1", "CP2102N-A02-GQFN28", 116.0, 126.0, 180)
pcb.add("Package_TO_SOT_SMD", "SOT-23-6", "U2", "USBLC6-2SC6", 121.0, 114.2, 0)

# CC pull-downs, flanking the connector (just below the connector body edge)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "5.1k", 124.5, 109.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "5.1k", 117.5, 109.5, 0)
# VBUS decoupling (right of the ESD array)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 128.0, 111.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 128.0, 115.0, 0)
# VDD decoupling (far-right column) + ~RST pull-up
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 135.0, 111.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C4", "10uF 10V X5R", 135.0, 115.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 132.0, 119.0, 0)
# UART series protection resistors (rot 270: pad1=CP side north, pad2=host side
# south) placed so each host-side output drops straight into its PMOD pad.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 119.27, 135.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 124.35, 135.0, 270)

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "GCT", "MPN": "USB4105-GF-A-120",
           "Datasheet": "https://gct.co/files/drawings/usb4105.pdf",
           "Description": "USB-C receptacle, USB 2.0, 16 pins (UFP, 5.1k CC pull-downs)"},
    "U1": {"Manufacturer": "Silicon Labs", "MPN": "CP2102N-A02-GQFN28",
           "Datasheet": "https://www.silabs.com/documents/public/data-sheets/cp2102n-datasheet.pdf",
           "Description": "USB 2.0 full-speed to UART bridge, QFN-28 (no VIO pin: I/O at internal VDD 3.3 V)"},
    "U2": {"Manufacturer": "STMicroelectronics", "MPN": "USBLC6-2SC6",
           "Datasheet": "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
           "Description": "USB 2.0 ESD protection array on D+/D-"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-075K1L", "Datasheet": YAGEO,
           "Description": "CC1 pull-down: UFP, advertises default USB power sink"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-075K1L", "Datasheet": YAGEO,
           "Description": "CC2 pull-down (both orientations)"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~RST pull-up to CP2102N VDD (belt-and-braces over the internal pull-up)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven data line (CP TXD -> host RXD)"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven flow line (CP ~RTS -> host CTS)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VREGIN/VBUS HF decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "VREGIN bulk (>=4.7uF per datasheet)"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VDD HF decoupling"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "VDD bulk (>=4.7uF per datasheet)"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header pad numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CTS", "3": "TXD", "5": "RXD", "7": "RTS", "9": "GND", "11": "V3V3",
        "2": "J1_2", "4": "J1_4", "6": "J1_6", "8": "J1_8",
        "10": "GND", "12": "V3V3",
    },
    "J2": {
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "SH": "GND",
        "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
        "A5": "CC1", "B5": "CC2",
        "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
        "A8": "J2_A8", "B8": "J2_B8",
    },
    # CP2102N QFN-28-1EP: 3 GND, 4 D+, 5 D-, 6 VDD, 7 VREGIN, 8 VBUS, 9 ~RST,
    # 23 ~CTS, 24 ~RTS, 25 RXD, 26 TXD, 29 EP=GND. All others no-connect.
    "U1": {
        "3": "GND", "4": "USB_DP", "5": "USB_DM", "6": "CP_VDD",
        "7": "VBUS", "8": "VBUS", "9": "CP_RST_N",
        "23": "RTS", "24": "CP_RTS", "25": "TXD", "26": "CP_TXD",
        "29": "GND",
        "1": "U1_1", "2": "U1_2", "10": "U1_10", "11": "U1_11", "12": "U1_12",
        "13": "U1_13", "14": "U1_14", "15": "U1_15", "16": "U1_16",
        "17": "U1_17", "18": "U1_18", "19": "U1_19", "20": "U1_20",
        "21": "U1_21", "22": "U1_22", "27": "U1_27", "28": "U1_28",
    },
    "U2": {"1": "USB_DM", "6": "USB_DM", "3": "USB_DP", "4": "USB_DP",
           "2": "GND", "5": "VBUS"},
    "R1": {"1": "CC1", "2": "GND"},
    "R2": {"1": "CC2", "2": "GND"},
    "R3": {"1": "CP_VDD", "2": "CP_RST_N"},
    "R4": {"1": "CP_TXD", "2": "RXD"},
    "R5": {"1": "CP_RTS", "2": "CTS"},
    "C1": {"1": "VBUS", "2": "GND"},
    "C2": {"1": "VBUS", "2": "GND"},
    "C3": {"1": "CP_VDD", "2": "GND"},
    "C4": {"1": "CP_VDD", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Layer discipline: the USB-C fine-pitch escapes, the D+/D- connector-to-ESD
# crossing, and every net that must cross the D+/D- device pair use B.Cu; short
# escapes and straight drops stay on F.Cu. GND is carried by the pours.
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3 (PMOD logic rail only): bridge the two connector pads.
pcb.track("V3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# --- CC pull-downs ---------------------------------------------------------
pcb.track("CC1", [pcb.pad_xy("J2", "A5"), (123.25, 108.6), pcb.pad_xy("R1", "1")], 0.2)
pcb.track("CC2", [pcb.pad_xy("J2", "B5"), (120.25, 109.0), pcb.pad_xy("R2", "1")], 0.2)

# --- USB D-/D+ : connector -> ESD (U2) -> CP2102N -----------------------------
# D- (USB_DM) stays on F.Cu (top ESD row, y=113.25). A7->U2.1, B7->U2.6, and a
# jumper ties the two I/O1 pads; the device tap drops west of the ESD to U1.5.
pcb.track("USB_DM", [pcb.pad_xy("J2", "A7"), (121.75, 111.0), (120.2, 112.4),
                     pcb.pad_xy("U2", "1")], 0.2)
pcb.track("USB_DM", [pcb.pad_xy("J2", "B7"), (122.75, 111.0), (122.138, 112.2),
                     pcb.pad_xy("U2", "6")], 0.2)
pcb.track("USB_DM", [pcb.pad_xy("U2", "1"), pcb.pad_xy("U2", "6")], 0.2)  # I/O1 jumper
# device tap: west of the ESD left column, straight down to U1 D- (pin 5)
pcb.track("USB_DM", [(119.9, 113.25), (119.3, 114.2), (119.3, 125.5),
                     pcb.pad_xy("U1", "5")], 0.2)

# D+ (USB_DP) must pass under the D- row: B.Cu from the connector to the ESD
# south row (y=115.15). B6->U2.3, A6->U2.4, jumper ties the two I/O2 pads; the
# device tap drops on F.Cu (x=121) to U1.4.
dp_b6 = pcb.via("USB_DP", 121.25, 109.2)
pcb.track("USB_DP", [pcb.pad_xy("J2", "B6"), dp_b6], 0.2)
dp_u3 = pcb.via("USB_DP", 118.9, 115.15)
pcb.track("USB_DP", [dp_b6, (120.0, 113.6), dp_u3], 0.2, B)
pcb.track("USB_DP", [dp_u3, pcb.pad_xy("U2", "3")], 0.2)
dp_a6 = pcb.via("USB_DP", 122.25, 109.2)
pcb.track("USB_DP", [pcb.pad_xy("J2", "A6"), dp_a6], 0.2)
dp_u4 = pcb.via("USB_DP", 123.3, 115.15)
pcb.track("USB_DP", [dp_a6, (123.3, 112.5), dp_u4], 0.2, B)
pcb.track("USB_DP", [dp_u4, pcb.pad_xy("U2", "4")], 0.2)
pcb.track("USB_DP", [pcb.pad_xy("U2", "3"), pcb.pad_xy("U2", "4")], 0.2)  # I/O2 jumper
# device tap: from the south jumper straight down (x=121) to U1 D+ (pin 4)
pcb.track("USB_DP", [(121.0, 115.15), (121.0, 124.3), (119.0, 126.0),
                     pcb.pad_xy("U1", "4")], 0.2)

# --- VBUS island (right side; never reaches the PMOD) -------------------------
# A9/B4 (left VBUS) hops to A4/B9 (right VBUS) over the top on B.Cu.
vbl_a = pcb.via("VBUS", 119.6, 108.3)
vbl_b = pcb.via("VBUS", 124.4, 108.3)
pcb.track("VBUS", [pcb.pad_xy("J2", "A9"), vbl_a], 0.3)
pcb.track("VBUS", [vbl_a, vbl_b], 0.3, B)
pcb.track("VBUS", [vbl_b, pcb.pad_xy("J2", "A4")], 0.3)
# right VBUS bus: A4 -> C1 -> C2 -> U2.5
pcb.track("VBUS", [pcb.pad_xy("J2", "A4"), (124.4, 108.6), (126.0, 108.6),
                   (127.225, 109.8), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("VBUS", [pcb.pad_xy("C1", "1"), (127.15, 113.0), pcb.pad_xy("C2", "1")], 0.3)
pcb.track("VBUS", [pcb.pad_xy("C2", "1"), (124.0, 115.0), (123.0, 114.2),
                   pcb.pad_xy("U2", "5")], 0.3)
# VBUS to U1 (pins 7 & 8): B.Cu, crossing the D+/D- device pair on the far layer.
vbu_1 = pcb.via("VBUS", 119.5, 124.5)
vbu_2 = pcb.via("VBUS", 124.0, 116.0)
pcb.track("VBUS", [pcb.pad_xy("U1", "7"), vbu_1], 0.3)
pcb.track("VBUS", [vbu_1, (121.0, 121.5), (124.0, 121.5), vbu_2], 0.3, B)
pcb.track("VBUS", [vbu_2, (124.0, 115.0)], 0.3)  # tie into the C2->U2.5 spine
pcb.track("VBUS", [pcb.pad_xy("U1", "8"), pcb.pad_xy("U1", "7")], 0.3)

# --- CP_VDD (internal 3.3 V; U1.6 + R3.1 + C3 + C4) --------------------------
vdd_1 = pcb.via("CP_VDD", 118.9, 125.0)
vdd_2 = pcb.via("CP_VDD", 131.0, 120.0)
pcb.track("CP_VDD", [pcb.pad_xy("U1", "6"), vdd_1], 0.3)
pcb.track("CP_VDD", [vdd_1, (118.9, 120.0), vdd_2], 0.3, B)
pcb.track("CP_VDD", [vdd_2, (131.175, 119.5), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("CP_VDD", [pcb.pad_xy("R3", "1"), (134.05, 117.0), pcb.pad_xy("C4", "1")], 0.3)
pcb.track("CP_VDD", [pcb.pad_xy("C4", "1"), (134.14, 113.0), pcb.pad_xy("C3", "1")], 0.3)

# --- CP_RST_N (U1.9 -> R3.2) : B.Cu lane above VDD --------------------------
rst_1 = pcb.via("CP_RST_N", 117.0, 122.5)
rst_2 = pcb.via("CP_RST_N", 132.825, 118.0)
pcb.track("CP_RST_N", [pcb.pad_xy("U1", "9"), rst_1], 0.2)
pcb.track("CP_RST_N", [rst_1, (117.0, 118.5), (132.825, 118.5), rst_2], 0.2, B)
pcb.track("CP_RST_N", [rst_2, pcb.pad_xy("R3", "2")], 0.2)

# --- UART to the PMOD --------------------------------------------------------
# RTS (U1.23 -> J1.7): F.Cu, skirting east of R5's column.
pcb.track("RTS", [pcb.pad_xy("U1", "23"), (115.0, 130.0), (116.73, 132.0),
                  pcb.pad_xy("J1", "7")], 0.2)
# CP_TXD (U1.26 -> R4.1) then RXD (R4.2 -> J1.5) straight down.
pcb.track("CP_TXD", [pcb.pad_xy("U1", "26"), (116.5, 131.0), (118.0, 132.5),
                     pcb.pad_xy("R4", "1")], 0.2)
pcb.track("RXD", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "5")], 0.2)
# TXD (U1.25 -> J1.3): B.Cu horizontal lane crosses the RXD drop cleanly.
txd_1 = pcb.via("TXD", 116.0, 130.0)
txd_2 = pcb.via("TXD", 121.81, 141.0)
pcb.track("TXD", [pcb.pad_xy("U1", "25"), txd_1], 0.2)
pcb.track("TXD", [txd_1, (117.0, 138.0), (121.81, 141.0)], 0.2, B)
pcb.track("TXD", [txd_2, pcb.pad_xy("J1", "3")], 0.2)
# CP_RTS (U1.24 -> R5.1): B.Cu crosses the whole UART bundle to the far right,
# then CTS (R5.2 -> J1.1) drops straight down.
rts_1 = pcb.via("CP_RTS", 115.5, 130.0)
rts_2 = pcb.via("CP_RTS", 124.35, 132.5)
pcb.track("CP_RTS", [pcb.pad_xy("U1", "24"), rts_1], 0.2)
pcb.track("CP_RTS", [rts_1, (118.0, 130.5), (124.35, 130.5), rts_2], 0.2, B)
pcb.track("CP_RTS", [rts_2, pcb.pad_xy("R5", "1")], 0.2)
pcb.track("CTS", [pcb.pad_xy("R5", "2"), pcb.pad_xy("J1", "1")], 0.2)

# --- GND: pours carry the plane; stitch every SMD-only GND pad to them --------
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 119.4, 126.5)], 0.25)
pcb.via("GND", 116.0, 126.0)                    # QFN exposed pad -> B.Cu pour
pcb.connect_pad("GND", "U2", "2", [(120.6, 114.2), pcb.via("GND", 121.0, 114.2)], 0.2)
pcb.connect_pad("GND", "R1", "2", [pcb.via("GND", 125.325, 108.3)], 0.25)
pcb.connect_pad("GND", "R2", "2", [pcb.via("GND", 118.325, 108.3)], 0.25)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 129.5, 111.0)], 0.25)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 129.7, 115.0)], 0.25)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 136.5, 111.0)], 0.25)
pcb.connect_pad("GND", "C4", "2", [pcb.via("GND", 136.7, 115.0)], 0.25)
# USB-C GND pads sit on F.Cu inside the pour; add stitch vias to the B.Cu pour.
pcb.via("GND", 125.2, 108.6)
pcb.via("GND", 118.8, 108.6)
# General stitching so the two pours stay one net across open copper.
for sx, sy in [(103.0, 103.0), (141.0, 103.0), (103.0, 126.0), (141.0, 126.0),
               (103.0, 149.0), (141.0, 149.0), (108.0, 140.0), (130.0, 128.0),
               (110.0, 118.0), (126.0, 140.0)]:
    pcb.via("GND", sx, sy)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXC-007 USB-UART CONSOLE", 122.0, 130.0, 1.0)
pcb.silk("USB-C : 5V/VBUS stays here", 122.0, 119.5, 0.8)
pcb.silk("PMOD : 3V3 LOGIC ONLY", 118.0, 143.0, 0.8)
pcb.silk("AXC-007 rev0.1", 122.0, 122.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
