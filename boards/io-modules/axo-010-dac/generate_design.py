#!/usr/bin/env python3
"""Generate the AXO-010 dual-DAC (MCP4725 I2C + MCP4822 SPI) PMOD module design.

Catalog entry #10 (L3) in boards/io-modules/README.md: BOTH waveform DACs on
one board per the catalog - the MCP4725 (12-bit, I2C) and the MCP4822 (dual
12-bit, SPI, internal 2.048 V reference). The DDS/waveform lab: sine tables
and phase accumulators in fabric, scoped on a 1x04 output header.

Hybrid PMOD map (documented deviation, both buses on one plug):
pins 1/2/4 = Type 2 SPI, pin 7 = ~LDAC, pins 9/10 = SCL/SDA - the bus-repeat
positions every AruviX I2C module already uses, so the I2C chain convention
is preserved while the top row stays a clean SPI port.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-010-dac"

MCP4725_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/22039d.pdf"
MCP4822_DATASHEET = "https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SOT236 = "Package_TO_SOT_SMD:SOT-23-6"
HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-010 Dual Waveform DAC (MCP4725 I2C + MCP4822 SPI) PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #10 - level L3 (DDS/waveform lab, two DAC idioms)",
            "HYBRID MAP: 1 ~CS, 2 MOSI, 4 SCK (Type 2 SPI); 7 ~LDAC; 9/10 SCL/SDA (I2C)",
            "~LDAC pulled DOWN: SPI writes latch at ~CS rise by default (see note)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    mcp4725 = sch.use_symbol("Analog_DAC", "MCP4725xxx-xCH")
    mcp4822 = sch.use_symbol("Analog_DAC", "MCP4822")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")
    sch.use_symbol("Connector_Generic", "Conn_01x04")

    sch.text("DUAL WAVEFORM DAC: MCP4725 (I2C) + MCP4822 (SPI)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Two DAC idioms side by side on one plug. MCP4725: 12-bit, VDD-referenced (0..3.3 V),\n"
        "I2C up to 3.4 MHz, EEPROM power-up value - the 'set a voltage' idiom. MCP4822: dual\n"
        "12-bit, SPI 20 MHz, INTERNAL 2.048 V reference - the streaming-waveform idiom (DDS\n"
        "phase accumulator + sine ROM in fabric). NOTE: MCP4822 gain=2x commands aim at\n"
        "4.096 V full scale but VDD=3.3 V clips the output near ~3.2 V; use gain=1x\n"
        "(2.048 V FS) for clean waveforms.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "HYBRID PMOD MAP - THIS BOARD IS BOTH SPI AND I2C.\n"
        "Top row pins 1/2/4 are a standard Type 2 SPI port (MCP4822); pins 9/10 carry\n"
        "SCL/SDA in the SAME positions every AruviX I2C module uses for its bus repeat,\n"
        "so I2C chaining conventions still hold. Pin 7 = ~LDAC (optional, see below).",
        20, 56, 1.4, "map-note", True,
    )

    sch.pmod_plug("J1", 45.72, 90, {
        1: "CS_N",
        2: "MOSI",
        3: None,
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "LDAC_N",
        8: None,
        9: "SCL",
        10: "SDA",
        11: "GND",
        12: "3V3",
    })

    # MCP4725 - I2C single DAC.
    u1x, u1y = 120.0, 60.0
    sch.component(
        mcp4725, "U1", "MCP4725A0", SOT236, MCP4725_DATASHEET,
        "12-bit DAC with EEPROM, I2C, VDD-referenced rail-to-rail output",
        ["1", "2", "3", "4", "5", "6"], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP4725A0T-E/CH"},
    )
    sch.label("SCL", u1x - 10.16, u1y - 2.54, "u1/scl", 180)
    sch.label("SDA", u1x - 10.16, u1y, "u1/sda", 180)
    sch.label("A0", u1x - 10.16, u1y + 2.54, "u1/a0", 180)
    sch.label("DAC_I2C", u1x + 10.16, u1y, "u1/vout")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("GND", u1x, u1y + 7.62, "u1/vss")

    # MCP4822 - SPI dual DAC.
    u2x, u2y = 120.0, 100.0
    sch.component(
        mcp4822, "U2", "MCP4822", SOIC8, MCP4822_DATASHEET,
        "Dual 12-bit DAC, SPI, internal 2.048 V reference, 1x/2x gain",
        [str(p) for p in range(1, 9)], u2x, u2y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP4822-E/SN"},
    )
    sch.label("SCK", u2x - 12.7, u2y - 2.54, "u2/sck", 180)
    sch.label("MOSI", u2x - 12.7, u2y + 2.54, "u2/sdi", 180)
    sch.label("LDAC_N", u2x - 12.7, u2y, "u2/ldac", 180)
    sch.label("CS_N", u2x - 12.7, u2y + 5.08, "u2/cs", 180)
    sch.label("DAC_A", u2x + 12.7, u2y - 2.54, "u2/va")
    sch.label("DAC_B", u2x + 12.7, u2y + 5.08, "u2/vb")
    sch.label("3V3", u2x, u2y - 10.16, "u2/vdd")
    sch.label("GND", u2x, u2y + 12.7, "u2/vss")

    # Output header through 100R series each (line rule: module-driven lines).
    j2x, j2y = 185.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "DAC OUT", HDR4, "",
        "Waveform outputs: 1 OUT_I2C (MCP4725), 2 OUT_A, 3 OUT_B (MCP4822), 4 GND",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin header"},
    )
    sch.label("OUT_I2C", j2x - 5.08, j2y - 2.54, "j2/i2c", 180)
    sch.label("OUT_A", j2x - 5.08, j2y, "j2/a", 180)
    sch.label("OUT_B", j2x - 5.08, j2y + 2.54, "j2/b", 180)
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd", 180)

    sch.text("SERIES RESISTORS, PULL-UPS/DOWN, ADDRESS, DECOUPLING", 20, 128, 2.5,
             "support-heading", True)
    for i, (src, dst) in enumerate([("DAC_I2C", "OUT_I2C"), ("DAC_A", "OUT_A"),
                                    ("DAC_B", "OUT_B")]):
        sch.passive(
            "Device:R", f"R{i + 1}", "100R", R0603, 30 + 14 * i, 142, src, dst,
            description=f"Series isolation on {dst} (op-amp output vs cable capacitance + miswire)",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
    sch.passive(
        "Device:R", "R4", "4.7k", R0603, 72, 142, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R5", "4.7k", R0603, 86, 142, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    # ~LDAC pull-DOWN, not up: with ~LDAC held low the MCP4822 output latches
    # are transparent, so every SPI write takes effect at the ~CS rising edge
    # (datasheet section 5.4) - the right default for single-channel streaming
    # and for hosts that leave PMOD pin 7 unconfigured. Drive pin 7 high, load
    # both channels, then pulse it low to update A and B simultaneously.
    sch.passive(
        "Device:R", "R6", "10k", R0603, 100, 142, "LDAC_N", "GND",
        description="~LDAC pull-DOWN: writes latch at ~CS rise by default; host raises then pulses for synchronized A+B update",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 114, 142, "3V3", "GND",
        description="MCP4725 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 128, 142, "3V3", "GND",
        description="MCP4822 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 142, 142, "3V3", "GND",
        description="Module bulk decoupling (DAC output step loads)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    jp1x, jp1y = 165.0, 137.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 165.0, 147.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    jp3x, jp3y = 195.0, 139.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x60/0x61", SJ3, "",
        "MCP4725 address: 1-2 A0 to GND 0x60 (default), 2-3 A0 to VDD 0x61",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("A0", jp3x, jp3y + 3.81, "jp3/common")

    sch.power_flag("#FLG01", "3V3", 220, 142)
    sch.power_flag("#FLG02", "GND", 234, 142)

    sch.text(
        "PMOD PIN MAP (HYBRID: TYPE 2 SPI + I2C ON THE 9/10 BUS-REPEAT POSITIONS)\n"
        "1 ~CS   2 MOSI   3 NC   4 SCK    5 GND   6 3V3\n"
        "7 ~LDAC (optional)   8 NC   9 SCL   10 SDA   11 GND  12 3V3\n"
        "MCP4822 frame: 15 ~A/B, 13 ~GA (1=1x), 12 ~SHDN (1=on), 11..0 data; latches at ~CS rise\n"
        "(~LDAC is pulled low on-module). MCP4725 addr 0x60 (JP3 default) / 0x61.\n"
        "J2: 1 OUT_I2C  2 OUT_A  3 OUT_B  4 GND - each through 100R.",
        20, 172, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#10 dual waveform DAC (MCP4725 I2C + MCP4822 SPI), level L3",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
