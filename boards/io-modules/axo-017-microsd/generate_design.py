#!/usr/bin/env python3
"""Generate the AXO-017 microSD card PMOD module design.

Catalog entry #17 (L4) in boards/io-modules/README.md - the storage keystone
of the standalone-computer path. Hirose DM3AT push-push microSD socket wired
for SPI mode on a PMOD Type 2A plug, with the full set of SD-spec 10k
pull-ups (CMD, DAT0-DAT3) and the card-detect switch on pin 7.

Catalog open decision resolved here: SPI mode ONLY - the 4-bit SD-mode pins
are deliberately not broken out (DAT1/DAT2 terminate in their pull-ups).
Revisit on a rev if a high-speed 4-bit lesson is ever wanted.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-017-microsd"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
DM3AT_DS = "https://www.hirose.com/product/document?clcode=CL0609-0031-9-00&productname=DM3AT-SF-PEJM5&series=DM3&documenttype=Catalog&lang=en"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-017 microSD Card PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #17 - level L4 (SPI-mode SD, FAT, block driver)",
            "PMOD Type 2A: 1 ~CS(DAT3), 2 MOSI(CMD), 3 MISO(DAT0), 4 SCK(CLK), 7 card detect",
            "SPI mode only: DAT1/DAT2 idle high in their pull-ups, not broken out",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sdcard = sch.use_symbol("Connector", "Micro_SD_Card_Det_Hirose_DM3AT")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("microSD CARD (SPI MODE)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The AruviOS storage keystone: SPI-mode SD init, FAT16/32 reading in HDL, then an\n"
        "AruviOS block driver. Hirose DM3AT push-push socket; every SD bus line carries the\n"
        "SD-spec 10k pull-up to 3V3. DAT1/DAT2 are unused in SPI mode but MUST idle high\n"
        "(a floating low would make the card think 4-bit SD mode is in play during init),\n"
        "so they terminate in pull-ups and are deliberately not routed to the PMOD.",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 2A (expanded SPI); pin 7 = card-detect interrupt-class line.
    sch.pmod_plug("J1", 45.72, 75, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "CD",
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Hirose DM3AT microSD socket. Symbol pin connection points (symbol at
    # x,y): pins 1-10 on the left at x-22.86, SHIELD on the right at x+20.32.
    j2x, j2y = 130.0, 75.0
    sch.component(
        sdcard, "J2", "microSD DM3AT",
        "Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",
        DM3AT_DS,
        "Hirose DM3AT-SF-PEJM5 push-push microSD socket with detect switch",
        [str(p) for p in range(1, 11)] + ["SH"], j2x, j2y,
        fields={"Manufacturer": "Hirose", "MPN": "DM3AT-SF-PEJM5"},
    )
    sch.label("SD_DAT2", j2x - 22.86, j2y - 10.16, "j2/dat2", 180)   # pin 1
    sch.label("CS_N", j2x - 22.86, j2y - 7.62, "j2/dat3", 180)       # pin 2 DAT3/CD = SPI ~CS
    sch.label("MOSI", j2x - 22.86, j2y - 5.08, "j2/cmd", 180)        # pin 3 CMD = SPI MOSI
    sch.label("3V3", j2x - 22.86, j2y - 2.54, "j2/vdd", 180)         # pin 4 VDD
    sch.label("SCK", j2x - 22.86, j2y, "j2/clk", 180)                # pin 5 CLK
    sch.label("GND", j2x - 22.86, j2y + 2.54, "j2/vss", 180)         # pin 6 VSS
    sch.label("SD_DAT0", j2x - 22.86, j2y + 5.08, "j2/dat0", 180)    # pin 7 DAT0 = SPI MISO
    sch.label("SD_DAT1", j2x - 22.86, j2y + 7.62, "j2/dat1", 180)    # pin 8
    sch.label("GND", j2x - 22.86, j2y + 10.16, "j2/deta", 180)       # pin 10 DET_A
    sch.label("SD_CD", j2x - 22.86, j2y + 12.7, "j2/detb", 180)      # pin 9 DET_B
    sch.label("GND", j2x + 20.32, j2y + 12.7, "j2/shield")           # SH

    # --- SD-spec pull-ups (10k to 3V3 on every bus line) -----------------------
    sch.text("SD BUS PULL-UPS (SD SPEC: 10k ON CMD AND DAT0-3)", 20, 108, 2.5, "pu-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 122, "3V3", "MOSI",
        description="CMD pull-up (SD spec)", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 122, "3V3", "CS_N",
        description="DAT3/~CS pull-up (SD spec; also keeps the card deselected before FPGA config)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 122, "3V3", "SD_DAT0",
        description="DAT0/MISO pull-up (SD spec)", fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 72, 122, "3V3", "SD_DAT1",
        description="DAT1 pull-up: unused in SPI mode but must idle high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 86, 122, "3V3", "SD_DAT2",
        description="DAT2 pull-up: unused in SPI mode but must idle high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R6", "10k", R0603, 100, 122, "3V3", "SD_CD",
        description="Card-detect pull-up: switch to GND closes on insertion, so CD reads LOW = card present",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    # Card-driven lines pass 100R series resistors per the line rule.
    sch.passive(
        "Device:R", "R7", "100R", R0603, 114, 122, "SD_DAT0", "MISO",
        description="Series protection on the card-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R8", "100R", R0603, 128, 122, "SD_CD", "CD",
        description="Series protection on the module-driven card-detect line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    sch.text("DECOUPLING", 20, 140, 2.5, "decoup-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 154, "3V3", "GND",
        description="Card VDD high-frequency decoupling at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 44, 154, "3V3", "GND",
        description="Bulk reservoir for card write-burst current (cards pulse tens of mA)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 66, 154)
    sch.power_flag("#FLG02", "GND", 80, 154)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS (DAT3)   2 MOSI (CMD)   3 MISO (DAT0)   4 SCK (CLK)   5 GND   6 3V3\n"
        "7 CD (LOW = card present)     8 NC   9 NC     10 NC         11 GND  12 3V3\n"
        "Init at 100-400 kHz with >= 74 clocks CS high, CMD0 -> CMD8 -> ACMD41; then up to 25 MHz.",
        20, 172, 1.15, "pinmap", True,
    )
    sch.text(
        "NOTES\n"
        "- HDL: sd_spi core (init FSM + block read/write) then fat_reader; AruviOS block driver on top.\n"
        "- SPI-mode only by design (catalog open decision resolved): 4-bit SD mode needs tighter\n"
        "  timing and licensing-grade controllers - out of scope for a PMOD lesson; revisit on a rev.\n"
        "- 3.3 V is the native SD interface voltage: no level shifting anywhere.",
        20, 192, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#17 microSD card, level L4, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
