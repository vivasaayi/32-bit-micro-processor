#!/usr/bin/env python3
"""Generate the AXS-042 SCD40 true-NDIR CO2 sensor PMOD module design.

Catalog entry #42 (L3, I2C): photoacoustic NDIR CO2 with T/RH readout.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-042-scd40"

SCD40_DATASHEET = (
    "https://sensirion.com/media/documents/48C4B7FB/64C134E7/"
    "Sensirion_SCD4x_Datasheet.pdf"
)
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
        title="AXS-042 SCD40 CO2 Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #42 - level L3 (I2C, CRC-8 command protocol)",
            "True photoacoustic NDIR CO2 (not an eCO2 estimate); also reports T and RH",
            "Emitter pulses draw >100 mA peaks: bulk reservoir fitted at the sensor",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    scd = sch.use_symbol("Sensor_Gas", "SCD40-D-R2")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("SCD40 TRUE-NDIR CO2 SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Sensirion's command protocol (16-bit commands, CRC-8 on every data word, ms-scale command\n"
        "latencies) is a step up in I2C protocol discipline. Fixed address 0x62.",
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
        scd, "U1", "SCD40",
        "Sensor:Sensirion_SCD4x-1EP_10.1x10.1mm_P1.25mm_EP4.8x4.8mm",
        SCD40_DATASHEET,
        "Photoacoustic NDIR CO2 sensor with integrated T/RH",
        ["6", "7", "9", "10", "19", "20", "21"], u1x, u1y,
        fields={"Manufacturer": "Sensirion", "MPN": "SCD40-D-R2"},
    )
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    sch.label("SDA", u1x + 10.16, u1y - 2.54, "u1/sda")

    sch.text("PULL-UPS AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 120, "3V3", "GND",
        description="VDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 120, "3V3", "GND",
        description="Emitter-pulse bulk reservoir (datasheet minimum)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 86, 120, "3V3", "GND",
        description="Second reservoir to hold droop below 0.1 V during pulses",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    jp1x, jp1y = 110.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 110.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.power_flag("#FLG01", "3V3", 130, 120)
    sch.power_flag("#FLG02", "GND", 144, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC   2 NC   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA  11 GND  12 3V3\n"
        "Fixed I2C address 0x62. Keep the sensor opening unobstructed at layout;\n"
        "no solder paste on the exposed thermal pad opening per Sensirion guidance.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#42 SCD40 CO2, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
