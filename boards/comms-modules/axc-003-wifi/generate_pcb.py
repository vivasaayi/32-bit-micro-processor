#!/usr/bin/env python3
"""Generate the AXC-003 ESP32-C3 WiFi/BLE co-processor PMOD PCB (44 x 52 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(144,152). PMOD plug J1 on the bottom edge at rotation
  270, body flush to the edge, mating pins overhanging toward the host socket.
  J1 carries 3.3 V logic only.
- U1 (ESP32-C3-WROOM-02) sits at the top with its PCB antenna facing the top
  board edge, away from the PMOD plug. The footprint carries its own antenna
  rule-area keep-out (local x[-14,14] y[-18.1,-7.1] -> board x[108,136]
  y[101.9,112.9]) that forbids tracks/vias/pads/copper-pour; every route and
  every stitch via stays at y>=113 so nothing intrudes, and the GND pours are
  carved out there automatically by that keep-out.
- Pull-ups sit next to the ESP pin they hold: R1 (EN), R4 (IO8), R2 (BOOT) on
  the left column; R3 (IO2) and the R5 UART series resistor on the right. The
  four ESP_3V3 decoupling/bulk caps (C2..C5) line up below U1; C1 is the EN
  glitch cap. J2 (DNP esp-hosted SPI header) is centre-low, JP1/JP2 sit above
  the plug, and J3 (DNP external-supply terminal block) is in the right margin.
- ESP_3V3 is distributed on a B.Cu trunk under the support band so the F.Cu
  signal drops cross it freely. GND pours on both layers carry GND; SMD-only
  GND pads (and the ESP EP) stitch to the plane with vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axc-003-wifi"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXC-003 ESP32-C3 WiFi/BLE Co-Processor PMOD Module",
    rev="0.1-layout",
    size=(52.0, 58.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "ESP_3V3": "/ESP_3V3",
    "EXT_3V3": "/EXT_3V3",
    "GND": "/GND",
    "EN": "/EN",
    "EN_HOST": "/EN_HOST",
    "BOOT": "/BOOT",
    "TXD": "/TXD",
    "RXD": "/RXD",
    "ESP_TX": "/ESP_TX",
    "IO2": "/ESP_IO2",
    "IO3": "/ESP_IO3",
    "IO4": "/ESP_IO4",
    "IO6": "/ESP_IO6",
    "IO7": "/ESP_IO7",
    "IO8": "/ESP_IO8",
    "IO10": "/ESP_IO10",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
    "U1_IO0_NC": "unconnected-(U1-IO0-Pad18)",
    "U1_IO1_NC": "unconnected-(U1-IO1-Pad17)",
    "U1_IO5_NC": "unconnected-(U1-IO5-Pad4)",
    "U1_IO18_NC": "unconnected-(U1-IO18-Pad13)",
    "U1_IO19_NC": "unconnected-(U1-IO19-Pad14)",
})

# --- placement -----------------------------------------------------------
pcb.add("RF_Module", "ESP32-C3-WROOM-02", "U1", "ESP32-C3-WROOM-02", 122.0, 120.0, 0)
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 130.35, 149.42, 270, hide_reference=False,
        silk_to_fab=True)
# Pull-ups next to the ESP pin they hold (left column and right column).
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 109.0, 115.5, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 109.0, 123.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 109.0, 124.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "1uF 10V X7R", 105.5, 120.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 135.0, 117.0, 180)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 135.0, 123.0, 0)
# ESP_3V3 decoupling / bulk row below U1.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 116.5, 130.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF 10V X5R", 120.5, 130.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C4", "10uF 10V X5R", 124.5, 130.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C5", "10uF 10V X5R", 128.5, 130.0, 0)
# esp-hosted SPI header (DNP), power-select jumper, EN-from-host jumper.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical",
        "J2", "ESP SPI (DNP)", 120.0, 140.0, 0)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP2", "PWR: PMOD/EXT", 108.0, 140.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "EN FROM HOST", 130.0, 140.0, 0)
pcb.add("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "J3", "EXT 3V3 IN (DNP)", 145.0, 128.0, 90)

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
ESP_DS = "https://www.espressif.com/sites/default/files/documentation/esp32-c3-wroom-02_datasheet_en.pdf"
pcb.set_fields({
    "U1": {"Manufacturer": "Espressif", "MPN": "ESP32-C3-WROOM-02-N4", "Datasheet": ESP_DS,
           "Description": "WiFi 4 + BLE 5 module, ESP32-C3, 4 MB flash, PCB antenna"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "J2": {"Manufacturer": "generic", "MPN": "TBD: 2x3 pin header 2.54 mm",
           "Description": "esp-hosted SPI upgrade header: IO6/IO7/IO2/IO10 + IO3/IO4 handshake; roles are firmware-defined"},
    "J3": {"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent",
           "Description": "External 3.3 V feed: 1 +3V3, 2 GND (common with PMOD GND). Fit for JP2 2-3."},
    "JP1": {"Description": "Bridged (default): PMOD pin 1 controls ESP EN. Cut to hand EN to R1 only."},
    "JP2": {"Description": "ESP rail source: 1-2 (default) PMOD 3V3; 2-3 external 3.3 V from J3"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "EN pull-up: module runs with JP1 cut or host pin floating"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "GPIO9/BOOT pull-up: normal SPI boot; host drives low for download mode"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "GPIO2 strap pull-up (must be 1 for both boot modes)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "GPIO8 strap pull-up (must be 1 for download mode)"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven UART TX line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "EN power-on delay / glitch filter"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Module HF decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "WiFi TX burst bulk reservoir (~350 mA bursts, line current-spike rule)"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "WiFi TX burst bulk reservoir (~350 mA bursts, line current-spike rule)"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "WiFi TX burst bulk reservoir (~350 mA bursts, line current-spike rule)"},
})

# DNP + BOM/POS exclusions to mirror the schematic (parity).
for ref in ("J2", "J3"):
    pcb.footprints[ref].SetDNP(True)
for ref in ("JP1", "JP2"):
    pcb.footprints[ref].SetExcludedFromBOM(True)
    pcb.footprints[ref].SetExcludedFromPosFiles(True)

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "U1": {
        "1": "ESP_3V3", "2": "EN", "3": "IO4", "4": "U1_IO5_NC", "5": "IO6",
        "6": "IO7", "7": "IO8", "8": "BOOT", "9": "GND", "10": "IO10",
        "11": "TXD", "12": "ESP_TX", "13": "U1_IO18_NC", "14": "U1_IO19_NC",
        "15": "IO3", "16": "IO2", "17": "U1_IO1_NC", "18": "U1_IO0_NC",
        "19": "GND",
    },
    "J1": {
        "1": "EN_HOST", "3": "TXD", "5": "RXD", "7": "BOOT", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "J1_6_NC", "8": "J1_8_NC",
        "10": "GND", "12": "3V3",
    },
    "J2": {"1": "IO6", "2": "IO7", "3": "IO2", "4": "IO10", "5": "IO3", "6": "IO4"},
    "J3": {"1": "EXT_3V3", "2": "GND"},
    "JP1": {"1": "EN_HOST", "2": "EN"},
    "JP2": {"1": "3V3", "2": "ESP_3V3", "3": "EXT_3V3"},
    "R1": {"1": "ESP_3V3", "2": "EN"},
    "R2": {"1": "ESP_3V3", "2": "BOOT"},
    "R3": {"1": "ESP_3V3", "2": "IO2"},
    "R4": {"1": "ESP_3V3", "2": "IO8"},
    "R5": {"1": "ESP_TX", "2": "RXD"},
    "C1": {"1": "EN", "2": "GND"},
    "C2": {"1": "ESP_3V3", "2": "GND"},
    "C3": {"1": "ESP_3V3", "2": "GND"},
    "C4": {"1": "ESP_3V3", "2": "GND"},
    "C5": {"1": "ESP_3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.save()
