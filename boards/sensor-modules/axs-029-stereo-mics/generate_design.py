#!/usr/bin/env python3
"""Generate the AXS-029 stereo ICS-43434 I2S microphone-pair PMOD module.

Catalog entry #29 (L4, I2S): two ICS-43434 microphones on one shared I2S bus
using slot multiplexing (U1 = left/WS-low, U2 = right/WS-high, hard-wired).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import (
    SchematicBuilder,
    embedded_symbol,
    generate_project_file,
)

PROJECT = "axs-029-stereo-mics"

ICS43434_DATASHEET = "https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-029 Stereo ICS-43434 I2S Microphone-Pair PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #29 - level L4 (stereo I2S streaming)",
            "Two ICS-43434 share one I2S bus: U1 LR=GND left slot, U2 LR=3V3 right",
            "No jumpers: slots are hard-wired; both SD outputs join one 100R",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # The stock symbol types SD as a plain output, but the ICS-43434 SD pad
    # is tri-stated outside the mic's own I2S slot (that is the whole point
    # of this board: two SD pads share one net). Patch the embedded copy to
    # the electrically true tri_state type so ERC models the shared bus.
    mic = "Sensor_Audio:ICS-43434"
    mic_block = embedded_symbol("Sensor_Audio", "ICS-43434")
    assert mic_block.count("(pin output line") == 1
    sch.use_custom_symbol(mic_block.replace("(pin output line", "(pin tri_state line"))
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("STEREO ICS-43434 I2S MICROPHONE PAIR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Stereo/beamforming intro: two mics on one I2S bus via slot multiplexing. U1 drives the\n"
        "WS-low (left) slot, U2 the WS-high (right) slot; each tri-states outside its slot, so\n"
        "their SD pins tie together into one series resistor. Target 10 cm mic spacing at layout.",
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

    # U1: left slot (LR hard-wired to GND).
    u1x, u1y = 120.0, 60.0
    sch.component(
        mic, "U1", "ICS-43434",
        "Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm", ICS43434_DATASHEET,
        "24-bit I2S digital MEMS microphone, left slot (LR=GND)",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434"},
    )
    sch.label("WS", u1x + 10.16, u1y - 2.54, "u1/ws")
    sch.label("GND", u1x - 10.16, u1y - 2.54, "u1/lr", 180)
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("SCK", u1x + 10.16, u1y, "u1/sck")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("MIC_SD", u1x + 10.16, u1y + 2.54, "u1/sd")

    # U2: right slot (LR hard-wired to 3V3).
    u2x, u2y = 120.0, 90.0
    sch.component(
        mic, "U2", "ICS-43434",
        "Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm", ICS43434_DATASHEET,
        "24-bit I2S digital MEMS microphone, right slot (LR=VDD)",
        [str(pin) for pin in range(1, 7)], u2x, u2y,
        fields={"Manufacturer": "TDK InvenSense", "MPN": "ICS-43434"},
    )
    sch.label("WS", u2x + 10.16, u2y - 2.54, "u2/ws")
    sch.label("3V3", u2x - 10.16, u2y - 2.54, "u2/lr", 180)
    sch.label("GND", u2x, u2y + 7.62, "u2/gnd")
    sch.label("SCK", u2x + 10.16, u2y, "u2/sck")
    sch.label("3V3", u2x, u2y - 7.62, "u2/vdd")
    sch.label("MIC_SD", u2x + 10.16, u2y + 2.54, "u2/sd")

    sch.text("OUTPUT CONDITIONING AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 130, "MIC_SD", "SD",
        description="Series protection on the shared microphone-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100k", R0603, 44, 130, "SD", "GND",
        description="SD idle pull-down: the tri-stated bus reads 0 outside both slots",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 130, "3V3", "GND",
        description="VDD decoupling close to U1",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 72, 130, "3V3", "GND",
        description="VDD decoupling close to U2",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 94, 130)
    sch.power_flag("#FLG02", "GND", 108, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 7 I2S, HOST IS CONTROLLER)\n"
        "1 WS (LRCLK)   2 NC (DAC)   3 SD (ADC)   4 SCK (BCLK)   5 GND   6 3V3\n"
        "7 NC    8 NC   9 NC    10 NC   11 GND  12 3V3\n"
        "SCK 0.5-3.6 MHz, WS = SCK/64: 24-bit left sample then 24-bit right sample per frame.\n"
        "Layout: 10 cm microphone spacing target, both port holes on the bottom side.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#29 stereo ICS-43434 pair, level L4, I2S",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
