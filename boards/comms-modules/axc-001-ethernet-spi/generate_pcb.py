#!/usr/bin/env python3
"""Generate the AXC-001 W5500 SPI Ethernet PMOD module PCB (54 x 60 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
-------------
- Larger-than-default frame (100,100)-(154,160): a W5500 LQFP-48, a 25 MHz
  crystal, the WIZnet analog termination bank and a Hanrun HR911105A
  integrated-magnetics RJ45 do not fit the 20x25 sensor outline. Recorded in
  LAYOUT_REVIEW_NOTES.md.
- The PMOD plug J1 carries 3.3V logic + GND only (SPI, ~INT, ~RST). It sits on
  the bottom edge (rotation 270) like the sensor template. No board power comes
  from anywhere else: the RJ45 magnetics center taps run off 3V3A, which is the
  PMOD 3V3 rail split through ferrite bead FB1 - so no separate power connector
  is required.
- U1 is rotated 270 so its SPI + crystal edge faces down toward J1 and its
  MDI/analog edge faces up toward the RJ45. The crystal sits directly below U1;
  the termination bank and RJ45 stack above it. GND pours on both layers carry
  GND; SMD GND pads connect to the pour, through-hole GND pads (J2, J1) tie to
  it directly. Signal crossings hop to B.Cu.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-001-ethernet-spi"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-001 W5500 SPI Ethernet PMOD Module",
    rev="0.1-layout",
    size=(54.0, 60.0),
)

# --- nets (mirror the exported schematic net names exactly) ------------------
pcb.add_nets({
    "3V3": "/3V3",
    "3V3A": "/3V3A",
    "GND": "/GND",
    "ACT_LED_A": "/ACT_LED_A",
    "ACT_LED_N": "/ACT_LED_N",
    "CS_N": "/CS_N",
    "EXRES1": "/EXRES1",
    "INT_N": "/INT_N",
    "LINK_LED_A": "/LINK_LED_A",
    "LINK_LED_N": "/LINK_LED_N",
    "MISO": "/MISO",
    "MOSI": "/MOSI",
    "RCT": "/RCT",
    "RST_N": "/RST_N",
    "RXN": "/RXN",
    "RXN_T": "/RXN_T",
    "RXP": "/RXP",
    "RXP_T": "/RXP_T",
    "SCK": "/SCK",
    "TCT": "/TCT",
    "TOCAP": "/TOCAP",
    "TXN": "/TXN",
    "TXP": "/TXP",
    "V1V2": "/V1V2",
    "W5500_INT_N": "/W5500_INT_N",
    "W5500_MISO": "/W5500_MISO",
    "XI": "/XI",
    "XO": "/XO",
    # single-pad "no-connect" nets from the schematic (kept for parity)
    "NC_J1_6": "unconnected-(J1-Pin_6-Pad6)",
    "NC_J1_8": "unconnected-(J1-Pin_8-Pad8)",
    "NC_J2_7": "unconnected-(J2-NC-Pad7)",
    "NC_U1_7": "unconnected-(U1-DNC-Pad7)",
    "NC_U1_26": "unconnected-(U1-DUPLED-Pad26)",
    "NC_U1_12": "unconnected-(U1-NC-Pad12)",
    "NC_U1_13": "unconnected-(U1-NC-Pad13)",
    "NC_U1_46": "unconnected-(U1-NC-Pad46)",
    "NC_U1_47": "unconnected-(U1-NC-Pad47)",
    "NC_U1_45": "unconnected-(U1-PMODE0-Pad45)",
    "NC_U1_44": "unconnected-(U1-PMODE1-Pad44)",
    "NC_U1_43": "unconnected-(U1-PMODE2-Pad43)",
    "NC_U1_24": "unconnected-(U1-SPDLED-Pad24)",
    "NC_U1_18": "unconnected-(U1-VBG-Pad18)",
})

# --- placement ---------------------------------------------------------------
pcb.add("Package_QFP", "LQFP-48_7x7mm_P0.5mm", "U1", "W5500", 142.0, 130.0, 270)
pcb.add("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y1", "25MHz 12pF",
        140.0, 137.5, 0)
pcb.add("Connector_RJ", "RJ45_Hanrun_HR911105A_Horizontal", "J2", "HR911105A",
        130.0, 113.0, 180)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 138.0, 155.5, 270,
        hide_reference=False, silk_to_fab=True)

# crystal support. Y1 (placed above) sits below U1's XI/XO pins (30/31), west
# enough that its XO pad clears the SPI escape corridor on U1's SE corner.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "12.4k 1%", 124.5, 132.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "1M", 140.0, 141.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "18pF 50V C0G", 136.0, 139.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "18pF 50V C0G", 144.0, 139.0, 90)

# analog termination bank: a clear row at y=122.5 between the J2 MDI pins
# (x 123.7..130) and U1's top-left pins. Placed to the RIGHT of every J2 pin so
# each MDI net can run as a single monotonic B.Cu lane in the y117.8..121.3 band
# without the tap risers crossing the J2 fan-in. TX shunts R1/R2 sit in the open
# area to the right of U1 and tap the TXP/TXN lanes there.
# RX / center-tap taps: 3.1 mm pitch (0603 courtyard is ~2.96 mm long), all
# kept right of their own J2 pin x so each MDI lane stays monotonic.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "10nF 50V X7R", 124.5, 122.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "6.8nF 50V X7R", 127.6, 122.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "49.9R 1%", 130.7, 122.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "6.8nF 50V X7R", 133.8, 122.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "49.9R 1%", 136.9, 122.5, 0)
# TX shunts, TCT feed + cap sit in the open area right of U1, tapping the
# 3V3A / TXP / TXN / TCT lanes there.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10R 1%", 145.0, 120.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "49.9R 1%", 148.5, 120.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "49.9R 1%", 151.5, 120.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "22nF 50V X7R", 148.0, 123.5, 0)

# left-side decoupling (U1 3V3A / TOCAP / V1V2 pins face left): 2 rows of 4 to
# the left of U1's left edge (x=137.8). 0603 courtyard is ~3.0 mm long, so use
# 4.0 mm row pitch and 3.5 mm column pitch.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C9", "100nF 16V X7R", 135.0, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C10", "100nF 16V X7R", 131.5, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C11", "100nF 16V X7R", 128.0, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C7", "4.7uF 10V X5R", 124.5, 128.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C8", "10nF 50V X7R", 135.0, 132.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C12", "100nF 16V X7R", 131.5, 132.0, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C15", "10uF 10V X5R", 128.0, 132.0, 90)

# ferrite bead 3V3 -> 3V3A (west of the crystal group)
pcb.add("Inductor_SMD", "L_0603_1608Metric", "FB1", "120R@100MHz", 132.5, 141.0, 0)

# host-side support (SPI series / pull-ups) between U1 and J1
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R12", "100R", 138.0, 145.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R13", "100R", 142.0, 145.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R10", "10k", 142.0, 143.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 134.5, 145.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C13", "100nF 16V X7R", 131.0, 148.5, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C14", "10uF 10V X5R", 127.0, 148.5, 0)

# LED current-limit resistors near the RJ45 LEDs
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "330R", 137.5, 108.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "330R", 114.0, 108.0, 90)

# --- procurement fields (mirror schematic for parity) ------------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
W5500_DS = "https://docs.wiznet.io/img/products/w5500/W5500_ds_v110e.pdf"


def cap(mpn, desc):
    return {"Manufacturer": "Murata", "MPN": mpn, "Description": desc}


def res(mpn, desc):
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO, "Description": desc}


pcb.set_fields({
    "C1": cap("GRM1885C1H180JA01D", "Crystal load cap (2x(CL-Cstray), CL=12pF, Cstray~3pF)"),
    "C2": cap("GRM1885C1H180JA01D", "Crystal load cap"),
    "C3": cap("GRM188R71H223KA01D", "TX center-tap decoupling"),
    "C4": cap("GRM188R71H682KA01D", "RX+ AC termination cap"),
    "C5": cap("GRM188R71H682KA01D", "RX- AC termination cap"),
    "C6": cap("GRM188R71H103KA01D", "RX center-tap decoupling"),
    "C7": cap("GRM188R61A475KE15D", "Internal 1.2V regulator TOCAP cap (4.7uF per datasheet)"),
    "C8": cap("GRM188R71H103KA01D", "1V2OUT cap (10nF per datasheet)"),
    "C9": cap("GRM188R71C104KA01D", "3V3A decoupling"),
    "C10": cap("GRM188R71C104KA01D", "3V3A decoupling"),
    "C11": cap("GRM188R71C104KA01D", "3V3A decoupling"),
    "C12": cap("GRM188R71C104KA01D", "3V3A decoupling"),
    "C13": cap("GRM188R71C104KA01D", "3V3 decoupling"),
    "C14": cap("GRM21BR61A106KE19L", "Digital rail bulk"),
    "C15": cap("GRM21BR61A106KE19L", "Analog rail bulk"),
    "FB1": {"Manufacturer": "Murata", "MPN": "BLM18AG121SN1D",
            "Description": "3V3 -> 3V3A analog-rail isolation bead (reference: HH-1M1608-121JT class)"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "Hanrun", "MPN": "HR911105A",
           "Datasheet": "https://www.lcsc.com/datasheet/C12074.pdf",
           "Description": "RJ45 MagJack, integrated 10/100 magnetics + green/yellow LEDs"},
    "R1": res("RC0603FR-0749R9L", "TX+ line pull-up (WIZnet reference termination)"),
    "R2": res("RC0603FR-0749R9L", "TX- line pull-up"),
    "R3": res("RC0603FR-0710RL", "TX center-tap feed from 3V3A (reference: 10R + 22nF)"),
    "R4": res("RC0603FR-0749R9L", "RX+ AC termination series element"),
    "R5": res("RC0603FR-0749R9L", "RX- AC termination series element"),
    "R6": res("RC0603FR-0712K4L", "EXRES1 bias: exact 12.4k 1% to GND required by the W5500 datasheet"),
    "R7": res("RC0603FR-071ML", "Crystal feedback bias resistor (per WIZnet reference)"),
    "R8": res("RC0603FR-07330RL", "Green (link) LED current limit"),
    "R9": res("RC0603FR-07330RL", "Yellow (activity) LED current limit"),
    "R10": res("RC0603FR-0710KL", "~INT pull-up (open-drain output, pulled up on-module per line rule)"),
    "R11": res("RC0603FR-0710KL", "~RST idle pull-up so an unconfigured host cannot hold the part in reset"),
    "R12": res("RC0603FR-07100RL", "Series protection on the module-driven MISO line"),
    "R13": res("RC0603FR-07100RL", "Series protection on the module-driven ~INT line"),
    "U1": {"Manufacturer": "WIZnet", "MPN": "W5500", "Datasheet": W5500_DS,
           "Description": "Hardwired TCP/IP embedded Ethernet controller, SPI, 8 sockets"},
    "Y1": {"Manufacturer": "Abracon", "MPN": "TBD: ABM8-25.000MHZ class, CL=12pF",
           "Description": "25 MHz crystal, CL = 12 pF, 3.2x2.5 mm 4-pad"},
})

# --- pad nets (exactly as exported netlist) ----------------------------------
pcb.connect({
    "U1": {
        "1": "TXN", "2": "TXP", "3": "GND", "4": "3V3A", "5": "RXN", "6": "RXP",
        "7": "NC_U1_7", "8": "3V3A", "9": "GND", "10": "EXRES1", "11": "3V3A",
        "12": "NC_U1_12", "13": "NC_U1_13", "14": "GND", "15": "3V3A", "16": "GND",
        "17": "3V3A", "18": "NC_U1_18", "19": "GND", "20": "TOCAP", "21": "3V3A",
        "22": "V1V2", "23": "GND", "24": "NC_U1_24", "25": "LINK_LED_N",
        "26": "NC_U1_26", "27": "ACT_LED_N", "28": "3V3", "29": "GND",
        "30": "XI", "31": "XO", "32": "CS_N", "33": "SCK", "34": "W5500_MISO",
        "35": "MOSI", "36": "W5500_INT_N", "37": "RST_N", "38": "GND",
        "39": "GND", "40": "GND", "41": "GND", "42": "GND", "43": "NC_U1_43",
        "44": "NC_U1_44", "45": "NC_U1_45", "46": "NC_U1_46", "47": "NC_U1_47",
        "48": "GND",
    },
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "INT_N", "4": "RST_N", "6": "NC_J1_6", "8": "NC_J1_8", "10": "GND", "12": "3V3",
    },
    "J2": {
        "1": "TXP", "2": "TXN", "3": "RXP", "4": "TCT", "5": "RCT", "6": "RXN",
        "7": "NC_J2_7", "8": "GND", "9": "LINK_LED_A", "10": "LINK_LED_N",
        "11": "ACT_LED_N", "12": "ACT_LED_A", "SH": "GND",
    },
    "Y1": {"1": "XI", "2": "GND", "3": "XO", "4": "GND"},
    "C1": {"1": "XI", "2": "GND"},
    "C2": {"1": "XO", "2": "GND"},
    "C3": {"1": "TCT", "2": "GND"},
    "C4": {"1": "RXP_T", "2": "GND"},
    "C5": {"1": "RXN_T", "2": "GND"},
    "C6": {"1": "RCT", "2": "GND"},
    "C7": {"1": "TOCAP", "2": "GND"},
    "C8": {"1": "V1V2", "2": "GND"},
    "C9": {"1": "3V3A", "2": "GND"},
    "C10": {"1": "3V3A", "2": "GND"},
    "C11": {"1": "3V3A", "2": "GND"},
    "C12": {"1": "3V3A", "2": "GND"},
    "C13": {"1": "3V3", "2": "GND"},
    "C14": {"1": "3V3", "2": "GND"},
    "C15": {"1": "3V3A", "2": "GND"},
    "FB1": {"1": "3V3", "2": "3V3A"},
    "R1": {"1": "3V3A", "2": "TXP"},
    "R2": {"1": "3V3A", "2": "TXN"},
    "R3": {"1": "3V3A", "2": "TCT"},
    "R4": {"1": "RXP", "2": "RXP_T"},
    "R5": {"1": "RXN", "2": "RXN_T"},
    "R6": {"1": "EXRES1", "2": "GND"},
    "R7": {"1": "XI", "2": "XO"},
    "R8": {"1": "3V3", "2": "LINK_LED_A"},
    "R9": {"1": "3V3", "2": "ACT_LED_A"},
    "R10": {"1": "3V3", "2": "W5500_INT_N"},
    "R11": {"1": "3V3", "2": "RST_N"},
    "R12": {"1": "W5500_MISO", "2": "MISO"},
    "R13": {"1": "W5500_INT_N", "2": "INT_N"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing (filled in after inspecting pad coordinates) --------------------

pcb.save()
