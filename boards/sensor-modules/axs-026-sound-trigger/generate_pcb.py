#!/usr/bin/env python3
"""Generate the AXS-026 sound trigger module PCB (2-layer).

Run with KiCad's bundled Python (pcbnew 10.0.x):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/\
Versions/Current/bin/python3 generate_pcb.py [--dump-pads]

Signal chain, left to right along the top of the board:
  MK1 electret -> U1 MAX9814 AGC amp -> C6 AC-couple -> U2 LMV7219 comparator
  -> R4 -> SOUND (PMOD pin 1); AMP_OUT also taps out via R5 -> SOUND_RAW.
RV1 sets the comparator threshold from the 3V3/GND rails. The PMOD plug J1 is
on the bottom edge (rotation 270) exactly as the gold template. GND pours on
both layers; SMD-only GND pads stitch to the pour through vias.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_pcb_lib import ModulePcb  # noqa: E402

PROJECT = "axs-026-sound-trigger"
OUT = ROOT / f"{PROJECT}.kicad_pcb"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dump-pads", action="store_true", help="print pad coordinates and exit without saving")
args = parser.parse_args()

pcb = ModulePcb(
    PROJECT, OUT,
    title="AXS-026 Sound Trigger PMOD Module",
    rev="0.1-layout",
    size=(64.0, 44.0),
)

pcb.add_nets({
    "3V3": "/3V3",
    "GND": "/GND",
    "SOUND": "/SOUND",
    "SOUND_RAW": "/SOUND_RAW",
    "MIC_P": "/MIC_P",
    "MICIN": "/MICIN",
    "MICBIAS": "/MICBIAS",
    "CT": "/CT",
    "CG": "/CG",
    "BIAS": "/BIAS",
    "GAIN": "/GAIN",
    "AMP_OUT": "/AMP_OUT",
    "CMP_IN": "/CMP_IN",
    "THRESH": "/THRESH",
    "CMP_OUT": "/CMP_OUT",
    "J1_2_NC": "unconnected-(J1-Pin_2-Pad2)",
    "J1_4_NC": "unconnected-(J1-Pin_4-Pad4)",
    "J1_5_NC": "unconnected-(J1-Pin_5-Pad5)",
    "J1_6_NC": "unconnected-(J1-Pin_6-Pad6)",
    "J1_7_NC": "unconnected-(J1-Pin_7-Pad7)",
    "J1_8_NC": "unconnected-(J1-Pin_8-Pad8)",
})

# --- placement -----------------------------------------------------------
pcb.add("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Horizontal",
        "J1", "PMOD PLUG 2x6", 130.0, 137.4, 270, hide_reference=False,
        silk_to_fab=True)
# Input stage (left): electret and its bias/coupling network.
pcb.add("Sensor_Audio", "CUI_CMC-4013-SMT", "MK1", "ELECTRET", 106.0, 110.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R1", "2.2k", 110.5, 110.0, 90)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF 16V X7R", 113.5, 111.5, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C2", "470nF 16V X7R", 113.5, 108.5, 0)
# MAX9814 AGC amplifier.
pcb.add("Package_DFN_QFN", "TDFN-14-1EP_3x3mm_P0.4mm_EP1.78x2.35mm", "U1", "MAX9814", 121.0, 110.0, 180)
pcb.add("Jumper", "SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
        "JP1", "GAIN 50/40/60dB", 121.5, 119.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C5", "470nF 16V X7R", 118.2, 115.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C3", "470nF 16V X7R", 122.0, 115.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C4", "2.2uF 10V X5R", 124.5, 115.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C7", "1uF 10V X7R", 125.0, 106.0, 270)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C8", "100nF 16V X7R", 127.0, 106.0, 270)
# Comparator stage (right).
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C6", "1uF 10V X7R", 131.0, 111.0, 0)
pcb.add("Package_TO_SOT_SMD", "SOT-23-5", "U2", "LMV7219", 138.0, 110.0, 0)
pcb.add("Capacitor_SMD", "C_0603_1608Metric", "C9", "100nF 16V X7R", 141.5, 106.0, 270)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R2", "100k", 138.0, 105.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R3", "100k", 143.0, 110.0, 90)
pcb.add("Potentiometer_SMD", "Potentiometer_Bourns_TC33X_Vertical", "RV1", "10k TRIMMER", 147.0, 111.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R4", "100R", 139.0, 116.0, 0)
pcb.add("Resistor_SMD", "R_0603_1608Metric", "R5", "100R", 131.0, 116.0, 0)

# Mirror the schematic procurement fields for the parity DRC check.
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MAX_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX9814.pdf"
LMV_DS = "https://www.ti.com/lit/ds/symlink/lmv7219.pdf"
pcb.set_fields({
    "J1": {"Manufacturer": "generic",
           "MPN": "TBD: 2x6 right-angle 2.54 mm male pin header",
           "Description": "PMOD peripheral plug (Digilent spec 1.2)"},
    "MK1": {"Manufacturer": "CUI Devices", "MPN": "CMC-4013-SMT-TR",
            "Datasheet": "https://www.cuidevices.com/product/resource/cmc-4013-smt-tr.pdf",
            "Description": "Electret condenser microphone capsule, SMT, omnidirectional"},
    "U1": {"Manufacturer": "Analog Devices", "MPN": "MAX9814ETD+T", "Datasheet": MAX_DS,
           "Description": "Microphone amplifier with AGC and low-noise microphone bias"},
    "U2": {"Manufacturer": "Texas Instruments", "MPN": "LMV7219M5X", "Datasheet": LMV_DS,
           "Description": "7 ns rail-to-rail comparator, push-pull output"},
    "RV1": {"Manufacturer": "Bourns", "MPN": "TC33X-2-103E",
            "Datasheet": "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
            "Description": "Threshold-set trimmer across 3V3/GND, wiper to comparator -in"},
    "JP1": {"Description": "MAX9814 gain strap: 1-2 GND 50 dB (default), 2-3 VDD 40 dB, open 60 dB"},
    "R1": {"Manufacturer": "Yageo", "MPN": "RC0603FR-072K2L", "Datasheet": YAGEO,
           "Description": "Electret bias feed from the MAX9814 MICBIAS output"},
    "R2": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
           "Description": "Comparator +in half-rail bias, upper leg"},
    "R3": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100KL", "Datasheet": YAGEO,
           "Description": "Comparator +in half-rail bias, lower leg"},
    "R4": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven SOUND line"},
    "R5": {"Manufacturer": "Yageo", "MPN": "RC0603FR-07100RL", "Datasheet": YAGEO,
           "Description": "Series protection on the module-driven SOUND_RAW line"},
    "C1": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "Microphone AC-coupling capacitor"},
    "C2": {"Manufacturer": "Murata", "MPN": "GRM188R71C474KA88D",
           "Description": "MICBIAS bypass (datasheet typical application)"},
    "C3": {"Manufacturer": "Murata", "MPN": "GRM188R71C474KA88D",
           "Description": "AGC attack/release timing capacitor"},
    "C4": {"Manufacturer": "Murata", "MPN": "GRM188R61A225KE34D",
           "Description": "Amplifier DC-offset capacitor (datasheet typical application)"},
    "C5": {"Manufacturer": "Murata", "MPN": "GRM188R71C474KA88D",
           "Description": "Amplifier bias bypass (datasheet typical application)"},
    "C6": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "AC coupling from the amplifier into the comparator"},
    "C7": {"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D",
           "Description": "MAX9814 VDD bypass (datasheet typical application)"},
    "C8": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "MAX9814 VDD high-frequency decoupling"},
    "C9": {"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D",
           "Description": "LMV7219 supply decoupling"},
})

# --- pad nets --------------------------------------------------------------
# J1 pad numbers are header numbers; PMOD 1-6 -> odd pads, 7-12 -> even.
pcb.connect({
    "J1": {
        "1": "SOUND", "3": "SOUND_RAW", "9": "GND", "11": "3V3",
        "2": "J1_2_NC", "4": "J1_4_NC", "5": "J1_5_NC", "6": "J1_6_NC",
        "7": "J1_7_NC", "8": "J1_8_NC", "10": "GND", "12": "3V3",
    },
    "MK1": {"1": "GND", "2": "MIC_P"},
    "U1": {"1": "CT", "2": "3V3", "3": "CG", "4": "GND", "5": "3V3",
           "6": "AMP_OUT", "7": "GND", "8": "MICIN", "9": "GND", "10": "GAIN",
           "11": "GND", "12": "BIAS", "13": "MICBIAS", "14": "3V3", "15": "GND"},
    "U2": {"1": "CMP_OUT", "2": "GND", "3": "CMP_IN", "4": "THRESH", "5": "3V3"},
    "RV1": {"1": "3V3", "2": "THRESH", "3": "GND"},
    "JP1": {"1": "GND", "2": "GAIN", "3": "3V3"},
    "R1": {"1": "MICBIAS", "2": "MIC_P"},
    "R2": {"1": "3V3", "2": "CMP_IN"},
    "R3": {"1": "CMP_IN", "2": "GND"},
    "R4": {"1": "CMP_OUT", "2": "SOUND"},
    "R5": {"1": "AMP_OUT", "2": "SOUND_RAW"},
    "C1": {"1": "MIC_P", "2": "MICIN"},
    "C2": {"1": "MICBIAS", "2": "GND"},
    "C3": {"1": "CT", "2": "GND"},
    "C4": {"1": "CG", "2": "GND"},
    "C5": {"1": "BIAS", "2": "GND"},
    "C6": {"1": "AMP_OUT", "2": "CMP_IN"},
    "C7": {"1": "3V3", "2": "GND"},
    "C8": {"1": "3V3", "2": "GND"},
    "C9": {"1": "3V3", "2": "GND"},
})

pcb.outline()
pcb.gnd_zones()

if args.dump_pads:
    pcb.dump_pads()
    raise SystemExit(0)

# --- routing -----------------------------------------------------------------
# Layer discipline: 3V3 is an F.Cu tree (left-edge trunk + top rail + drops);
# every signal rides B.Cu (short F.Cu escapes at the pads); GND is the poured
# plane on both layers. Keeping 3V3 on F and signals on B removes almost all
# same-layer crossings. All parts are top-side SMD, so B.Cu is a free plane.
F = pcbnew.F_Cu
B = pcbnew.B_Cu
VS, VD = 0.45, 0.20


def vlink(net, x, y):
    return pcb.via(net, x, y, VS, VD)


def px(ref, pad):
    return pcb.pad_xy(ref, pad)


# === U1 exposed-pad GND + one stitch via ====================================
pcb.track("GND", [px("U1", "9"), (120.50, 109.20)], 0.2)
pcb.track("GND", [px("U1", "11"), (120.50, 110.00)], 0.2)
pcb.track("GND", [px("U1", "7"), (121.50, 108.80)], 0.2)
pcb.track("GND", [px("U1", "4"), (121.50, 110.00)], 0.2)
vlink("GND", 121.00, 110.00)

# === U1 left fanout (escape left, spread via column) ========================
v_micin = vlink("MICIN", 117.40, 108.00)
v_gain = vlink("GAIN", 117.40, 109.20)
v_bias = vlink("BIAS", 118.30, 110.40)
v_mbias = vlink("MICBIAS", 116.40, 111.40)
v_3v3l = vlink("3V3", 115.00, 113.50)
pcb.track("MICIN", [px("U1", "8"), (118.50, 108.80), v_micin], 0.15)
pcb.track("GAIN", [px("U1", "10"), (118.50, 109.60), v_gain], 0.15)
pcb.track("BIAS", [px("U1", "12"), v_bias], 0.15)
pcb.track("MICBIAS", [px("U1", "13"), (118.90, 110.80), v_mbias], 0.15)
pcb.track("3V3", [px("U1", "14"), (118.70, 111.20), v_3v3l], 0.15)

# === U1 right fanout ========================================================
v_amp = vlink("AMP_OUT", 124.30, 108.40)
v_3v3a = vlink("3V3", 124.30, 109.60)
v_cg = vlink("CG", 124.30, 110.80)
v_3v3b = vlink("3V3", 123.50, 112.00)
pcb.track("AMP_OUT", [px("U1", "6"), (123.50, 109.20), v_amp], 0.15)
pcb.track("3V3", [px("U1", "5"), (123.50, 109.60), v_3v3a], 0.15)
pcb.track("CG", [px("U1", "3"), (123.50, 110.40), v_cg], 0.15)
pcb.track("3V3", [px("U1", "2"), (123.50, 110.80), v_3v3b], 0.15)
# CT stays on F.Cu straight down to C3.
pcb.track("CT", [px("U1", "1"), (122.00, 112.50), px("C3", "1")], 0.2)

# === Input stage (B.Cu): MK1's GND pad is a large plate that surrounds the
# small MIC_P centre pad, so MIC_P escapes down through a via on the pad. =====
mv_mk = vlink("MIC_P", 106.00, 110.00)          # via sits inside the MIC_P pad
mv_r12 = vlink("MIC_P", 110.50, 109.50)
pcb.track("MIC_P", [mv_mk, (108.00, 109.50), (110.50, 109.50)], 0.2, B)
pcb.track("MIC_P", [mv_r12, px("R1", "2")], 0.2)
mv_c1 = vlink("MIC_P", 112.00, 111.80)
pcb.track("MIC_P", [(110.50, 109.50), (112.00, 109.50), (112.00, 111.80)], 0.2, B)
pcb.track("MIC_P", [mv_c1, px("C1", "1")], 0.2)

# MICIN (B.Cu) -> C1.2
mv_micin = vlink("MICIN", 114.275, 111.00)
pcb.track("MICIN", [v_micin, (114.275, 108.00), (114.275, 111.00)], 0.2, B)
pcb.track("MICIN", [mv_micin, px("C1", "2")], 0.2)

# MICBIAS (B.Cu) -> C2.1 and R1.1
mv_c2 = vlink("MICBIAS", 112.725, 109.30)
mv_r1 = vlink("MICBIAS", 110.50, 111.30)
pcb.track("MICBIAS", [v_mbias, (116.40, 113.00), (112.725, 113.00), mv_c2], 0.2, B)
pcb.track("MICBIAS", [(112.725, 113.00), (110.50, 113.00), mv_r1], 0.2, B)
pcb.track("MICBIAS", [mv_c2, px("C2", "1")], 0.2)
pcb.track("MICBIAS", [mv_r1, px("R1", "1")], 0.2)

# BIAS (B.Cu) -> C5.1
mv_bias = vlink("BIAS", 118.20, 113.50)
pcb.track("BIAS", [v_bias, (118.20, 110.40), mv_bias], 0.2, B)
pcb.track("BIAS", [mv_bias, px("C5", "1")], 0.2)

# CG (B.Cu) -> C4.1
mv_cg = vlink("CG", 124.50, 113.50)
pcb.track("CG", [v_cg, (124.50, 110.80), mv_cg], 0.2, B)
pcb.track("CG", [mv_cg, px("C4", "1")], 0.2)

# GAIN (B.Cu) -> JP1.2
mv_gain = vlink("GAIN", 121.50, 118.20)
pcb.track("GAIN", [v_gain, (117.40, 117.80), (121.50, 117.80), mv_gain], 0.2, B)
pcb.track("GAIN", [mv_gain, px("JP1", "2")], 0.2)

# === AMP_OUT (B.Cu) -> C6.1 and R5.1 ========================================
pcb.track("AMP_OUT", [v_amp, (123.00, 108.40), (123.00, 115.50), (130.20, 115.50)], 0.25, B)
mv_amp_r5 = vlink("AMP_OUT", 130.175, 115.50)
pcb.track("AMP_OUT", [mv_amp_r5, px("R5", "1")], 0.25)
mv_amp_c6 = vlink("AMP_OUT", 130.225, 111.50)
pcb.track("AMP_OUT", [(130.20, 115.50), (130.225, 111.50)], 0.25, B)
pcb.track("AMP_OUT", [mv_amp_c6, px("C6", "1")], 0.25)

# === CMP_IN (B.Cu): C6.2, U2.3, R2.2, R3.1 ==================================
mv_c6b = vlink("CMP_IN", 131.775, 111.60)
pcb.track("CMP_IN", [mv_c6b, px("C6", "2")], 0.25)
mv_u2in = vlink("CMP_IN", 136.863, 111.60)
pcb.track("CMP_IN", [mv_c6b, (136.863, 111.60), mv_u2in], 0.25, B)
pcb.track("CMP_IN", [mv_u2in, px("U2", "3")], 0.25)
mv_r3in = vlink("CMP_IN", 143.00, 111.60)
pcb.track("CMP_IN", [(136.863, 111.60), (143.00, 111.60), mv_r3in], 0.25, B)
pcb.track("CMP_IN", [mv_r3in, px("R3", "1")], 0.25)
mv_r2in = vlink("CMP_IN", 138.825, 106.00)
pcb.track("CMP_IN", [mv_r2in, (138.825, 108.00), (135.80, 108.00), (135.80, 111.60),
                     (136.863, 111.60)], 0.25, B)
pcb.track("CMP_IN", [mv_r2in, px("R2", "2")], 0.25)

# === THRESH (F.Cu): U2.4 -> RV1.2 (crosses CMP_IN on the far layer) =========
pcb.track("THRESH", [px("U2", "4"), (141.00, 110.95), (141.00, 114.00),
                     (148.45, 114.00), px("RV1", "2")], 0.25)

# === CMP_OUT (F.Cu): U2.1 -> R4.1 ===========================================
pcb.track("CMP_OUT", [px("U2", "1"), (136.863, 108.00), (135.90, 108.00),
                      (135.90, 116.00), px("R4", "1")], 0.25)

# === SOUND / SOUND_RAW (B.Cu) to the PMOD plug ==============================
mv_snd = vlink("SOUND", 139.825, 116.50)
pcb.track("SOUND", [px("R4", "2"), mv_snd], 0.25)
pcb.track("SOUND", [mv_snd, (139.825, 133.00), (130.00, 135.50), px("J1", "1")], 0.3, B)
mv_sndr = vlink("SOUND_RAW", 131.825, 116.50)
pcb.track("SOUND_RAW", [px("R5", "2"), mv_sndr], 0.25)
pcb.track("SOUND_RAW", [mv_sndr, (131.825, 132.00), (127.46, 135.00), px("J1", "3")], 0.3, B)

# === 3V3 tree (F.Cu) ========================================================
pcb.track("3V3", [px("J1", "11"), px("J1", "12")], 0.4)
pcb.track("3V3", [px("J1", "11"), (103.00, 137.40), (103.00, 102.50)], 0.4)
RAIL_Y = 102.50
pcb.track("3V3", [(103.00, RAIL_Y), (146.00, RAIL_Y)], 0.4)
# left 3V3 (U1.14) drops into the south channel and joins the trunk at y125
pcb.track("3V3", [v_3v3l, (115.00, 125.00), (103.00, 125.00)], 0.25, B)
vlink("3V3", 103.00, 125.00)
# right 3V3 (U1.2/5) up the far side to the rail
pcb.track("3V3", [v_3v3a, (128.00, 109.60)], 0.25, B)
pcb.track("3V3", [v_3v3b, (123.50, 114.80), (128.00, 114.80), (128.00, 109.60)], 0.25, B)
pcb.track("3V3", [(128.00, 109.60), (128.00, 104.00)], 0.25, B)
pcb.track("3V3", [vlink("3V3", 128.00, 104.00), (128.00, RAIL_Y)], 0.25)
# top-side load drops from the rail (F.Cu)
pcb.track("3V3", [(125.00, RAIL_Y), px("C7", "1")], 0.3)
pcb.track("3V3", [(127.00, RAIL_Y), px("C8", "1")], 0.3)
pcb.track("3V3", [(141.50, RAIL_Y), px("C9", "1")], 0.3)
pcb.track("3V3", [(137.175, RAIL_Y), px("R2", "1")], 0.3)
pcb.track("3V3", [(140.00, RAIL_Y), (140.00, 109.05), px("U2", "5")], 0.3)
pcb.track("3V3", [(145.20, RAIL_Y), px("RV1", "1")], 0.3)
pcb.track("3V3", [(129.00, RAIL_Y), (129.00, 119.00), px("JP1", "3")], 0.3)

# === GND stitch vias to the pours ===========================================
for ref, pad, vx, vy in [
    ("MK1", "1", 107.20, 108.625),
    ("U2", "2", 137.80, 110.00),
    ("RV1", "3", 145.20, 112.80),
    ("JP1", "1", 119.30, 119.00),
    ("R3", "2", 143.00, 108.40),
    ("C2", "2", 115.20, 108.50),
    ("C3", "2", 122.00, 116.60),
    ("C4", "2", 124.50, 116.60),
    ("C5", "2", 118.20, 116.60),
    ("C7", "2", 125.00, 107.60),
    ("C8", "2", 127.00, 107.60),
    ("C9", "2", 141.50, 107.60),
    ("J1", "9", 119.84, 135.20),
    ("J1", "10", 118.60, 139.94),
]:
    pcb.connect_pad("GND", ref, pad, [vlink("GND", vx, vy)], 0.3)

# --- silkscreen ---------------------------------------------------------------
pcb.silk("AXS-026 SOUND TRIGGER", 128.0, 124.0, 1.0)
pcb.silk("CLAP / KNOCK DETECT", 128.0, 126.5, 0.8)
pcb.silk("MIC", 106.0, 116.0, 0.9)
pcb.silk("RV1 THRESHOLD", 147.0, 116.5, 0.8)
pcb.silk("PIN1", 134.0, 135.6, 0.8)
pcb.silk("1:SOUND 2:SOUND_RAW 5/11:GND 6/12:3V3", 128.0, 130.0, 0.9, layer=pcbnew.B_SilkS)
pcb.silk("AXS-026 rev0.1", 128.0, 132.5, 0.9, layer=pcbnew.B_SilkS)

pcb.save()
