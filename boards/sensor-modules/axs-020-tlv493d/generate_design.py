#!/usr/bin/env python3
"""Generate the AXS-020 TLV493D 3D hall-effect sensor PMOD module design.

Catalog entry #20 (L3, I2C) in boards/sensor-modules/README.md. Uses the
TLV493D-A1B6 (the catalog named the AS5600 for the rotary-position lesson;
a diametral magnet over a 3D hall sensor gives angle via atan2 in fabric
and the TLV493D has stock KiCad assets).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-020-tlv493d"

TLV493D_DATASHEET = (
    "https://www.infineon.com/dgdl/Infineon-TLV493D-A1B6-DataSheet-v01_10-EN.pdf"
)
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
        title="AXS-020 TLV493D 3D Hall-Effect Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #20 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "Address 0x5E; strap = SDA level at power-up. INT multiplexes on SCL",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    hall = sch.use_symbol("Sensor_Magnetic", "TLV493D")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("TLV493D 3D HALL-EFFECT SENSOR (ROTARY POSITION)", 20, 20, 2.5, "heading", True)
    sch.text(
        "Rotary-position lesson: a diametral magnet on a shaft above the sensor; the fabric computes\n"
        "angle = atan2(By, Bx). Substitution: catalog listed the AS5600 (no stock KiCad assets);\n"
        "the TLV493D teaches the same lesson plus 3D field measurement and a CORDIC exercise.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 6 extended; no interrupt line - the TLV493D has no dedicated
    # INT pin (it pulses SCL during host idle when interrupt mode is enabled).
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

    u1x, u1y = 130.0, 70.0
    sch.component(
        hall, "U1", "TLV493D",
        "Package_TO_SOT_SMD:SOT-23-6",
        TLV493D_DATASHEET,
        "Low-power 3D magnetic (hall) sensor, +/-130 mT, I2C, SOT-23-6",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "Infineon", "MPN": "TLV493D-A1B6 HTSA1"},
    )
    # VDD pin 4 at (0, +12.7); GND pins 5/3/2 at (-2.54/0/+2.54, -10.16),
    # all visible, so each needs a label.
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("GND", u1x - 2.54, u1y + 10.16, "u1/gnd5")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd3")
    sch.label("GND", u1x + 2.54, u1y + 10.16, "u1/gnd2")
    # Bus on the left: pin 1 SCL/INT, pin 6 SDA/ADDR.
    sch.label("SCL", u1x - 10.16, u1y - 2.54, "u1/scl", 180)
    sch.label("SDA", u1x - 10.16, u1y, "u1/sda", 180)

    sch.text("DECOUPLING AND PULL-UPS", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="VDD decoupling close to U1",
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

    # Pull-up disconnect jumpers, bridged by default.
    jp1x, jp1y = 90.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 90.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.power_flag("#FLG01", "3V3", 115, 120)
    sch.power_flag("#FLG02", "GND", 129, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA   11 GND  12 3V3",
        20, 150, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- I2C address 0x5E. The A1B6 variant latches its address from the SDA level at power-up,\n"
        "  so hold the bus idle (SDA high through the pull-up) while VDD ramps.\n"
        "- No dedicated INT pin: interrupt pulses multiplex onto SCL; leave interrupt mode off\n"
        "  unless the host FSM is written to tolerate them.",
        20, 170, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#20 TLV493D 3D hall sensor, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
