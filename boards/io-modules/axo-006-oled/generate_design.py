#!/usr/bin/env python3
"""Generate the AXO-006 SSD1306 OLED carrier PMOD module design.

Catalog entry #6 (L3, I2C) in boards/io-modules/README.md. Socketed carrier
for the ubiquitous 0.96" SSD1306 128x64 I2C breakout (no stock KiCad assets
for the bare OLED flex, and the breakout is what everyone owns anyway) -
same pattern as sensor modules axs-021/axs-046.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-006-oled"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOCKET4 = "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-006 SSD1306 OLED Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #6 - level L3 (I2C, framebuffer graphics)",
            "Socketed carrier for the common 0.96in SSD1306 I2C breakout, address 0x3C",
            "CHECK BREAKOUT PIN ORDER BEFORE PLUGGING: GND/VCC vs VCC/GND boards exist",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("SSD1306 0.96in OLED CARRIER (I2C)", 20, 18, 2.5, "heading", True)
    sch.text(
        "First graphic framebuffer: 128x64 monochrome, 1 KiB of display RAM the host owns.\n"
        "Natural HDL ladder: init-sequence ROM player -> pixel writes -> full framebuffer\n"
        "with a font ROM (chargen core). Runs from PMOD 3V3: the breakout's onboard charge\n"
        "pump makes the OLED panel voltage; typical draw is 20-30 mA, PMOD-safe.\n"
        "I2C address 0x3C on virtually all 0.96in breakouts (0x3D variant exists - scan first).",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "!!! PIN-ORDER WARNING - READ BEFORE PLUGGING THE BREAKOUT IN !!!\n"
        "J2 is wired 1 GND, 2 VCC, 3 SCL, 4 SDA. The market splits between GND-first\n"
        "and VCC-first breakouts, AND REVERSING POWER KILLS THE MODULE INSTANTLY.\n"
        "Compare the silkscreen on YOUR breakout with the silkscreen next to J2;\n"
        "if the order differs, do not force it - rework or use jumper wires.",
        20, 56, 1.4, "order-warning", True,
    )

    # PMOD Type 6 extended (I2C, bus repeated on 9/10).
    sch.pmod_plug("J1", 45.72, 90, {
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

    # OLED breakout socket.
    j2x, j2y = 120.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "SSD1306 OLED (GND/VCC/SCL/SDA)",
        SOCKET4, "https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf",
        "0.96in SSD1306 I2C breakout socket: 1 GND, 2 VCC(3V3), 3 SCL, 4 SDA - VERIFY ORDER",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x4 2.54 mm pin socket",
            "PlugIn": "0.96in SSD1306 128x64 I2C breakout, address 0x3C",
        },
    )
    sch.label("GND", j2x - 5.08, j2y - 2.54, "j2/gnd", 180)
    sch.label("3V3", j2x - 5.08, j2y, "j2/vcc", 180)
    sch.label("SCL", j2x - 5.08, j2y + 2.54, "j2/scl", 180)
    sch.label("SDA", j2x - 5.08, j2y + 5.08, "j2/sda", 180)

    # Pull-ups behind cuttable jumpers (standard I2C module pattern). Most
    # breakouts carry their own 10k pull-ups; ours in parallel still give a
    # legal bus, and JP1/JP2 let you shed them when chaining.
    sch.text("PULL-UPS AND DECOUPLING", 20, 118, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 132, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 132, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 132, "3V3", "GND",
        description="Decoupling at the OLED socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 132, "3V3", "GND",
        description="Bulk for the breakout's charge-pump switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    jp1x, jp1y = 100.0, 127.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 100.0, 137.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.power_flag("#FLG01", "3V3", 130, 132)
    sch.power_flag("#FLG02", "GND", 144, 132)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 NC   2 NC   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC   8 NC   9 SCL   10 SDA  11 GND  12 3V3\n"
        "SSD1306 I2C address 0x3C (write 0x78). Control byte 0x00 = command,\n"
        "0x40 = data stream. 400 kHz fast mode is fine for full-frame updates.",
        20, 160, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#6 SSD1306 OLED carrier, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
