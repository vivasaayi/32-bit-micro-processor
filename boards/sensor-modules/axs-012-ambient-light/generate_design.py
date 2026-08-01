#!/usr/bin/env python3
"""Generate the AXS-012 APDS-9301 ambient-light PMOD module design.

Catalog entry #12 (L3, I2C) in boards/sensor-modules/README.md. The catalog
originally named the BH1750; this module uses the APDS-9301 - a stock-
supported lux sensor teaching the same lesson (dual photodiode channels,
lux math from raw counts, threshold interrupt).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-012-ambient-light"

APDS9301_DATASHEET = "https://docs.broadcom.com/doc/AV02-2315EN"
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
        title="AXS-012 APDS-9301 Ambient Light PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #12 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 LIGHT_INT, 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "JP3 selects I2C address 0x29 (default) / 0x49; float = 0x39",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    als = sch.use_symbol("Sensor_Optical", "APDS-9301")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("APDS-9301 AMBIENT LIGHT (LUX) SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Broadcom APDS-9301 dual-channel (visible+IR / IR-only) light sensor; lux is computed from the\n"
        "two raw counts - a nice fixed-point math exercise on top of the I2C FSM, plus a threshold interrupt.\n"
        "SUBSTITUTION: the catalog named the BH1750; the APDS-9301 is the stock-supported equivalent lesson.\n"
        "JP1/JP2 carry the 4.7k bus pull-ups; cut them when another module on the chain provides pull-ups.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "LIGHT_INT",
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

    # APDS-9301 pin table: 1 VDD (0,10.16), 2 GND (0,-10.16), 3 ADR_SEL
    # (-10.16,0), 4 SCL (10.16,0), 5 SDA (10.16,2.54), 6 INT (10.16,-2.54).
    u1x, u1y = 120.0, 70.0
    sch.component(
        als, "U1", "APDS-9301",
        "OptoDevice:Broadcom_APDS-9301", APDS9301_DATASHEET,
        "Miniature ambient-light photo sensor, dual channel, I2C, lux output",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "Broadcom", "MPN": "APDS-9301-020"},
    )
    sch.label("3V3", u1x, u1y - 10.16, "u1/vdd")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")
    sch.label("ADDR_SEL", u1x - 10.16, u1y, "u1/adr-sel", 180)
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    sch.label("SDA", u1x + 10.16, u1y - 2.54, "u1/sda")
    sch.label("ALS_INT", u1x + 10.16, u1y + 2.54, "u1/int")

    sch.text("DECOUPLING, PULL-UPS, AND OPTIONS", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 44, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 58, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 72, 120, "3V3", "ALS_INT",
        description="Pull-up for the open-drain INT output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 86, 120, "ALS_INT", "LIGHT_INT",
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

    # ADDR_SEL: GND = 0x29 (default), VDD = 0x49, float = 0x39 (cut the
    # 1-2 bridge and leave the jumper open).
    jp3x, jp3y = 160.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x29/0x49", SJ3, "",
        "I2C address: 1-2 GND 0x29 (default), 2-3 VDD 0x49, all open (cut 1-2) float 0x39",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR_SEL", jp3x, jp3y + 3.81, "jp3/common")

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 LIGHT_INT   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC          8 NC   9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- INT is open-drain: 10k pull-up on-module (R3), 100R series (R4) to the host.\n"
        "- ADDR_SEL float (0x39) needs JP3 fully open: cut the factory 1-2 bridge, bridge nothing.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#12 APDS-9301 ambient light, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
