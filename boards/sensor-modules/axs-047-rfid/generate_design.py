#!/usr/bin/env python3
"""Generate the AXS-047 RC522 RFID carrier PMOD module design.

Catalog entry #47 (L3, SPI) in boards/sensor-modules/README.md. Carrier for
the ubiquitous MFRC522 "RC522 blue board" 13.56 MHz RFID/NFC breakout on a
1x8 socket. The breakout is 3.3 V throughout.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-047-rfid"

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
        title="AXS-047 RC522 RFID Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #47 - level L3 (SPI register map + ISO14443A)",
            "Carrier socket for the common MFRC522 blue breakout (3.3 V only)",
            "MISO and IRQ are module-driven: series 100R; RST_N pulled up on-module",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x08")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("RC522 RFID CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "13.56 MHz RFID/NFC reader (MFRC522). Lessons: a real SPI register map (FIFO, IRQ,\n"
        "CRC coprocessor), then the ISO14443A anticollision dance to read MIFARE UIDs.\n"
        "WARNING: J2 follows the common blue-board order SDA(SS) / SCK / MOSI / MISO / IRQ /\n"
        "GND / RST / 3.3V - clones differ, verify your breakout's silkscreen before fitting.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2A (expanded SPI): IRQ on pin 7, RESET on pin 8.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: "MOSI",
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: "RFID_IRQ",
        8: "RST_N",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # RC522 blue-board socket: SDA(SS), SCK, MOSI, MISO, IRQ, GND, RST, 3.3V.
    j2x, j2y = 125.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x08", "J2", "RC522 SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "",
        "Socket for the common RC522 breakout: 1 SDA/SS, 2 SCK, 3 MOSI, 4 MISO, 5 IRQ, 6 GND, 7 RST, 8 3.3V",
        [str(pin) for pin in range(1, 9)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x8 pin socket 2.54 mm",
            "PlugIn": "MFRC522 blue breakout (3.3 V, SPI mode)",
        },
    )
    sch.label("CS_N", j2x - 5.08, j2y - 7.62, "j2/ss", 180)
    sch.label("SCK", j2x - 5.08, j2y - 5.08, "j2/sck", 180)
    sch.label("MOSI", j2x - 5.08, j2y - 2.54, "j2/mosi", 180)
    sch.label("RC522_MISO", j2x - 5.08, j2y, "j2/miso", 180)
    sch.label("RC522_IRQ", j2x - 5.08, j2y + 2.54, "j2/irq", 180)
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd", 180)
    sch.label("RST_N", j2x - 5.08, j2y + 7.62, "j2/rst", 180)
    sch.label("3V3", j2x - 5.08, j2y + 10.16, "j2/vcc", 180)

    sch.text("LINE CONDITIONING, PULL-UP, AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "RC522_MISO", "MISO",
        description="Series protection on the module-driven MISO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 120, "RC522_IRQ", "RFID_IRQ",
        description="Series protection on the module-driven IRQ line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 120, "3V3", "RST_N",
        description="RST_N pull-up: reader out of reset until the host drives it low",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 72, 120, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 86, 120, "3V3", "GND",
        description="RF transmit-burst bulk reservoir at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 120)
    sch.power_flag("#FLG02", "GND", 118, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 2A EXPANDED SPI)\n"
        "1 ~CS (SS)   2 MOSI   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 RFID_IRQ   8 RST_N  9 NC     10 NC   11 GND  12 3V3\n"
        "SPI mode 0, SCK up to 10 MHz. The blue board straps the MFRC522 for SPI\n"
        "(I2C/UART pads tied); SDA doubles as the SPI ~SS pin.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#47 RC522 RFID carrier, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
