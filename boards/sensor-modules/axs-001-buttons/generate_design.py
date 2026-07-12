#!/usr/bin/env python3
"""Generate the AXS-001 button & switch pack PMOD module design.

Catalog entry #1 (L1, GPIO) in boards/sensor-modules/README.md: four tactile
buttons and one slide switch for first GPIO reads, debouncing, and edge
detection exercises.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-001-buttons"

R0603 = "Resistor_SMD:R_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-001 Button & Switch Pack PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #1 - level L1 (GPIO, debouncing)",
            "Buttons are active-low with 10k pull-ups; slide switch drives rail levels",
            "All module-driven lines pass through 100R series resistors",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Switch", "SW_Push")
    sch.use_symbol("Switch", "SW_SPDT")
    sch.use_symbol("Device", "R")

    sch.text("BUTTON AND SWITCH PACK", 20, 20, 2.5, "heading", True)
    sch.text(
        "Four active-low tactile buttons (BTN1-BTN4 on PMOD 1-4) and one SPDT slide switch (SLIDE on PMOD 7).\n"
        "No hardware debouncing is fitted on purpose: debouncing in fabric is the lesson.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "BTN1",
        2: "BTN2",
        3: "BTN3",
        4: "BTN4",
        5: "GND",
        6: "3V3",
        7: "SLIDE",
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Four identical button channels: 3V3 -10k- BTNx_N -SW- GND, with a 100R
    # series resistor between the node and the PMOD line.
    for index in range(1, 5):
        x = 90.0 + 26.0 * (index - 1)
        sch.component(
            "Switch:SW_Push", f"SW{index}", "SKQG 5.2mm",
            "Button_Switch_SMD:SW_SPST_SKQG_WithoutStem",
            "https://tech.alpsalpine.com/e/products/detail/SKQGABE010/",
            "Low-profile SMD tactile button", ["1", "2"], x, 60,
            fields={"Manufacturer": "Alps Alpine", "MPN": "SKQGABE010"},
        )
        sch.label(f"BTN{index}_N", x - 5.08, 60, f"sw{index}/a", 180)
        sch.label("GND", x + 5.08, 60, f"sw{index}/b")
        sch.passive(
            "Device:R", f"R{index}", "10k", R0603, x - 6, 80,
            "3V3", f"BTN{index}_N",
            description="Active-low button pull-up",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{index + 4}", "100R", R0603, x + 6, 80,
            f"BTN{index}_N", f"BTN{index}",
            description="Series protection on the module-driven button line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    # Slide switch: common through a series resistor, throws tied to rails so
    # the line always carries a defined level.
    swx, swy = 100.0, 120.0
    sch.component(
        "Switch:SW_SPDT", "SW5", "SPDT SLIDE",
        "Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN",
        "https://www.ckswitches.com/media/1422/js.pdf",
        "SPDT slide switch between 3V3 and GND", ["1", "2", "3"], swx, swy,
        fields={"Manufacturer": "C&K", "MPN": "JS102011SAQN"},
    )
    sch.label("3V3", swx + 5.08, swy - 2.54, "sw5/a")
    sch.label("SLIDE_C", swx - 5.08, swy, "sw5/common", 180)
    sch.label("GND", swx + 5.08, swy + 2.54, "sw5/c")
    sch.passive(
        "Device:R", "R9", "100R", R0603, 130, 120, "SLIDE_C", "SLIDE",
        description="Series protection on the module-driven slide line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    sch.power_flag("#FLG01", "3V3", 30, 120)
    sch.power_flag("#FLG02", "GND", 44, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 BTN1   2 BTN2   3 BTN3   4 BTN4   5 GND   6 3V3\n"
        "7 SLIDE  8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "Buttons read 0 when pressed. SLIDE reads the switch position.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#1 button & switch pack, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
