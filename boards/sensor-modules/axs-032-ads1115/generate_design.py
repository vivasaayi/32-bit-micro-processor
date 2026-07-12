#!/usr/bin/env python3
"""Generate the AXS-032 ADS1115 16-bit precision ADC PMOD module design.

Catalog entry #32 (L3, I2C): 4-channel 16-bit sigma-delta ADC with PGA.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-032-ads1115"

ADS1115_DATASHEET = "https://www.ti.com/lit/ds/symlink/ads1115.pdf"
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
        title="AXS-032 ADS1115 16-Bit Precision ADC PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #32 - level L3 (I2C, precision analog)",
            "4 single-ended / 2 differential inputs, PGA 256 mV..6.144 V FS",
            "ALERT/RDY is open-drain: pulled up on-module, series 100R to the host",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "ADS1115IDGS")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")
    sch.use_symbol("Connector_Generic", "Conn_01x05")

    sch.text("ADS1115 16-BIT PRECISION ADC", 20, 20, 2.5, "heading", True)
    sch.text(
        "Brings real analog measurement to the FPGA over I2C: PGA configuration, single-shot vs\n"
        "continuous conversion, and the ALERT/RDY handshake. Inputs land on J2 for breadboard use.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "ADC_RDY",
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

    u1x, u1y = 120.0, 70.0
    sch.component(
        adc, "U1", "ADS1115",
        "Package_SO:TSSOP-10_3x3mm_P0.5mm", ADS1115_DATASHEET,
        "16-bit 4-channel sigma-delta ADC with PGA and comparator",
        [str(pin) for pin in range(1, 11)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ADS1115IDGSR"},
    )
    sch.label("ADDR", u1x + 10.16, u1y + 5.08, "u1/addr")
    sch.label("ADC_RDY_RAW", u1x + 10.16, u1y - 5.08, "u1/alert")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("SDA", u1x + 10.16, u1y + 2.54, "u1/sda")
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    for index, dy in ((0, -2.54), (1, 0), (2, 2.54), (3, 5.08)):
        sch.label(f"AIN{index}", u1x - 10.16, u1y + dy, f"u1/ain{index}", 180)

    # Analog input header for breadboard experiments.
    j2x, j2y = 160.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J2", "ANALOG IN",
        "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", "",
        "Analog input header: AIN0-AIN3 and GND reference",
        ["1", "2", "3", "4", "5"], j2x, j2y,
    )
    for pin, (net, local_y) in enumerate(
        zip(("AIN0", "AIN1", "AIN2", "AIN3", "GND"), (5.08, 2.54, 0, -2.54, -5.08)), 1,
    ):
        sch.label(net, j2x - 5.08, j2y - local_y, f"j2/{pin}", 180)

    sch.text("PULL-UPS, ADDRESS, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 120, "3V3", "ADC_RDY_RAW",
        description="ALERT/RDY open-drain pull-up",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 120, "ADC_RDY_RAW", "ADC_RDY",
        description="Series protection on the ADC-driven ALERT/RDY line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 120, "3V3", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    jp1x, jp1y = 110.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 110.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    jp3x, jp3y = 140.0, 117.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x48/0x49", SJ3, "",
        "I2C address select: 1-2 ADDR to GND 0x48 (default), 2-3 ADDR to VDD 0x49",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR", jp3x, jp3y + 3.81, "jp3/common")

    sch.power_flag("#FLG01", "3V3", 160, 120)
    sch.power_flag("#FLG02", "GND", 174, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 ALERT/RDY   2 NC   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC          8 NC   9 SCL   10 SDA  11 GND  12 3V3\n"
        "Inputs must stay within GND-0.3 V .. VDD+0.3 V regardless of PGA range.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#32 ADS1115 precision ADC, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
