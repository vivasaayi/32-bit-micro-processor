#!/usr/bin/env python3
"""Generate the AXS-009 BME280 environment sensor PMOD module design.

Catalog entry #9 (L3, I2C): combined temperature / humidity / pressure.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-009-bme280"

BME280_DATASHEET = (
    "https://www.bosch-sensortec.com/media/boschsensortec/downloads/"
    "datasheets/bst-bme280-ds002.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-009 BME280 Environment Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #9 - level L3 (I2C, multi-register calibration)",
            "BME280 wired for I2C: CSB tied high; SDO selects 0x76 (default) or 0x77",
            "PMOD Type 6 extended, bus repeated on the bottom row",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    bme = sch.use_symbol("Sensor", "BME280")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("BME280 TEMPERATURE / HUMIDITY / PRESSURE", 20, 20, 2.5, "heading", True)
    sch.text(
        "The compensation formulas need the factory calibration words read from NVM registers -\n"
        "a good exercise in multi-register I2C reads and fixed-point arithmetic in fabric.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: None,
        2: None,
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

    u1x, u1y = 120.0, 70.0
    sch.component(
        bme, "U1", "BME280",
        "Package_LGA:Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering",
        BME280_DATASHEET,
        "Combined temperature, humidity, and pressure sensor",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Bosch Sensortec", "MPN": "BME280"},
    )
    sch.label("GND", u1x - 2.54, u1y + 15.24, "u1/gnd1", 180)
    sch.label("GND", u1x + 2.54, u1y + 15.24, "u1/gnd7")
    sch.label("3V3", u1x - 2.54, u1y - 15.24, "u1/vddio", 180)
    sch.label("3V3", u1x + 2.54, u1y - 15.24, "u1/vdd")
    sch.label("3V3", u1x + 15.24, u1y + 7.62, "u1/csb")  # CSB high = I2C mode
    sch.label("SDA", u1x + 15.24, u1y + 2.54, "u1/sdi")
    sch.label("SCL", u1x + 15.24, u1y - 2.54, "u1/sck")
    sch.label("ADDR", u1x + 15.24, u1y - 7.62, "u1/sdo")

    sch.text("PULL-UPS, ADDRESS, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="VDDIO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 58, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up",
        fields={"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO},
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 72, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up",
        fields={"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO},
    )

    jp1x, jp1y = 100.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 100.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    jp3x, jp3y = 130.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x76/0x77", SJ3, "",
        "I2C address select: 1-2 SDO low 0x76 (default), 2-3 SDO high 0x77",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR", jp3x, jp3y + 3.81, "jp3/common")

    sch.power_flag("#FLG01", "3V3", 150, 120)
    sch.power_flag("#FLG02", "GND", 164, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC   2 NC   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA  11 GND  12 3V3\n"
        "I2C address 0x76 (JP3 default) or 0x77.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#9 BME280 environment, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
