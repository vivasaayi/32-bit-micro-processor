#!/usr/bin/env python3
"""Generate the AXS-035 MAX31855K thermocouple front-end PMOD module design.

Catalog entry #35 (L3, SPI): type-K thermocouple to digital, read-only SPI.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-035-max31855"

MAX31855_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31855.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-035 MAX31855K Thermocouple Front End PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #35 - level L3 (read-only SPI framing)",
            "Type-K thermocouple; cold junction compensated on-chip",
            "32-bit read carries two temperatures plus open/short fault flags",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    tc = sch.use_symbol("Sensor_Temperature", "MAX31855KASA")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x02")

    sch.text("MAX31855K THERMOCOUPLE FRONT END", 20, 20, 2.5, "heading", True)
    sch.text(
        "Read-only SPI: ~CS low clocks out a fixed 32-bit frame - no MOSI at all. Parsing the\n"
        "frame (14-bit TC temp, 12-bit cold junction, 3 fault bits) is a clean bit-slicing lesson.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2 with MOSI unused (read-only device).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: None,
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    u1x, u1y = 120.0, 70.0
    sch.component(
        tc, "U1", "MAX31855K",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", MAX31855_DATASHEET,
        "Type-K thermocouple to digital converter with cold-junction compensation",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "MAX31855KASA+"},
    )
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("TC_M", u1x - 10.16, u1y + 2.54, "u1/t-", 180)
    sch.label("TC_P", u1x - 10.16, u1y - 2.54, "u1/t+", 180)
    sch.label("3V3", u1x, u1y - 10.16, "u1/vcc")
    sch.label("SCK", u1x + 10.16, u1y - 5.08, "u1/sck")
    sch.label("CS_N", u1x + 10.16, u1y + 2.54, "u1/cs")
    sch.label("TC_SO", u1x + 10.16, u1y - 2.54, "u1/so")

    # Thermocouple terminal block.
    j2x, j2y = 160.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "TYPE-K TC",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "Thermocouple terminal: 1 = T+ (yellow, K), 2 = T- (red, K)",
        ["1", "2"], j2x, j2y,
    )
    sch.label("TC_P", j2x - 5.08, j2y, "j2/1", 180)
    sch.label("TC_M", j2x - 5.08, j2y + 2.54, "j2/2", 180)

    sch.text("FILTERING, SERIES PROTECTION, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="Supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10nF 50V C0G", C0603, 44, 120, "TC_P", "TC_M",
        description="Differential filter across the thermocouple inputs (datasheet recommendation)",
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 58, 120, "TC_SO", "MISO",
        description="Series protection on the sensor-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 72, 120, "3V3", "CS_N",
        description="~CS idle pull-up so the output stays released until the host selects it",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 90, 120)
    sch.power_flag("#FLG02", "GND", 104, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI, READ-ONLY)\n"
        "1 ~CS   2 NC (no MOSI)   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 NC             9 NC     10 NC   11 GND  12 3V3\n"
        "SCK max 5 MHz. Keep J2 and U1 close and isothermal at layout for cold-junction accuracy.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#35 MAX31855K thermocouple, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
