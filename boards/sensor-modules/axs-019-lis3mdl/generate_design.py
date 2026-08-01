#!/usr/bin/env python3
"""Generate the AXS-019 LIS3MDL 3-axis magnetometer PMOD module design.

Catalog entry #19 (L3, I2C) in boards/sensor-modules/README.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-019-lis3mdl"

LIS3MDL_DATASHEET = "https://www.st.com/resource/en/datasheet/lis3mdl.pdf"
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
        title="AXS-019 LIS3MDL 3-Axis Magnetometer PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #19 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 MAG_INT, 2 MAG_DRDY, 3 SCL, 4 SDA, 9/10 chain",
            "I2C mode: ~CS tied to 3V3; JP3 selects address 0x1C (default) / 0x1E",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    mag = sch.use_symbol("Sensor_Magnetic", "LIS3MDL")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("LIS3MDL 3-AXIS MAGNETOMETER", 20, 20, 2.5, "heading", True)
    sch.text(
        "ST LIS3MDL on the AruviX I2C PMOD template: compass heading, hard/soft-iron calibration.\n"
        "I2C address 0x1C with JP3 in the default 1-2 position (SA1 low); bridge 2-3 for 0x1E.\n"
        "JP1/JP2 carry the 4.7k bus pull-ups; cut them when another module on the chain provides pull-ups.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 6 extended: interrupt lines on the two spare top-row pins,
    # bus repeated on 9/10 for daisy-chaining.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "MAG_INT",
        2: "MAG_DRDY",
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

    u1x, u1y = 130.0, 70.0
    sch.component(
        mag, "U1", "LIS3MDL",
        "Package_LGA:LGA-12_2x2mm_P0.5mm",
        LIS3MDL_DATASHEET,
        "3-axis magnetometer, +/-4 to +/-16 gauss, I2C/SPI",
        [str(pin) for pin in range(1, 13)], u1x, u1y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "LIS3MDLTR"},
    )
    # Supplies: Vdd pin 5 at (0, +12.7), Vdd_IO pin 6 at (+2.54, +12.7),
    # GND pin 3 (+ hidden stacked 2/12) at (0, -12.7).
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("3V3", u1x + 2.54, u1y - 12.7, "u1/vddio")
    sch.label("GND", u1x, u1y + 12.7, "u1/gnd")
    # Left side: ~CS high selects I2C mode permanently; SDO/SA1 is the
    # address strap (JP3).
    sch.label("3V3", u1x - 12.7, u1y - 5.08, "u1/cs", 180)
    sch.label("SCL", u1x - 12.7, u1y - 2.54, "u1/scl", 180)
    sch.label("SDA", u1x - 12.7, u1y, "u1/sda", 180)
    sch.label("ADDR", u1x - 12.7, u1y + 2.54, "u1/sa1", 180)
    # Right side: interrupt and data-ready to the host, C1 regulator cap node.
    sch.label("LIS_DRDY", u1x + 12.7, u1y - 5.08, "u1/drdy")
    sch.label("LIS_INT", u1x + 12.7, u1y - 2.54, "u1/int")
    sch.label("C1_REG", u1x + 12.7, u1y + 2.54, "u1/c1")

    sch.text("DECOUPLING, PULL-UPS, AND OPTIONS", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "C1_REG", "GND",
        description="C1 internal-regulator capacitor per datasheet",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="Vdd/Vdd_IO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "1uF 10V X7R", C0603, 58, 120, "3V3", "GND",
        description="Module bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 72, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 86, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 100, 120, "LIS_INT", "MAG_INT",
        description="Series protection on the sensor-driven INT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 114, 120, "LIS_DRDY", "MAG_DRDY",
        description="Series protection on the sensor-driven DRDY line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # Pull-up disconnect jumpers, bridged by default.
    jp1x, jp1y = 140.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 140.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # I2C address select, default bridged 1-2 = SA1 low = 0x1C.
    jp3x, jp3y = 170.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x1C/0x1E", SJ3, "",
        "I2C address select: 1-2 SA1 low 0x1C (default), 2-3 SA1 high 0x1E",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR", jp3x, jp3y + 3.81, "jp3/common")

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 MAG_INT   2 MAG_DRDY   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC        8 NC         9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; ~CS is hard-wired high, so SPI mode is not reachable on this board.\n"
        "- Sensor-driven INT/DRDY pass through R3/R4; SCL/SDA are the open-drain bus.\n"
        "- C1 (100 nF) on the C1 pin is the LIS3MDL internal-regulator capacitor, not decoupling.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#19 LIS3MDL magnetometer, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
