#!/usr/bin/env python3
"""Generate the AXS-016 ADXL343 3-axis accelerometer PMOD module design.

Catalog entry #16 (L3, SPI) in boards/sensor-modules/README.md. Uses the
ADXL343 (pin- and register-compatible sibling of the ADXL345 named in the
original catalog; cheaper and present in the stock KiCad libraries).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-016-adxl343"

ADXL343_DATASHEET = (
    "https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL343.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-016 ADXL343 3-Axis Accelerometer PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #16 - level L3 (SPI protocol FSM)",
            "ADXL343 in 4-wire SPI mode; PMOD Type 2A with INT1/INT2 on pins 7/8",
            "SDO/INT lines are sensor-driven and pass through 100R series resistors",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adxl = sch.use_symbol("Sensor_Motion", "ADXL343")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("ADXL343 3-AXIS ACCELEROMETER", 20, 20, 2.5, "heading", True)
    sch.text(
        "4-wire SPI (mode 3, CS active low). Register-compatible with the ADXL345.\n"
        "INT1/INT2 expose tap, double-tap, activity, and free-fall events for interrupt-driven design exercises.\n"
        "I2C fallback is intentionally not wired: this module is the SPI lesson; use AXS-007 for I2C.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2A (expanded SPI).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "INT1",
        8: "INT2",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    u1x, u1y = 130.0, 70.0
    sch.component(
        adxl, "U1", "ADXL343",
        "Package_LGA:LGA-14_3x5mm_P0.8mm_LayoutBorder1x6y",
        ADXL343_DATASHEET,
        "3-axis digital accelerometer, +/-2g to +/-16g, SPI/I2C",
        [str(pin) for pin in range(1, 15)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "ADXL343BCCZ-RL7"},
    )
    # Supplies: Vdd_I/O pin 1 at (+5.08, +12.7), Vs pin 6 at (0, +12.7),
    # GND pins 2/4/5 stacked at (0, -12.7).
    sch.label("3V3", u1x + 5.08, u1y - 12.7, "u1/vddio")
    sch.label("3V3", u1x, u1y - 12.7, "u1/vs")
    sch.label("GND", u1x, u1y + 12.7, "u1/gnd")
    # SPI, host side on the left.
    sch.label("ACC_SDO", u1x - 12.7, u1y - 2.54, "u1/sdo", 180)
    sch.label("MOSI", u1x - 12.7, u1y, "u1/sdi", 180)
    sch.label("SCK", u1x - 12.7, u1y + 2.54, "u1/sclk", 180)
    sch.label("CS_N", u1x - 12.7, u1y + 5.08, "u1/cs", 180)
    # Interrupts on the right.
    sch.label("ACC_INT1", u1x + 12.7, u1y, "u1/int1")
    sch.label("ACC_INT2", u1x + 12.7, u1y + 2.54, "u1/int2")
    # RES pins 3 and 11 may be left open per datasheet; pin 10 is NC-typed.
    sch.no_connect(u1x - 5.08, u1y - 12.7, "u1/res3")
    sch.no_connect(u1x + 5.08, u1y + 12.7, "u1/res11")

    sch.text("DECOUPLING AND SERIES PROTECTION", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "1uF 10V X7R", C0603, 30, 125, "3V3", "GND",
        description="Vs bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 125, "3V3", "GND",
        description="Vs high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 58, 125, "3V3", "GND",
        description="Vdd_I/O decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 76, 125, "ACC_SDO", "MISO",
        description="Series protection on the sensor-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 90, 125, "ACC_INT1", "INT1",
        description="Series protection on the sensor-driven INT1 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 104, 125, "ACC_INT2", "INT2",
        description="Series protection on the sensor-driven INT2 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    # Keep the part in SPI mode even before the host FPGA configures: CS
    # must not float low into I2C mode.
    sch.passive(
        "Device:R", "R4", "10k", R0603, 118, 125, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 136, 125)
    sch.power_flag("#FLG02", "GND", 150, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS    2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 INT1   8 INT2   9 NC     10 NC    11 GND  12 3V3\n"
        "SPI mode 3 (CPOL=1, CPHA=1), max 5 MHz.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#16 ADXL343 accelerometer, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
