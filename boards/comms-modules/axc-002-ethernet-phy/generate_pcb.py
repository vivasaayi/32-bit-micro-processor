#!/usr/bin/env python3
"""Generate the AXC-002 LAN8720A RMII Ethernet PHY dual-PMOD module PCB.

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent
-------------
- 84 x 70 mm 2-layer board (recorded in LAYOUT_REVIEW_NOTES.md).  Two PMOD
  plugs on 0.9" (22.86 mm) centres on the bottom edge, rot 270, bodies flush
  to the edge with the mating pins overhanging:
    J1 (right)  = RMII DATA: TXD0/1, TX_EN, MDC, RXD0/1, RX_ER, CRS_DV
    J3 (left)   = MGMT/CLK : MDIO, REF_CLK, ~INT, ~RST
- U1 (LAN8720A, VQFN-24) sits centre-right, rot 0.  Its pin sides fan out to
  the right places:
    TOP    (19-24) = MDI pairs TXP/TXN/RXP/RXN + one 3V3A + RBIAS -> RJ45 above
    BOTTOM (7-12)  = RX group PHY_RXD0/1, PHY_RXER, PHY_CRS_DV + MDIO + 3V3
    RIGHT  (13-18) = MDC, ~INT, ~RST, TX_EN, TXD0, TXD1
    LEFT   (1-6)   = 3V3A, NINTSEL, REGOFF, XTAL2(NC), PHY_CLKIN, VDDCR
- RJ45 MagJack J2 (HR911105A) at the top edge, rot 180 so its 8 magnetics
  pads face down toward U1.  It is given a GENEROUS courtyard-clear zone: the
  49.9R MDI line pull-ups (R1-R4) and the centre-tap caps (C1/C2) sit BELOW
  the jack in the U1<->jack corridor, never under the jack body.
- REF_CLK clocking: JP1 selects host 50 MHz (J3.2 -> REF_CLK, default 1-2) or
  the on-board oscillator U2 (DNP, 2-3).  The block sits between J3 and U1 so
  PHY_CLKIN -> U1.5 and REF_CLK -> J3 are short.  U2/R19 are DNP but placed
  and routed.
- GND poured on both layers; every SMD-only GND pad stitches to the pour with
  a via.  The RJ45 THT GND/shield and the PMOD THT GND pads land in the pour.

Power topology note (see LAYOUT_REVIEW_NOTES.md): this is a comms-line dual-
PMOD board.  Both PMOD plugs carry only 3.3 V logic + GND from the host; there
is NO separate power connector.  The RJ45 magnetics run on a 3V3A analog rail
derived on-board from 3V3 through ferrite bead FB1, exactly as the final
schematic defines it (parity is authoritative).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-002-ethernet-phy"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

LAN8720A_DS = "https://ww1.microchip.com/downloads/en/DeviceDoc/00002165B.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-002 LAN8720A RMII Ethernet PHY Dual-PMOD Module",
    rev="0.1-layout",
    origin=(100.0, 100.0),
    size=(84.0, 70.0),
)

# --- nets (mirror the exported schematic net names exactly) ------------------
pcb.add_nets({
    "3V3": "/3V3",
    "3V3A": "/3V3A",
    "GND": "/GND",
    "VDDCR": "/VDDCR",
    "TXD0": "/TXD0", "TXD1": "/TXD1", "TX_EN": "/TX_EN", "MDC": "/MDC",
    "MDIO": "/MDIO",
    "RXD0": "/RXD0", "RXD1": "/RXD1", "RX_ER": "/RX_ER", "CRS_DV": "/CRS_DV",
    "PHY_RXD0": "/PHY_RXD0", "PHY_RXD1": "/PHY_RXD1",
    "PHY_RXER": "/PHY_RXER", "PHY_CRS_DV": "/PHY_CRS_DV",
    "PHY_INT_N": "/PHY_INT_N", "INT_N": "/INT_N", "RST_N": "/RST_N",
    "REF_CLK": "/REF_CLK", "PHY_CLKIN": "/PHY_CLKIN", "OSC_OUT": "/OSC_OUT",
    "TXP": "/TXP", "TXN": "/TXN", "RXP": "/RXP", "RXN": "/RXN",
    "RBIAS": "/RBIAS", "REGOFF": "/REGOFF", "NINTSEL": "/NINTSEL",
    # single-pad no-connect nets kept for parity
    "J2_7_NC": "unconnected-(J2-NC-Pad7)",
    "J2_9_NC": "unconnected-(J2-Pad9)",
    "J2_10_NC": "unconnected-(J2-Pad10)",
    "J2_11_NC": "unconnected-(J2-Pad11)",
    "J2_12_NC": "unconnected-(J2-Pad12)",
    "J3_2_NC": "unconnected-(J3-Pin_2-Pad2)",
    "J3_4_NC": "unconnected-(J3-Pin_4-Pad4)",
    "J3_6_NC": "unconnected-(J3-Pin_6-Pad6)",
    "J3_8_NC": "unconnected-(J3-Pin_8-Pad8)",
    "U1_4_NC": "unconnected-(U1-XTAL2-Pad4)",
})

# --- placement ---------------------------------------------------------------
# PMOD plugs: bottom edge y = 170, origin y = 170 - 6.58 = 163.42.
YB = 163.42
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD A: RMII DATA", 160.0, YB, 270,
        hide_reference=False, silk_to_fab=True)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J3", "PMOD B: MGMT/CLK", 137.14, YB, 270,
        hide_reference=False, silk_to_fab=True)

# PHY, centre-right.
pcb.add("Package_DFN_QFN", "VQFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm_ThermalVias",
        "U1", "LAN8720A", 156.0, 140.0, 0)

# RJ45 MagJack at the top edge, rot 180 (magnetics pads face down toward U1).
pcb.add("Connector_RJ", "RJ45_Hanrun_HR911105A_Horizontal",
        "J2", "HR911105A", 168.0, 122.0, 180, hide_reference=False)

# MDI 49.9R line pull-ups (to 3V3A) + centre-tap caps: BELOW the jack, in the
# U1 <-> jack corridor (row A, y=130).  Never under the jack courtyard
# (RJ45 courtyard bottom is y=127.85).
# Ordered L->R as RXP, RXN, TXP, TXN to match U1's top-side pad order, so the
# four bottom runs to U1 fan straight in without crossing.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "49.9R 1%", 159.5, 130.0, 90)  # RXP
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "49.9R 1%", 161.5, 130.0, 90)  # RXN
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 163.5, 130.0, 90)  # RCT
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "49.9R 1%", 165.5, 130.0, 90)  # TXP
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "49.9R 1%", 167.5, 130.0, 90)  # TXN
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 169.5, 130.0, 90)  # TCT

# 3V3A analog decoupling + bulk + bead (row B, y=134).  MDI lines duck under
# this row on B.Cu, so it does not block the U1<->jack corridor.
pcb.add("Inductor_SMD", "L_0603_1608Metric", "FB1", "120R@100MHz", 154.0, 134.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C7", "100nF 16V X7R", 157.5, 134.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "100nF 16V X7R", 161.0, 134.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C9", "10uF 10V X5R", 165.0, 134.0, 0)

# 3V3 digital decoupling + bulk, left of U1 (row B continues left).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 149.5, 134.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C8", "10uF 10V X5R", 145.0, 134.0, 0)

# VDDCR (internal 1.2 V reg) caps in the clear band below the series row.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "1uF 10V X7R", 145.0, 154.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "470pF 50V C0G", 142.0, 154.0, 0)

# RBIAS + left-side straps.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "12.1k 1%", 150.0, 130.5, 0)   # RBIAS->GND
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R10", "10k", 150.0, 139.5, 90)      # NINTSEL
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 150.0, 141.5, 90)      # REGOFF->GND

# Strap row (y=146), L->R matching U1 bottom-pad order (RXD1,RXD0,RXER,CRS_DV).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R7", "10k", 150.0, 146.0, 0)        # MODE1 (PHY_RXD1)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R6", "10k", 153.0, 146.0, 0)        # MODE0 (PHY_RXD0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "10k", 156.0, 146.0, 0)        # PHYAD0 (PHY_RXER->GND)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R8", "10k", 159.0, 146.0, 0)        # MODE2 (PHY_CRS_DV)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R12", "1.5k", 146.0, 146.0, 0)      # MDIO pull-up

# Series row (y=150): PHY_* -> host RXD/CRS_DV/RXER, same L->R order.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R15", "100R", 150.0, 150.0, 0)      # RXD1
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R14", "100R", 153.0, 150.0, 0)      # RXD0
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R17", "100R", 156.0, 150.0, 0)      # RX_ER
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R16", "100R", 159.0, 150.0, 0)      # CRS_DV
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R13", "10k", 162.5, 143.0, 0)       # ~RST pull-up
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R18", "100R", 138.0, 153.0, 0)      # ~INT series

# REF_CLK block between J3 and U1.
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "REF_CLK SRC", 139.0, 146.0, 0)
pcb.add("Oscillator", "Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
        "U2", "50MHz OSC (DNP)", 128.0, 146.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R19", "100R", 131.0, 152.0, 0)      # OSC->host (DNP)

# --- procurement fields (mirror the schematic for parity) --------------------
def res(mpn, desc):
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO, "Description": desc}


def cap(mpn, desc):
    return {"Manufacturer": "Murata", "MPN": mpn, "Description": desc}


PMOD_FIELDS = {"Manufacturer": "generic",
               "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
               "Description": "PMOD peripheral plug (Digilent spec 1.2)"}
pcb.set_fields({
    "J1": PMOD_FIELDS,
    "J3": PMOD_FIELDS,
    "J2": {"Manufacturer": "Hanrun", "MPN": "HR911105A",
           "Datasheet": "https://www.lcsc.com/datasheet/C12074.pdf",
           "Description": "RJ45 MagJack, integrated 10/100 magnetics + LEDs (LEDs unused here)"},
    "U1": {"Manufacturer": "Microchip", "MPN": "LAN8720A-CP-TR",
           "Datasheet": LAN8720A_DS,
           "Description": "10/100 Ethernet PHY, RMII, VQFN-24"},
    "U2": {"Manufacturer": "Abracon", "MPN": "TBD: ASE-50.000MHZ-LC-T",
           "Datasheet": "https://abracon.com/Oscillators/ASE.pdf",
           "Description": "50 MHz 3.3 V CMOS oscillator, 3.2x2.5 mm; fit only for JP1 2-3 mode"},
    "JP1": {"Description": "1-2 (default): host 50 MHz from J3.2 -> XTAL1/CLKIN; 2-3: on-board oscillator"},
    "FB1": {"Manufacturer": "Murata", "MPN": "BLM18AG121SN1D",
            "Description": "3V3 -> 3V3A analog-rail isolation bead"},
    "R1": res("RC0603FR-0749R9L", "TX+ 49.9R 1% line pull-up (current-mode MDI termination)"),
    "R2": res("RC0603FR-0749R9L", "TX- 49.9R 1% line pull-up"),
    "R3": res("RC0603FR-0749R9L", "RX+ 49.9R 1% line pull-up"),
    "R4": res("RC0603FR-0749R9L", "RX- 49.9R 1% line pull-up"),
    "R5": res("RC0603FR-0712K1L", "RBIAS: exact 12.1k 1% to GND per datasheet"),
    "R6": res("RC0603FR-0710KL", "MODE0 strap high (with R7/R8: MODE=111, all-capable autoneg)"),
    "R7": res("RC0603FR-0710KL", "MODE1 strap high"),
    "R8": res("RC0603FR-0710KL", "MODE2 strap high"),
    "R9": res("RC0603FR-0710KL", "PHYAD0 strap low: PHY address 0"),
    "R10": res("RC0603FR-0710KL", "nINTSEL strap high: pin 14 is ~INT (not REFCLKO)"),
    "R11": res("RC0603FR-0710KL", "REGOFF strap low: internal 1.2V regulator enabled"),
    "R12": res("RC0603FR-071K5L", "MDIO bus pull-up (1.5k per LAN8720A datasheet)"),
    "R13": res("RC0603FR-0710KL", "~RST idle pull-up"),
    "R14": res("RC0603FR-07100RL", "Series protection on the PHY-driven RXD0 line"),
    "R15": res("RC0603FR-07100RL", "Series protection on the PHY-driven RXD1 line"),
    "R16": res("RC0603FR-07100RL", "Series protection on the PHY-driven CRS_DV line"),
    "R17": res("RC0603FR-07100RL", "Series protection on the PHY-driven RXER line"),
    "R18": res("RC0603FR-07100RL", "Series protection on the PHY-driven ~INT line"),
    "R19": res("RC0603FR-07100RL", "Oscillator-to-host feed for JP1 2-3 mode; fit together with U2"),
    "C1": cap("GRM188R71C104KA01D", "TX center-tap decoupling (place at J2 TCT)"),
    "C2": cap("GRM188R71C104KA01D", "RX center-tap decoupling (place at J2 RCT)"),
    "C3": cap("GRM188R71C104KA01D", "VDDIO decoupling"),
    "C4": cap("GRM188R71A105KA61D", "VDDCR (internal 1.2V regulator) 1uF per datasheet"),
    "C5": cap("GRM1885C1H471JA01D", "VDDCR 470pF per datasheet"),
    "C6": cap("GRM188R71C104KA01D", "VDD1A decoupling"),
    "C7": cap("GRM188R71C104KA01D", "VDD2A decoupling"),
    "C8": cap("GRM21BR61A106KE19L", "Digital rail bulk"),
    "C9": cap("GRM21BR61A106KE19L", "Analog rail bulk"),
})

# --- pad nets (mirror the exported schematic netlist exactly) ----------------
pcb.connect({
    "J1": {"1": "TXD0", "2": "RXD1", "3": "TXD1", "4": "CRS_DV", "5": "TX_EN",
           "6": "RX_ER", "7": "RXD0", "8": "MDC", "9": "GND", "10": "GND",
           "11": "3V3", "12": "3V3"},
    "J3": {"1": "MDIO", "2": "J3_2_NC", "3": "REF_CLK", "4": "J3_4_NC",
           "5": "INT_N", "6": "J3_6_NC", "7": "RST_N", "8": "J3_8_NC",
           "9": "GND", "10": "GND", "11": "3V3", "12": "3V3"},
    "U1": {"1": "3V3A", "2": "NINTSEL", "3": "REGOFF", "4": "U1_4_NC",
           "5": "PHY_CLKIN", "6": "VDDCR", "7": "PHY_RXD1", "8": "PHY_RXD0",
           "9": "3V3", "10": "PHY_RXER", "11": "PHY_CRS_DV", "12": "MDIO",
           "13": "MDC", "14": "PHY_INT_N", "15": "RST_N", "16": "TX_EN",
           "17": "TXD0", "18": "TXD1", "19": "3V3A", "20": "TXN", "21": "TXP",
           "22": "RXN", "23": "RXP", "24": "RBIAS", "25": "GND"},
    "J2": {"1": "TXP", "2": "TXN", "3": "RXP", "4": "3V3A", "5": "3V3A",
           "6": "RXN", "7": "J2_7_NC", "8": "GND", "9": "J2_9_NC",
           "10": "J2_10_NC", "11": "J2_11_NC", "12": "J2_12_NC", "SH": "GND"},
    "JP1": {"1": "REF_CLK", "2": "PHY_CLKIN", "3": "OSC_OUT"},
    "U2": {"1": "3V3", "2": "GND", "3": "OSC_OUT", "4": "3V3"},
    "FB1": {"1": "3V3", "2": "3V3A"},
    "R1": {"1": "3V3A", "2": "TXP"},
    "R2": {"1": "3V3A", "2": "TXN"},
    "R3": {"1": "3V3A", "2": "RXP"},
    "R4": {"1": "3V3A", "2": "RXN"},
    "R5": {"1": "RBIAS", "2": "GND"},
    "R6": {"1": "3V3", "2": "PHY_RXD0"},
    "R7": {"1": "3V3", "2": "PHY_RXD1"},
    "R8": {"1": "3V3", "2": "PHY_CRS_DV"},
    "R9": {"1": "PHY_RXER", "2": "GND"},
    "R10": {"1": "3V3", "2": "NINTSEL"},
    "R11": {"1": "REGOFF", "2": "GND"},
    "R12": {"1": "3V3", "2": "MDIO"},
    "R13": {"1": "3V3", "2": "RST_N"},
    "R14": {"1": "PHY_RXD0", "2": "RXD0"},
    "R15": {"1": "PHY_RXD1", "2": "RXD1"},
    "R16": {"1": "PHY_CRS_DV", "2": "CRS_DV"},
    "R17": {"1": "PHY_RXER", "2": "RX_ER"},
    "R18": {"1": "PHY_INT_N", "2": "INT_N"},
    "R19": {"1": "OSC_OUT", "2": "REF_CLK"},
    "C1": {"1": "3V3A", "2": "GND"},
    "C2": {"1": "3V3A", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "C4": {"1": "VDDCR", "2": "GND"},
    "C5": {"1": "VDDCR", "2": "GND"},
    "C6": {"1": "3V3A", "2": "GND"},
    "C7": {"1": "3V3A", "2": "GND"},
    "C8": {"1": "3V3", "2": "GND"},
    "C9": {"1": "3V3A", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones(margin=0.5)

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

SIG = 0.2
PWR = 0.35
GST = 0.3  # gnd stub


def xy(ref, num):
    return pcb.pad_xy(ref, num)


# ===== 3V3A island (F.Cu, upper right) =======================================
# Row-A trunk across the pull-up / centre-tap 3V3A pads.
pcb.track("3V3A", [(156.725, 130.825), (169.5, 130.825)], PWR)
# Row-B 3V3A caps drop up to the trunk.
pcb.track("3V3A", [xy("C7", "1"), (156.725, 130.825)], PWR)
pcb.track("3V3A", [xy("C6", "1"), (160.225, 130.825)], PWR)
pcb.track("3V3A", [xy("C9", "1"), (164.05, 130.825)], PWR)
pcb.track("3V3A", [xy("FB1", "2"), (156.0, 134.0), (156.0, 132.5), (156.725, 131.8)], PWR)
# U1 analog rail pins into the island.
pcb.track("3V3A", [xy("U1", "19"), (157.25, 136.0), (156.725, 134.0)], SIG)
pcb.track("3V3A", [xy("U1", "1"), (154.062, 136.5), (154.787, 135.0), xy("FB1", "2")], SIG)
# RJ45 centre taps up to the trunk.
pcb.track("3V3A", [xy("J2", "4"), (164.2, 130.825)], SIG)
pcb.track("3V3A", [xy("J2", "5"), (162.92, 128.0), (162.5, 130.825)], SIG)

# ===== MDI pairs =============================================================
# Top runs (R.n2 -> RJ45): RXN/TXN on F, RXP/TXP hop to B to cross them.
pcb.track("RXN", [xy("R4", "2"), xy("J2", "6")], SIG)                 # F
pcb.track("TXN", [xy("R2", "2"), (167.0, 126.5), xy("J2", "2")], SIG)  # F
rxp_t = pcb.via("RXP", 159.5, 128.4)
pcb.track("RXP", [xy("R3", "2"), rxp_t], SIG)
pcb.track("RXP", [rxp_t, (164.0, 124.0), (165.46, 123.2)], SIG, B)
rxp_j = pcb.via("RXP", 165.46, 123.2)
pcb.track("RXP", [rxp_j, xy("J2", "3")], SIG)
txp_t = pcb.via("TXP", 165.5, 128.4)
pcb.track("TXP", [xy("R1", "2"), txp_t], SIG)
pcb.track("TXP", [txp_t, (167.5, 124.5), (168.0, 122.9)], SIG, B)
txp_j = pcb.via("TXP", 168.0, 122.9)
pcb.track("TXP", [txp_j, xy("J2", "1")], SIG)
# Bottom runs (R.n2 -> U1 top pad) on B.Cu, staggered vias at U1.
mdi = [("RXP", "R3", "23", rxp_t, (154.6, 136.2)),
       ("RXN", "R4", "22", None, (155.4, 137.0)),
       ("TXP", "R1", "21", txp_t, (156.2, 136.2)),
       ("TXN", "R2", "20", None, (157.0, 137.0))]
for net, rref, upad, top_via, uvia in mdi:
    if top_via is None:
        top_via = pcb.via(net, xy(rref, "2")[0], 128.4)
        pcb.track(net, [xy(rref, "2"), top_via], SIG)
    u_v = pcb.via(net, *uvia)
    pcb.track(net, [top_via, (top_via[0], 133.0), (uvia[0], uvia[1])], SIG, B)
    pcb.track(net, [u_v, xy("U1", upad)], SIG)

# ===== RBIAS =================================================================
rb_v = pcb.via("RBIAS", 151.7, 132.0)
pcb.track("RBIAS", [xy("R5", "1"), (149.175, 131.5), (151.7, 131.0), rb_v], SIG)
rb_u = pcb.via("RBIAS", 153.2, 136.6)
pcb.track("RBIAS", [rb_v, (151.7, 135.5), (153.2, 136.6)], SIG, B)
pcb.track("RBIAS", [rb_u, (154.0, 137.4), xy("U1", "24")], SIG)

# ===== U1 left-side straps ===================================================
pcb.track("NINTSEL", [xy("U1", "2"), (152.0, 139.25), xy("R10", "2")], SIG)
pcb.track("REGOFF", [xy("U1", "3"), (152.5, 140.6), (150.9, 142.0), xy("R11", "1")], SIG)
# PHY_CLKIN: U1.5 -> JP1.2 on B.Cu.
ck_u = pcb.via("PHY_CLKIN", 152.5, 141.6)
pcb.track("PHY_CLKIN", [xy("U1", "5"), (152.8, 141.0), ck_u], SIG)
ck_j = pcb.via("PHY_CLKIN", 139.0, 144.6)
pcb.track("PHY_CLKIN", [ck_u, (150.0, 143.0), (144.0, 143.0), (139.0, 144.6), ck_j], SIG, B)
pcb.track("PHY_CLKIN", [ck_j, xy("JP1", "2")], SIG)

# ===== VDDCR =================================================================
vd_u = pcb.via("VDDCR", 152.5, 141.9)
pcb.track("VDDCR", [xy("U1", "6"), (153.0, 141.6), vd_u], SIG)
vd_c = pcb.via("VDDCR", 146.0, 152.5)
pcb.track("VDDCR", [vd_u, (150.0, 144.0), (146.0, 149.0), (146.0, 152.5), vd_c], SIG, B)
pcb.track("VDDCR", [vd_c, xy("C4", "1")], SIG)
pcb.track("VDDCR", [xy("C4", "1"), (145.0, 155.2), (142.0, 155.2), xy("C5", "1")], SIG)

# ===== RX group: U1 -> strap -> series (F.Cu, straight down) =================
pcb.track("PHY_RXD1", [xy("U1", "7"), (154.75, 143.5), (150.825, 145.0), xy("R7", "2")], SIG)
pcb.track("PHY_RXD1", [xy("R7", "2"), (150.825, 147.5), xy("R15", "1")], SIG)
pcb.track("PHY_RXD0", [xy("U1", "8"), (155.25, 143.5), (153.825, 145.0), xy("R6", "2")], SIG)
pcb.track("PHY_RXD0", [xy("R6", "2"), (153.825, 147.5), xy("R14", "1")], SIG)
pcb.track("PHY_RXER", [xy("U1", "10"), (156.25, 143.5), (155.175, 145.0), xy("R9", "1")], SIG)
pcb.track("PHY_RXER", [xy("R9", "1"), (155.175, 147.5), xy("R17", "1")], SIG)
pcb.track("PHY_CRS_DV", [xy("U1", "11"), (156.75, 143.5), (159.825, 145.0), xy("R8", "2")], SIG)
pcb.track("PHY_CRS_DV", [xy("R8", "2"), (159.825, 147.5), xy("R16", "1")], SIG)

# ===== 3V3 comb (F.Cu) =======================================================
# Main trunk y=143.8 feeding straps + U1.9 + R13 + PMOD/left caps.
pcb.track("3V3", [(126.95, 143.8), (161.675, 143.8)], PWR)
pcb.track("3V3", [xy("R7", "1"), (149.175, 143.8)], SIG)
pcb.track("3V3", [xy("R6", "1"), (152.175, 143.8)], SIG)
pcb.track("3V3", [xy("R8", "1"), (158.175, 143.8)], SIG)
pcb.track("3V3", [xy("R12", "1"), (145.175, 143.8)], SIG)
pcb.track("3V3", [xy("R10", "1"), (148.0, 140.325), (148.0, 143.8)], SIG)
pcb.track("3V3", [xy("U1", "9"), (155.75, 143.8)], SIG)
pcb.track("3V3", [xy("R13", "1"), (161.675, 143.8)], SIG)
# left caps + bead + PMOD feeds up to the trunk.
pcb.track("3V3", [xy("C8", "1"), (144.05, 143.8)], SIG)
pcb.track("3V3", [xy("C3", "1"), (148.725, 137.0), (147.5, 138.0), (147.5, 143.8)], SIG)
pcb.track("3V3", [xy("FB1", "1"), (151.8, 135.5), (151.8, 143.8)], SIG)
pcb.track("3V3", [xy("J1", "11"), (147.3, 143.8)], PWR)
pcb.track("3V3", [xy("J1", "11"), xy("J1", "12")], PWR)
pcb.track("3V3", [xy("J3", "11"), xy("J3", "12")], PWR)
pcb.track("3V3", [xy("J3", "11"), (124.44, 149.0), (126.95, 147.0), xy("U2", "1")], PWR)
pcb.track("3V3", [xy("U2", "1"), xy("U2", "4")], SIG)
pcb.track("3V3", [xy("U2", "4"), (126.95, 143.8)], SIG)

# ===== REF_CLK / OSC_OUT =====================================================
pcb.track("REF_CLK", [xy("JP1", "1"), (137.0, 148.0), (135.5, 150.0), xy("R19", "2")], SIG)
pcb.track("REF_CLK", [xy("R19", "2"), (133.5, 153.5), (134.6, 158.0), xy("J3", "3")], SIG)
pcb.track("OSC_OUT", [xy("JP1", "3"), (140.3, 149.0), (135.0, 149.5), xy("U2", "3")], SIG)
pcb.track("OSC_OUT", [xy("U2", "3"), (130.175, 149.5), xy("R19", "1")], SIG)

# ===== INT_N / PHY_INT_N =====================================================
pi_u = pcb.via("PHY_INT_N", 159.4, 141.1)
pcb.track("PHY_INT_N", [xy("U1", "14"), pi_u], SIG)
pi_r = pcb.via("PHY_INT_N", 137.175, 155.0)
pcb.track("PHY_INT_N", [pi_u, (159.4, 145.0), (145.0, 156.0), (137.175, 156.0), pi_r], SIG, B)
pcb.track("PHY_INT_N", [pi_r, xy("R18", "1")], SIG)
pcb.track("INT_N", [xy("R18", "2"), (138.825, 158.0), (132.06, 160.0), xy("J3", "5")], SIG)

# ===== RST_N =================================================================
rs_u = pcb.via("RST_N", 160.2, 140.5)
pcb.track("RST_N", [xy("U1", "15"), rs_u], SIG)
pcb.track("RST_N", [rs_u, (162.0, 142.0), xy("R13", "2")], SIG, B)
pcb.track("RST_N", [xy("R13", "2"), (164.5, 145.0), (164.5, 158.0), (129.52, 160.5), xy("J3", "7")], SIG, B)

# ===== MDIO =================================================================
md_u = pcb.via("MDIO", 158.6, 142.4)
pcb.track("MDIO", [xy("U1", "12"), md_u], SIG)
pcb.track("MDIO", [md_u, (158.6, 147.0), (146.825, 147.0), xy("R12", "2")], SIG, B)
pcb.track("MDIO", [xy("R12", "2"), (146.825, 149.0), (137.14, 160.0), xy("J3", "1")], SIG, B)

# ===== TX group + MDC: U1 right -> J1 (via B.Cu) =============================
# escape vias on U1 right side
txd0_u = pcb.via("TXD0", 160.2, 139.0)
pcb.track("TXD0", [xy("U1", "17"), txd0_u], SIG)
pcb.track("TXD0", [txd0_u, (162.0, 140.0), (162.0, 160.0), (160.0, 162.0), xy("J1", "1")], SIG, B)
txd1_u = pcb.via("TXD1", 159.4, 138.4)
pcb.track("TXD1", [xy("U1", "18"), txd1_u], SIG)
pcb.track("TXD1", [txd1_u, (161.2, 139.2), (161.2, 159.0), (157.46, 161.5), xy("J1", "3")], SIG, B)
txen_u = pcb.via("TX_EN", 159.4, 139.9)
pcb.track("TX_EN", [xy("U1", "16"), txen_u], SIG)
pcb.track("TX_EN", [txen_u, (160.6, 141.0), (160.6, 158.0), (154.92, 161.5), xy("J1", "5")], SIG, B)
mdc_u = pcb.via("MDC", 160.4, 141.8)
pcb.track("MDC", [xy("U1", "13"), mdc_u], SIG)
# MDC -> J1.8 (back pad) threading from below on F.Cu
pcb.track("MDC", [mdc_u, (163.5, 143.0), (163.5, 161.0), (151.11, 167.0)], SIG, B)
mdc_b = pcb.via("MDC", 151.11, 167.0)
pcb.track("MDC", [mdc_b, (152.38, 167.0), xy("J1", "8")], SIG)

# ===== RXD0 (front pad, B.Cu) ===============================================
pcb.track("RXD0", [xy("R14", "2"), (153.825, 158.0), (152.38, 160.0), xy("J1", "7")], SIG, B)

# ===== RXD1 / CRS_DV / RX_ER: series -> J1 back pads (thread on F.Cu) ========
# back pad2 RXD1 (col x160) via gap 158.73
pcb.track("RXD1", [xy("R15", "2"), (150.825, 156.5), (158.73, 156.5), (158.73, 165.0),
                   (160.0, 165.2), xy("J1", "2")], SIG)
# back pad4 CRS_DV (col x157.46) via gap 156.19
pcb.track("CRS_DV", [xy("R16", "2"), (159.825, 157.5), (156.19, 157.5), (156.19, 165.0),
                     (157.46, 165.2), xy("J1", "4")], SIG)
# back pad6 RX_ER (col x154.92) via gap 153.65
pcb.track("RX_ER", [xy("R17", "2"), (156.825, 158.5), (153.65, 158.5), (153.65, 165.0),
                    (154.92, 165.2), xy("J1", "6")], SIG)

# ===== GND stitching =========================================================
# EP thermal/stitch vias.
for vx, vy in [(155, 139), (157, 139), (155, 141), (157, 141), (156, 140)]:
    pcb.via("GND", vx, vy)
# SMD-only GND pads -> stub to a via that ties into the B.Cu pour.
gnd_stitch = [
    ("C1", "2", 170.3, 129.225), ("C2", "2", 163.5, 128.2),
    ("C3", "2", 151.0, 133.0), ("C6", "2", 162.5, 133.0),
    ("C7", "2", 158.9, 133.0), ("C8", "2", 146.7, 134.9),
    ("C9", "2", 166.8, 134.9), ("C4", "2", 147.8, 155.2),
    ("C5", "2", 144.8, 155.2), ("R5", "2", 151.7, 130.5),
    ("R9", "2", 156.825, 144.5), ("R11", "2", 148.7, 140.675),
    ("U2", "2", 129.05, 147.9),
]
for ref, num, vx, vy in gnd_stitch:
    v = pcb.via("GND", vx, vy)
    pcb.track("GND", [xy(ref, num), v], GST)

# Extra plane-tie vias to keep the two GND pours knitted together.
for vx, vy in [(104.0, 104.0), (180.0, 104.0), (104.0, 158.0), (180.0, 158.0),
               (140.0, 118.0), (170.0, 150.0), (120.0, 140.0), (150.0, 158.0)]:
    pcb.via("GND", vx, vy)

# --- silkscreen --------------------------------------------------------------
pcb.silk("AXC-002 LAN8720A RMII PHY", 142.0, 108.0, 1.0)
pcb.silk("PMOD A: RMII DATA", 152.0, 158.5, 0.8)
pcb.silk("PMOD B: MGMT/CLK", 130.0, 158.5, 0.8)
pcb.silk("AXC-002 rev0.1", 120.0, 105.0, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
