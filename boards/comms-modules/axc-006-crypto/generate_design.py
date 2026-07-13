#!/usr/bin/env python3
"""Generate the AXC-006 ATECC608B crypto element PMOD module design.

Catalog entry #6 (L3, I2C) in boards/comms-modules/README.md. Secure boot,
signing, and authenticated telemetry lessons; pairs with AXC-001..004 for
the security mini-curriculum.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axc-006-crypto"

ATECC_DATASHEET = (
    "https://ww1.microchip.com/downloads/aemDocuments/documents/SCBU/"
    "ProductDocuments/DataSheets/ATECC608B-CryptoAuthentication-Device-Summary-Data-Sheet-DS40002239.pdf"
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXC-006 ATECC608B Crypto Element PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX comms line - catalog #6 - level L3 (I2C, secure element)",
            "PMOD Type 6 extended: 3 SCL, 4 SDA, bus repeated on 9/10 for chaining",
            "I2C address: 8-bit write 0xC0 = 7-bit 0x60 (factory default)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    atecc = sch.use_symbol("Security", "ATECC608B-SSHDA")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("ATECC608B CRYPTO ELEMENT (SECURE BOOT / SIGNING)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Hardware ECC P-256 keys that never leave the die: sign telemetry before AXC-003\n"
        "publishes it, verify AruviOS boot images, authenticate radio peers on AXC-001..004.\n"
        "ADDRESS CONVENTION: the datasheet's 0xC0 is the 8-bit write address; as a 7-bit\n"
        "address (the convention AruviOS drivers use) the device answers at 0x60.\n"
        "WAKE QUIRK: the part sleeps hard - drive SDA low for >60 us (tWLO), release, wait\n"
        "1.5 ms (tWHI), then poll; a plain START at 100 kHz does NOT wake it reliably.",
        20, 30, 1.25, "heading-note",
    )

    # --- PMOD (Type 6 extended) ---------------------------------------------
    sch.pmod_plug("J1", 45.72, 80, {
        1: None,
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

    # --- secure element ---------------------------------------------------------
    u1x, u1y = 130.0, 80.0
    sch.component(
        atecc, "U1", "ATECC608B-SSHDA-T", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        ATECC_DATASHEET,
        "CryptoAuthentication secure element, ECC P-256, I2C, SOIC-8",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "ATECC608B-SSHDA-T"},
    )
    sch.label("3V3", u1x, u1y - 7.62, "u1/vcc")
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")
    sch.label("SDA", u1x + 7.62, u1y - 2.54, "u1/sda")
    sch.label("SCL", u1x + 7.62, u1y + 2.54, "u1/scl")

    # --- pull-ups and decoupling ---------------------------------------------------
    sch.text("PULL-UPS AND DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 125, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 125, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    jp1x, jp1y = 64.0, 120.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 64.0, 130.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 84, 125, "3V3", "GND",
        description="U1 decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 102, 125)
    sch.power_flag("#FLG02", "GND", 116, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED I2C)\n"
        "1 NC   2 NC   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA   11 GND  12 3V3\n"
        "7-bit address 0x60 (8-bit write 0xC0), 100 kHz-1 MHz. Wake: SDA low >60 us.\n"
        "JP1/JP2 carry the 4.7k pull-ups; cut when another chained module provides them.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXC_CATALOG": "#6 ATECC608B crypto element, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
