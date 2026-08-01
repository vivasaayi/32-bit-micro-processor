#!/usr/bin/env python3
"""Generate the AXS-018 ICM-20602 high-rate 6-axis IMU PMOD module design.

Catalog entry #18 (L4, SPI) in boards/sensor-modules/README.md. Uses the
ICM-20602 (the catalog named the ICM-42688-P, which has no stock KiCad
assets; the ICM-20602 is the same 32 kHz-gyro-class FIFO-streaming lesson).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-018-icm20602"

ICM20602_DATASHEET = (
    "https://invensense.tdk.com/wp-content/uploads/2016/10/DS-000176-ICM-20602-v1.0.pdf"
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
        title="AXS-018 ICM-20602 High-Rate 6-Axis IMU PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #18 - level L4 (high-rate SPI streaming)",
            "ICM-20602 in 4-wire SPI mode; PMOD Type 2A with INT1 on pin 7",
            "REGOUT bypassed with 100nF; FSYNC tied to GND (unused)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    imu = sch.use_symbol("Sensor_Motion", "ICM-20602")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("ICM-20602 HIGH-RATE 6-AXIS IMU", 20, 20, 2.5, "heading", True)
    sch.text(
        "4-wire SPI up to 10 MHz, 32 kHz gyro sample class, 1 kB FIFO: the streaming/DMA lesson.\n"
        "Substitution: catalog listed the ICM-42688-P, which has no stock KiCad symbol/footprint;\n"
        "the ICM-20602 keeps the high-rate-FIFO curriculum with stock assets.",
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
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    u1x, u1y = 130.0, 70.0
    sch.component(
        imu, "U1", "ICM-20602",
        "Package_LGA:LGA-16_3x3mm_P0.5mm_LayoutBorder3x5y",
        ICM20602_DATASHEET,
        "High-performance 6-axis IMU, 3-axis gyro + 3-axis accel, SPI/I2C, 1 kB FIFO",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "TDK InvenSense", "MPN": "ICM-20602"},
    )
    # Supplies: VDD pin 16 at (0, +12.7), VDDIO pin 1 at (+2.54, +12.7),
    # GND pin 9 (+ hidden stacked 10/11/12/13/15) at (0, -12.7).
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("3V3", u1x + 2.54, u1y - 12.7, "u1/vddio")
    sch.label("GND", u1x, u1y + 12.7, "u1/gnd")
    # Host SPI on the left: pin 2 SCL/SPC, pin 3 SDA/SDI, pin 4 SAO/SDO,
    # pin 5 ~CS. RESV pin 7 is no_connect-typed in the symbol (leave open
    # per datasheet).
    sch.label("IMU_SDO", u1x - 12.7, u1y - 2.54, "u1/sdo", 180)
    sch.label("MOSI", u1x - 12.7, u1y, "u1/sdi", 180)
    sch.label("SCK", u1x - 12.7, u1y + 2.54, "u1/spc", 180)
    sch.label("CS_N", u1x - 12.7, u1y + 5.08, "u1/cs", 180)
    # Right side: INT to the host, FSYNC unused (input, tie low per
    # datasheet), REGOUT regulator bypass capacitor node.
    sch.label("IMU_INT1", u1x + 12.7, u1y - 2.54, "u1/int")
    sch.label("GND", u1x + 12.7, u1y, "u1/fsync")
    sch.label("REGOUT", u1x + 12.7, u1y + 2.54, "u1/regout")

    sch.text("DECOUPLING AND SERIES PROTECTION", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 125, "3V3", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 125, "3V3", "GND",
        description="VDDIO decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "2.2uF 10V X5R", C0603, 58, 125, "3V3", "GND",
        description="Module bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "TBD: GRM188R61A225KE34D (confirm orderable part)"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 72, 125, "REGOUT", "GND",
        description="REGOUT internal-regulator bypass per datasheet",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 90, 125, "IMU_SDO", "MISO",
        description="Series protection on the sensor-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 104, 125, "IMU_INT1", "INT1",
        description="Series protection on the sensor-driven INT1 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    # Keep the part deselected/in SPI mode before the host FPGA configures.
    sch.passive(
        "Device:R", "R3", "10k", R0603, 118, 125, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 136, 125)
    sch.power_flag("#FLG02", "GND", 150, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS    2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 INT1   8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "SPI mode 0 or 3, max 10 MHz. VDD = VDDIO = 3V3.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#18 ICM-20602 high-rate IMU, level L4, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
