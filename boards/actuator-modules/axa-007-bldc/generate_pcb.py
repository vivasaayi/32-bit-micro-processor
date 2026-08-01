#!/usr/bin/env python3
"""Generate the AXA-007 STSPIN230 BLDC/FOC driver dual-PMOD module PCB.

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent (actuator-line rules -- motor power NEVER through the PMOD):
- 74 x 58 mm 2-layer board. Two PMOD plugs on the bottom edge on 0.9" (22.86 mm)
  centres so the module mates two adjacent host PMODs at once: J1 (DRIVE, right)
  carries the six gate inputs + EN + STBY, J3 (SENSE, left) carries the ADC SPI
  + halls. Both rot 270, body flush to the bottom edge, pins overhanging.
- Right half = the motor/drive island: STSPIN230 U1 (VQFN-16), the VM screw
  terminal J2 and the 3-phase terminal J4, VM bulk/HF decoupling. OUTU/OUTV/OUTW
  and VMOT are routed in wide (0.8 mm) copper; VM and phase copper stay on the
  right, away from the PMOD logic.
- Left half = the sense island: the low-side shunt R10 (2512) with a SHORT
  kelvin SNS_P pair into the INA240 U2, the ADS7042 U3, the VREF mid-rail
  divider, hall pull-ups/series resistors and the hall socket J5.
- GND poured on both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axa-007-bldc"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

STSPIN230_DS = "https://www.st.com/resource/en/datasheet/stspin230.pdf"
INA240_DS = "https://www.ti.com/lit/ds/symlink/ina240.pdf"
ADS7042_DS = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
VISHAY = "https://www.vishay.com/docs/30100/wsl.pdf"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXA-007 STSPIN230 BLDC/FOC Driver Dual-PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(74.0, 58.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "VMOT": "/VMOT",
    "INUH": "/INUH", "INUL": "/INUL",
    "INVH": "/INVH", "INVL": "/INVL",
    "INWH": "/INWH", "INWL": "/INWL",
    "EN": "/EN", "EN_FLT": "/EN_FLT", "STBY": "/STBY",
    "OUTU": "/OUTU", "OUTV": "/OUTV", "OUTW": "/OUTW",
    "SNS_P": "/SNS_P",
    "VREF_MID": "/VREF_MID",
    "INA_OUT": "/INA_OUT",
    "ADC_SDO": "/ADC_SDO",
    "MISO": "/MISO", "SCK": "/SCK", "CS_N": "/CS_N",
    "HALL1": "/HALL1", "HALL2": "/HALL2", "HALL3": "/HALL3",
    "H1_RAW": "/H1_RAW", "H2_RAW": "/H2_RAW", "H3_RAW": "/H3_RAW",
    "J3_3_NC": "unconnected-(J3-Pin_3-Pad3)",
    "J3_8_NC": "unconnected-(J3-Pin_8-Pad8)",
    "U1_5_NC": "unconnected-(U1-NC-Pad5)",
})

# --- placement -------------------------------------------------------------
YB = 151.42  # PMOD plug origin y (body flush to bottom edge at y=158)
# Two plugs on 0.9" (22.86 mm) centres. J1 pad1 x=150 -> centre 143.65;
# J3 centre 120.79 -> pad1 x=127.14.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD A: DRIVE", 150.0, YB, 270,
        hide_reference=False, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J3", "PMOD B: SENSE", 127.14, YB, 270,
        hide_reference=False, silk_to_fab=True)

# Drive island (right).
pcb.add("Package_DFN_QFN", "VQFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm",
        "U1", "STSPIN230", 150.0, 121.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J2", "VM IN 1.8-10V", 156.0, 106.0, 0)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
        "J4", "PHASES (U/V/W)", 160.0, 128.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C1", "10uF 25V X5R", 150.0, 108.5, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 25V X5R", 150.0, 112.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 149.75, 128.0, 90)

# EN / STBY conditioning: R1/R2 stacked in the free x=141.1 gate lane,
# R3 (STBY pull-down) parked in open space right of U1.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 141.1, 134.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 141.1, 138.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 162.0, 120.0, 0)

# Sense island (left).
pcb.add("Amplifier_Current" if False else "Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm",
        "U2", "INA240A1", 114.0, 126.0, 0)
pcb.add("Package_SO", "VSSOP-8_2.3x2mm_P0.5mm", "U3", "ADS7042", 122.0, 140.0, 0)
pcb.add("Resistor_SMD", "R_2512_6332Metric", "R10", "0.05R 1% 2512", 130.0, 120.0, 90)

# VREF mid-rail divider + INA/ADC decoupling.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 106.0, 130.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R12", "10k", 106.0, 134.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R13", "100R", 130.0, 146.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF 16V X7R", 108.5, 120.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "100nF 16V X7R", 122.0, 133.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "100nF 16V X7R", 110.0, 138.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C7", "1uF 10V X7R", 106.0, 142.0, 0)

# Hall socket + hall pull-ups/series resistors (left edge).
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_1x05_P2.54mm_Vertical",
        "J5", "HALLS (3V3/GND/H1/H2/H3)", 104.0, 108.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 108.0, 108.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 108.0, 111.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 108.0, 114.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "100R", 106.0, 146.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "100R", 106.0, 149.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "100R", 112.0, 146.0, 0)

# --- procurement fields (mirror the schematic for parity) ------------------
R10K = {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO}
R100 = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO}
MUR104 = {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"}
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J3": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "STMicroelectronics", "MPN": "STSPIN230",
           "Datasheet": STSPIN230_DS,
           "Description": "Low-voltage 3-phase motor driver, 1.8-10 V, 1.3 A rms, integrated interlock"},
    "U2": {"Manufacturer": "Texas Instruments", "MPN": "INA240A1D",
           "Datasheet": INA240_DS,
           "Description": "Bidirectional current-sense amp, 20 V/V, enhanced PWM rejection"},
    "U3": {"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR",
           "Datasheet": ADS7042_DS,
           "Description": "12-bit 1 MSPS SPI SAR ADC, single-ended"},
    "J2": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "Motor supply input: 1 VM (1.8-10 V), 2 GND (joins PMOD GND here)"},
    "J4": {"Manufacturer": "Phoenix Contact",
           "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent",
           "Description": "Motor phases: 1 OUTU, 2 OUTV, 3 OUTW"},
    "J5": {"Manufacturer": "generic", "MPN": "TBD: 1x5 2.54 mm pin socket",
           "Description": "Hall sensor socket: 1 3V3, 2 GND, 3 H1, 4 H2, 5 H3 (open-collector OK)"},
    "R10": {"Manufacturer": "Vishay", "MPN": "TBD: WSL2512R0500FEA",
            "Datasheet": VISHAY,
            "Description": "Low-side shunt in the SENSEU/SENSEVW return (50 mV/A into the INA240)"},
    "R1": {**R10K, "Description": "EN/nFAULT open-drain pull-up (bidirectional enable/fault line)"},
    "R2": {**R100, "Description": "Series protection on the driver-driven nFAULT direction of EN"},
    "R3": {**R10K, "Description": "STBY pull-down: power stage in standby until the host enables"},
    "R4": {**R10K, "Description": "H1 pull-up (hall outputs are open-collector)"},
    "R5": {**R10K, "Description": "H2 pull-up (hall outputs are open-collector)"},
    "R6": {**R10K, "Description": "H3 pull-up (hall outputs are open-collector)"},
    "R7": {**R100, "Description": "Series protection on the hall-driven HALL1 line"},
    "R8": {**R100, "Description": "Series protection on the hall-driven HALL2 line"},
    "R9": {**R100, "Description": "Series protection on the hall-driven HALL3 line"},
    "R11": {**R10K, "Description": "INA240 REF divider top: mid-rail for bidirectional sensing"},
    "R12": {**R10K, "Description": "INA240 REF divider bottom (zero current reads 3V3/2 = 0x800 ish)"},
    "R13": {**R100, "Description": "Series protection on the ADC-driven MISO line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "VM bulk reservoir"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L",
           "Description": "VM bulk reservoir"},
    "C3": {**MUR104, "Description": "VM high-frequency decoupling at the driver"},
    "C4": {**MUR104, "Description": "INA240 supply decoupling"},
    "C5": {**MUR104, "Description": "ADS7042 AVDD/DVDD decoupling"},
    "C6": {**MUR104, "Description": "Mid-rail reference filter"},
    "C7": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Analog 3V3 bulk for the sense chain"},
})

# --- pad nets (mirror the exported schematic netlist) ----------------------
pcb.connect({
    "J1": {"1": "INUH", "2": "INUL", "3": "INVH", "4": "INVL",
           "5": "INWH", "6": "INWL", "7": "EN", "8": "STBY",
           "9": "GND", "10": "GND", "11": "3V3", "12": "3V3"},
    "J3": {"1": "CS_N", "2": "HALL1", "3": "J3_3_NC", "4": "HALL2",
           "5": "MISO", "6": "HALL3", "7": "SCK", "8": "J3_8_NC",
           "9": "GND", "10": "GND", "11": "3V3", "12": "3V3"},
    "U1": {"1": "INUL", "2": "INUH", "3": "OUTU", "4": "SNS_P",
           "5": "U1_5_NC", "6": "VMOT", "7": "GND", "8": "OUTV",
           "9": "SNS_P", "10": "OUTW", "11": "INWL", "12": "INWH",
           "13": "EN_FLT", "14": "STBY", "15": "INVL", "16": "INVH",
           "17": "GND"},
    "U2": {"1": "GND", "2": "GND", "3": "VREF_MID", "4": "GND",
           "5": "INA_OUT", "6": "3V3", "7": "VREF_MID", "8": "SNS_P"},
    "U3": {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "CS_N",
           "5": "GND", "6": "INA_OUT", "7": "3V3", "8": "GND"},
    "J2": {"1": "VMOT", "2": "GND"},
    "J4": {"1": "OUTU", "2": "OUTV", "3": "OUTW"},
    "J5": {"1": "3V3", "2": "GND", "3": "H1_RAW", "4": "H2_RAW", "5": "H3_RAW"},
    "R1": {"1": "3V3", "2": "EN_FLT"},
    "R2": {"1": "EN_FLT", "2": "EN"},
    "R3": {"1": "STBY", "2": "GND"},
    "R4": {"1": "3V3", "2": "H1_RAW"},
    "R5": {"1": "3V3", "2": "H2_RAW"},
    "R6": {"1": "3V3", "2": "H3_RAW"},
    "R7": {"1": "H1_RAW", "2": "HALL1"},
    "R8": {"1": "H2_RAW", "2": "HALL2"},
    "R9": {"1": "H3_RAW", "2": "HALL3"},
    "R10": {"1": "SNS_P", "2": "GND"},
    "R11": {"1": "3V3", "2": "VREF_MID"},
    "R12": {"1": "VREF_MID", "2": "GND"},
    "R13": {"1": "ADC_SDO", "2": "MISO"},
    "C1": {"1": "VMOT", "2": "GND"},
    "C2": {"1": "VMOT", "2": "GND"},
    "C3": {"1": "VMOT", "2": "GND"},
    "C4": {"1": "3V3", "2": "GND"},
    "C5": {"1": "3V3", "2": "GND"},
    "C6": {"1": "VREF_MID", "2": "GND"},
    "C7": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones(margin=0.6)

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
# Parity is already clean; this only lays copper.  B.Cu is the through-highway
# (passes under F.Cu SMD pads freely); F.Cu carries short pad stubs.  Buses that
# must cross are split across the two layers so crossings become inter-layer.
F = pcbnew.F_Cu
B = pcbnew.B_Cu
SIG, ESC, P3, VM, PH = 0.25, 0.2, 0.4, 0.6, 0.5


def P(ref, pad):
    return pcb.pad_xy(ref, pad)


# --- U1 (VQFN-16) escape stubs ---------------------------------------------
ESC_U1 = {
    "1": ("INUL", (147.6, 120.25)), "2": ("INUH", (147.6, 120.75)),
    "3": ("OUTU", (147.6, 121.25)), "4": ("SNS_P", (147.6, 121.75)),
    "6": ("VMOT", (149.75, 123.6)), "7": ("GND", (150.25, 123.6)),
    "8": ("OUTV", (150.75, 123.6)),
    "9": ("SNS_P", (152.4, 121.75)), "10": ("OUTW", (152.4, 121.25)),
    "11": ("INWL", (152.4, 120.75)), "12": ("INWH", (152.4, 120.25)),
    "13": ("EN_FLT", (150.75, 118.4)), "14": ("STBY", (150.25, 118.4)),
    "15": ("INVL", (149.75, 118.4)), "16": ("INVH", (149.25, 118.4)),
}
eU1 = {pin: end for pin, (_n, end) in ESC_U1.items()}
for pin, (net, end) in ESC_U1.items():
    pcb.track(net, [P("U1", pin), end], ESC, F)

# --- U3 (VSSOP-8) escape stubs ---------------------------------------------
for pin in ("1", "2", "3", "4"):
    net = {"1": "3V3", "2": "SCK", "3": "ADC_SDO", "4": "CS_N"}[pin]
    pcb.track(net, [P("U3", pin), (119.0, P("U3", pin)[1])], ESC, F)
for pin in ("5", "6", "7", "8"):
    net = {"5": "GND", "6": "INA_OUT", "7": "3V3", "8": "GND"}[pin]
    pcb.track(net, [P("U3", pin), (125.0, P("U3", pin)[1])], ESC, F)

# ===========================================================================
# VMOT : wide F.Cu, drive island only.
# ===========================================================================
pcb.track("VMOT", [P("J2", "1"), (156.0, 107.0), (149.05, 107.0), P("C1", "1")], VM, F)
pcb.track("VMOT", [P("C1", "1"), P("C2", "1")], VM, F)
pcb.track("VMOT", [P("C2", "1"), (149.05, 110.5)], VM, F)
pcb.via("VMOT", 149.05, 110.5)
pcb.track("VMOT", [(149.05, 110.5), (142.3, 110.5), (142.3, 128.775)], VM, B)
pcb.via("VMOT", 142.3, 128.775)
pcb.track("VMOT", [(142.3, 128.775), P("C3", "1")], SIG, F)
pcb.track("VMOT", [P("C3", "1"), (148.5, 128.775), (148.5, 123.6), eU1["6"]], SIG, F)

# ===========================================================================
# Phases : all on B.Cu to J4 (nested channels, no mutual crossings).
# ===========================================================================
pcb.via("OUTU", 147.0, 122.3)
pcb.track("OUTU", [eU1["3"], (147.0, 121.5), (147.0, 122.3)], ESC, F)
pcb.track("OUTU", [(147.0, 122.3), (147.0, 126.5), (160.0, 126.5), (160.0, 128.0), P("J4", "1")], PH, B)
pcb.via("OUTV", 150.75, 124.8)
pcb.track("OUTV", [eU1["8"], (150.75, 124.8)], ESC, F)
pcb.track("OUTV", [(150.75, 124.8), (150.75, 125.3), (165.08, 125.3), (165.08, 128.0), P("J4", "2")], PH, B)
pcb.via("OUTW", 153.2, 122.5)
pcb.track("OUTW", [eU1["10"], (153.2, 121.25), (153.2, 122.5)], ESC, F)
pcb.track("OUTW", [(153.2, 122.5), (153.2, 124.0), (170.16, 124.0), P("J4", "3")], PH, B)

# ===========================================================================
# 3V3 : right cluster + left B.Cu trunk (x=113.5) + one F.Cu cross-link.
# ===========================================================================
pcb.track("3V3", [P("J1", "11"), P("J1", "12")], SIG, F)
pcb.track("3V3", [P("J1", "11"), (137.3, 131.0)], P3, B)
pcb.via("3V3", 137.3, 131.0)
pcb.track("3V3", [(137.3, 131.0), (141.1, 131.0), P("R1", "1")], SIG, F)
pcb.track("3V3", [(137.3, 131.0), (113.5, 131.0)], P3, F)
pcb.via("3V3", 113.5, 131.0)
pcb.track("3V3", [P("J3", "11"), P("J3", "12")], SIG, F)
pcb.track("3V3", [P("J3", "11"), (113.5, 150.0)], SIG, F)
pcb.via("3V3", 113.5, 150.0)
pcb.track("3V3", [(113.5, 150.0), (113.5, 108.0)], P3, B)
pcb.track("3V3", [(113.5, 133.5), P("C5", "1")], SIG, B); pcb.via("3V3", *P("C5", "1"))
pcb.track("3V3", [(113.5, 126.635), P("U2", "6")], SIG, B); pcb.via("3V3", *P("U2", "6"))
pcb.track("3V3", [(113.5, 120.775), P("C4", "1")], SIG, B); pcb.via("3V3", *P("C4", "1"))
pcb.track("3V3", [(113.5, 129.175), (106.0, 129.175), P("R11", "1")], SIG, B); pcb.via("3V3", *P("R11", "1"))
pcb.track("3V3", [(113.5, 108.0), (104.0, 108.0), P("J5", "1")], SIG, B)
pcb.track("3V3", [(113.5, 108.5), P("R4", "1")], SIG, B); pcb.via("3V3", *P("R4", "1"))
pcb.track("3V3", [(113.5, 111.5), P("R5", "1")], SIG, B); pcb.via("3V3", *P("R5", "1"))
pcb.track("3V3", [(113.5, 114.5), P("R6", "1")], SIG, B); pcb.via("3V3", *P("R6", "1"))
pcb.track("3V3", [(113.5, 144.0), (105.225, 144.0), P("C7", "1")], SIG, B); pcb.via("3V3", *P("C7", "1"))
# U3 3V3 (pin1 left fan, pin7 right fan).
pcb.via("3V3", 115.0, 137.5)
pcb.track("3V3", [(119.0, 139.25), (115.0, 137.5)], ESC, F)
pcb.track("3V3", [(115.0, 137.5), (113.5, 137.5)], SIG, B)
pcb.via("3V3", 129.0, 138.5)
pcb.track("3V3", [(125.0, 139.75), (129.0, 138.5)], ESC, F)
pcb.track("3V3", [(129.0, 138.5), (129.0, 135.0), (120.0, 135.0), (120.0, 133.5), P("C5", "1")], SIG, B)

# ===========================================================================
# Gate inputs.  B.Cu vertical lanes; bottom jogs split F/B; top jogs F.
# ===========================================================================
def lane(net, j1pad, lane_x, bot_y, top, blayer):
    jp = P("J1", j1pad)
    pcb.track(net, [jp, (jp[0], bot_y), (lane_x, bot_y)], SIG, blayer)
    if blayer == F:
        pcb.via(net, lane_x, bot_y)
    pcb.track(net, [(lane_x, bot_y), (lane_x, top[0][1])], SIG, B)
    pcb.via(net, lane_x, top[0][1])
    pcb.track(net, top, SIG, F)

lane("INUH", "1", 146.19, 149.0, [(146.19, 121.25), eU1["2"]], B)
lane("INUL", "2", 143.65, 157.0, [(143.65, 120.25), eU1["1"]], F)
lane("INVH", "3", 136.20, 146.5, [(136.2, 117.8), (149.25, 117.8), eU1["16"]], F)
lane("INVL", "4", 135.00, 155.8, [(135.0, 117.2), (149.75, 117.2), eU1["15"]], F)
lane("STBY", "8", 138.57, 155.7, [(138.57, 116.6), (150.25, 116.6), eU1["14"]], B)
pcb.via("STBY", 150.25, 116.6)
pcb.track("STBY", [(150.25, 116.6), (150.25, 111.0), (162.0, 111.0), (162.0, 120.0), P("R3", "1")], SIG, B)
pcb.via("STBY", *P("R3", "1"))
# INWH : down the right on F.Cu, across (above J1.5) into J1.5.
pcb.track("INWH", [eU1["12"], (155.0, 120.25), (155.0, 147.5)], SIG, F)
pcb.via("INWH", 155.0, 147.5)
pcb.track("INWH", [(155.0, 147.5), (146.8, 147.5)], SIG, B)
pcb.via("INWH", 146.8, 147.5)
pcb.track("INWH", [(146.8, 147.5), (144.92, 147.5), P("J1", "5")], SIG, F)
# INWL : down the right on F.Cu, along the bottom to J1.6.
pcb.track("INWL", [eU1["11"], (154.0, 120.75), (154.0, 156.5)], SIG, F)
pcb.via("INWL", 154.0, 156.5)
pcb.track("INWL", [(154.0, 156.5), (144.92, 156.5), P("J1", "6")], SIG, B)

# ===========================================================================
# EN / EN_FLT.
# ===========================================================================
pcb.track("EN", [P("J1", "7"), (142.38, 149.0), (141.1, 149.0), P("R2", "2")], SIG, B)
pcb.via("EN", *P("R2", "2"))
pcb.track("EN_FLT", [P("R1", "2"), P("R2", "1")], SIG, F)
pcb.track("EN_FLT", [P("R1", "2"), (144.5, 134.825)], SIG, F)
pcb.via("EN_FLT", 144.5, 134.825)
pcb.track("EN_FLT", [(144.5, 134.825), (144.5, 117.5), (151.5, 117.5)], SIG, B)
pcb.via("EN_FLT", 151.5, 117.5)
pcb.track("EN_FLT", [(151.5, 117.5), eU1["13"]], SIG, F)

# ===========================================================================
# SNS_P : both sense pins -> shunt R10 -> INA (short kelvin).  All F.
# ===========================================================================
pcb.track("SNS_P", [eU1["4"], (147.6, 122.963), (133.5, 122.963), P("R10", "1")], SIG, F)
# pin9 sense joins pin4 locally, tucked under U1 on B.Cu.
pcb.track("SNS_P", [eU1["9"], (152.0, 123.5)], ESC, F)
pcb.via("SNS_P", 152.0, 123.5)
pcb.track("SNS_P", [(152.0, 123.5), (147.8, 123.5)], SIG, B)
pcb.via("SNS_P", 147.8, 123.5)
pcb.track("SNS_P", [(147.8, 123.5), (147.6, 122.963)], SIG, F)
pcb.track("SNS_P", [P("R10", "1"), (126.0, 124.095), (119.5, 124.095)], SIG, F)
pcb.via("SNS_P", 119.5, 124.095)
pcb.track("SNS_P", [(119.5, 124.095), P("U2", "8")], SIG, B)
pcb.via("SNS_P", *P("U2", "8"))

# ===========================================================================
# INA / ADC sense chain.
# ===========================================================================
pcb.via("INA_OUT", 116.475, 129.5)
pcb.track("INA_OUT", [P("U2", "5"), (116.475, 129.5)], SIG, F)
pcb.track("INA_OUT", [(116.475, 129.5), (116.475, 132.3), (130.0, 132.3), (130.0, 140.25)], SIG, B)
pcb.via("INA_OUT", 130.0, 140.25)
pcb.track("INA_OUT", [(130.0, 140.25), (125.0, 140.25)], SIG, F)
pcb.via("SCK", 116.0, 139.75)
pcb.track("SCK", [(119.0, 139.75), (116.0, 139.75)], ESC, F)
pcb.track("SCK", [(116.0, 139.75), (116.0, 150.0), (119.52, 150.0), P("J3", "7")], SIG, B)
pcb.via("CS_N", 118.5, 141.5)
pcb.track("CS_N", [(119.0, 140.75), (118.5, 141.5)], ESC, F)
pcb.track("CS_N", [(118.5, 141.5), (118.5, 149.5), (127.14, 149.5), P("J3", "1")], SIG, B)
pcb.track("ADC_SDO", [(119.0, 140.25), (116.8, 140.25), (116.8, 143.0), (129.175, 143.0), P("R13", "1")], SIG, F)
pcb.track("MISO", [P("R13", "2"), (130.825, 149.8), (122.06, 149.8), P("J3", "5")], SIG, F)

# ===========================================================================
# VREF mid-rail.
# ===========================================================================
pcb.track("VREF_MID", [P("R11", "2"), P("R12", "1")], SIG, F)
pcb.track("VREF_MID", [P("R11", "2"), (108.0, 130.825), (108.0, 126.635), (111.525, 126.635), P("U2", "3")], SIG, F)
pcb.track("VREF_MID", [P("U2", "7"), (118.5, 125.365), (118.5, 122.0), (104.5, 122.0)], SIG, F)
pcb.via("VREF_MID", 104.5, 122.0)
pcb.track("VREF_MID", [(104.5, 122.0), (104.5, 138.775), P("C6", "1")], SIG, B)
pcb.via("VREF_MID", *P("C6", "1"))
pcb.track("VREF_MID", [P("C6", "1"), (108.5, 138.775), (108.5, 133.675), P("R12", "1")], SIG, B)
pcb.via("VREF_MID", *P("R12", "1"))

# ===========================================================================
# Halls.  H*_RAW: pull-up (F) + J5 tap + series R (B margin).  HALLx: fan below J3.
# ===========================================================================
pcb.track("H1_RAW", [P("R4", "2"), (108.825, 109.6), (105.7, 109.6), (105.7, 113.08), P("J5", "3")], SIG, F)
pcb.track("H1_RAW", [P("R7", "1"), (100.9, 146.0), (100.9, 113.08), P("J5", "3")], SIG, F)
pcb.via("H1_RAW", 105.175, 146.0)
pcb.track("H2_RAW", [P("R5", "2"), (108.825, 112.6), (106.2, 112.6), (106.2, 115.62), P("J5", "4")], SIG, F)
pcb.track("H2_RAW", [P("R8", "1"), (101.6, 149.5), (101.6, 115.62), P("J5", "4")], SIG, B)
pcb.via("H2_RAW", 101.6, 149.5)
pcb.via("H2_RAW", 105.175, 149.5)
pcb.track("H3_RAW", [P("R6", "2"), (108.825, 115.6), (106.7, 115.6), (106.7, 118.16), P("J5", "5")], SIG, F)
pcb.track("H3_RAW", [P("R9", "1"), (111.175, 145.0), (102.3, 145.0), (102.3, 118.16), P("J5", "5")], SIG, B)
pcb.via("H3_RAW", 111.175, 145.0)
# HALLx : planar fan below J3 (channels y155/156/157; HALL2 offset to x=108).
pcb.track("HALL3", [P("R9", "2"), (112.825, 155.5), (122.06, 155.5), P("J3", "6")], SIG, B)
pcb.via("HALL3", *P("R9", "2"))
pcb.track("HALL2", [P("R8", "2"), (108.8, 150.5), (108.8, 156.0), (124.6, 156.0), P("J3", "4")], SIG, F)
pcb.track("HALL1", [P("R7", "2"), (106.825, 147.0), (107.8, 147.5), (107.8, 157.0), (127.14, 157.0), P("J3", "2")], SIG, B)
pcb.via("HALL1", *P("R7", "2"))
pcb.via("H3_RAW", *P("R9", "1"))

# ===========================================================================
# GND : pours carry it; stitch every SMD-only GND pad to the pour with a via.
# ===========================================================================
pcb.via("GND", 150.0, 121.0)            # U1 exposed pad
pcb.track("GND", [eU1["7"], (150.0, 124.6)], ESC, F); pcb.via("GND", 150.0, 124.6)
pcb.track("GND", [P("R10", "2"), (126.0, 119.0), (115.0, 120.8)], SIG, F)
pcb.via("GND", 115.0, 120.8)
pcb.track("GND", [(115.0, 120.8), (115.0, 124.5)], SIG, B)
pcb.via("GND", 115.0, 124.5)
pcb.track("GND", [(115.0, 124.5), P("U2", "1")], SIG, F)
pcb.connect_pad("GND", "U2", "2", [pcb.via("GND", 109.8, 125.365)], SIG)
pcb.connect_pad("GND", "U2", "4", [pcb.via("GND", 109.8, 127.905)], SIG)
pcb.via("GND", 131.0, 141.5)
pcb.track("GND", [(125.0, 140.75), (131.0, 141.5)], ESC, F)
pcb.via("GND", 128.0, 137.0)
pcb.track("GND", [(125.0, 139.25), (128.0, 137.0)], ESC, F)
for ref, pad in (("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"), ("C5", "2"),
                 ("C6", "2"), ("C7", "2"), ("R3", "2"), ("R10", "2"), ("R12", "2")):
    pcb.via("GND", *P(ref, pad))

pcb.save()
