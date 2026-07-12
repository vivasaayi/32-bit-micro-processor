#!/usr/bin/env python3
"""Generate the AXS-007 SHT31 temperature/humidity PMOD module design.

Catalog entry #7 (L3, I2C) in boards/sensor-modules/README.md and the first
pilot module proving the shared generator in ../common/sensor_module_lib.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-007-sht31"

SHT31_DATASHEET = (
    "https://sensirion.com/media/documents/213E6A3B/63A5A569/"
    "Datasheet_SHT3x_DIS.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"

YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-007 SHT31 Temperature/Humidity PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #7 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 ALERT, 2 ~RESET, 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "3.3 V only; I2C pull-ups default fitted, cut JP1/JP2 when chained",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # --- symbols -----------------------------------------------------------
    sht31 = sch.use_symbol("Sensor_Humidity", "SHT31-DIS")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    # --- headings ------------------------------------------------------------
    sch.text("SHT31 TEMPERATURE / HUMIDITY SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Sensirion SHT31-DIS-B on the AruviX PMOD sensor-module template.\n"
        "I2C address 0x44 with JP3 in the default 1-2 position (ADDR low); bridge 2-3 for 0x45.\n"
        "JP1/JP2 carry the 4.7k bus pull-ups; cut them when another module on the chain provides pull-ups.",
        20, 32, 1.25, "heading-note",
    )

    # --- PMOD plug -----------------------------------------------------------
    # Type 6 (I2C) on the top row; the bottom row repeats the bus for
    # daisy-chain probing and experiments.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "ALERT",
        2: "RESET_N",
        3: "SCL",
        4: "SDA",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: "SCL",
        10: "SDA",
        11: "GND",
        12: "3V3",
    })

    # --- sensor ---------------------------------------------------------------
    u1x, u1y = 120.0, 70.0
    sch.component(
        sht31, "U1", "SHT31-DIS-B",
        "Sensor_Humidity:Sensirion_DFN-8-1EP_2.5x2.5mm_P0.5mm_EP1.1x1.7mm",
        SHT31_DATASHEET,
        "Digital temperature and relative-humidity sensor, +/-0.2C +/-2%RH",
        [str(pin) for pin in range(1, 10)], u1x, u1y,
        fields={"Manufacturer": "Sensirion", "MPN": "SHT31-DIS-B2.5KS"},
    )
    sch.label("SDA", u1x + 10.16, u1y - 2.54, "u1/sda")
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    sch.label("SHT_ALERT", u1x + 10.16, u1y + 2.54, "u1/alert")
    sch.label("ADDR", u1x - 10.16, u1y - 2.54, "u1/addr", 180)
    sch.label("RESET_N", u1x - 10.16, u1y, "u1/reset", 180)
    sch.label("GND", u1x - 10.16, u1y + 2.54, "u1/r", 180)
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("GND", u1x, u1y + 7.62, "u1/vss")

    # --- support components -----------------------------------------------------
    sch.text("DECOUPLING, PULL-UPS, AND OPTIONS", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="Sensor decoupling at U1 VDD",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 10V X7R", C0603, 44, 120, "3V3", "GND",
        description="Module bulk decoupling at the PMOD plug",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 58, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 72, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 86, 120, "3V3", "RESET_N",
        description="~RESET idle pull-up so an unconfigured host FPGA pin cannot float the sensor into reset",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 120, "SHT_ALERT", "ALERT",
        description="Series protection on the sensor-driven ALERT line (miswire tolerance per line design rules)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # Pull-up disconnect jumpers, bridged by default.
    jp1x, jp1y = 130.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 130.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # I2C address select, default bridged 1-2 = ADDR low = 0x44.
    jp3x, jp3y = 160.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x44/0x45", SJ3, "",
        "I2C address select: 1-2 ADDR low 0x44 (default), 2-3 ADDR high 0x45",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR", jp3x, jp3y + 3.81, "jp3/common")

    # ERC source markers: the PMOD host supplies both rails.
    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 ALERT   2 ~RESET   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC      8 NC       9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- Sensor-driven ALERT passes through R4; SCL/SDA/~RESET are host-driven.\n"
        "- The DFN thermal pad and pin 7 (R) tie to GND per the SHT3x datasheet.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#7 SHT31 temp/humidity, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
