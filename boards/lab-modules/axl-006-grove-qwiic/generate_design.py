#!/usr/bin/env python3
"""Generate the AXL-006 Grove + Qwiic adapter PMOD module design.

Catalog entry #6 (L1, adapters) in boards/lab-modules/README.md. Opens the
Seeed/SparkFun/Adafruit ecosystems: 2x Qwiic (JST-SH, stock footprint
verified) and 2x Grove. Grove sockets are NOT in the stock libraries
(confirmed by the line review), so a generic 2.00 mm 1x04 pin-header
footprint stands in - pin-compatible with HY-2.0 sockets; the shroud
outline must be added manually at layout.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-006-grove-qwiic"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
QWIIC_FP = "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
GROVE_FP = "Connector_PinHeader_2.00mm:PinHeader_1x04_P2.00mm_Vertical"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-006 Grove + Qwiic Adapter PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #6 - level L1 (classroom adapter)",
            "2x Qwiic (JST-SH stock) + 2x Grove (2.00 mm header stand-in per review finding)",
            "Shared I2C on PMOD 3/4 + 9/10; Grove GPIO D0/D1 on PMOD 7/8 via 100R",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("GROVE + QWIIC ADAPTER", 20, 18, 2.5, "heading", True)
    sch.text(
        "One I2C bus shared by both Qwiic sockets, Grove 1, and the PMOD (3/4 with the 9/10\n"
        "repeat); one set of 4.7k pull-ups behind JP1/JP2 - cut them when a plugged device\n"
        "already provides pull-ups. Grove sockets are a generic 2.00 mm pin-header footprint:\n"
        "pin-compatible with Seeed HY-2.0 sockets but WITHOUT the shroud outline - add a\n"
        "courtyard/silk rectangle manually at layout (review finding; see README).\n"
        "Qwiic pinout (standard): 1 GND, 2 3V3, 3 SDA, 4 SCL. Grove I2C (Seeed): 1 SCL,\n"
        "2 SDA, 3 VCC, 4 GND. Grove GPIO: 1 D0, 2 D1, 3 VCC, 4 GND.",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 6 extended + GPIO pair on 7/8.
    sch.pmod_plug("J1", 45.72, 78, {
        1: None, 2: None, 3: "SCL", 4: "SDA", 5: "GND", 6: "3V3",
        7: "D0", 8: "D1", 9: "SCL", 10: "SDA", 11: "GND", 12: "3V3",
    })

    # Qwiic sockets (stock JST-SH horizontal, verified).
    for idx, (ref, y) in enumerate((("J2", 70.0), ("J3", 90.0))):
        sch.component(
            "Connector_Generic:Conn_01x04", ref, f"QWIIC {idx + 1}", QWIIC_FP,
            "https://www.sparkfun.com/qwiic",
            "Qwiic / STEMMA QT socket: 1 GND, 2 3V3, 3 SDA, 4 SCL",
            ["1", "2", "3", "4"], 110.0, y,
            fields={"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)"},
        )
        sch.label("GND", 110.0 - 5.08, y - 2.54, f"{ref.lower()}/gnd", 180)
        sch.label("3V3", 110.0 - 5.08, y, f"{ref.lower()}/3v3", 180)
        sch.label("SDA", 110.0 - 5.08, y + 2.54, f"{ref.lower()}/sda", 180)
        sch.label("SCL", 110.0 - 5.08, y + 5.08, f"{ref.lower()}/scl", 180)

    # Grove 1: I2C (Seeed pin order SCL/SDA/VCC/GND).
    j4x, j4y = 150.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J4", "GROVE 1 I2C", GROVE_FP,
        "https://wiki.seeedstudio.com/Grove_System/",
        "Grove I2C socket (2.00 mm header stand-in): 1 SCL, 2 SDA, 3 VCC, 4 GND",
        ["1", "2", "3", "4"], j4x, j4y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: Seeed HY-2.0 4P socket (2.00 mm header is pin-compatible)",
        },
    )
    sch.label("SCL", j4x - 5.08, j4y - 2.54, "j4/scl", 180)
    sch.label("SDA", j4x - 5.08, j4y, "j4/sda", 180)
    sch.label("3V3", j4x - 5.08, j4y + 2.54, "j4/vcc", 180)
    sch.label("GND", j4x - 5.08, j4y + 5.08, "j4/gnd", 180)

    # Grove 2: GPIO pair to PMOD 7/8 via 100R.
    j5x, j5y = 150.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J5", "GROVE 2 GPIO", GROVE_FP,
        "https://wiki.seeedstudio.com/Grove_System/",
        "Grove GPIO socket (2.00 mm header stand-in): 1 D0, 2 D1, 3 VCC, 4 GND",
        ["1", "2", "3", "4"], j5x, j5y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: Seeed HY-2.0 4P socket (2.00 mm header is pin-compatible)",
        },
    )
    sch.label("G_D0", j5x - 5.08, j5y - 2.54, "j5/d0", 180)
    sch.label("G_D1", j5x - 5.08, j5y, "j5/d1", 180)
    sch.label("3V3", j5x - 5.08, j5y + 2.54, "j5/vcc", 180)
    sch.label("GND", j5x - 5.08, j5y + 5.08, "j5/gnd", 180)

    sch.text("SERIES RESISTORS, I2C PULL-UPS, DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 26, 130, "G_D0", "D0",
        description="Series protection on the Grove D0 line (either side may drive)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 40, 130, "G_D1", "D1",
        description="Series protection on the Grove D1 line (either side may drive)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "4.7k", R0603, 54, 130, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R4", "4.7k", R0603, 68, 130, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    jp1x, jp1y = 84.0, 126.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut when a plugged Qwiic/Grove device already provides SDA pull-up",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 84.0, 134.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut when a plugged Qwiic/Grove device already provides SCL pull-up",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 104, 130, "3V3", "GND",
        description="Rail decoupling at the sockets",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 118, 130, "3V3", "GND",
        description="Bulk for plugged Qwiic/Grove devices (within the 100 mA PMOD budget)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 136, 130)
    sch.power_flag("#FLG02", "GND", 150, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED + GPIO PAIR)\n"
        "1 NC    2 NC    3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 D0    8 D1    9 SCL   10 SDA  11 GND  12 3V3\n"
        "All sockets are 3.3 V only - Grove modules that need 5 V take the AXL-005 adapter.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#6 Grove + Qwiic adapter, level L1, I2C/GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
