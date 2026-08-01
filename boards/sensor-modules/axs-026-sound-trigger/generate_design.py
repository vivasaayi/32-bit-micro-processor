#!/usr/bin/env python3
"""Generate the AXS-026 sound trigger PMOD module design.

Catalog entry #26 (L1, GPIO): electret capsule into a MAX9814 AGC microphone
amplifier, then an LMV7219 comparator with a trimmer-set threshold. The host
sees a clean digital SOUND pulse on PMOD pin 1 plus the raw amplifier output
on pin 2 for scope probing.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-026-sound-trigger"

MAX9814_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX9814.pdf"
LMV7219_DATASHEET = "https://www.ti.com/lit/ds/symlink/lmv7219.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def cap_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Murata", "MPN": mpn}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-026 Sound Trigger PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #26 - level L1 (GPIO edge detection)",
            "Electret capsule -> MAX9814 AGC amp -> LMV7219 comparator -> SOUND pulse",
            "Raw amplifier output on PMOD pin 2 (SOUND_RAW) for scope probing",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    amp = sch.use_symbol("Amplifier_Audio", "MAX9814")
    cmp_ = sch.use_symbol("Comparator", "LMV7219M5")
    sch.use_symbol("Device", "Microphone")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("SOUND TRIGGER (CLAP DETECTOR)", 20, 20, 2.5, "heading", True)
    sch.text(
        "The MAX9814 AGC keeps the audio level roughly constant, so the LMV7219 threshold set by\n"
        "trimmer RV1 fires on transients (claps, knocks) rather than on absolute loudness.\n"
        "SOUND is a clean 3V3 pulse for a GPIO edge-detect lesson; SOUND_RAW is the analog amp output.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "SOUND",
        2: "SOUND_RAW",
        3: None,
        4: None,
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Electret capsule, biased from the MAX9814's low-noise MICBIAS output
    # through R1 (datasheet typical application).
    mkx, mky = 90.0, 70.0
    sch.component(
        "Device:Microphone", "MK1", "ELECTRET",
        "Sensor_Audio:CUI_CMC-4013-SMT", "https://www.cuidevices.com/product/resource/cmc-4013-smt-tr.pdf",
        "Electret condenser microphone capsule, SMT, omnidirectional",
        ["1", "2"], mkx, mky,
        fields={"Manufacturer": "CUI Devices", "MPN": "CMC-4013-SMT-TR"},
    )
    sch.label("MIC_P", mkx, mky - 5.08, "mk1/plus")
    sch.label("GND", mkx, mky + 5.08, "mk1/minus")

    # MAX9814 microphone amplifier with AGC.
    u1x, u1y = 140.0, 70.0
    sch.component(
        amp, "U1", "MAX9814",
        "Package_DFN_QFN:TDFN-14-1EP_3x3mm_P0.4mm_EP1.78x2.35mm", MAX9814_DATASHEET,
        "Microphone amplifier with AGC and low-noise microphone bias",
        [str(pin) for pin in range(1, 16)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "MAX9814ETD+T"},
    )
    sch.label("CT", u1x - 22.86, u1y - 10.16, "u1/ct", 180)
    sch.label("3V3", u1x - 5.08, u1y - 15.24, "u1/shdn")
    sch.label("CG", u1x - 22.86, u1y + 10.16, "u1/cg", 180)
    sch.label("3V3", u1x, u1y - 15.24, "u1/vdd")
    sch.label("GND", u1x, u1y + 15.24, "u1/gnd")
    sch.label("AMP_OUT", u1x + 22.86, u1y + 2.54, "u1/micout")
    sch.label("MICIN", u1x - 22.86, u1y + 2.54, "u1/micin", 180)
    sch.label("GND", u1x - 22.86, u1y - 7.62, "u1/ar", 180)
    sch.label("GAIN", u1x - 22.86, u1y + 5.08, "u1/gain", 180)
    sch.label("BIAS", u1x - 22.86, u1y + 7.62, "u1/bias", 180)
    sch.label("MICBIAS", u1x - 22.86, u1y, "u1/micbias", 180)
    sch.label("3V3", u1x - 22.86, u1y - 5.08, "u1/th", 180)

    # LMV7219 comparator: +in is the AC-coupled, mid-rail-biased audio,
    # -in is the trimmer-set threshold.
    u2x, u2y = 190.0, 70.0
    sch.component(
        cmp_, "U2", "LMV7219",
        "Package_TO_SOT_SMD:SOT-23-5", LMV7219_DATASHEET,
        "7 ns rail-to-rail comparator, push-pull output",
        ["1", "2", "3", "4", "5"], u2x, u2y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "LMV7219M5X"},
    )
    sch.label("CMP_IN", u2x - 7.62, u2y - 2.54, "u2/inp", 180)
    sch.label("THRESH", u2x - 7.62, u2y + 2.54, "u2/inm", 180)
    sch.label("CMP_OUT", u2x + 7.62, u2y, "u2/out")
    sch.label("3V3", u2x - 2.54, u2y - 7.62, "u2/v+")
    sch.label("GND", u2x - 2.54, u2y + 7.62, "u2/v-")

    # Threshold trimmer across the rails, wiper to the inverting input.
    rvx, rvy = 220.0, 70.0
    sch.component(
        "Device:R_Potentiometer", "RV1", "10k TRIMMER",
        "Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical",
        "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
        "Threshold-set trimmer across 3V3/GND, wiper to comparator -in",
        ["1", "2", "3"], rvx, rvy,
        fields={"Manufacturer": "Bourns", "MPN": "TC33X-2-103E"},
    )
    sch.label("3V3", rvx, rvy - 3.81, "rv1/top")
    sch.label("THRESH", rvx + 3.81, rvy, "rv1/wiper")
    sch.label("GND", rvx, rvy + 3.81, "rv1/bottom")

    # Gain strap: bridged 1-2 = GND = 50 dB (default); 2-3 = VDD = 40 dB;
    # both open = 60 dB (GAIN unconnected).
    jp1x, jp1y = 90.0, 95.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "GAIN 50/40/60dB", SJ3, "",
        "MAX9814 gain strap: 1-2 GND 50 dB (default), 2-3 VDD 40 dB, open 60 dB",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp1x - 5.08, jp1y, "jp1/gnd", 180)
    sch.label("3V3", jp1x + 5.08, jp1y, "jp1/vdd")
    sch.label("GAIN", jp1x, jp1y + 3.81, "jp1/common")

    sch.text("BIAS, COUPLING, TIMING, AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "2.2k", R0603, 30, 130, "MICBIAS", "MIC_P",
        description="Electret bias feed from the MAX9814 MICBIAS output",
        fields=resistor_fields("RC0603FR-072K2L"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 130, "MIC_P", "MICIN",
        description="Microphone AC-coupling capacitor",
        fields=cap_fields("GRM188R71C104KA01D"),
    )
    sch.passive(
        "Device:C", "C2", "470nF 16V X7R", C0603, 58, 130, "MICBIAS", "GND",
        description="MICBIAS bypass (datasheet typical application)",
        fields=cap_fields("GRM188R71C474KA88D"),
    )
    sch.passive(
        "Device:C", "C3", "470nF 16V X7R", C0603, 72, 130, "CT", "GND",
        description="AGC attack/release timing capacitor",
        fields=cap_fields("GRM188R71C474KA88D"),
    )
    sch.passive(
        "Device:C", "C4", "2.2uF 10V X5R", C0603, 86, 130, "CG", "GND",
        description="Amplifier DC-offset capacitor (datasheet typical application)",
        fields=cap_fields("GRM188R61A225KE34D"),
    )
    sch.passive(
        "Device:C", "C5", "470nF 16V X7R", C0603, 100, 130, "BIAS", "GND",
        description="Amplifier bias bypass (datasheet typical application)",
        fields=cap_fields("GRM188R71C474KA88D"),
    )
    sch.passive(
        "Device:C", "C6", "1uF 10V X7R", C0603, 114, 130, "AMP_OUT", "CMP_IN",
        description="AC coupling from the amplifier into the comparator",
        fields=cap_fields("GRM188R71A105KA61D"),
    )
    sch.passive(
        "Device:R", "R2", "100k", R0603, 128, 130, "3V3", "CMP_IN",
        description="Comparator +in half-rail bias, upper leg",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:R", "R3", "100k", R0603, 142, 130, "CMP_IN", "GND",
        description="Comparator +in half-rail bias, lower leg",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 156, 130, "CMP_OUT", "SOUND",
        description="Series protection on the module-driven SOUND line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 170, 130, "AMP_OUT", "SOUND_RAW",
        description="Series protection on the module-driven SOUND_RAW line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C7", "1uF 10V X7R", C0603, 184, 130, "3V3", "GND",
        description="MAX9814 VDD bypass (datasheet typical application)",
        fields=cap_fields("GRM188R71A105KA61D"),
    )
    sch.passive(
        "Device:C", "C8", "100nF 16V X7R", C0603, 198, 130, "3V3", "GND",
        description="MAX9814 VDD high-frequency decoupling",
        fields=cap_fields("GRM188R71C104KA01D"),
    )
    sch.passive(
        "Device:C", "C9", "100nF 16V X7R", C0603, 212, 130, "3V3", "GND",
        description="LMV7219 supply decoupling",
        fields=cap_fields("GRM188R71C104KA01D"),
    )

    sch.power_flag("#FLG01", "3V3", 230, 130)
    sch.power_flag("#FLG02", "GND", 244, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 SOUND   2 SOUND_RAW   3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC      8 NC          9 NC    10 NC   11 GND  12 3V3\n"
        "A/R tied to GND (attack:release 1:500, fast release for trigger use); TH tied to VDD.",
        20, 160, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#26 sound trigger, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
