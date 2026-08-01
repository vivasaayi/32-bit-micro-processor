#!/usr/bin/env python3
"""Generate the AXS-034 INA219 current/power monitor PMOD module design.

Catalog entry #34 (L3, I2C): high-side current, bus voltage, and power.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-034-ina219"

INA219_DATASHEET = "https://www.ti.com/lit/ds/symlink/ina219.pdf"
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
        title="AXS-034 INA219 Current/Power Monitor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #34 - level L3 (I2C, fixed-point calibration)",
            "0.1R 1% shunt: 3.2 A full scale at the +/-320 mV PGA setting",
            "Measured circuit shares ground with the host through the PMOD",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    ina = sch.use_symbol("Sensor_Energy", "INA219AxD")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")
    sch.use_symbol("Connector_Generic", "Conn_01x03")

    sch.text("INA219 CURRENT / POWER MONITOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "High-side sensing: the load current flows VIN+ -> shunt -> VIN- through J2.\n"
        "The calibration-register math (current_LSB, cal value) is a classic fixed-point exercise.",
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
        ina, "U1", "INA219",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", INA219_DATASHEET,
        "High-side current shunt and power monitor, 26 V bus",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "INA219AIDR"},
    )
    sch.label("A1", u1x + 10.16, u1y + 2.54, "u1/a1")
    sch.label("A0", u1x + 10.16, u1y + 5.08, "u1/a0")
    sch.label("SDA", u1x + 10.16, u1y - 5.08, "u1/sda")
    sch.label("SCL", u1x + 10.16, u1y - 2.54, "u1/scl")
    sch.label("3V3", u1x, u1y - 10.16, "u1/vs")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")
    sch.label("VIN_M", u1x - 10.16, u1y + 2.54, "u1/in-", 180)
    sch.label("VIN_P", u1x - 10.16, u1y - 2.54, "u1/in+", 180)

    # Shunt and load path. J2 pin 1 -> shunt -> J2 pin 2 -> load.
    sch.passive(
        "Device:R", "R5", "0.1R 1% 2W", "Resistor_SMD:R_2512_6332Metric",
        150, 70, "VIN_P", "VIN_M",
        description="Current shunt (kelvin-route the sense traces at layout)",
        fields={"Manufacturer": "Bourns", "MPN": "CRA2512-FZ-R100ELF"},
    )
    j2x, j2y = 170.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "LOAD PATH",
        "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "",
        "1 supply-in, 2 load-out (through shunt), 3 GND reference",
        ["1", "2", "3"], j2x, j2y,
    )
    sch.label("VIN_P", j2x - 5.08, j2y - 2.54, "j2/1", 180)
    sch.label("VIN_M", j2x - 5.08, j2y, "j2/2", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/3", 180)

    sch.text("PULL-UPS, ADDRESS, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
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
        description="Supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    jp1x, jp1y = 80.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 80.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    jp3x, jp3y = 110.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "A0", SJ3, "",
        "A0 select: 1-2 GND (default), 2-3 VDD", ["1", "2", "3"],
        jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("A0", jp3x, jp3y + 3.81, "jp3/common")

    jp4x, jp4y = 130.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP4", "A1", SJ3, "",
        "A1 select: 1-2 GND (default), 2-3 VDD", ["1", "2", "3"],
        jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp4x - 5.08, jp4y, "jp4/low", 180)
    sch.label("3V3", jp4x + 5.08, jp4y, "jp4/high")
    sch.label("A1", jp4x, jp4y + 3.81, "jp4/common")

    sch.power_flag("#FLG01", "3V3", 150, 120)
    sch.power_flag("#FLG02", "GND", 164, 120)
    sch.power_flag("#FLG03", "VIN_P", 178, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC   2 NC   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA  11 GND  12 3V3\n"
        "Address 0x40-0x45 via JP3/JP4 (GND/VDD codes). Bus rail on J2 up to 26 V;\n"
        "keep the measured supply's ground tied to J2 pin 3.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#34 INA219 current/power monitor, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
