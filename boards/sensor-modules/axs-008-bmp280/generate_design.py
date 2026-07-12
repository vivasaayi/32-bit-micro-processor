#!/usr/bin/env python3
"""Generate the AXS-008 BMP280 barometric-pressure PMOD module design.

Catalog entry #8 (L3, I2C) in boards/sensor-modules/README.md. The catalog
originally named the BMP390; this module uses the BMP280 - the stock-
supported Bosch sibling in the same driver family - so the schematic can be
built entirely from stock KiCad assets.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-008-bmp280"

BMP280_DATASHEET = (
    "https://www.bosch-sensortec.com/media/boschsensortec/downloads/"
    "datasheets/bst-bmp280-ds001.pdf"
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
        title="AXS-008 BMP280 Barometric Pressure PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #8 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 3 SCL, 4 SDA, 9/10 SCL/SDA chain, 1/2/7/8 NC",
            "BMP280 fixed in I2C mode (CSB high); JP3 selects 0x76/0x77",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # --- symbols -----------------------------------------------------------
    bmp = sch.use_symbol("Sensor_Pressure", "BMP280")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    # --- headings ------------------------------------------------------------
    sch.text("BMP280 BAROMETRIC PRESSURE SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Bosch BMP280 absolute-pressure + temperature sensor on the AruviX PMOD template.\n"
        "SUBSTITUTION: the catalog named the BMP390; the BMP280 is the stock-supported Bosch sibling\n"
        "(same driver family). CSB is tied to 3V3 = I2C mode; JP3 sets SDO for address 0x76 (default)/0x77.\n"
        "JP1/JP2 carry the 4.7k bus pull-ups; cut them when another module on the chain provides pull-ups.",
        20, 32, 1.25, "heading-note",
    )

    # --- PMOD plug -----------------------------------------------------------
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

    # --- sensor ---------------------------------------------------------------
    # BMP280 pin table (Sensor_Pressure:BMP280): 1 GND (0,-7.62), 2 CSB
    # (-10.16,-2.54), 3 SDI (-10.16,2.54), 4 SCK (-10.16,5.08), 5 SDO
    # (-10.16,0), 6 VDDIO (0,10.16), 7 GND (2.54,-7.62), 8 VDD (2.54,10.16).
    u1x, u1y = 120.0, 70.0
    sch.component(
        bmp, "U1", "BMP280",
        "Package_LGA:Bosch_LGA-8_2x2.5mm_P0.65mm_ClockwisePinNumbering",
        BMP280_DATASHEET,
        "Absolute barometric pressure and temperature sensor, 300-1100 hPa, I2C/SPI",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Bosch Sensortec", "MPN": "BMP280"},
    )
    sch.label("SCL", u1x - 10.16, u1y - 5.08, "u1/sck", 180)
    sch.label("SDA", u1x - 10.16, u1y - 2.54, "u1/sdi", 180)
    sch.label("ADDR", u1x - 10.16, u1y, "u1/sdo", 180)
    sch.label("3V3", u1x - 10.16, u1y + 2.54, "u1/csb", 180)  # CSB high = I2C mode
    sch.label("3V3", u1x, u1y - 10.16, "u1/vddio")
    sch.label("3V3", u1x + 2.54, u1y - 10.16, "u1/vdd")
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd1")
    sch.label("GND", u1x + 2.54, u1y + 7.62, "u1/gnd7")

    # --- support components -----------------------------------------------------
    sch.text("DECOUPLING, PULL-UPS, AND OPTIONS", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="U1 VDDIO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 58, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 72, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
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

    # I2C address select on SDO, default bridged 1-2 = SDO low = 0x76.
    jp3x, jp3y = 160.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x76/0x77", SJ3, "",
        "I2C address select: 1-2 SDO low 0x76 (default), 2-3 SDO high 0x77",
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
        "1 NC   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- CSB tied to 3V3 keeps the part latched in I2C mode from power-on.\n"
        "- SDO doubles as the address pin in I2C mode; never leave it floating (JP3 default = GND).",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#8 BMP280 barometric pressure, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
