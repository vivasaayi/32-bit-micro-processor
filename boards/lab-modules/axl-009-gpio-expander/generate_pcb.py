#!/usr/bin/env python3
"""Generate the AXL-009 GPIO expander lab PMOD PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

MCP23017 16-bit I2C GPIO expander. Port A (GPA0-7) drives 8 indicator LEDs
through 330R ballast; port B (GPB0-7) reads 8 tactile buttons to GND on the
chip's internal pull-ups. Large lab module (16 IO), board 60 x 64 mm.

Layout intent (routing-driven placement):
- U1 (SSOP-28) vertical in the centre. Left pads carry GPB0-7 (top) then the
  I2C/power pins (SCL/SDA/VDD/VSS); right pads carry GPA7..GPA0 (top) then the
  INT/RESET/ADDR pins (bottom).
- The far-left corridor (x ~ 111..121) is kept clear of parts so the eight
  GPB nets can fan from U1 straight out to the button column without crossing.
- The button column is on the left; the LED+ballast column on the right, both
  ordered so the port fans are crossing-free.
- All support parts (decoupling, I2C pull-ups + cut jumpers, INT pull-up +
  series pairs, ~RESET pull-up, address jumper) sit in a band between U1 and
  the PMOD plug, all at x >= 122 so they clear the GPB corridor, and at
  x <= 141 so they clear the GPA descent channel on the right.
- 2-layer: F.Cu carries the GPB fan, the upper GPA fan, LED anodes and short
  escapes; B.Cu carries the long hauls (3V3 tree, SDA/SCL, the descending
  GPA0-3, and the INT/RESET/ADDR/INT-output nets). GND is poured on both
  layers and every GND SMD pad is stitched to the pour with a via. PMOD J1
  carries 3.3 V logic only (no motor/analog rails).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axl-009-gpio-expander"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXL-009 GPIO Expander Lab PMOD Module (MCP23017)",
    rev="0.1-layout",
    size=(60.0, 64.0),
)

# --- nets ------------------------------------------------------------------
nets = {
    "3V3": "/3V3",
    "GND": "/GND",
    "SCL": "/SCL",
    "SDA": "/SDA",
    "SCL_PU": "/SCL_PU",
    "SDA_PU": "/SDA_PU",
    "ADDR0": "/ADDR0",
    "RESET_N": "/RESET_N",
    "EXP_INTA": "/EXP_INTA",
    "EXP_INTB": "/EXP_INTB",
    "INTA": "/INTA",
    "INTB": "/INTB",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "U1_11_NC": "unconnected-(U1-NC-Pad11)",
    "U1_14_NC": "unconnected-(U1-NC-Pad14)",
}
for k in range(8):
    nets[f"GPA{k}"] = f"/GPA{k}"
    nets[f"GPB{k}"] = f"/GPB{k}"
    nets[f"LED{k}_A"] = f"/LED{k}_A"
pcb.add_nets(nets)

# --- placement -------------------------------------------------------------
# U1 (SSOP-28) vertical in the centre.
U1X, U1Y = 128.0, 122.0
pcb.add("Package_SO", "SSOP-28_5.3x10.2mm_P0.65mm", "U1", "MCP23017-E/SS",
        U1X, U1Y, 0)

# Button column (far left). SW1 top (GPB0) -> SW8 bottom (GPB7).
BTN_X = 106.0
BTN_Y0, BTN_DY = 104.0, 7.3
for k in range(8):
    pcb.add("Button_Switch_SMD", "SW_SPST_SKQG_WithoutStem",
            f"SW{k + 1}", "SKQG 5.2mm", BTN_X, BTN_Y0 + BTN_DY * k, 0)

# LED + ballast column (far right). Row 0 top = GPA7 (D8/R8) ... row 7 = GPA0.
RES_X, LED_X = 150.0, 156.0
LED_Y0, LED_DY = 104.0, 6.4
for k in range(8):
    idx = 8 - k        # component number 8..1, so D8/R8 sit at the top
    y = LED_Y0 + LED_DY * k
    pcb.add("Resistor_SMD", "R_0603_1608Metric", f"R{idx}", "330R", RES_X, y, 0)
    pcb.add("LED_SMD", "LED_0603_1608Metric", f"D{idx}", "GREEN", LED_X, y, 180)

# PMOD plug on the bottom edge (body flush, mating pins overhang the edge).
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 130.0, 157.42, 270,
        hide_reference=False, silk_to_fab=True)

# Support band between U1 and J1 (all x in [122,141]).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 124.0, 131.0, 0)
pcb.add("Capacitor_SMD", "C_0805_2012Metric", "C2", "10uF 10V X5R", 128.0, 131.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R15", "10k", 140.0, 131.0, 0)   # ~RESET
# I2C cut jumpers sit inline on the SDA / SCL descent lanes; the two pull-ups
# live in the gap between those lanes so the main lines run straight to J1.
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP1", "SDA PULL-UP", 122.3, 152.0, 90)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP2", "SCL PULL-UP", 125.7, 152.0, 90)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R9", "4.7k", 124.0, 148.5, 0)   # SDA_PU
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R10", "4.7k", 124.0, 145.0, 0)  # SCL_PU
# INTB chain sits under U1 (target J1.3 at x=127.46); INTA chain to the right
# (target J1.1 at x=130) so the two open-drain lines never cross.
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R13", "10k", 131.5, 141.0, 0)   # INTB pull-up
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R14", "100R", 131.5, 146.0, 0)  # INTB series
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R11", "10k", 137.0, 141.0, 0)   # INTA pull-up
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R12", "100R", 137.0, 146.0, 0)  # INTA series
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP3", "ADDR 0x20/0x21", 132.0, 151.0, 0)

# --- procurement fields (mirror the schematic for parity) ------------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MCP_DS = "https://ww1.microchip.com/downloads/en/devicedoc/20001952c.pdf"
KB = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"
ALPS = "https://tech.alpsalpine.com/e/products/detail/SKQGABE010/"

fields = {
    "U1": {"Manufacturer": "Microchip", "MPN": "MCP23017-E/SS", "Datasheet": MCP_DS,
           "Description": "16-bit I2C GPIO expander with interrupts, SSOP-28"},
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L",
           "Description": "Module bulk (8 LEDs switching)"},
    "R9": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
           "Description": "I2C SDA pull-up"},
    "R10": {"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO,
            "Description": "I2C SCL pull-up"},
    "R11": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "INTA pull-up (configure IOCON open-drain; line rule for open-drain outputs)"},
    "R12": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
            "Description": "Series protection on the module-driven INTA line"},
    "R13": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "INTB pull-up"},
    "R14": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
            "Description": "Series protection on the module-driven INTB line"},
    "R15": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
            "Description": "~RESET pull-up: expander always out of reset (no host reset line)"},
    "JP1": {"Description": "Cut to remove the SDA pull-up when chaining modules"},
    "JP2": {"Description": "Cut to remove the SCL pull-up when chaining modules"},
    "JP3": {"Description": "I2C address: 1-2 A0 low 0x20 (default), 2-3 A0 high 0x21 (A1/A2 fixed low)"},
}
for k in range(8):
    fields[f"R{k + 1}"] = {"Manufacturer": "Yageo", "MPN": "RC0603FR-07330RL",
                           "Datasheet": YAGEO,
                           "Description": f"Ballast for the GPA{k} LED (~5 mA at 3.3 V)"}
    fields[f"D{k + 1}"] = {"Manufacturer": "Kingbright", "MPN": "APT1608SGC",
                           "Datasheet": KB, "Description": f"GPA{k} indicator LED"}
    fields[f"SW{k + 1}"] = {"Manufacturer": "Alps Alpine", "MPN": "SKQGABE010",
                            "Datasheet": ALPS,
                            "Description": f"GPB{k} tactile button (active low, internal pull-up)"}
pcb.set_fields(fields)

# --- pad nets --------------------------------------------------------------
u1_map = {
    "1": "GPB0", "2": "GPB1", "3": "GPB2", "4": "GPB3",
    "5": "GPB4", "6": "GPB5", "7": "GPB6", "8": "GPB7",
    "9": "3V3", "10": "GND", "11": "U1_11_NC", "12": "SCL",
    "13": "SDA", "14": "U1_14_NC", "15": "ADDR0", "16": "GND",
    "17": "GND", "18": "RESET_N", "19": "EXP_INTB", "20": "EXP_INTA",
    "21": "GPA0", "22": "GPA1", "23": "GPA2", "24": "GPA3",
    "25": "GPA4", "26": "GPA5", "27": "GPA6", "28": "GPA7",
}
conn = {
    "U1": u1_map,
    "J1": {
        "1": "INTA", "3": "INTB", "5": "SCL", "7": "SDA", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "6": "SCL", "8": "SDA", "10": "GND", "12": "3V3",
    },
    "R9": {"1": "3V3", "2": "SDA_PU"},
    "R10": {"1": "3V3", "2": "SCL_PU"},
    "JP1": {"1": "SDA_PU", "2": "SDA"},
    "JP2": {"1": "SCL_PU", "2": "SCL"},
    "R11": {"1": "3V3", "2": "EXP_INTA"},
    "R12": {"1": "EXP_INTA", "2": "INTA"},
    "R13": {"1": "3V3", "2": "EXP_INTB"},
    "R14": {"1": "EXP_INTB", "2": "INTB"},
    "R15": {"1": "3V3", "2": "RESET_N"},
    "JP3": {"1": "GND", "2": "ADDR0", "3": "3V3"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
}
for k in range(8):
    conn[f"R{k + 1}"] = {"1": f"GPA{k}", "2": f"LED{k}_A"}
    conn[f"D{k + 1}"] = {"1": "GND", "2": f"LED{k}_A"}
    conn[f"SW{k + 1}"] = {"1": f"GPB{k}", "2": "GND"}
pcb.connect(conn)

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

pcb.save()
