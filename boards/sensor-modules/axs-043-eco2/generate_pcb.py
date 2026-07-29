#!/usr/bin/env python3
"""Generate the AXS-043 CCS811 eCO2/TVOC module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(122,134); PMOD plug on the bottom edge at rotation
  270 with its body face flush to the edge and the mating pins overhanging
  toward the host socket.
- CCS811 (U1) sits at the top, away from connector handling, with its 100nF
  VDD cap (C1) close on the left. C2 (10uF bulk) feeds the pulsed MOX heater.
- Pull-ups and option jumpers occupy the mid band; signals hop to B.Cu where
  they must cross. GND pours on both layers carry the plane.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-043-eco2"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-043 CCS811 eCO2/TVOC Gas Sensor PMOD Module",
    rev="0.1-layout",
    size=(22.0, 34.0),
)

# The ams LGA-10-1EP footprint packs its exposed GND pad 0.1 mm from the
# signal pads (vendor geometry); relax the board minimum clearance to 0.1 mm
# so that intra-footprint spacing is legal. Routed spacing stays >=0.2 mm.
_ds = pcb.board.GetDesignSettings()
_ds.m_MinClearance = pcbnew.FromMM(0.1)
pcb.board.GetAllNetClasses()["Default"].SetClearance(pcbnew.FromMM(0.1))

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SCL": "/SCL",
    "SDA": "/SDA",
    "SCL_PU": "/SCL_PU",
    "SDA_PU": "/SDA_PU",
    "ADDR": "/ADDR",
    "RESET_N": "/RESET_N",
    "WAKE_N": "/WAKE_N",
    "ECO2_WAKE_N": "/ECO2_WAKE_N",
    "CCS_INT_N": "/CCS_INT_N",
    "ECO2_INT_N": "/ECO2_INT_N",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_4_NC": "unconnected-(U1-PWM-Pad4)",
    "U1_5_NC": "unconnected-(U1-Sense-Pad5)",
    "U1_8_NC": "unconnected-(U1-AUX-Pad8)",
})

# --- placement -----------------------------------------------------------
# J1 shifted so its 12.7 mm pad span centres in the 100..122 frame; pads land
# at x = 104.65 (3V3) .. 117.35 (ECO2_INT_N).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 117.35, 127.46, 270, hide_reference=False,
        silk_to_fab=True)
# U1 rot 0: west column (x-1.05) = ADDR/RESET/INT/NC/NC (top->bottom),
# east column (x+1.05) = 3V3/WAKE/NC/SDA/SCL (bottom->top).
pcb.add("Package_LGA", "AMS_LGA-10-1EP_2.7x4mm_P0.6mm",
        "U1", "CCS811", 111.0, 106.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 115.2, 105.4, 90)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 104.6, 112.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "10k", 105.5, 109.5, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP4", "ADDR 0x5A/0x5B", 104.5, 116.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "4.7k", 107.8, 113.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 108.6, 116.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "4.7k", 113.2, 113.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 112.6, 116.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 116.8, 109.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 116.8, 112.5, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "~WAKE SEL", 114.5, 119.5, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "ams (ScioSense)", "MPN": "CCS811B-JOPD500",
           "Datasheet": "https://cdn.sparkfun.com/assets/2/c/c/6/5/CN04-2019_attachment_CCS811_Datasheet_v1-06.pdf",
           "Description": "Digital eCO2 and TVOC gas sensor, I2C, on-chip MCU with baseline engine"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD high-frequency decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Bulk reservoir for the pulsed MOX heater supply"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SCL pull-up"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "Pull-up for the open-drain ~INT output"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven ~INT line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~RESET pull-up (on-module only; not routed to the PMOD - use I2C SW_RESET)"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "~WAKE source: 1-2 GND always awake (default), 2-3 host-driven ECO2_WAKE_N on PMOD pin 2"},
    "JP4": {"Description": "I2C address select: 1-2 ADDR low 0x5A (default), 2-3 ADDR high 0x5B"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "ECO2_INT_N", "3": "ECO2_WAKE_N", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "U1": {"1": "ADDR", "2": "RESET_N", "3": "CCS_INT_N", "4": "U1_4_NC",
           "5": "U1_5_NC", "6": "3V3", "7": "WAKE_N", "8": "U1_8_NC",
           "9": "SDA", "10": "SCL", "11": "GND"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "R1": {"1": "3V3", "2": "SDA_PU"},
    "R2": {"1": "3V3", "2": "SCL_PU"},
    "R3": {"1": "3V3", "2": "CCS_INT_N"},
    "R4": {"1": "CCS_INT_N", "2": "ECO2_INT_N"},
    "R5": {"1": "3V3", "2": "RESET_N"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "JP3": {"1": "GND", "2": "WAKE_N", "3": "ECO2_WAKE_N"},
    "JP4": {"1": "GND", "2": "ADDR", "3": "3V3"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# GND: pours carry the plane; stitch every SMD-only GND pad through a via.
pcb.connect_pad("GND", "U1", "11", [pcb.via("GND", 111.0, 105.5)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 116.0, 104.625)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 103.7, 111.05)], 0.3)
pcb.connect_pad("GND", "JP3", "1", [(113.2, 120.6), pcb.via("GND", 113.2, 121.5)], 0.35)
pcb.connect_pad("GND", "JP4", "1", [(103.0, 117.4), pcb.via("GND", 103.0, 118.0)], 0.35)

# --- 3V3 -----------------------------------------------------------------
# West subtree (F.Cu): connector 3V3 pins up to the west option/pull-up chain.
pcb.track("3V3", [pcb.pad_xy("J1", "12"), pcb.pad_xy("J1", "11")], 0.5)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), (104.65, 122.0), (106.0, 120.0),
                  (105.8, 118.5), pcb.pad_xy("JP4", "3")], 0.4)
pcb.track("3V3", [pcb.pad_xy("JP4", "3"), (106.8, 114.5), pcb.pad_xy("R1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), (105.6, 113.0), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R1", "1"), (106.975, 110.8), (105.6, 110.0),
                  pcb.pad_xy("R5", "1")], 0.3)
# East subtree (F.Cu): VDD exits south (clear of the signal fan), then east to
# its 100nF, the INT pull-up and the SCL pull-up.
pcb.track("3V3", [pcb.pad_xy("U1", "6"), (112.05, 108.4), (113.4, 108.4)], 0.3)
pcb.track("3V3", [(113.4, 108.4), (115.2, 108.4), pcb.pad_xy("C1", "1")], 0.3)
pcb.track("3V3", [(115.2, 108.4), (115.975, 108.9), pcb.pad_xy("R3", "1")], 0.3)
pcb.track("3V3", [(113.4, 108.4), (112.375, 109.5), pcb.pad_xy("R2", "1")], 0.3)
# West<->East link on B.Cu through the open corridor above the connector.
pcb.track("3V3", [pcb.pad_xy("JP4", "3"), (105.8, 118.0)], 0.35)
v3_w = pcb.via("3V3", 105.8, 118.0)
v3_e = pcb.via("3V3", 115.975, 110.5)
pcb.track("3V3", [v3_w, (105.8, 122.8), (115.975, 122.8), v3_e], 0.35, B)
pcb.track("3V3", [v3_e, pcb.pad_xy("R3", "1")], 0.3)

# --- CCS_INT_N: west sensor pin on a B.Cu top lane to the east INT resistors.
pcb.track("CCS_INT_N", [pcb.pad_xy("U1", "3"), (108.9, 106.0)], 0.25)
vint = pcb.via("CCS_INT_N", 108.9, 106.0)
vint2 = pcb.via("CCS_INT_N", 117.625, 109.0)
pcb.track("CCS_INT_N", [vint, (108.9, 103.0), (117.625, 103.0), vint2], 0.25, B)
pcb.track("CCS_INT_N", [vint2, pcb.pad_xy("R3", "2")], 0.25)
pcb.track("CCS_INT_N", [pcb.pad_xy("R3", "2"), pcb.pad_xy("R4", "1")], 0.25)

# --- ADDR: west sensor pin on a B.Cu diagonal down the west side to JP4.
pcb.track("ADDR", [pcb.pad_xy("U1", "1"), (108.3, 104.5)], 0.25)
va_1 = pcb.via("ADDR", 108.3, 104.5)
va_2 = pcb.via("ADDR", 104.5, 116.0)
pcb.track("ADDR", [va_1, (104.5, 116.0)], 0.25, B)
pcb.track("ADDR", [va_2, pcb.pad_xy("JP4", "2")], 0.25)

# --- RESET_N: sensor ~RESET to its on-module pull-up (not routed to PMOD).
pcb.track("RESET_N", [pcb.pad_xy("U1", "2"), (108.3, 105.4), (108.3, 108.0),
                      (106.325, 109.0), pcb.pad_xy("R5", "2")], 0.25)

# --- WAKE_N: sensor ~WAKE on its own B.Cu lane to the JP3 centre pad.
pcb.track("WAKE_N", [pcb.pad_xy("U1", "7"), (114.2, 107.0)], 0.25)
vw_1 = pcb.via("WAKE_N", 114.2, 107.0)
vw_2 = pcb.via("WAKE_N", 114.2, 119.0)
pcb.track("WAKE_N", [vw_1, (114.2, 108.5), vw_2], 0.25, B)
pcb.track("WAKE_N", [vw_2, pcb.pad_xy("JP3", "2")], 0.25)

# --- SDA: sensor SDA hops to B.Cu, runs down/west to the SDA jumper + connector.
pcb.track("SDA", [pcb.pad_xy("U1", "9"), (112.9, 105.4)], 0.25)
vsda_1 = pcb.via("SDA", 112.9, 105.4)
vsda_2 = pcb.via("SDA", 110.0, 114.5)
pcb.track("SDA", [vsda_1, (112.9, 110.5), (110.0, 113.0), vsda_2], 0.25, B)
pcb.track("SDA", [vsda_2, (109.25, 115.5), pcb.pad_xy("JP1", "2")], 0.25)
pcb.track("SDA", [pcb.pad_xy("JP1", "2"), (109.25, 118.0), (109.73, 120.0),
                  pcb.pad_xy("J1", "7")], 0.25)
pcb.track("SDA", [pcb.pad_xy("J1", "7"), pcb.pad_xy("J1", "8")], 0.25)
pcb.track("SDA_PU", [pcb.pad_xy("R1", "2"), (108.625, 114.5), (107.95, 115.5),
                     pcb.pad_xy("JP1", "1")], 0.25)

# --- SCL: sensor SCL hops to B.Cu, resurfaces at the SCL jumper and connector.
pcb.track("SCL", [pcb.pad_xy("U1", "10"), (113.6, 104.8)], 0.25)
vscl_1 = pcb.via("SCL", 113.6, 104.8)
vscl_2 = pcb.via("SCL", 113.25, 115.8)
pcb.track("SCL", [vscl_1, (113.6, 111.0), (113.25, 112.0), vscl_2], 0.25, B)
pcb.track("SCL", [vscl_2, pcb.pad_xy("JP2", "2")], 0.25)
pcb.track("SCL", [pcb.pad_xy("JP2", "2"), (112.6, 118.0), (112.27, 120.0),
                  pcb.pad_xy("J1", "5")], 0.25)
pcb.track("SCL", [pcb.pad_xy("J1", "5"), pcb.pad_xy("J1", "6")], 0.25)
pcb.track("SCL_PU", [pcb.pad_xy("R2", "2"), (112.5, 114.5), pcb.pad_xy("JP2", "1")], 0.25)

# --- INT / WAKE routed out to the connector (F.Cu vertical drops).
pcb.track("ECO2_INT_N", [pcb.pad_xy("R4", "2"), (117.5, 114.0), (117.5, 127.46),
                         pcb.pad_xy("J1", "1")], 0.25)
pcb.track("ECO2_WAKE_N", [pcb.pad_xy("JP3", "3"), (115.8, 123.0), (114.81, 125.0),
                          pcb.pad_xy("J1", "3")], 0.25)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-043 eCO2/TVOC", 111.0, 124.5, 0.9)
pcb.silk("CCS811", 111.0, 109.6, 0.7)
pcb.silk("PIN1", 119.6, 126.4, 0.8)
pcb.silk("AXS-043 rev0.1", 111.0, 108.0, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("I2C 0x5A eCO2/TVOC", 111.0, 110.0, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
