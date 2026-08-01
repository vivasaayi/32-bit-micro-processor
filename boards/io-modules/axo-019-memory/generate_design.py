#!/usr/bin/env python3
"""Generate the AXO-019 memory sampler PMOD module design.

Catalog entry #19 (L3) in boards/io-modules/README.md. Two non-volatile
memories on one PMOD to contrast the technologies:

- 24LC256 I2C EEPROM (byte-writable, 32 KB) on the I2C bus-repeat pins 9/10
- W25Q128JVS SPI NOR flash (page-program / sector-erase, 16 MB) on Type 2
  SPI pins 1-4 - the same flash family the ECP5 host boots from.

Hybrid pin map like the axo-010 DAC board: SPI on 1/2/3/4, I2C on 9/10 (the
line's bus-repeat positions).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-019-memory"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
EEPROM_DS = "https://ww1.microchip.com/downloads/en/DeviceDoc/24AA256-24LC256-24FC256-Data-Sheet-20001203X.pdf"
FLASH_DS = "https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-019 Memory Sampler PMOD Module (EEPROM + NOR Flash)",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #19 - level L3 (I2C EEPROM vs SPI NOR flash)",
            "Hybrid map: SPI flash on PMOD 1-4 (Type 2), I2C EEPROM on 9/10 (bus-repeat)",
            "24LC256 addr 0x50 (JP3 A0 strap for 0x51); W25Q128 = ECP5 boot-flash family",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    eeprom = sch.use_symbol("Memory_EEPROM", "24LC256")
    flash = sch.use_symbol("Memory_Flash", "W25Q128JVS")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("MEMORY SAMPLER: I2C EEPROM + SPI NOR FLASH", 20, 18, 2.5, "heading", True)
    sch.text(
        "One board, two non-volatile technologies, both protocols:\n"
        "- 24LC256 EEPROM: byte-writable (any single byte, ~5 ms), 64-byte pages, 32 KB, I2C.\n"
        "- W25Q128JV NOR flash: program 1->0 only, page-program 256 B, erase whole 4 KB sectors\n"
        "  back to 1, 16 MB, SPI - exactly the flash family the ECP5 host boots from.\n"
        "The contrast (byte rewrite vs program/erase asymmetry) IS the lesson.",
        20, 30, 1.25, "heading-note",
    )

    # Hybrid pin map: Type 2 SPI on the top row, I2C on the bus-repeat 9/10.
    sch.pmod_plug("J1", 45.72, 78, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: "SCL",
        10: "SDA",
        11: "GND",
        12: "3V3",
    })

    # 24LC256 I2C EEPROM. Pins (symbol at x,y): A0/A1/A2 left, SDA/SCL/WP
    # right, VCC top, GND bottom.
    u1x, u1y = 125.0, 70.0
    sch.component(
        eeprom, "U1", "24LC256",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        EEPROM_DS,
        "32 KB I2C EEPROM, byte/page writable, addr 0x50/0x51 via A0",
        [str(p) for p in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "24LC256-I/SN"},
    )
    sch.label("EE_A0", u1x - 10.16, u1y - 2.54, "u1/a0", 180)
    sch.label("GND", u1x - 10.16, u1y, "u1/a1", 180)
    sch.label("GND", u1x - 10.16, u1y + 2.54, "u1/a2", 180)
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("SDA", u1x + 10.16, u1y - 2.54, "u1/sda")
    sch.label("SCL", u1x + 10.16, u1y, "u1/scl")
    sch.label("EE_WP", u1x + 10.16, u1y + 2.54, "u1/wp")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vcc")

    # W25Q128JVS SPI NOR flash. All signal pins on the left; VCC top, GND
    # bottom. SOIC-8 208 mil = the symbol's default SOIC-8_5.3x5.3mm.
    u2x, u2y = 170.0, 70.0
    sch.component(
        flash, "U2", "W25Q128JVS",
        "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
        FLASH_DS,
        "128 Mbit (16 MB) SPI NOR flash, 208-mil SOIC-8, ECP5 boot-flash family",
        [str(p) for p in range(1, 9)], u2x, u2y,
        fields={"Manufacturer": "Winbond", "MPN": "W25Q128JVSIQ"},
    )
    sch.label("CS_N", u2x - 10.16, u2y - 7.62, "u2/cs", 180)
    sch.label("SCK", u2x - 10.16, u2y - 5.08, "u2/clk", 180)
    sch.label("MOSI", u2x - 10.16, u2y - 2.54, "u2/di", 180)
    sch.label("FLASH_DO", u2x - 10.16, u2y, "u2/do", 180)
    sch.label("FLASH_WP_N", u2x - 10.16, u2y + 2.54, "u2/wp", 180)
    sch.label("FLASH_HOLD_N", u2x - 10.16, u2y + 5.08, "u2/hold", 180)
    sch.label("3V3", u2x, u2y - 12.7, "u2/vcc")
    sch.label("GND", u2x, u2y + 12.7, "u2/gnd")

    # --- support components -----------------------------------------------------
    sch.text("PULL-UPS, STRAPS, AND DECOUPLING", 20, 108, 2.5, "support-heading", True)

    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 122, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 122, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 58, 122, "FLASH_DO", "MISO",
        description="Series protection on the flash-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 122, "3V3", "FLASH_WP_N",
        description="~WP pull-up: status-register writes allowed; IO2 idle high for future quad use",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 86, 122, "3V3", "FLASH_HOLD_N",
        description="~HOLD pull-up so a floating host cannot pause the flash mid-transfer",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R6", "10k", R0603, 100, 122, "3V3", "CS_N",
        description="~CS idle pull-up so the flash stays deselected before FPGA config",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 114, 122, "3V3", "GND",
        description="U1 EEPROM decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 128, 122, "3V3", "GND",
        description="U2 flash decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 142, 122, "3V3", "GND",
        description="Bulk reservoir for flash program/erase current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    # I2C pull-up disconnect jumpers, bridged by default.
    jp1x, jp1y = 160.0, 118.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 160.0, 128.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # EEPROM A0 address strap: default bridged 1-2 = GND = 0x50.
    jp3x, jp3y = 185.0, 118.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "A0 0x50/0x51", SJ3, "",
        "EEPROM address: 1-2 A0 low 0x50 (default), 2-3 A0 high 0x51 (A1/A2 tied low)",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("EE_A0", jp3x, jp3y + 3.81, "jp3/common")

    # EEPROM write-protect strap: default bridged 1-2 = GND = writable.
    jp4x, jp4y = 185.0, 128.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP4", "WP OFF/ON", SJ3, "",
        "EEPROM write protect: 1-2 WP low = writable (default), 2-3 WP high = write-protected",
        ["1", "2", "3"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp4x - 5.08, jp4y, "jp4/low", 180)
    sch.label("3V3", jp4x + 5.08, jp4y, "jp4/high")
    sch.label("EE_WP", jp4x, jp4y + 3.81, "jp4/common")

    sch.power_flag("#FLG01", "3V3", 30, 142)
    sch.power_flag("#FLG02", "GND", 44, 142)

    sch.text(
        "PMOD PIN MAP (HYBRID: TYPE 2 SPI + I2C ON THE BUS-REPEAT PINS)\n"
        "1 ~CS   2 MOSI (DI)   3 MISO (DO)   4 SCK    5 GND   6 3V3\n"
        "7 NC    8 NC          9 SCL         10 SDA   11 GND  12 3V3\n"
        "Same hybrid map as the axo-010 DAC board: SPI top row, I2C on 9/10.",
        20, 158, 1.15, "pinmap", True,
    )
    sch.text(
        "NOTES\n"
        "- EEPROM: I2C addr 0x50 (JP3 -> 0x51); A1/A2 tied to GND. JP4 default = writable.\n"
        "- Flash: W25Q128JVSIQ, SPI mode 0/3, up to 133 MHz (PMOD wiring will be far slower);\n"
        "  ~WP and ~HOLD pulled high = plain SPI; quad mode not wired on this rev.\n"
        "- Lesson: write a byte to each. The EEPROM just takes it; the flash needs a sector\n"
        "  erase first unless you only clear bits. Then compare write endurance and size.",
        20, 178, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#19 memory sampler (24LC256 + W25Q128), level L3, I2C+SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
