#!/usr/bin/env python3
"""Generate the AXS-028 ICS-43434 I2S microphone PMOD module design.

Catalog entry #28 (L4, I2S): digital MEMS microphone with 24-bit I2S output.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-028-ics43434"

ICS43434_DATASHEET = "https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-028 ICS-43434 I2S Microphone PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #28 - level L4 (I2S streaming audio)",
            "24-bit I2S; L/R slot selected by JP1 (default left/WS-low slot)",
            "Two modules on one bus (one per slot) make a stereo pair",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    mic = sch.use_symbol("Sensor_Audio", "ICS-43434")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("ICS-43434 I2S MEMS MICROPHONE", 20, 20, 2.5, "heading", True)
    sch.text(
        "First streaming-audio board: the host generates SCK/WS and deserializes 24-bit two's-\n"
        "complement samples. Natural follow-ups in fabric: level meter, FIR filter, FFT display.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "WS",
        2: None,
        3: "SD",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    u1x, u1y = 120.0, 70.0
    sch.component(
        mic, "U1", "ICS-43434",
        "Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm", ICS43434_DATASHEET,
        "24-bit I2S digital MEMS microphone, -26 dBFS, 65 dB SNR",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434"},
    )
    sch.label("WS", u1x + 10.16, u1y - 2.54, "u1/ws")
    sch.label("LR", u1x - 10.16, u1y - 2.54, "u1/lr", 180)
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("SCK", u1x + 10.16, u1y, "u1/sck")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("MIC_SD", u1x + 10.16, u1y + 2.54, "u1/sd")

    sch.text("OUTPUT CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "MIC_SD", "SD",
        description="Series protection on the microphone-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100k", R0603, 44, 120, "SD", "GND",
        description="SD idle pull-down: the tri-stated bus reads 0 outside this mic's slot",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 120, "3V3", "GND",
        description="VDD decoupling close to the microphone",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    jp1x, jp1y = 80.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "L/R SLOT", SJ3, "",
        "I2S slot select: 1-2 LR to GND = left/WS-low (default), 2-3 LR to VDD = right/WS-high",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp1x - 5.08, jp1y, "jp1/low", 180)
    sch.label("3V3", jp1x + 5.08, jp1y, "jp1/high")
    sch.label("LR", jp1x, jp1y + 3.81, "jp1/common")

    sch.power_flag("#FLG01", "3V3", 100, 120)
    sch.power_flag("#FLG02", "GND", 114, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 7 I2S, HOST IS CONTROLLER)\n"
        "1 WS (LRCLK)   2 NC (DAC)   3 SD (ADC)   4 SCK (BCLK)   5 GND   6 3V3\n"
        "7 NC    8 NC   9 NC    10 NC   11 GND  12 3V3\n"
        "SCK 0.5-3.6 MHz for 48 kHz/24-bit stereo framing; WS = SCK/64.\n"
        "Layout: microphone port hole on the bottom side, keep it clear of paste and pour.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#28 ICS-43434 I2S microphone, level L4, I2S",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
