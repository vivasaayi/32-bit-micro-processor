#!/usr/bin/env python3
"""Generate the AXS-013 APDS-9251 RGB+IR color-sensor PMOD module design.

Catalog entry #13 (L3, I2C) in boards/sensor-modules/README.md. The catalog
originally named the TCS34725; this module uses the APDS-9251-001 - a
stock-supported RGB + IR color/ALS sensor teaching the same lesson.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-013-color"

APDS9251_DATASHEET = "https://docs.broadcom.com/doc/APDS-9251-001-DS"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-013 APDS-9251 RGB+IR Color Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #13 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 COLOR_INT, 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "Fixed I2C address 0x52; INT is open-drain with on-module pull-up",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    clr = sch.use_symbol("Sensor_Optical", "APDS-9251-001")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("APDS-9251 RGB + IR COLOR / ALS SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Broadcom APDS-9251-001 four-channel (R/G/B/IR) digital color and ambient-light sensor.\n"
        "Color-balance math over four raw channels plus a programmable threshold interrupt.\n"
        "SUBSTITUTION: the catalog named the TCS34725; the APDS-9251 is the stock-supported equivalent.\n"
        "JP1/JP2 carry the 4.7k bus pull-ups; cut them when another module on the chain provides pull-ups.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "COLOR_INT",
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

    # APDS-9251-001 pin table (pins 1/4/8 do not exist in the symbol - LGA
    # substrate pads): 2 VDD (2.54,7.62), 3 GND (2.54,-7.62), 5 SCL
    # (10.16,0), 6 SDA (10.16,2.54), 7 INT (10.16,-2.54).
    u1x, u1y = 120.0, 70.0
    sch.component(
        clr, "U1", "APDS-9251-001",
        "OptoDevice:Broadcom_LGA-8_2x2mm_P0.5mm", APDS9251_DATASHEET,
        "Digital RGB + IR color and ambient-light sensor, I2C, interrupt output",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Broadcom", "MPN": "APDS-9251-001"},
    )
    sch.label("3V3", u1x + 2.54, u1y - 7.62, "u1/vdd")
    sch.label("GND", u1x + 2.54, u1y + 7.62, "u1/gnd")
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    sch.label("SDA", u1x + 10.16, u1y - 2.54, "u1/sda")
    sch.label("CLR_INT", u1x + 10.16, u1y + 2.54, "u1/int")

    sch.text("DECOUPLING, PULL-UPS, AND INTERRUPT", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 10V X7R", C0603, 44, 120, "3V3", "GND",
        description="U1 VDD bulk decoupling",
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
        "Device:R", "R3", "10k", R0603, 86, 120, "3V3", "CLR_INT",
        description="Pull-up for the open-drain INT output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 120, "CLR_INT", "COLOR_INT",
        description="Series protection on the sensor-driven INT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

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

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 COLOR_INT   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC          8 NC   9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- Fixed I2C address 0x52 - use bus chaining, not address jumpers, for multiples.\n"
        "- INT is open-drain: 10k pull-up on-module (R3), 100R series (R4) to the host.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#13 APDS-9251 RGB+IR color, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
