#!/usr/bin/env python3
"""Generate the AXS-023 VL53L1X time-of-flight ranger PMOD module design.

Catalog entry #23 (L3, I2C): laser time-of-flight distance up to 4 m.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-023-vl53l1x"

VL53L1X_DATASHEET = "https://www.st.com/resource/en/datasheet/vl53l1x.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-023 VL53L1X Time-of-Flight Ranger PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #23 - level L3 (I2C, interrupt-driven ranging)",
            "VL53L1X at 3.3 V (2.6-3.5 V rating); VCSEL rail decoupled separately",
            "GPIO1 is open-drain: pulled up on-module, series 100R to the host",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    tof = sch.use_symbol("Sensor_Distance", "VL53L1CXV0FY1")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("VL53L1X TIME-OF-FLIGHT RANGER", 20, 20, 2.5, "heading", True)
    sch.text(
        "940 nm class-1 VCSEL time-of-flight ranging to 4 m. The I2C register model is rich\n"
        "(timing budgets, ROI, interrupt thresholds) - a step up from simple polled sensors.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "TOF_INT",
        2: "XSHUT",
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
        tof, "U1", "VL53L1CXV0FY1",
        "Sensor_Distance:ST_VL53L1x", VL53L1X_DATASHEET,
        "Time-of-flight ranging sensor, 4 m, 940 nm VCSEL",
        [str(pin) for pin in range(1, 13)], u1x, u1y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "VL53L1CXV0FY/1"},
    )
    sch.label("3V3", u1x + 2.54, u1y - 15.24, "u1/avddvcsel")
    sch.label("3V3", u1x, u1y - 15.24, "u1/avdd")
    sch.label("GND", u1x + 2.54, u1y + 15.24, "u1/avssvcsel")
    sch.label("GND", u1x, u1y + 15.24, "u1/gnd")
    sch.label("XSHUT", u1x - 10.16, u1y + 7.62, "u1/xshut", 180)
    sch.label("TOF_INT_RAW", u1x - 10.16, u1y - 5.08, "u1/gpio1", 180)
    sch.label("SDA", u1x - 10.16, u1y, "u1/sda", 180)
    sch.label("SCL", u1x - 10.16, u1y + 2.54, "u1/scl", 180)

    sch.text("PULL-UPS, INTERRUPT, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 120, "3V3", "XSHUT",
        description="XSHUT pull-up: sensor enabled unless the host drives it low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 120, "3V3", "TOF_INT_RAW",
        description="GPIO1 open-drain interrupt pull-up",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 86, 120, "TOF_INT_RAW", "TOF_INT",
        description="Series protection on the sensor-driven interrupt line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 100, 120, "3V3", "GND",
        description="AVDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "4.7uF 10V X5R", C0805, 114, 120, "3V3", "GND",
        description="VCSEL pulse-current reservoir",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A475KA73L"},
    )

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

    sch.power_flag("#FLG01", "3V3", 160, 120)
    sch.power_flag("#FLG02", "GND", 174, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 INT (GPIO1)   2 XSHUT   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC            8 NC      9 SCL   10 SDA  11 GND  12 3V3\n"
        "I2C address 0x29 (programmable after XSHUT release for multi-sensor buses).",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#23 VL53L1X time-of-flight, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
