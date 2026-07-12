#!/usr/bin/env python3
"""Generate the AXS-031 MCP3008 8-channel ADC PMOD module design.

Catalog entry #31 (L3): MCP3008 8-channel 10-bit SPI ADC with two onboard
teaching loads (thumb pot on CH0, LDR divider on CH1) and CH2-CH7 on a
breadboard header.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-031-mcp3008"

MCP3008_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/21295d.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-031 MCP3008 8-Channel ADC PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #31 - level L3 (SPI protocol FSM)",
            "8-channel 10-bit SAR ADC; pot on CH0 and LDR on CH1 as onboard loads",
            "CH2-CH7 plus rails on J2 for breadboard experiments",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "MCP3008")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "R_Photo")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x08")

    sch.text("MCP3008 8-CHANNEL 10-BIT ADC", 20, 20, 2.5, "heading", True)
    sch.text(
        "The classic first SPI ADC: a 17-clock transaction carries start bit, single/diff select,\n"
        "channel address, and the 10-bit result. CH0 (thumb pot) and CH1 (light-dependent resistor)\n"
        "give immediately twiddleable signals; CH2-CH7 land on J2 next to GND and 3V3.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2 (SPI).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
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

    u1x, u1y = 130.0, 70.0
    sch.component(
        adc, "U1", "MCP3008",
        "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", MCP3008_DATASHEET,
        "8-channel 10-bit SAR ADC, SPI, 200 ksps",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP3008-I/SL"},
    )
    channel_nets = ["CH0", "CH1", "CH2", "CH3", "CH4", "CH5", "CH6", "CH7"]
    for index, net in enumerate(channel_nets):
        sch.label(net, u1x - 15.24, u1y - 7.62 + 2.54 * index, f"u1/ch{index}", 180)
    sch.label("GND", u1x + 5.08, u1y + 15.24, "u1/dgnd")
    sch.label("GND", u1x - 2.54, u1y + 15.24, "u1/agnd")
    sch.label("CS_N", u1x + 15.24, u1y + 5.08, "u1/cs")
    sch.label("MOSI", u1x + 15.24, u1y + 2.54, "u1/din")
    sch.label("ADC_DOUT", u1x + 15.24, u1y, "u1/dout")
    sch.label("SCK", u1x + 15.24, u1y - 2.54, "u1/clk")
    sch.label("3V3", u1x - 2.54, u1y - 12.7, "u1/vref")
    sch.label("3V3", u1x + 5.08, u1y - 12.7, "u1/vdd")

    # Onboard teaching load 1: thumb pot across the rails, wiper to CH0.
    rvx, rvy = 170.0, 60.0
    sch.component(
        "Device:R_Potentiometer", "RV1", "10k THUMB POT",
        "Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical",
        "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
        "Onboard load: full-rail pot, wiper to CH0",
        ["1", "2", "3"], rvx, rvy,
        fields={"Manufacturer": "Bourns", "MPN": "TC33X-2-103E"},
    )
    sch.label("3V3", rvx, rvy - 3.81, "rv1/top")
    sch.label("CH0", rvx + 3.81, rvy, "rv1/wiper")
    sch.label("GND", rvx, rvy + 3.81, "rv1/bottom")

    # Onboard teaching load 2: LDR divider to CH1 (LDR up, 10k down).
    sch.passive(
        "Device:R_Photo", "R1", "GL5528 LDR",
        "OptoDevice:R_LDR_D6.4mm_P3.4mm_Vertical", 170, 82, "3V3", "CH1",
        datasheet="", description="Light-dependent resistor, ~10k at 10 lux",
        fields={"Manufacturer": "generic", "MPN": "TBD: GL5528"},
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 184, 82, "CH1", "GND",
        description="LDR divider lower leg",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    # Breadboard header: CH2-CH7 plus rails.
    j2x, j2y = 210.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x08", "J2", "CH2-CH7 + RAILS",
        "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "",
        "Breadboard header: CH2-CH7, GND, 3V3",
        [str(pin) for pin in range(1, 9)], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x8 pin header 2.54 mm"},
    )
    j2_nets = ["CH2", "CH3", "CH4", "CH5", "CH6", "CH7", "GND", "3V3"]
    for pin, net in enumerate(j2_nets, 1):
        sch.label(net, j2x - 5.08, j2y - 7.62 + 2.54 * (pin - 1), f"j2/{pin}", 180)

    sch.text("PULL-UP, SERIES PROTECTION, AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R3", "10k", R0603, 30, 130, "3V3", "CS_N",
        description="~CS idle pull-up so an unconfigured host cannot start a conversion",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 44, 130, "ADC_DOUT", "MISO",
        description="Series protection on the ADC-driven DOUT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 130, "3V3", "GND",
        description="VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 72, 130, "3V3", "GND",
        description="VREF decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "1uF 10V X7R", C0603, 86, 130, "3V3", "GND",
        description="Supply bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 130)
    sch.power_flag("#FLG02", "GND", 118, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI)\n"
        "1 ~CS   2 MOSI   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 NC     9 NC     10 NC   11 GND  12 3V3\n"
        "VREF = VDD = 3V3, so full scale is the rail. Max 1.35 MHz SCLK at 2.7 V (200 ksps).",
        20, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#31 MCP3008 8-channel ADC, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
