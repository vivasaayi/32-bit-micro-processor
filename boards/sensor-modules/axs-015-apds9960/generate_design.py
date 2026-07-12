#!/usr/bin/env python3
"""Generate the AXS-015 APDS-9960 gesture/proximity/RGB PMOD module design.

Catalog entry #15 (L3, I2C) in boards/sensor-modules/README.md: gesture,
proximity, RGB color, and ambient light in one part with an on-package IR
LED driven by the internal LED driver (LDR sink pin).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-015-apds9960"

APDS9960_DATASHEET = "https://docs.broadcom.com/doc/AV02-4191EN"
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
        title="AXS-015 APDS-9960 Gesture/Proximity/RGB PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #15 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 GESTURE_INT, 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "Single 3V3 rail: LEDA to 3V3, LEDK to the internal LDR driver",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    gst = sch.use_symbol("Sensor", "APDS-9960")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("APDS-9960 GESTURE / PROXIMITY / RGB SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "Broadcom APDS-9960: gesture engine (4 directional photodiodes), proximity, RGB color, and ALS.\n"
        "Single-3V3-rail hookup per the SparkFun/Adafruit reference: LEDA ties to 3V3 and LEDK returns\n"
        "through the internal LDR sink - the IR LED pulses come from the 10uF bulk capacitor.\n"
        "Fixed I2C address 0x39. JP1/JP2 carry the 4.7k bus pull-ups; cut when the chain provides them.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "GESTURE_INT",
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

    # APDS-9960 pin table: 1 SDA (-10.16,0), 2 INT (-10.16,-2.54), 3 LDR
    # (10.16,-2.54), 4 LED_K (10.16,0), 5 LED_A (10.16,2.54), 6 GND
    # (0,-10.16), 7 SCL (-10.16,2.54), 8 VDD (0,10.16).
    u1x, u1y = 120.0, 70.0
    sch.component(
        gst, "U1", "APDS-9960",
        "Sensor:Avago_APDS-9960", APDS9960_DATASHEET,
        "Digital proximity, ambient light, RGB, and gesture sensor, I2C",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Broadcom", "MPN": "APDS-9960"},
    )
    sch.label("SCL", u1x - 10.16, u1y - 2.54, "u1/scl", 180)
    sch.label("SDA", u1x - 10.16, u1y, "u1/sda", 180)
    sch.label("GST_INT", u1x - 10.16, u1y + 2.54, "u1/int", 180)
    sch.label("3V3", u1x + 10.16, u1y - 2.54, "u1/leda")
    sch.label("LED_K", u1x + 10.16, u1y, "u1/ledk")
    sch.label("LED_K", u1x + 10.16, u1y + 2.54, "u1/ldr")
    sch.label("3V3", u1x, u1y - 10.16, "u1/vdd")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")

    sch.text("DECOUPLING, PULL-UPS, AND INTERRUPT", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 44, 120, "3V3", "GND",
        description="Bulk reservoir for the IR LED drive pulses (up to 100 mA bursts)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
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
        "Device:R", "R3", "10k", R0603, 86, 120, "3V3", "GST_INT",
        description="Pull-up for the open-drain INT output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 120, "GST_INT", "GESTURE_INT",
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
        "1 GESTURE_INT   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC            8 NC   9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- LEDA=3V3, LEDK-LDR joined: the internal driver sinks the IR LED current (single-supply hookup).\n"
        "- Keep C2 close to U1 at layout - gesture mode pulses the LED hard.\n"
        "- INT is open-drain: 10k pull-up on-module (R3), 100R series (R4) to the host.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#15 APDS-9960 gesture/proximity/RGB, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
