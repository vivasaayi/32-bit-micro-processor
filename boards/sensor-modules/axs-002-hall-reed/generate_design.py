#!/usr/bin/env python3
"""Generate the AXS-002 hall-effect + reed switch PMOD module design.

Catalog entry #2 (L1, GPIO) in boards/sensor-modules/README.md. Two magnetic
detectors side by side: a solid-state omnipolar hall switch (AH1806) and a
mechanical reed switch, so the same magnet exercise contrasts a clean
open-drain output with a bouncy mechanical contact.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-002-hall-reed"

AH1806_DATASHEET = "https://www.diodes.com/assets/Datasheets/AH1806.pdf"
CT10_DATASHEET = (
    "https://www.cotorelay.com/wp-content/uploads/2014/09/"
    "ct10_reed_switch_datasheet.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-002 Hall-Effect + Reed Switch PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #2 - level L1 (GPIO input)",
            "PMOD Type 1: 1 HALL (AH1806 open-drain), 2 REED (contact to GND)",
            "Both lines idle high through 10k pull-ups; active low near a magnet",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    hall = sch.use_symbol("Sensor_Magnetic", "AH1806-W")
    sch.use_symbol("Switch", "SW_Reed")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("HALL-EFFECT + REED MAGNETIC SWITCHES", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: the same magnet trips two very different detectors. The AH1806 hall switch\n"
        "gives a clean solid-state open-drain edge; the CT10 reed switch is a mechanical contact\n"
        "that bounces, motivating the debounce exercise. Both lines idle high, go low on magnet.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "HALL",
        2: "REED",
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

    # Hall switch: VDD pin 1 top, open-drain OUTPUT pin 2 right, GND pin 3 bottom.
    u1x, u1y = 120.0, 65.0
    sch.component(
        hall, "U1", "AH1806-W",
        "Package_TO_SOT_SMD:SC-59",
        AH1806_DATASHEET,
        "Omnipolar hall-effect switch, 2.5-5.5 V, open-drain output",
        ["1", "2", "3"], u1x, u1y,
        fields={"Manufacturer": "Diodes Incorporated", "MPN": "AH1806-W-7"},
    )
    sch.label("3V3", u1x, u1y - 10.16, "u1/vdd")
    sch.label("HALL_OUT", u1x + 7.62, u1y, "u1/out")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")

    # Reed switch: one side GND, other side pulled up and sensed.
    sw1x, sw1y = 120.0, 90.0
    sch.component(
        "Switch:SW_Reed", "SW1", "CT10-1540-G4",
        "Button_Switch_SMD:SW_SPST_REED_CT10-XXXX-G4",
        CT10_DATASHEET,
        "SPST-NO reed switch, 10-15 AT sensitivity, SMD",
        ["1", "2"], sw1x, sw1y,
        fields={"Manufacturer": "Coto Technology", "MPN": "CT10-1540-G4"},
    )
    sch.label("GND", sw1x - 5.08, sw1y, "sw1/gnd", 180)
    sch.label("REED_SENSE", sw1x + 5.08, sw1y, "sw1/sense")

    sch.text("PULL-UPS, SERIES PROTECTION, DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 125, "3V3", "HALL_OUT",
        description="Pull-up for the AH1806 open-drain output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 125, "HALL_OUT", "HALL",
        description="Series protection on the module-driven HALL line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 125, "3V3", "REED_SENSE",
        description="Pull-up for the reed contact",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 125, "REED_SENSE", "REED",
        description="Series protection on the module-driven REED line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 125, "3V3", "GND",
        description="AH1806 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 125)
    sch.power_flag("#FLG02", "GND", 118, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 HALL   2 REED   3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "Both lines idle high; low while a magnet is present.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#2 hall + reed magnetic switches, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
