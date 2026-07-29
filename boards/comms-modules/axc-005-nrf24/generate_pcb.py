#!/usr/bin/env python3
"""Generate the AXC-005 nRF24L01+ socket-carrier module PCB (20 x 40 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,140). PMOD plug J1 on the bottom edge at rotation
  270, body face flush to the edge with the 6 mm mating pins overhanging toward
  the host socket. J1 carries 3.3 V logic only (SPI + CE/~IRQ).
- The nRF24 2x4 socket J2 sits at the TOP edge so the plugged-in breakout's PCB
  antenna hangs off-board (RF keep-out).
- Support band in the middle: series R1/R2 on the module-driven MISO/~IRQ lines,
  R3 ~IRQ pull-up, R4 CE pull-down, socket bulk C1/C2/C3 on the left with the
  3V3 spine.
- 2-layer discipline: F.Cu carries the vertical signal lanes and the 3V3 spine,
  B.Cu carries the horizontal "escape" jogs out from under the socket and into
  the far PMOD pads. Every horizontal B.Cu lane sits on its own y so B.Cu tracks
  never collide. GND pours on both layers; SMD-only GND pads stitch to the pour
  through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-005-nrf24"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-005 nRF24L01+ Socket Carrier PMOD Module",
    rev="0.1-layout",
    size=(20.0, 40.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "IRQ_N": "/IRQ_N",
    "CE": "/CE",
    "NRF_MISO": "/NRF_MISO",
    "NRF_IRQ": "/NRF_IRQ",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
# nRF24 2x4 socket at the top: pin1 GND, 2 3V3, 3 CE, 4 CSN, 5 SCK, 6 MOSI,
# 7 MISO, 8 IRQ. Odd column x=110 (pins 1,3,5,7), even column x=107.46.
pcb.add("Connector_PinSocket_2.54mm", "PinSocket_2x04_P2.54mm_Vertical",
        "J2", "nRF24 SOCKET (2x4)", 110.0, 108.0, 0)
# PMOD plug on the bottom edge (3.3 V logic only).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 133.42, 270, hide_reference=False,
        silk_to_fab=True)
# Socket decoupling / bulk column on the left, tied to the 3V3 spine + GND pour.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.0, 121.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 104.0, 125.0, 270)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 104.0, 129.5, 270)
# Signal support resistors.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 110.0, 127.0, 270)   # MISO series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 111.5, 123.0, 270)    # CE pull-down
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 114.0, 127.0, 270)   # IRQ series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 113.0, 120.0, 0)      # IRQ pull-up

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic",
           "MPN": "TBD: 2x4 pin socket 2.54 mm",
           "PlugIn": "nRF24L01+ breakout (3.3 V supply, 5 V-tolerant logic NOT assumed)",
           "Description": "Socket for an nRF24L01+ breakout: 1 GND, 2 VCC, 3 CE, 4 CSN, 5 SCK, 6 MOSI, 7 MISO, 8 IRQ"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Socket HF decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Socket bulk: nRF24 TX ramp brownout is the classic failure"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Socket bulk (second reservoir)"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven ~IRQ line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~IRQ pull-up (active-low interrupt, pulled up on-module per line rule)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "CE pull-DOWN: radio stays in standby until the host drives CE high"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "IRQ_N", "4": "CE", "6": "J1_6_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    # J2: 1 GND, 2 3V3, 3 CE, 4 CSN, 5 SCK, 6 MOSI, 7 MISO(NRF), 8 IRQ(NRF)
    "J2": {"1": "GND", "2": "3V3", "3": "CE", "4": "CS_N",
           "5": "SCK", "6": "MOSI", "7": "NRF_MISO", "8": "NRF_IRQ"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "R1": {"1": "NRF_MISO", "2": "MISO"},
    "R2": {"1": "NRF_IRQ", "2": "IRQ_N"},
    "R3": {"1": "3V3", "2": "NRF_IRQ"},
    "R4": {"1": "CE", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

p = pcb.pad_xy

# ---- 3V3: left spine (F.Cu) + a B.Cu branch to the far-side pull-up R3 -------
pcb.track("3V3", [p("J1", "11"), p("J1", "12")], 0.4)
pcb.track("3V3", [p("J1", "11"), (102.2, 132.4), (102.2, 107.0)], 0.4)
pcb.track("3V3", [(102.2, 120.175), p("C1", "1")], 0.3)
pcb.track("3V3", [(102.2, 124.05), p("C2", "1")], 0.3)
pcb.track("3V3", [(102.2, 128.55), p("C3", "1")], 0.3)
# tap up to socket pin 2 (VCC), approached from above the socket top row
pcb.track("3V3", [(102.2, 107.0), (107.46, 107.0), p("J2", "2")], 0.35)
# B.Cu branch across to R3 (~IRQ pull-up), on its own y-lane
v3v3 = pcb.via("3V3", 102.2, 120.0)
pcb.track("3V3", [v3v3, (112.175, 120.0)], 0.3, B)
v3v3b = pcb.via("3V3", 112.175, 120.0)
pcb.track("3V3", [v3v3b, p("R3", "1")], 0.3)

# ---- GND: pours carry the plane; stitch SMD-only pads + a few tie vias -------
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 105.2, 121.825)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 105.4, 125.95)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 105.4, 130.45)], 0.3)
pcb.connect_pad("GND", "R4", "2", [(110.8, 123.825), pcb.via("GND", 110.8, 124.6)], 0.3)
for sx, sy in ((100.9, 112.0), (118.5, 112.0), (118.5, 131.0), (100.9, 131.0)):
    pcb.via("GND", sx, sy)

# ---- SCK: socket pin5 -> PMOD pad7, all F.Cu (lane clears socket pin6/8) ---
pcb.track("SCK", [p("J2", "5"), (108.8, 113.08), (108.8, 132.4), p("J1", "7")], 0.25)

# ---- NRF_MISO -> R1 -> MISO -> PMOD pad5 -----------------------------------
pcb.track("NRF_MISO", [p("J2", "7"), p("R1", "1")], 0.25)          # straight down x=110
pcb.track("MISO", [p("R1", "2"), (110.0, 132.0), p("J1", "5")], 0.25)

# ---- CE: socket pin3 -> R4 (pull-down) -> PMOD pad4 ------------------------
pcb.track("CE", [p("J2", "3"), (111.5, 110.54), p("R4", "1")], 0.25)
# R4 -> pad4 (even row): exit R4.1 to the right (clearing R4.2 GND directly
# below it), F.Cu down, then B.Cu through the odd-row gap to pad4.
pcb.track("CE", [p("R4", "1"), (112.3, 122.175), (112.3, 131.0)], 0.25)
vce = pcb.via("CE", 112.3, 131.0)
pcb.track("CE", [vce, (112.54, 131.0), (112.54, 135.96), p("J1", "4")], 0.25, B)

# ---- MOSI: socket pin6 escape (B.Cu) -> lane x=113 (F.Cu) -> PMOD pad3 ------
pcb.track("MOSI", [p("J2", "6"), (106.3, 113.08), (106.3, 118.0), (113.0, 118.0)], 0.25, B)
vmosi = pcb.via("MOSI", 113.0, 118.0)
pcb.track("MOSI", [vmosi, (113.0, 131.5), p("J1", "3")], 0.25)

# ---- CS_N: socket pin4 escape (B.Cu) -> lane x=115 (F.Cu) -> PMOD pad1 ------
pcb.track("CS_N", [p("J2", "4"), (105.3, 110.54), (105.3, 119.0), (115.0, 119.0)], 0.25, B)
vcs = pcb.via("CS_N", 115.0, 119.0)
pcb.track("CS_N", [vcs, (115.0, 131.5), p("J1", "1")], 0.25)

# ---- NRF_IRQ: socket pin8 -> R3 pull-up node -> R2 series -------------------
# pin8 escapes on B.Cu to the R3.2 node, resurfaces on F.Cu.
pcb.track("NRF_IRQ", [p("J2", "8"), (107.46, 117.0), (113.825, 117.0)], 0.25, B)
virq = pcb.via("NRF_IRQ", 113.825, 117.0)
pcb.track("NRF_IRQ", [virq, p("R3", "2")], 0.25)
# R3.2 -> R2.1 (both NRF_IRQ), F.Cu lane x~113.9
pcb.track("NRF_IRQ", [p("R3", "2"), (113.9, 121.0), (113.9, 125.0), p("R2", "1")], 0.25)

# ---- IRQ_N: R2 -> PMOD pad2 (even row) -------------------------------------
pcb.track("IRQ_N", [p("R2", "2"), (114.0, 131.0)], 0.25)
virqn = pcb.via("IRQ_N", 114.0, 131.0)
pcb.track("IRQ_N", [virqn, (115.08, 131.0), (115.08, 135.96), p("J1", "2")], 0.25, B)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXC-005 nRF24L01+", 110.0, 104.0, 0.9)
pcb.silk("PIN1 GND", 105.5, 106.0, 0.6)
pcb.silk("RF KEEPOUT -> off top edge", 110.0, 101.3, 0.7)
pcb.silk("J1 PMOD 3V3 LOGIC", 110.0, 138.6, 0.8)
pcb.silk("AXC-005 rev0.1  SPI+CE/IRQ", 110.0, 116.0, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
