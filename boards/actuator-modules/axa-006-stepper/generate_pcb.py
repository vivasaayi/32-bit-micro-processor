#!/usr/bin/env python3
"""Generate the AXA-006 TMC2209 stepper driver PCB (54 x 52 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Actuator-line rule: motor power NEVER flows through the PMOD. VS (4.75-29 V)
enters on the J2 screw terminal only; grounds join on this module. The coil
outputs (OA1/OA2/OB1/OB2) and the VMOT rail are routed in wide copper.

Layout regions (top -> bottom):
- Top edge: three Phoenix MKDS screw terminals - J4 MOTOR B (OB1/OB2), J2 VS IN
  (VMOT/GND), J3 MOTOR A (OA1/OA2). All THT, so coil/VMOT copper can reach the
  terminal pads on either layer.
- Middle: the TMC2209 VQFN-28 with its thermal-via EP stitched to the GND pour.
  North pins carry the coils/sense/VMOT up to the terminals and reservoir caps;
  east/west/south pins carry logic, charge-pump and VREF to the lower band.
- Bottom edge: the PMOD plug J1 (rotation 270, body flush to the edge) carrying
  3V3 logic only; control passives fill the band between driver and connector.

Fine-pitch QFN discipline: every used pad gets a straight 0.2 mm escape stub,
then routes in open copper (0.25 mm signal, 0.4 mm 3V3, 0.5 mm VMOT/coil).
Layer crossings use well-spaced vias; GND perimeter and SMD-only GND pads are
tied to the pour by thermal spokes plus edge stitching vias (never hand-routed).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-006-stepper"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-006 TMC2209 Stepper Driver PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(54.0, 54.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "STEP": "/STEP",
    "DIR": "/DIR",
    "ENN": "/ENN",
    "DIAG": "/DIAG",
    "INDEX": "/INDEX",
    "UART_TX": "/UART_TX",
    "UART_RX": "/UART_RX",
    "TMC_DIAG": "/TMC_DIAG",
    "TMC_INDEX": "/TMC_INDEX",
    "PDN_UART": "/PDN_UART",
    "MS1": "/MS1",
    "MS2": "/MS2",
    "VMOT": "/VMOT",
    "VCP": "/VCP",
    "CPO": "/CPO",
    "CPI": "/CPI",
    "V5OUT": "/V5OUT",
    "VREF": "/VREF",
    "SENSE_A": "/SENSE_A",
    "SENSE_B": "/SENSE_B",
    "OA1": "/OA1",
    "OA2": "/OA2",
    "OB1": "/OB1",
    "OB2": "/OB2",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_25_NC": "unconnected-(U1-NC-Pad25)",
})

# --- footprint libs -------------------------------------------------------
QFN = ("Package_DFN_QFN", "VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias")
MKDS = ("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
R1206 = ("Resistor_SMD", "R_1206_3216Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
C1210 = ("Capacitor_SMD", "C_1210_3225Metric")
SJ2B = ("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm")

# --- placement -----------------------------------------------------------
# Top-edge screw terminals (THT: pads on both layers).
pcb.add(*MKDS, "J4", "MOTOR B", 104.0, 107.0, 0)          # OB1 / OB2
pcb.add(*MKDS, "J2", "VS IN 4.75-29V", 123.0, 107.0, 0)   # VMOT / GND
pcb.add(*MKDS, "J3", "MOTOR A", 143.0, 107.0, 0)          # OA1 / OA2

# TMC2209 driver, centred.
pcb.add(*QFN, "U1", "TMC2209-LA", 127.0, 129.0, 0)

# PMOD plug on the bottom edge (rotation 270, body flush to edge).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 127.0, 145.42, 270,
        hide_reference=False, silk_to_fab=True)

# Top band: VMOT reservoirs + HF cap + phase-sense shunts.
pcb.add(*C1210, "C1", "22uF 35V X7R", 118.0, 116.0, 0)   # VMOT-GND bulk
pcb.add(*C1210, "C2", "22uF 35V X7R", 136.0, 116.0, 0)   # VMOT-GND bulk
pcb.add(*C0603, "C3", "100nF 50V X7R", 123.0, 122.0, 0)  # VMOT-GND HF (near chip)
pcb.add(*R1206, "R7", "0.11R 1% 1206", 116.0, 121.0, 0)  # SENSE_B-GND
pcb.add(*R1206, "R6", "0.11R 1% 1206", 143.0, 118.0, 0)  # SENSE_A-GND

# Charge-pump cluster, west of the driver (short flying-cap loop).
pcb.add(*C0603, "C5", "22nF 50V X7R", 120.5, 129.25, 270)   # CPO(up)-CPI(down)
pcb.add(*C0603, "C4", "100nF 50V X7R", 117.5, 131.0, 180)   # VCP(right)-VMOT(left)
pcb.add(*C0603, "C6", "4.7uF 10V X5R", 137.0, 133.0, 0)   # V5OUT-GND (east, on V5OUT rail)

# VREF divider + filter, in the open area east of the driver.
pcb.add(*R0603, "R8", "10k", 144.0, 122.0, 90)    # V5OUT(down)-VREF(up)
pcb.add(*R0603, "R9", "10k", 144.0, 125.5, 90)    # VREF(down)-GND(up)
pcb.add(*C0603, "C7", "100nF 16V X7R", 147.0, 124.0, 90)  # VREF-GND
pcb.add(*C0603, "C8", "100nF 16V X7R", 133.0, 131.5, 0)   # 3V3-GND VCCIO

# Bottom band: control-line series/pull-up R + MS straps, kept to the sides so
# the driver->PMOD throat stays a clean routing channel.
pcb.add(*R0603, "R1", "10k", 113.0, 133.0, 0)    # 3V3-ENN pull-up
pcb.add(*R0603, "R2", "100R", 109.0, 139.0, 0)     # TMC_DIAG-DIAG
pcb.add(*R0603, "R3", "100R", 118.0, 142.0, 0)     # TMC_INDEX(left)-INDEX(right)
pcb.add(*R0603, "R4", "1k", 142.0, 138.0, 0)     # UART_TX-PDN_UART
pcb.add(*R0603, "R5", "100R", 142.0, 141.0, 0)   # PDN_UART-UART_RX
pcb.add(*SJ2B, "JP1", "MS1=GND", 104.0, 139.0, 0)   # left-fan destination
pcb.add(*SJ2B, "JP2", "MS2=GND", 108.0, 143.0, 0)   # left-fan destination

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
BOURNS = "https://www.bourns.com/docs/Product-Datasheets/CRL.pdf"
TMC_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2209_datasheet_rev1.08.pdf"


def rf(mpn):
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


pcb.set_fields({
    "U1": {"Manufacturer": "Analog Devices (Trinamic)", "MPN": "TMC2209-LA-T",
           "Datasheet": TMC_DS,
           "Description": "2-phase stepper driver, 2.8 A peak, stealthChop2, single-wire UART, StallGuard4"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor supply input: 1 VS (4.75-29 V), 2 GND (joins PMOD GND here)"},
    "J3": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor phase A: 1 OA1, 2 OA2"},
    "J4": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor phase B: 1 OB1, 2 OB2"},
    "JP1": {"Description": "MS1/AD0 strap, bridged to GND (cut + bodge to 3V3 for address/microstep change)"},
    "JP2": {"Description": "MS2/AD1 strap, bridged to GND"},
    "R1": {**rf("RC0603FR-0710KL"),
           "Description": "ENN pull-up: driver disabled until the host drives ENN low"},
    "R2": {**rf("RC0603FR-07100RL"),
           "Description": "Series protection on the driver-driven DIAG line"},
    "R3": {**rf("RC0603FR-07100RL"),
           "Description": "Series protection on the driver-driven INDEX line"},
    "R4": {**rf("RC0603FR-071KL"),
           "Description": "Single-wire UART: host TX through 1k (Trinamic convention)"},
    "R5": {**rf("RC0603FR-07100RL"),
           "Description": "Host RX senses the UART wire (100R per module-driven line rule)"},
    "R6": {"Manufacturer": "Bourns", "MPN": "TBD: CRL1206-FW-R110ELF", "Datasheet": BOURNS,
           "Description": "Phase A sense resistor (RDSonSense off): sets full-scale current"},
    "R7": {"Manufacturer": "Bourns", "MPN": "TBD: CRL1206-FW-R110ELF", "Datasheet": BOURNS,
           "Description": "Phase B sense resistor"},
    "R8": {**rf("RC0603FR-0710KL"),
           "Description": "VREF divider top: 5VOUT/2 = 2.5 V full analog scale"},
    "R9": {**rf("RC0603FR-0710KL"), "Description": "VREF divider bottom"},
    "C1": {"Manufacturer": "Murata", "MPN": "TBD: GRM32ER7YA226KA12L - confirm",
           "Description": "VS bulk reservoir (chopper ripple)"},
    "C2": {"Manufacturer": "Murata", "MPN": "TBD: GRM32ER7YA226KA12L - confirm",
           "Description": "VS bulk reservoir"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D",
           "Description": "VS high-frequency decoupling at the driver"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D",
           "Description": "Charge pump reservoir VCP->VS (datasheet standard application)"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM188R71H223KA01D",
           "Description": "Charge pump flying capacitor CPO-CPI"},
    "C6": {"Manufacturer": "Murata", "MPN": "GRM188R61A475KE15D",
           "Description": "5VOUT regulator output capacitor (datasheet: 2.2-4.7 uF)"},
    "C7": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VREF filter capacitor"},
    "C8": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "VCC_IO decoupling"},
})

# --- pad nets ------------------------------------------------------------
# J1 pad numbers mirror the schematic J1 pin numbers directly.
pcb.connect({
    "J1": {
        "1": "STEP", "2": "UART_TX", "3": "DIR", "4": "INDEX", "5": "ENN",
        "6": "UART_RX", "7": "DIAG", "8": "J1_8_NC", "9": "GND", "10": "GND",
        "11": "3V3", "12": "3V3",
    },
    "U1": {
        "1": "OB2", "2": "ENN", "3": "GND", "4": "CPO", "5": "CPI", "6": "VCP",
        "7": "GND", "8": "V5OUT", "9": "MS1", "10": "MS2", "11": "TMC_DIAG",
        "12": "TMC_INDEX", "13": "GND", "14": "PDN_UART", "15": "3V3",
        "16": "STEP", "17": "VREF", "18": "GND", "19": "DIR", "20": "GND",
        "21": "OA2", "22": "VMOT", "23": "SENSE_A", "24": "OA1", "25": "U1_25_NC",
        "26": "OB1", "27": "SENSE_B", "28": "VMOT", "29": "GND",
    },
    "J2": {"1": "VMOT", "2": "GND"},
    "J3": {"1": "OA1", "2": "OA2"},
    "J4": {"1": "OB1", "2": "OB2"},
    "C1": {"1": "VMOT", "2": "GND"},
    "C2": {"1": "VMOT", "2": "GND"},
    "C3": {"1": "VMOT", "2": "GND"},
    "C4": {"1": "VCP", "2": "VMOT"},
    "C5": {"1": "CPO", "2": "CPI"},
    "C6": {"1": "V5OUT", "2": "GND"},
    "C7": {"1": "VREF", "2": "GND"},
    "C8": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "ENN"},
    "R2": {"1": "TMC_DIAG", "2": "DIAG"},
    "R3": {"1": "TMC_INDEX", "2": "INDEX"},
    "R4": {"1": "UART_TX", "2": "PDN_UART"},
    "R5": {"1": "PDN_UART", "2": "UART_RX"},
    "R6": {"1": "SENSE_A", "2": "GND"},
    "R7": {"1": "SENSE_B", "2": "GND"},
    "R8": {"1": "V5OUT", "2": "VREF"},
    "R9": {"1": "VREF", "2": "GND"},
    "JP1": {"1": "MS1", "2": "GND"},
    "JP2": {"1": "MS2", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu
ESC, SIG, P3, VM, PH = 0.2, 0.25, 0.4, 0.5, 0.5


def P(ref, num):
    return pcb.pad_xy(ref, num)


# QFN escape stubs (0.2 mm straight out of each used pad).
E = {
    "1": (123.4, 127.5), "2": (123.4, 128.0), "4": (123.4, 129.0),
    "5": (123.4, 129.5), "6": (123.4, 130.0),
    "8": (125.5, 132.6), "9": (126.0, 132.6), "10": (126.5, 132.6),
    "11": (127.0, 132.6), "12": (127.5, 132.6), "14": (128.5, 132.6),
    "15": (130.6, 130.5), "16": (130.6, 130.0), "17": (130.6, 129.5),
    "19": (130.6, 128.5), "21": (130.6, 127.5),
    "22": (128.5, 125.4), "23": (128.0, 125.4), "24": (127.5, 125.4),
    "26": (126.5, 125.4), "27": (126.0, 125.4), "28": (125.5, 125.4),
}
ESCNET = {
    "1": "OB2", "2": "ENN", "4": "CPO", "5": "CPI", "6": "VCP",
    "8": "V5OUT", "9": "MS1", "10": "MS2", "11": "TMC_DIAG", "12": "TMC_INDEX",
    "14": "PDN_UART", "15": "3V3", "16": "STEP", "17": "VREF", "19": "DIR",
    "21": "OA2", "22": "VMOT", "23": "SENSE_A", "24": "OA1", "26": "OB1",
    "27": "SENSE_B", "28": "VMOT",
}
for pad, end in E.items():
    pcb.track(ESCNET[pad], [P("U1", pad), end], ESC, F)


def jog(net, pts, layer, width=SIG):
    """A poly-track that starts and ends with a via (drop / rise)."""
    pcb.via(net, *pts[0])
    pcb.via(net, *pts[-1])
    pcb.track(net, pts, width, layer)


# ============================ VMOT (wide) ============================
pcb.track("VMOT", [(116.525, 112.5), (134.525, 112.5)], VM, F)   # top bus
pcb.track("VMOT", [P("J2", "1"), (123.0, 112.5)], VM, F)
pcb.track("VMOT", [P("C1", "1"), (116.525, 112.5)], VM, F)
pcb.track("VMOT", [P("C2", "1"), (134.525, 112.5)], VM, F)
# North VMOT pins: 28 (left) -> C3 -> bus; 22 (right) -> bus near C2.
# Thin transition off the fine-pitch pad, then widen to VM.
pcb.track("VMOT", [E["28"], (124.5, 124.2)], ESC, F)
pcb.track("VMOT", [(124.5, 124.2), (122.5, 123.0), P("C3", "1")], VM, F)
pcb.track("VMOT", [P("C3", "1"), (122.225, 112.5)], VM, F)
pcb.track("VMOT", [E["22"], (129.8, 124.3)], ESC, F)
pcb.track("VMOT", [(129.8, 124.3), (131.0, 120.0), (133.0, 117.0), (134.525, 114.0)], VM, F)
# Charge-pump reservoir C4 VMOT: short F hop up-right to the C3 VMOT pad, well
# clear of the OB1/OB2 coil corridor and the left margin.
# Dip to B.Cu under the OB2 F coil, then up into the C3 VMOT pad.
pcb.track("VMOT", [P("C4", "2"), (116.675, 129.0)], P3, F)
pcb.via("VMOT", 116.675, 129.0)
pcb.track("VMOT", [(116.675, 129.0), (120.0, 124.5)], P3, B)
pcb.via("VMOT", 120.0, 124.5)
pcb.track("VMOT", [(120.0, 124.5), P("C3", "1")], P3, F)

# ============================ Coils (wide) ============================
pcb.track("OA1", [E["24"], (127.5, 124.6)], ESC, F)
jog("OA1", [(127.5, 124.6), (127.8, 122.5), (140.0, 111.0), P("J3", "1")], B, width=PH)
pcb.track("OA2", [E["21"], (131.5, 127.0)], ESC, F)
jog("OA2", [(131.5, 127.0), (139.0, 121.0), (146.0, 110.0), P("J3", "2")], B, width=PH)
# OB1: B.Cu to just left of J4, rising to F only for the last hop to J4.1.
# OB1: B.Cu (under OB2 F) to just right of J4.1, then a short F hop up to the pad.
pcb.track("OB1", [E["26"], (126.7, 124.7)], ESC, F)
pcb.via("OB1", 126.7, 124.7)
pcb.track("OB1", [(126.7, 124.7), (125.0, 121.0), (116.0, 114.0), (106.0, 109.0)], PH, B)
pcb.via("OB1", 106.0, 109.0)
pcb.track("OB1", [(106.0, 109.0), (104.0, 107.5), P("J4", "1")], PH, F)
# OB2 stays on F.Cu; thin off the pad, then wide, over OB1's B.Cu run. Its
# vertical approach to J4.2 stops above the VMOT bus so nothing shorts.
pcb.track("OB2", [E["1"], (122.5, 126.8)], ESC, F)
pcb.track("OB2", [(122.5, 126.8), (114.0, 124.0), (110.0, 115.0), (109.08, 110.0),
                  P("J4", "2")], PH, F)

# ============================ SENSE ============================
# A: B.Cu out (via placed in the OA1/VMOT gap), F.Cu into R6; B: B.Cu to R7.
pcb.track("SENSE_A", [E["23"], (128.5, 123.5)], ESC, F)
jog("SENSE_A", [(128.5, 123.5), (131.0, 122.0), (133.0, 121.0)], B)
pcb.track("SENSE_A", [(133.0, 121.0), (138.0, 119.5), P("R6", "1")], SIG, F)
pcb.track("SENSE_B", [E["27"], (125.3, 123.7)], ESC, F)
jog("SENSE_B", [(125.3, 123.7), (118.0, 121.5), (115.5, 121.5)], B)
pcb.track("SENSE_B", [(115.5, 121.5), P("R7", "1")], SIG, F)

# ============================ Charge pump ============================
pcb.track("CPO", [E["4"], (122.0, 128.7), P("C5", "1")], SIG, F)
pcb.track("CPI", [E["5"], (122.0, 129.8), P("C5", "2")], SIG, F)
pcb.track("VCP", [E["6"], (120.5, 131.0), P("C4", "1")], SIG, F)

# ============================ V5OUT ============================
# F vertical at x125.5 down to a y=136.5 rail that runs east to R8; C6 taps it.
pcb.track("V5OUT", [E["8"], (125.5, 136.5), (142.5, 136.5), (142.5, 123.5),
                    P("R8", "1")], SIG, F)
pcb.track("V5OUT", [(136.175, 136.5), P("C6", "1")], SIG, F)   # tap up to C6

# ============================ VREF divider ============================
pcb.track("VREF", [E["17"], (131.5, 129.5), (135.0, 127.0), (141.0, 124.0),
                   (143.5, 122.0), P("R8", "2")], SIG, F)
pcb.track("VREF", [P("R8", "2"), (145.5, 121.5), (145.5, 126.0), P("R9", "1")], SIG, F)
pcb.track("VREF", [(145.5, 124.0), P("C7", "1")], SIG, F)

# ============================ 3V3 ============================
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], P3, F)
# Chip VCC_IO pin15 -> C8 (F); east<->west crossing drops right of C8, dips under
# the V5OUT rail, then runs F at y=137.3 to R1 (shared ENN node) and to J1.11.
pcb.track("3V3", [E["15"], (131.0, 131.5), P("C8", "1")], P3, F)
pcb.track("3V3", [P("C8", "1"), (132.175, 132.5), (135.5, 132.5), (135.5, 135.8)], SIG, F)
pcb.via("3V3", 135.5, 135.8)
pcb.track("3V3", [(135.5, 135.8), (135.5, 137.3)], SIG, B)     # under V5OUT rail
pcb.via("3V3", 135.5, 137.3)
pcb.track("3V3", [(135.5, 137.3), (112.5, 137.3), (112.175, 134.0), P("R1", "1")], SIG, F)
pcb.track("3V3", [(112.5, 137.3), (112.0, 141.0), (112.0, 145.0), P("J1", "11")], P3, F)

# ============================ STEP / DIR -> PMOD (B.Cu descenders) ==========
pcb.track("STEP", [E["16"], (131.5, 130.2)], SIG, F)
jog("STEP", [(131.5, 130.2), (131.5, 135.0), (129.0, 142.0), P("J1", "1")], B)
# DIR reaches J1.3 (left of STEP); it crosses the STEP lane on a short F jog.
pcb.track("DIR", [E["19"], (132.2, 128.2)], SIG, F)
pcb.via("DIR", 132.2, 128.2)
pcb.track("DIR", [(132.2, 128.2), (133.0, 133.0), (133.0, 139.0)], SIG, B)
pcb.via("DIR", 133.0, 139.0)
pcb.track("DIR", [(133.0, 139.0), (126.0, 139.5)], SIG, F)     # F jog over STEP
pcb.via("DIR", 126.0, 139.5)
pcb.track("DIR", [(126.0, 139.5), (124.5, 141.5), P("J1", "3")], SIG, B)

# ============================ ENN (shares R1 node with 3V3) ================
pcb.track("ENN", [E["2"], (122.5, 128.0)], SIG, F)
jog("ENN", [(122.5, 128.0), (117.0, 130.5), (114.5, 132.0)], B)
pcb.track("ENN", [(114.5, 132.0), P("R1", "2")], SIG, F)
# R1.2 -> J1.5: F right (above the TMC_INDEX peel), then a B dip under the
# V5OUT rail and 3V3 F, then F down to J1.5.
pcb.track("ENN", [P("R1", "2"), (117.0, 133.5), (120.0, 136.0)], SIG, F)
pcb.via("ENN", 120.0, 136.0)
# Stay on B.Cu (under the V5OUT rail and 3V3 F run) all the way to J1.5 (THT).
pcb.track("ENN", [(120.0, 136.0), (121.0, 138.0), (121.92, 143.0), P("J1", "5")], SIG, B)

# ==================== South west-going fan: MS1/MS2/TMC_DIAG/TMC_INDEX =======
# Staggered vias (0.45 mm) at 0.5 mm pin pitch, then each runs left on its own
# B.Cu lane. Lane order matches destination-leftness (MS1 top -> INDEX bottom)
# so no lane crosses another's peel to its pad.
pcb.track("MS1", [E["9"], (126.0, 133.0)], SIG, F)
pcb.via("MS1", 126.0, 133.0, 0.45, 0.25)
pcb.track("MS1", [(126.0, 133.0), (103.35, 133.0), (103.35, 138.5)], SIG, B)
pcb.via("MS1", 103.35, 138.5, 0.45, 0.25)
pcb.track("MS1", [(103.35, 138.5), P("JP1", "1")], SIG, F)
pcb.track("MS2", [E["10"], (126.5, 133.7)], SIG, F)
pcb.via("MS2", 126.5, 133.7, 0.45, 0.25)
pcb.track("MS2", [(126.5, 133.7), (107.35, 133.7), (107.35, 142.5)], SIG, B)
pcb.via("MS2", 107.35, 142.5, 0.45, 0.25)
pcb.track("MS2", [(107.35, 142.5), P("JP2", "1")], SIG, F)
pcb.track("TMC_DIAG", [E["11"], (127.0, 134.4)], SIG, F)
pcb.via("TMC_DIAG", 127.0, 134.4, 0.45, 0.25)
pcb.track("TMC_DIAG", [(127.0, 134.4), (108.175, 134.4), (108.175, 138.5)], SIG, B)
pcb.via("TMC_DIAG", 108.175, 138.5, 0.45, 0.25)
pcb.track("TMC_DIAG", [(108.175, 138.5), P("R2", "1")], SIG, F)
pcb.track("DIAG", [P("R2", "2"), (110.5, 140.0)], SIG, F)
pcb.via("DIAG", 110.5, 140.0)
pcb.track("DIAG", [(110.5, 140.0), (115.0, 142.5), (118.5, 144.5), P("J1", "7")], SIG, B)
pcb.track("TMC_INDEX", [E["12"], (127.5, 135.1)], SIG, F)
pcb.via("TMC_INDEX", 127.5, 135.1, 0.45, 0.25)
pcb.track("TMC_INDEX", [(127.5, 135.1), (117.175, 135.1), (117.175, 141.0)], SIG, B)
pcb.via("TMC_INDEX", 117.175, 141.0, 0.45, 0.25)
pcb.track("TMC_INDEX", [(117.175, 141.0), P("R3", "1")], SIG, F)
# INDEX (J1.4, even row): F right of R3.2, then B down through the J1.3/J1.1 gap
# and up into J1.4 -- clear of the odd-row pins.
pcb.track("INDEX", [P("R3", "2"), (125.7, 142.5)], SIG, F)
pcb.via("INDEX", 125.7, 142.5, 0.45, 0.25)
pcb.track("INDEX", [(125.7, 142.5), (125.7, 148.0), (124.46, 148.5), P("J1", "4")], SIG, B)

# ============================ UART single wire ============================
pcb.track("PDN_UART", [E["14"], (129.0, 134.0), (134.0, 134.0)], SIG, F)  # F over STEP/DIR
pcb.via("PDN_UART", 134.0, 134.0)
pcb.track("PDN_UART", [(134.0, 134.0), (139.0, 137.5), (141.175, 140.5)], SIG, B)
pcb.via("PDN_UART", 141.175, 140.5)
pcb.track("PDN_UART", [(141.175, 140.5), P("R5", "1")], SIG, F)
pcb.track("PDN_UART", [P("R5", "1"), (141.175, 139.5), (143.5, 139.0), P("R4", "2")], SIG, F)
# TX and RX approach their even-row J1 pins from below on B.Cu.
pcb.track("UART_TX", [P("R4", "1"), (139.0, 143.0)], SIG, F)
jog("UART_TX", [(139.0, 143.0), (130.0, 149.0), (127.0, 148.8), P("J1", "2")], B)
pcb.track("UART_RX", [P("R5", "2"), (143.5, 143.5)], SIG, F)
jog("UART_RX", [(143.5, 143.5), (132.0, 150.5), (121.92, 150.5), P("J1", "6")], B)

# ============================ GND (pours + stitching) ============================
# The EP thermal vias tie the driver ground to B.Cu; both pours flood around the
# tracks and spoke to the perimeter/SMD GND pads. Perimeter QFN GND pins are
# bonded to the EP with short F stubs; edge stitching keeps the pours at one
# potential across the board.
pcb.track("GND", [P("U1", "3"), (125.6, 128.5)], ESC, F)
pcb.track("GND", [P("U1", "7"), (125.6, 130.5)], ESC, F)
pcb.track("GND", [P("U1", "13"), (128.0, 130.4)], ESC, F)
pcb.track("GND", [P("U1", "18"), (128.4, 129.0)], ESC, F)
pcb.track("GND", [P("U1", "20"), (128.4, 128.0)], ESC, F)
# SMD GND pads bonded to the B.Cu pour so their F island is never orphaned.
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 124.5, 122.5)], SIG)
pcb.connect_pad("GND", "C8", "2", [pcb.via("GND", 135.5, 131.0)], SIG)
pcb.connect_pad("GND", "R9", "2", [pcb.via("GND", 143.5, 124.0)], SIG)
# Stitch the thin GND slivers along the east/west QFN escape edges (0.45 mm vias).
pcb.via("GND", 131.3, 128.9, 0.45, 0.25)
pcb.via("GND", 123.9, 128.5, 0.45, 0.25)
for x, y in [
    (102.0, 118.0), (102.0, 130.0), (102.0, 142.0),
    (152.0, 118.0), (152.0, 130.0), (152.0, 142.0),
    (127.0, 111.0), (110.0, 147.0), (144.0, 147.0),
    (105.0, 124.0), (149.0, 133.0), (121.0, 110.0), (136.0, 110.0),
    (115.0, 127.0), (137.0, 128.0), (108.0, 120.0), (146.0, 124.0),
    (124.0, 116.0), (130.0, 116.0), (140.0, 120.0), (112.0, 124.0),
    (139.0, 131.0), (109.0, 135.0), (150.0, 145.0), (104.0, 152.0),
    (126.0, 116.0), (128.5, 116.0), (120.0, 119.0), (133.0, 120.0),
    (115.0, 132.0), (140.0, 134.0), (131.0, 118.0), (124.0, 119.0),
    (120.0, 150.0), (133.0, 148.0), (117.5, 113.5), (138.5, 113.5),
    (106.0, 145.0), (145.0, 141.0), (127.0, 118.0), (122.0, 128.0),
    (125.0, 113.0), (129.0, 113.0), (113.0, 130.0), (141.0, 122.0),
    (131.0, 124.0), (126.0, 139.5), (130.0, 140.0), (135.0, 141.0),
    (119.0, 141.0), (123.0, 141.0), (136.0, 138.0), (110.0, 131.0),
]:
    pcb.via("GND", x, y)

# --- silkscreen ----------------------------------------------------------
pcb.silk("AXA-006 TMC2209 STEPPER", 127.0, 141.0, 0.9)
pcb.silk("MOTOR B", 104.0, 101.0, 0.8)
pcb.silk("VS 4.75-29V", 123.0, 101.0, 0.7)
pcb.silk("MOTOR A", 143.0, 101.0, 0.8)
pcb.silk("VMOT NOT VIA PMOD", 127.0, 119.5, 0.7)
pcb.silk("PIN1", 131.0, 145.4, 0.7)
pcb.silk("AXA-006 rev0.1", 127.0, 127.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
