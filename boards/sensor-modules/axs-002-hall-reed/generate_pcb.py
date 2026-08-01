#!/usr/bin/env python3
"""Generate the AXS-002 Hall-Effect + Reed Switch module PCB (24 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(124,125). The CT10 reed switch is a 20.4 mm-wide part,
  so the board is widened to 24 mm to seat it across the top edge with the
  sensing axis parallel to the board.
- PMOD plug J1 on the bottom edge at rotation 270, body flush to the edge.
- AH1806 hall switch sits mid-board with its decoupling cap alongside; the
  10k pull-ups + 100R series resistors form two idle-high GPIO chains
  (HALL, REED) that drop into the connector.
- GND pours on both layers; SMD-only GND pads stitch to the pour with a via.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-002-hall-reed"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-002 Hall-Effect + Reed Switch PMOD Module",
    rev="0.1-layout",
    size=(24.0, 25.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "HALL": "/HALL",
    "REED": "/REED",
    "HALL_OUT": "/HALL_OUT",
    "REED_SENSE": "/REED_SENSE",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 118.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Button_Switch_SMD", "SW_SPST_REED_CT10-XXXX-G4",
        "SW1", "CT10-1540-G4", 112.0, 103.2, 0)
pcb.add("Package_TO_SOT_SMD", "SC-59", "U1", "AH1806-W", 107.0, 110.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 104.0, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 112.0, 109.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 118.35, 114.5, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 120.0, 110.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 115.81, 114.5, 270)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Diodes Incorporated", "MPN": "AH1806-W-7",
           "Datasheet": "https://www.diodes.com/assets/Datasheets/AH1806.pdf",
           "Description": "Omnipolar hall-effect switch, 2.5-5.5 V, open-drain output"},
    "SW1": {"Manufacturer": "Coto Technology", "MPN": "CT10-1540-G4",
            "Datasheet": "https://www.cotorelay.com/wp-content/uploads/2014/09/ct10_reed_switch_datasheet.pdf",
            "Description": "SPST-NO reed switch, 10-15 AT sensitivity, SMD"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "AH1806 supply decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the AH1806 open-drain output"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven HALL line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the reed contact"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven REED line"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "HALL", "3": "REED", "9": "GND", "11": "3V3",
        "10": "GND", "12": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "5": "J1_5_NC",
        "6": "J1_6_NC", "7": "J1_7_NC", "8": "J1_8_NC",
    },
    "U1": {"1": "3V3", "2": "HALL_OUT", "3": "GND"},
    "SW1": {"1": "GND", "2": "REED_SENSE"},
    "C1": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "HALL_OUT"},
    "R2": {"1": "HALL_OUT", "2": "HALL"},
    "R3": {"1": "3V3", "2": "REED_SENSE"},
    "R4": {"1": "REED_SENSE", "2": "REED"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: bottom header pins -> up the left margin -> top supply lane (y=107.3,
# clear of the reed body) with a vertical tap down to each 3V3 pad.
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (102.0, 118.42), (102.0, 107.3),
                  (120.0, 107.3)], 0.35)
pcb.track("3V3", [(104.0, 107.3), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(105.8, 107.3), pcb.pad_xy("U1", "1")], 0.3)
pcb.track("3V3", [(110.0, 107.3), pcb.pad_xy("R1", "1")], 0.3)
pcb.track("3V3", [(120.0, 107.3), pcb.pad_xy("R3", "1")], 0.3)

# GND: pours carry the plane; stitch the SMD-only pads through vias.
pcb.connect_pad("GND", "SW1", "1", [pcb.via("GND", 102.78, 105.8)], 0.3)
pcb.connect_pad("GND", "U1", "3", [pcb.via("GND", 109.6, 110.0)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 104.0, 112.0)], 0.3)

# HALL_OUT: sensor open-drain output ties the 10k pull-up (R1) and the
# 100R series resistor (R2) together on F.Cu.
pcb.track("HALL_OUT", [pcb.pad_xy("U1", "2"), (105.8, 110.95), (112.0, 110.95),
                       (118.35, 110.95), pcb.pad_xy("R2", "1")], 0.25)
pcb.track("HALL_OUT", [(112.0, 110.95), pcb.pad_xy("R1", "2")], 0.25)

# HALL: 100R series output drops straight down to the connector on F.Cu.
pcb.track("HALL", [pcb.pad_xy("R2", "2"), pcb.pad_xy("J1", "1")], 0.25)

# REED: 100R series output drops straight down to the connector on F.Cu.
pcb.track("REED", [pcb.pad_xy("R4", "2"), pcb.pad_xy("J1", "3")], 0.25)

# REED_SENSE: reed contact (top right) -> reed pull-up (R3) -> 100R series
# input (R4). A short B.Cu hop ducks under the HALL_OUT vertical at x=118.35.
pcb.track("REED_SENSE", [pcb.pad_xy("SW1", "2"), (121.22, 110.825),
                         pcb.pad_xy("R3", "2")], 0.25)
rs_via_a = pcb.via("REED_SENSE", 120.0, 112.0)
rs_via_b = pcb.via("REED_SENSE", 115.81, 112.0)
pcb.track("REED_SENSE", [pcb.pad_xy("R3", "2"), rs_via_a], 0.25)
pcb.track("REED_SENSE", [rs_via_a, rs_via_b], 0.25, B)
pcb.track("REED_SENSE", [rs_via_b, pcb.pad_xy("R4", "1")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-002 HALL+REED", 112.0, 116.0, 0.9)
pcb.silk("PIN1", 120.7, 116.6, 0.8)
pcb.silk("AXS-002 rev0.1", 112.0, 108.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("1:HALL 3:REED", 112.0, 110.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("idle high, low on magnet", 112.0, 111.6, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
