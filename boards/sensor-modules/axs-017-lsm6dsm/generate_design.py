#!/usr/bin/env python3
"""Generate the AXS-017 LSM6DSM 6-axis IMU PMOD module design.

Catalog entry #17 (L3, SPI) in boards/sensor-modules/README.md. Uses the
LSM6DSM (the catalog named the LSM6DSO; the LSM6DSM is the stock-KiCad-
supported sibling with the same LGA-14 package, SPI map, and lesson value).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-017-lsm6dsm"

LSM6DSM_DATASHEET = (
    "https://www.st.com/resource/en/datasheet/lsm6dsm.pdf"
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
        title="AXS-017 LSM6DSM 6-Axis IMU PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #17 - level L3 (SPI protocol FSM)",
            "LSM6DSM in 4-wire SPI mode; PMOD Type 2A with INT1/INT2 on pins 7/8",
            "Aux (OIS) SPI unused: SDx/SCx/OCS_Aux tied to VDDIO, SDO_Aux open",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    imu = sch.use_symbol("Sensor_Motion", "LSM6DSM")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("LSM6DSM 6-AXIS IMU (ACCEL + GYRO)", 20, 20, 2.5, "heading", True)
    sch.text(
        "4-wire SPI (mode 0 or 3, CS active low), 6.7 kHz ODR, 4 kB FIFO.\n"
        "Substitution: catalog listed the LSM6DSO; the LSM6DSM is the stock-KiCad-supported sibling\n"
        "(same LGA-14 2.5x3 mm class, same SPI register discipline) so the lesson is unchanged.",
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
        imu, "U1", "LSM6DSM",
        "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
        LSM6DSM_DATASHEET,
        "6-axis IMU, 3-axis accelerometer + 3-axis gyroscope, SPI/I2C, 4 kB FIFO",
        [str(pin) for pin in range(1, 15)], u1x, u1y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "LSM6DSMTR"},
    )
    # Supplies: VDDIO pin 5 at (0, +15.24), VDD pin 8 at (+2.54, +15.24),
    # GND pins 6/7 stacked at (0, -15.24).
    sch.label("3V3", u1x, u1y - 15.24, "u1/vddio")
    sch.label("3V3", u1x + 2.54, u1y - 15.24, "u1/vdd")
    sch.label("GND", u1x, u1y + 15.24, "u1/gnd")
    # Host SPI on the left: pin 13 SCL=SPC, pin 14 SDA=SDI, pin 12 CS,
    # pin 1 SDO/SA0 = 4-wire SPI data out.
    sch.label("IMU_SDO", u1x - 15.24, u1y - 7.62, "u1/sdo", 180)
    sch.label("MOSI", u1x - 15.24, u1y + 2.54, "u1/sdi", 180)
    sch.label("SCK", u1x - 15.24, u1y + 5.08, "u1/spc", 180)
    sch.label("CS_N", u1x - 15.24, u1y + 7.62, "u1/cs", 180)
    # Aux (mode 3/4, OIS/sensor-hub) interface is unused. OCS_Aux (10) is the
    # aux SPI chip select and must not float low, so it ties to VDDIO
    # (deselected); the aux data/clock pads SDx (2) and SCx (3) are gated
    # while the aux interface is disabled and stay open, as on ST's own
    # STEVAL eval boards, along with the SDO_Aux (11) output.
    sch.no_connect(u1x - 15.24, u1y - 5.08, "u1/sdx")
    sch.no_connect(u1x - 15.24, u1y - 2.54, "u1/scx")
    sch.label("3V3", u1x - 15.24, u1y, "u1/ocs-aux", 180)
    sch.no_connect(u1x - 15.24, u1y - 10.16, "u1/sdo-aux")
    # Interrupts on the right.
    sch.label("IMU_INT1", u1x + 15.24, u1y - 7.62, "u1/int1")
    sch.label("IMU_INT2", u1x + 15.24, u1y - 5.08, "u1/int2")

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
        "Device:R", "R1", "100R", R0603, 62, 125, "IMU_SDO", "MISO",
        description="Series protection on the sensor-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 76, 125, "IMU_INT1", "INT1",
        description="Series protection on the sensor-driven INT1 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 90, 125, "IMU_INT2", "INT2",
        description="Series protection on the sensor-driven INT2 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    # Keep the part in SPI mode (deselected) before the host FPGA configures.
    sch.passive(
        "Device:R", "R4", "10k", R0603, 104, 125, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot drop the part into I2C mode",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 122, 125)
    sch.power_flag("#FLG02", "GND", 136, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS    2 MOSI   3 MISO   4 SCK    5 GND   6 3V3\n"
        "7 INT1   8 INT2   9 NC     10 NC    11 GND  12 3V3\n"
        "SPI mode 0 or 3, max 10 MHz. VDD = VDDIO = 3V3.",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#17 LSM6DSM 6-axis IMU, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
