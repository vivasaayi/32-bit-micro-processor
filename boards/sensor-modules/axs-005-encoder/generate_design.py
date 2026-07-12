#!/usr/bin/env python3
"""Generate the AXS-005 rotary encoder PMOD module design.

Catalog entry #5 (L2, GPIO) in boards/sensor-modules/README.md. An Alps
EC11E quadrature encoder with push switch: A/B/switch idle high through
10k pull-ups, the common and one switch side tie to GND, and light 10nF
snubbers take the worst edge off the contacts - the real debouncing and
quadrature decoding are the fabric lesson.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-005-encoder"

EC11_DATASHEET = "https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-005 Rotary Encoder PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #5 - level L2 (quadrature decode + debounce)",
            "Alps EC11E encoder with push switch; A/B/SW idle high, active low",
            "PMOD Type 1: 1 ENC_A, 2 ENC_B, 3 ENC_SW, rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    encoder = sch.use_symbol("Device", "RotaryEncoder_Switch")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("EC11 ROTARY ENCODER + PUSH SWITCH", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: quadrature. A leads B one way, B leads A the other; decode direction and\n"
        "count detents in fabric. The 10nF snubbers only take the worst RF edge off the contacts -\n"
        "proper debouncing (synchronizers + state machine or counters) is the point of the lesson.\n"
        "The shaft push switch on ENC_SW bounces hard: scope it.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "ENC_A",
        2: "ENC_B",
        3: "ENC_SW",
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

    # Encoder: A/C/B on the left (C = common), S1/S2 switch on the right.
    sw1x, sw1y = 120.0, 70.0
    sch.component(
        encoder, "SW1", "EC11E15244G1",
        "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
        EC11_DATASHEET,
        "Rotary encoder, 30 detents, 15 pulses, with push switch",
        ["A", "B", "C", "S1", "S2"], sw1x, sw1y,
        fields={"Manufacturer": "Alps Alpine", "MPN": "EC11E15244G1"},
    )
    sch.label("ENC_A_RAW", sw1x - 7.62, sw1y - 2.54, "sw1/a", 180)
    sch.label("GND", sw1x - 7.62, sw1y, "sw1/c", 180)
    sch.label("ENC_B_RAW", sw1x - 7.62, sw1y + 2.54, "sw1/b", 180)
    sch.label("ENC_SW_RAW", sw1x + 7.62, sw1y - 2.54, "sw1/s1")
    sch.label("GND", sw1x + 7.62, sw1y + 2.54, "sw1/s2")

    sch.text("PULL-UPS, SNUBBERS, SERIES PROTECTION", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 120, "3V3", "ENC_A_RAW",
        description="Phase A pull-up", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 120, "3V3", "ENC_B_RAW",
        description="Phase B pull-up", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 120, "3V3", "ENC_SW_RAW",
        description="Push-switch pull-up", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 120, "ENC_A_RAW", "ENC_A",
        description="Series protection on the module-driven ENC_A line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 86, 120, "ENC_B_RAW", "ENC_B",
        description="Series protection on the module-driven ENC_B line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R6", "100R", R0603, 100, 120, "ENC_SW_RAW", "ENC_SW",
        description="Series protection on the module-driven ENC_SW line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "10nF 50V X7R", C0603, 114, 120, "ENC_A_RAW", "GND",
        description="Light phase-A contact snubber; main debouncing is done in fabric",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10nF 50V X7R", C0603, 128, 120, "ENC_B_RAW", "GND",
        description="Light phase-B contact snubber; main debouncing is done in fabric",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 146, 120)
    sch.power_flag("#FLG02", "GND", 160, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 ENC_A   2 ENC_B   3 ENC_SW   4 NC    5 GND   6 3V3\n"
        "7 NC      8 NC      9 NC       10 NC   11 GND  12 3V3\n"
        "All three lines idle high; contacts pull to GND.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#5 EC11 rotary encoder, level L2, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
