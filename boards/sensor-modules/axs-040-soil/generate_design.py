#!/usr/bin/env python3
"""Generate the AXS-040 capacitive soil-moisture carrier PMOD module design.

Catalog entry #40 (L3, SPI) in boards/sensor-modules/README.md. Carrier for a
3.3 V analog capacitive soil probe (v1.2-style breakout) plus an on-carrier
ADS7042 12-bit SPI ADC, so the analog probe becomes a clean digital PMOD.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-040-soil"

ADS7042_DATASHEET = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-040 Capacitive Soil Moisture Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #40 - level L3 (SPI ADC readout of an analog probe)",
            "Socket for a 3.3 V capacitive soil probe; ADS7042 12-bit SPI ADC on-carrier",
            "Probe AOUT is RC-filtered (1k + 10 nF) before the ADC input",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "ADS7042xDCU")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("CAPACITIVE SOIL MOISTURE CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "The common capacitive soil probe (v1.2 style) outputs a slow analog voltage.\n"
        "This carrier digitizes it with an ADS7042: a minimal 12-bit SPI ADC - the SPI frame\n"
        "is just ~CS low + 16 SCLKs, a gentle first analog-acquisition lesson.\n"
        "WARNING: probe breakouts vary - verify the VCC/GND/AOUT order on J2 before plugging in,\n"
        "and use a 3.3 V-capable probe (most v1.2 boards run 3.3-5.5 V).",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2 (SPI), read-only: no MOSI.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "ADC_CS_N",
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

    # ADS7042 12-bit SAR ADC, VSSOP-8 (DCU).
    u1x, u1y = 120.0, 70.0
    sch.component(
        adc, "U1", "ADS7042",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", ADS7042_DATASHEET,
        "12-bit 1 MSPS SAR ADC, SPI, AVDD as reference",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR"},
    )
    sch.label("3V3", u1x, u1y - 10.16, "u1/dvdd")          # pin 1 DVDD
    sch.label("3V3", u1x - 2.54, u1y - 10.16, "u1/avdd")   # pin 7 AVDD
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")           # pin 8 GND
    sch.label("SCK", u1x + 15.24, u1y, "u1/sclk")          # pin 2 SCLK
    sch.label("ADC_SDO", u1x + 15.24, u1y - 2.54, "u1/sdo")  # pin 3 SDO
    sch.label("ADC_CS_N", u1x + 15.24, u1y + 2.54, "u1/cs")  # pin 4 ~CS
    sch.label("GND", u1x - 15.24, u1y + 2.54, "u1/ainm", 180)      # pin 5 AINM
    sch.label("SOIL_FILT", u1x - 15.24, u1y - 2.54, "u1/ainp", 180)  # pin 6 AINP

    # Soil probe socket: VCC, GND, AOUT (order-check warning above).
    j2x, j2y = 170.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "SOIL PROBE SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x03_P2.54mm_Vertical", "",
        "Socket for a 3.3 V analog capacitive soil probe: 1 VCC, 2 GND, 3 AOUT",
        ["1", "2", "3"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x3 pin socket 2.54 mm",
            "PlugIn": "Capacitive soil moisture probe v1.2 (3.3 V analog out)",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/vcc", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/gnd", 180)
    sch.label("SOIL_AOUT", j2x - 5.08, j2y + 2.54, "j2/aout", 180)

    sch.text("INPUT FILTER, SERIES PROTECTION, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "1k", R0603, 30, 120, "SOIL_AOUT", "SOIL_FILT",
        description="RC anti-alias / charge-bucket source resistor into the SAR input",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:C", "C3", "10nF 50V C0G", C0603, 44, 120, "SOIL_FILT", "GND",
        description="RC filter / charge reservoir at the ADC input",
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D"},
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 58, 120, "ADC_SDO", "MISO",
        description="Series protection on the ADC-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 72, 120, "3V3", "GND",
        description="ADS7042 AVDD/DVDD decoupling (place at the pins)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 16V X5R", C0603, 86, 120, "3V3", "GND",
        description="ADS7042 reference/bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R61C105KA93D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 100, 120, "3V3", "GND",
        description="Probe socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C5", "10uF 10V X5R", C0805, 114, 120, "3V3", "GND",
        description="Probe socket bulk reservoir",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 120)
    sch.power_flag("#FLG02", "GND", 146, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI, READ-ONLY)\n"
        "1 ~CS   2 NC (no MOSI)   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 NC             9 NC     10 NC   11 GND  12 3V3\n"
        "ADS7042 frame: drop ~CS, clock 16 SCLKs, data is 12 bits left-aligned after 2 zeros.\n"
        "Full scale = AVDD = 3.3 V. The soil probe settles slowly - average many samples.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#40 capacitive soil carrier + ADS7042, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
