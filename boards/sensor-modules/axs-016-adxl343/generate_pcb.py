#!/usr/bin/env python3
"""Generate the AXS-016 ADXL343 accelerometer module PCB (20 x 25 mm, 2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Board frame (100,100)-(120,125); PMOD plug on the bottom edge at rotation
  270 with its body flush to the edge and the mating pins overhanging toward
  the host socket. Pad column is centred on the board (J1 origin x=116.35).
- U1 ADXL343 LGA-14 sits at the top, away from connector heat. Left column of
  the part is power/ground (3V3, GND) into the decoupling caps on the left;
  the right column carries the sensor-driven SDO/INT lines into the series
  resistors; the top/bottom centre pads carry SCK and ~CS.
- Fine-pitch escape: left/right column pads fan straight out of their own
  side, GND pads stitch to the pour through vias, and the six down-signals run
  as separate lanes on B.Cu (SCK, MOSI, MISO, INT1, INT2) / F.Cu (CS_N) into
  the connector so nothing crosses on a single layer.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-016-adxl343"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-016 ADXL343 3-Axis Accelerometer PMOD Module",
    rev="0.1-layout",
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "MOSI": "/MOSI",
    "MISO": "/MISO",
    "SCK": "/SCK",
    "INT1": "/INT1",
    "INT2": "/INT2",
    "ACC_SDO": "/ACC_SDO",
    "ACC_INT1": "/ACC_INT1",
    "ACC_INT2": "/ACC_INT2",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 116.35, 118.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_LGA", "LGA-14_3x5mm_P0.8mm_LayoutBorder1x6y",
        "U1", "ADXL343", 110.0, 107.5)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "1uF 10V X7R", 104.5, 106.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 104.5, 109.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 104.5, 112.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "100R", 115.0, 106.3, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 115.0, 108.3, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 115.0, 110.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 110.0, 114.5, 0)

# Mirror the schematic procurement fields for the parity check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "ADXL343BCCZ-RL7",
           "Datasheet": "https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL343.pdf",
           "Description": "3-axis digital accelerometer, +/-2g to +/-16g, SPI/I2C"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "Vs bulk decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Vs high-frequency decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Vdd_I/O decoupling"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven MISO line"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT1 line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven INT2 line"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers equal the schematic symbol pin numbers (PMOD 2A expanded SPI).
pcb.connect({
    "J1": {
        "1": "CS_N", "2": "INT1", "3": "MOSI", "4": "INT2", "5": "MISO",
        "7": "SCK", "9": "GND", "10": "GND", "11": "3V3", "12": "3V3",
    },
    "U1": {"1": "3V3", "2": "GND", "4": "GND", "5": "GND", "6": "3V3",
           "7": "CS_N", "8": "ACC_INT1", "9": "ACC_INT2",
           "12": "ACC_SDO", "13": "MOSI", "14": "SCK"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "3V3", "2": "GND"},
    "R1": {"1": "ACC_SDO", "2": "MISO"},
    "R2": {"1": "ACC_INT1", "2": "INT1"},
    "R3": {"1": "ACC_INT2", "2": "INT2"},
    "R4": {"1": "3V3", "2": "CS_N"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# 3V3: left-side spine dropping into the connector, taps to the caps, U1 power.
pcb.track("3V3", [(103.65, 118.42), (103.2, 118.42), (103.2, 104.0)], 0.35)
pcb.track("3V3", [(103.65, 118.42), (103.65, 120.96)], 0.35)          # J1.11 -> J1.12
pcb.track("3V3", [(103.2, 106.775), pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [(103.2, 109.775), pcb.pad_xy("C2", "1")], 0.35)
pcb.track("3V3", [(103.2, 112.775), pcb.pad_xy("C3", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("R4", "1"), (103.2, 114.5)], 0.35)
pcb.track("3V3", [pcb.pad_xy("U1", "6"), (103.2, 109.5)], 0.35)       # crosses C2.1 (same net)
pcb.track("3V3", [pcb.pad_xy("U1", "1"), (109.0, 104.0), (103.2, 104.0)], 0.35)

# GND: pours on both layers carry the net; stitch every SMD-only pad with a via.
pcb.connect_pad("GND", "U1", "2", [pcb.via("GND", 107.0, 106.3)], 0.3)
pcb.connect_pad("GND", "U1", "4", [pcb.via("GND", 107.0, 107.9)], 0.3)
pcb.connect_pad("GND", "U1", "5", [pcb.via("GND", 107.0, 108.7)], 0.3)
pcb.connect_pad("GND", "C1", "2", [pcb.via("GND", 106.0, 105.225)], 0.3)
pcb.connect_pad("GND", "C2", "2", [pcb.via("GND", 106.0, 108.225)], 0.3)
pcb.connect_pad("GND", "C3", "2", [pcb.via("GND", 106.0, 111.225)], 0.3)

# Series-resistor inputs from the sensor's right column (short F.Cu hops).
pcb.track("ACC_SDO", [pcb.pad_xy("U1", "12"), pcb.pad_xy("R1", "1")], 0.25)
pcb.track("ACC_INT2", [pcb.pad_xy("U1", "9"), pcb.pad_xy("R3", "1")], 0.25)
pcb.track("ACC_INT1", [pcb.pad_xy("U1", "8"), pcb.pad_xy("R2", "1")], 0.25)

# CS_N: sensor bottom-centre pad -> pull-up R4 -> connector, all on F.Cu.
pcb.track("CS_N", [pcb.pad_xy("U1", "7"), (110.0, 114.5), pcb.pad_xy("R4", "2")], 0.25)
pcb.track("CS_N", [pcb.pad_xy("R4", "2"), (110.825, 116.8), (116.35, 116.8),
                   pcb.pad_xy("J1", "1")], 0.25)

# SCK: top-centre pad escapes up, drops to B.Cu, own lane down to the connector.
sck_via = pcb.via("SCK", 110.0, 103.5)
pcb.track("SCK", [pcb.pad_xy("U1", "14"), sck_via], 0.25)
pcb.track("SCK", [sck_via, (108.7, 104.8), (108.7, 117.6), pcb.pad_xy("J1", "7")], 0.25, B)

# MOSI: top-right pad escapes to B.Cu, own lane down to J1.3.
mosi_via = pcb.via("MOSI", 112.0, 104.8)
pcb.track("MOSI", [pcb.pad_xy("U1", "13"), mosi_via], 0.25)
pcb.track("MOSI", [mosi_via, (113.5, 106.5), (113.5, 117.6), pcb.pad_xy("J1", "3")], 0.25, B)

# MISO: R1 output sweeps right and along the bottom of U1 on F.Cu, then a via
# down to B.Cu into J1.5 (keeps clear of the B.Cu down-lanes to its right).
miso_via = pcb.via("MISO", 111.27, 112.0)
pcb.track("MISO", [pcb.pad_xy("R1", "2"), (117.3, 106.3), (117.3, 112.0), miso_via], 0.25)
pcb.track("MISO", [miso_via, pcb.pad_xy("J1", "5")], 0.25, B)

# INT2: R3 output -> B.Cu lane threaded between the J1.3 and J1.1 columns,
# entering the back-row pad J1.4 from the right (the header PTH pads are 1.7 mm).
int2_via = pcb.via("INT2", 116.5, 108.3)
pcb.track("INT2", [pcb.pad_xy("R3", "2"), int2_via], 0.25)
pcb.track("INT2", [int2_via, (115.08, 110.0), (115.08, 120.96), pcb.pad_xy("J1", "4")], 0.25, B)

# INT1: R2 output -> B.Cu far-right-margin lane -> J1.2 (back row) from the right.
int1_via = pcb.via("INT1", 116.5, 110.0)
pcb.track("INT1", [pcb.pad_xy("R2", "2"), int1_via], 0.25)
pcb.track("INT1", [int1_via, (118.0, 111.0), (118.0, 120.96), pcb.pad_xy("J1", "2")], 0.25, B)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-016", 105.0, 102.2, 0.8)
pcb.silk("ADXL343", 114.0, 102.2, 0.8)
pcb.silk("PIN1", 118.0, 116.9, 0.7)
pcb.silk("AXS-016 ADXL343 SPI rev0.1", 110.0, 113.5, 0.8, layer=pcbnew.B_SilkS)

pcb.save()
