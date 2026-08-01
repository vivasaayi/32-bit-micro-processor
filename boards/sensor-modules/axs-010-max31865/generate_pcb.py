#!/usr/bin/env python3
"""Generate the AXS-010 MAX31865 PT100 RTD front-end module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Layout intent:
- Larger frame than the 20x25 default: the Phoenix 4-pos RTD terminal block
  and the SSOP-20 need room. PMOD plug on the bottom edge (rotation 270, body
  flush to the edge). RTD screw terminal J2 on the top edge so field wiring
  enters away from the host socket.
- U1 (MAX31865, SSOP-20) centred. Analog force/sense pins (left pads 4-12 and
  right pads 11/12) face the top: reference resistor R1, the RTD input filters
  C3/C4 and the wiring jumpers JP3/JP4/JP5 sit between U1 and J2. Digital SPI
  pins (right pads 14-17, left pad 1) face the PMOD plug with series resistors
  R2/R3 and the ~CS pull-up R4 in the drop lanes.
- GND pours on both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-010-max31865"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true",
                    help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-010 MAX31865 PT100 RTD Front End PMOD Module",
    rev="0.1-layout",
    size=(46.0, 42.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "CS_N": "/CS_N",
    "DRDY_N": "/DRDY_N",
    "MISO": "/MISO",
    "MOSI": "/MOSI",
    "SCK": "/SCK",
    "RTD_SDO": "/RTD_SDO",
    "RTD_DRDY_N": "/RTD_DRDY_N",
    "VBIAS": "/VBIAS",
    "REFIN_N": "/REFIN_N",
    "FORCE_P": "/FORCE_P",
    "FORCE_N": "/FORCE_N",
    "FORCE2": "/FORCE2",
    "RTDIN_P": "/RTDIN_P",
    "RTDIN_N": "/RTDIN_N",
    "J1_4": "unconnected-(J1-Pin_4-Pad4)",
    "J1_6": "unconnected-(J1-Pin_6-Pad6)",
    "J1_8": "unconnected-(J1-Pin_8-Pad8)",
    "U1_20": "unconnected-(U1-NC-Pad20)",
})

# --- placement -----------------------------------------------------------
# Board frame x100..146, y100..142. Centre column x=123.
# U1 rotated 180 so the analog force/sense pins face the top edge (toward the
# RTD terminal J2 and the wiring jumpers) and the SPI pins face the PMOD plug.
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 123.0, 137.42, 270, hide_reference=False,
        silk_to_fab=True)
pcb.add("Package_SO", "SSOP-20_5.3x7.2mm_P0.65mm",
        "U1", "MAX31865", 120.0, 120.0, 180)
pcb.add("TerminalBlock_Phoenix",
        "TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
        "J2", "PT100 RTD", 120.0, 105.0, 180, silk_to_fab=True)

# Analog front end (top). RTD force/sense nets and wiring jumpers.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "10nF 50V C0G", 120.0, 111.6, 180)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF 16V X7R", 120.0, 113.6, 180)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP3", "2/3-WIRE +", 129.0, 112.0, 0)
pcb.add("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
        "JP4", "2-WIRE -", 111.0, 112.3, 0)
pcb.add("Resistor_SMD", "R_0805_2012Metric", "R1", "400R 0.1%", 127.0, 120.0, 90)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP5", "FORCE2 SEL", 132.0, 120.0, 90)

# Digital side (below U1) and decoupling, feeding the PMOD plug.
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF 16V X7R", 114.0, 128.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100R", 118.0, 128.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 121.5, 128.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 125.0, 128.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100R", 129.0, 128.0, 90)

# --- procurement fields (mirror the schematic for parity) ----------------
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "MAX31865AAP+",
           "Datasheet": "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf",
           "Description": "RTD-to-digital converter, 15-bit ratiometric, 2/3/4-wire PT100/PT1000"},
    "J2": {"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/4-5,08 (1715048)",
           "Description": "RTD terminal: 1 FORCE+, 2 SENSE+ (RTDIN+), 3 SENSE- (RTDIN-), 4 FORCE-"},
    "R1": {"Manufacturer": "Panasonic",
           "MPN": "TBD: confirm ERA-6AEB4000V (400R 0.1% 0805)",
           "Datasheet": "https://industrial.panasonic.com/ww/products/pt/precision-chip-r",
           "Description": "RTD reference resistor, 400R 0.1% 25ppm (PT100 range)"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven MISO line"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the sensor-driven ~DRDY line (push-pull)"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-0710KL", "Datasheet": YAGEO,
           "Description": "~CS idle pull-up so the SPI port stays deselected until the host drives it"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 VDD (analog supply) decoupling"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "U1 DVDD (digital supply) decoupling"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Differential filter across the RTD sense inputs (datasheet typical application)"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D",
           "Description": "Filter across the RTD force leads"},
    "JP3": {"Description": "Bridges FORCE+ to RTDIN+ for 2/3-wire RTDs; cut for true 4-wire sensing"},
    "JP4": {"Description": "Bridges RTDIN- to FORCE- for 2-wire RTDs; cut for 3-wire and 4-wire sensing"},
    "JP5": {"Description": "FORCE2 per datasheet: 1-2 GND for 2/4-wire (default), 2-3 FORCE+ for 3-wire"},
})

# --- pad nets --------------------------------------------------------------
pcb.connect({
    "J1": {
        "1": "CS_N", "3": "MOSI", "5": "MISO", "7": "SCK", "9": "GND", "11": "3V3",
        "2": "DRDY_N", "4": "J1_4", "6": "J1_6", "8": "J1_8", "10": "GND", "12": "3V3",
    },
    "U1": {
        "1": "RTD_DRDY_N", "2": "3V3", "3": "3V3", "4": "VBIAS", "5": "VBIAS",
        "6": "REFIN_N", "7": "REFIN_N", "8": "FORCE_P", "9": "FORCE2",
        "10": "RTDIN_P", "11": "RTDIN_N", "12": "FORCE_N", "13": "GND",
        "14": "MOSI", "15": "SCK", "16": "CS_N", "17": "RTD_SDO",
        "18": "GND", "19": "GND", "20": "U1_20",
    },
    "J2": {"1": "FORCE_P", "2": "RTDIN_P", "3": "RTDIN_N", "4": "FORCE_N"},
    "R1": {"1": "VBIAS", "2": "REFIN_N"},
    "R2": {"1": "RTD_SDO", "2": "MISO"},
    "R3": {"1": "RTD_DRDY_N", "2": "DRDY_N"},
    "R4": {"1": "3V3", "2": "CS_N"},
    "C1": {"1": "3V3", "2": "GND"},
    "C2": {"1": "3V3", "2": "GND"},
    "C3": {"1": "RTDIN_P", "2": "RTDIN_N"},
    "C4": {"1": "FORCE_P", "2": "FORCE_N"},
    "JP3": {"1": "FORCE_P", "2": "RTDIN_P"},
    "JP4": {"1": "RTDIN_N", "2": "FORCE_N"},
    "JP5": {"1": "GND", "2": "FORCE2", "3": "FORCE_P"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing ---------------------------------------------------------------
F = pcbnew.F_Cu
B = pcbnew.B_Cu

# === Analog front end (top) ================================================
# Every U1 pad is broken out perpendicular to its pad column (right column
# exits +x, left column exits -x) before turning, so a track never grazes the
# 0.65 mm-pitch neighbour pads. Crossing nets (FORCE2, ~DRDY, C4/C3 bridges)
# duck onto B.Cu.
#
# VBIAS: U1 pins 4/5 tie together and to the reference resistor R1.1.
pcb.track("VBIAS", [pcb.pad_xy("U1", "5"), pcb.pad_xy("U1", "4")], 0.25)
pcb.track("VBIAS", [pcb.pad_xy("U1", "4"), (125.0, 120.975), pcb.pad_xy("R1", "1")], 0.3)
# REFIN_N: U1 pins 6/7 tie together and to R1.2.
pcb.track("REFIN_N", [pcb.pad_xy("U1", "6"), pcb.pad_xy("U1", "7")], 0.25)
pcb.track("REFIN_N", [pcb.pad_xy("U1", "7"), (125.0, 119.025), pcb.pad_xy("R1", "2")], 0.3)
# FORCE2: U1 pin 9 ducks on B.Cu (under R1) to the FORCE2-select jumper JP5.2.
fc2_via_a = pcb.via("FORCE2", 125.0, 117.725)
fc2_via_b = pcb.via("FORCE2", 130.5, 120.0)
pcb.track("FORCE2", [pcb.pad_xy("U1", "9"), fc2_via_a], 0.25)
pcb.track("FORCE2", [fc2_via_a, (130.0, 119.0), fc2_via_b], 0.25, B)
pcb.track("FORCE2", [fc2_via_b, pcb.pad_xy("JP5", "2")], 0.25)

# FORCE_P tree: U1.8, JP3.1, JP5.3, C4.1, J2.1 (C4.1 bridges on B.Cu).
pcb.track("FORCE_P", [pcb.pad_xy("U1", "8"), (125.5, 118.375), (126.5, 115.0),
                      (127.5, 112.6), pcb.pad_xy("JP3", "1")], 0.25)
pcb.track("FORCE_P", [pcb.pad_xy("C4", "1"), (120.0, 108.0), pcb.pad_xy("J2", "1")], 0.25)
fp_via_a = pcb.via("FORCE_P", 121.5, 110.5)
fp_via_b = pcb.via("FORCE_P", 128.35, 110.5)
pcb.track("FORCE_P", [pcb.pad_xy("C4", "1"), fp_via_a], 0.25)
pcb.track("FORCE_P", [fp_via_a, fp_via_b], 0.25, B)
pcb.track("FORCE_P", [fp_via_b, pcb.pad_xy("JP3", "1")], 0.25)
pcb.track("FORCE_P", [fp_via_b, (131.0, 110.0), (132.5, 113.0), (132.0, 116.0),
                      pcb.pad_xy("JP5", "3")], 0.25)

# RTDIN_P tree: U1.10, C3.1, JP3.2 (B.Cu run), J2.2 (F.Cu from the right).
pcb.track("RTDIN_P", [pcb.pad_xy("U1", "10"), (124.5, 117.075), (124.5, 115.5),
                      (121.5, 114.2), pcb.pad_xy("C3", "1")], 0.25)
rp_via = pcb.via("RTDIN_P", 120.0, 114.3)
rp_via2 = pcb.via("RTDIN_P", 130.5, 112.0)
pcb.track("RTDIN_P", [pcb.pad_xy("C3", "1"), rp_via], 0.25)
pcb.track("RTDIN_P", [rp_via, (124.0, 113.0), rp_via2], 0.25, B)
pcb.track("RTDIN_P", [rp_via2, pcb.pad_xy("JP3", "2")], 0.25)
pcb.track("RTDIN_P", [pcb.pad_xy("J2", "2"), (115.5, 111.0), (118.5, 113.5),
                      rp_via], 0.25, B)

# RTDIN_N tree: U1.11, C3.2 (F.Cu), JP4.1 (B.Cu, clean exit off the top pad).
pcb.track("RTDIN_N", [pcb.pad_xy("U1", "11"), (118.0, 116.0), (119.225, 114.5),
                      pcb.pad_xy("C3", "2")], 0.25)
rn_via_a = pcb.via("RTDIN_N", 114.0, 115.5)
rn_via_b = pcb.via("RTDIN_N", 110.35, 112.9)
pcb.track("RTDIN_N", [pcb.pad_xy("U1", "11"), rn_via_a], 0.25)
pcb.track("RTDIN_N", [rn_via_a, (110.35, 113.5), rn_via_b], 0.25, B)
pcb.track("RTDIN_N", [rn_via_b, pcb.pad_xy("JP4", "1")], 0.25)
pcb.track("RTDIN_N", [pcb.pad_xy("J2", "3"), (110.0, 110.0), pcb.pad_xy("JP4", "1")], 0.25)

# FORCE_N tree: all nodes meet at JP4.2 (all F.Cu; RTDIN_N is now on B.Cu here).
# J2.4 ducks on B.Cu under J2.3.
pcb.track("FORCE_N", [pcb.pad_xy("U1", "12"), (115.0, 117.725), (112.5, 115.0),
                      (112.2, 113.0), pcb.pad_xy("JP4", "2")], 0.25)
pcb.track("FORCE_N", [pcb.pad_xy("C4", "2"), (116.0, 110.5), (113.0, 111.5),
                      (112.3, 112.0), pcb.pad_xy("JP4", "2")], 0.25)
fn_via_c = pcb.via("FORCE_N", 112.0, 110.8)
pcb.track("FORCE_N", [pcb.pad_xy("J2", "4"), (108.0, 110.0), fn_via_c], 0.25, B)
pcb.track("FORCE_N", [fn_via_c, pcb.pad_xy("JP4", "2")], 0.25)

# === Digital SPI (bottom): B.Cu verticals fan out to the PMOD plug ==========
# SCK: exit left (clears CS pad below), then straight down.
sck_via = pcb.via("SCK", 114.8, 119.675)
pcb.track("SCK", [pcb.pad_xy("U1", "15"), sck_via], 0.25)
pcb.track("SCK", [sck_via, (115.38, 136.0), pcb.pad_xy("J1", "7")], 0.25, B)
# MOSI: breakout under U1 (own lane) then down to J1.3.
mosi_via = pcb.via("MOSI", 120.4, 119.025)
pcb.track("MOSI", [pcb.pad_xy("U1", "14"), mosi_via], 0.25)
pcb.track("MOSI", [mosi_via, (120.46, 136.0), pcb.pad_xy("J1", "3")], 0.25, B)
# CS_N: breakout under U1, down to J1.1, tapping the pull-up R4.2 en route.
cs_via = pcb.via("CS_N", 121.8, 120.325)
r4_via = pcb.via("CS_N", 122.325, 129.2)
pcb.track("CS_N", [pcb.pad_xy("U1", "16"), cs_via], 0.25)
pcb.track("CS_N", [cs_via, r4_via, (123.0, 136.0), pcb.pad_xy("J1", "1")], 0.25, B)
pcb.track("CS_N", [pcb.pad_xy("R4", "2"), r4_via], 0.25)
# RTD_SDO: sensor pin 17 exits left then B.Cu to series resistor R2.1.
sdo_via = pcb.via("RTD_SDO", 115.8, 120.975)
sdo_via2 = pcb.via("RTD_SDO", 117.175, 127.3)
pcb.track("RTD_SDO", [pcb.pad_xy("U1", "17"), sdo_via], 0.25)
pcb.track("RTD_SDO", [sdo_via, sdo_via2], 0.25, B)
pcb.track("RTD_SDO", [sdo_via2, pcb.pad_xy("R2", "1")], 0.25)
# MISO: R2.2 down to J1.5.
miso_via = pcb.via("MISO", 118.825, 129.0)
pcb.track("MISO", [pcb.pad_xy("R2", "2"), miso_via], 0.25)
pcb.track("MISO", [miso_via, (117.92, 136.0), pcb.pad_xy("J1", "5")], 0.25, B)

# ~DRDY: U1.1 ducks on B.Cu (under the 3V3 rail) to series R3 -> J1.2.
dr_via_a = pcb.via("RTD_DRDY_N", 124.3, 123.5)
dr_via_b = pcb.via("RTD_DRDY_N", 128.0, 128.2)
pcb.track("RTD_DRDY_N", [pcb.pad_xy("U1", "1"), dr_via_a], 0.25)
pcb.track("RTD_DRDY_N", [dr_via_a, (127.0, 126.0), dr_via_b], 0.25, B)
pcb.track("RTD_DRDY_N", [dr_via_b, pcb.pad_xy("R3", "1")], 0.25)
pcb.track("DRDY_N", [pcb.pad_xy("R3", "2"), (130.5, 127.175), (130.5, 134.0),
                     (126.0, 138.0), (123.8, 139.96), pcb.pad_xy("J1", "2")], 0.25)

# === 3V3 (F.Cu rail; SPI verticals cross it on B.Cu) =======================
pcb.track("3V3", [pcb.pad_xy("U1", "2"), pcb.pad_xy("U1", "3")], 0.3)
pcb.track("3V3", [pcb.pad_xy("U1", "3"), (125.0, 121.625), (125.0, 127.0),
                  pcb.pad_xy("C1", "1")], 0.35)
pcb.track("3V3", [pcb.pad_xy("C1", "1"), (124.225, 130.5)], 0.35)
pcb.track("3V3", [pcb.pad_xy("R4", "1"), (120.675, 130.5)], 0.35)
pcb.track("3V3", [pcb.pad_xy("C2", "1"), (113.225, 130.5)], 0.35)
pcb.track("3V3", [(124.225, 130.5), (113.225, 130.5), (110.3, 130.5),
                  pcb.pad_xy("J1", "11")], 0.35)
pcb.track("3V3", [pcb.pad_xy("J1", "11"), pcb.pad_xy("J1", "12")], 0.4)

# === GND (pours carry the plane; stitch SMD-only pads through vias) =========
pcb.connect_pad("GND", "U1", "13", [(114.8, 118.375), pcb.via("GND", 114.3, 119.0)], 0.25)
pcb.connect_pad("GND", "U1", "18", [(114.5, 121.625), pcb.via("GND", 114.0, 121.5)], 0.25)
pcb.connect_pad("GND", "U1", "19", [(114.5, 122.275), pcb.via("GND", 114.0, 123.0)], 0.25)
pcb.connect_pad("GND", "C1", "2", [(126.5, 127.0), pcb.via("GND", 126.5, 127.0)], 0.3)
pcb.connect_pad("GND", "C2", "2", [(114.0, 126.5), pcb.via("GND", 114.0, 126.0)], 0.3)
pcb.connect_pad("GND", "JP5", "1", [(133.7, 121.3), pcb.via("GND", 133.7, 121.3)], 0.3)

# --- silkscreen ------------------------------------------------------------
pcb.silk("AXS-010 MAX31865 RTD", 120.0, 133.0, 0.9)
pcb.silk("PIN1", 125.0, 136.0, 0.8)
pcb.silk("PT100  F+ S+ S- F-", 113.0, 101.5, 0.8)
pcb.silk("AXS-010 rev0.1  2/3/4-wire", 120.0, 116.5, 0.8, layer=pcbnew.B_SilkS)
pcb.silk("2wire:JP3+JP4 br, JP5 1-2", 120.0, 118.2, 0.7, layer=pcbnew.B_SilkS)

pcb.save()
