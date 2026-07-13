#!/usr/bin/env python3
"""Generate the AXO-005 LCD1602 character LCD PMOD module design.

Catalog entry #5 (L3, parallel 4-bit) in boards/io-modules/README.md. A
WC1602A (HD44780-class 16x2) running at 5 V from an external screw terminal.
Host 3.3 V signals are NOT legal HD44780 inputs (VIH = 0.7*VDD = 3.5 V), so
RS/E/D4-D7 are buffered through a 74AHCT541 (TTL-threshold inputs, 5 V out).
R/W is tied to GND: write-only, so no 5 V ever drives back toward the host.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-005-lcd1602"

AHCT541_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74ahct541.pdf"
WC1602A_DATASHEET = "https://www.winstar.com.tw/products/character-lcd-display-module/wc1602a.html"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOIC20W = "Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm"
TC33X = "Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

# Buffered signals in 74AHCT541 channel order A0..A5 -> Y0..Y5.
SIGNALS = ["RS", "E", "D4", "D5", "D6", "D7"]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-005 LCD1602 Character LCD PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #5 - level L3 (HD44780 4-bit protocol)",
            "LCD runs at 5 V from J2; HD44780 VIH=3.5 V, so RS/E/D4-D7 via 74AHCT541",
            "R/W tied to GND: write-only, nothing 5 V can drive back to the host",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    lcd = sch.use_symbol("Display_Character", "WC1602A")
    ahct541 = sch.use_symbol("74xx", "74AHCT541")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Connector_Generic", "Conn_01x02")

    sch.text("LCD1602 CHARACTER LCD (HD44780, 4-BIT MODE)", 20, 18, 2.5, "heading", True)
    sch.text(
        "The classic character LCD, driven the honest way: an HDL FSM generating the HD44780\n"
        "init dance (function set 3x, then 4-bit mode) and busy-free timed writes. WRITE-ONLY\n"
        "on purpose: R/W is grounded because a read would drive 5 V logic back at the host -\n"
        "there is no return level shifter, so the busy flag is replaced by worst-case delays\n"
        "(the datasheet numbers ARE the lesson). D0-D3 are grounded (unused in 4-bit mode,\n"
        "always inputs since R/W=GND).",
        20, 34, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: EXTERNAL 5 V ON J2 REQUIRED. LCD logic + backlight run from J2\n"
        "(backlight alone is ~120 mA - beyond the PMOD budget). J2 GND is common with\n"
        "the PMOD ground. Never feed 5 V into any PMOD pin.",
        20, 58, 1.4, "5v-warning", True,
    )

    # PMOD (GPIO-style parallel map).
    sch.pmod_plug("J1", 45.72, 85, {
        1: "RS",
        2: "E",
        3: "D4",
        4: "D5",
        5: "GND",
        6: "3V3",
        7: "D6",
        8: "D7",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # External 5 V entry.
    j2x, j2y = 40.0, 110.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "EXT 5V IN", MKDS2,
        "", "External 5 V for LCD logic and backlight: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j2x - 5.08, j2y, "j2/5v", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # 74AHCT541 level shifter: A0-A5 = RS/E/D4-D7, A6/A7 grounded, Y6/Y7 open.
    u2x, u2y = 85.0, 145.0
    sch.component(
        ahct541, "U2", "74AHCT541", SOIC20W, AHCT541_DATASHEET,
        "Octal 3-state buffer, TTL-threshold inputs (3.3 V -> 5 V level shift)",
        [str(p) for p in range(1, 21)], u2x, u2y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT541DW"},
    )
    for ch, name in enumerate(SIGNALS):
        py = 12.7 - 2.54 * ch
        sch.label(name, u2x - 12.7, u2y - py, f"u2/a{ch}", 180)
        sch.label(f"{name}_5V", u2x + 12.7, u2y - py, f"u2/y{ch}")
    sch.label("GND", u2x - 12.7, u2y + 2.54, "u2/a6", 180)
    sch.label("GND", u2x - 12.7, u2y + 5.08, "u2/a7", 180)
    sch.no_connect(u2x + 12.7, u2y + 2.54, "u2/y6")
    sch.no_connect(u2x + 12.7, u2y + 5.08, "u2/y7")
    sch.label("GND", u2x - 12.7, u2y + 10.16, "u2/g1", 180)
    sch.label("GND", u2x - 12.7, u2y + 12.7, "u2/g2", 180)
    sch.label("EXT_5V", u2x, u2y - 20.32, "u2/vcc")
    sch.label("GND", u2x, u2y + 20.32, "u2/gnd")

    # WC1602A LCD.
    u1x, u1y = 170.0, 90.0
    sch.component(
        lcd, "U1", "WC1602A", "Display:WC1602A", WC1602A_DATASHEET,
        "16x2 character LCD module, HD44780-class controller, 5 V logic",
        [str(p) for p in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "Winstar", "MPN": "TBD: WC1602A0-SFH-NT or stocked WC1602A variant"},
    )
    sch.label("GND", u1x, u1y + 20.32, "u1/vss")
    sch.label("EXT_5V", u1x, u1y - 20.32, "u1/vdd")
    sch.label("VO", u1x + 10.16, u1y - 15.24, "u1/vo")
    sch.label("RS_5V", u1x - 10.16, u1y - 10.16, "u1/rs", 180)
    sch.label("GND", u1x - 10.16, u1y - 12.7, "u1/rw", 180)  # R/W: write-only
    sch.label("E_5V", u1x - 10.16, u1y - 15.24, "u1/e", 180)
    for i in range(4):  # D0-D3 grounded (4-bit mode, R/W=GND keeps them inputs)
        sch.label("GND", u1x - 10.16, u1y - 2.54 + 2.54 * i, f"u1/d{i}", 180)
    for i, name in enumerate(["D4", "D5", "D6", "D7"]):
        sch.label(f"{name}_5V", u1x - 10.16, u1y + 7.62 + 2.54 * i, f"u1/{name.lower()}", 180)
    sch.label("BL_A", u1x + 10.16, u1y - 7.62, "u1/led-plus")
    sch.label("GND", u1x + 10.16, u1y - 5.08, "u1/led-minus")

    # Contrast: 10k trimmer across 5V/GND, wiper to VO.
    sch.text("CONTRAST AND BACKLIGHT", 200, 58, 2.5, "contrast-heading", True)
    rv1x, rv1y = 215.0, 75.0
    sch.component(
        "Device:R_Potentiometer", "RV1", "10k", TC33X,
        "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf",
        "Contrast trimmer: ends across EXT_5V/GND, wiper to VO",
        ["1", "2", "3"], rv1x, rv1y,
        fields={"Manufacturer": "Bourns", "MPN": "TC33X-2-103E"},
    )
    sch.label("EXT_5V", rv1x, rv1y - 3.81, "rv1/top")
    sch.label("GND", rv1x, rv1y + 3.81, "rv1/bottom")
    sch.label("VO", rv1x + 3.81, rv1y, "rv1/wiper")

    # Backlight: WC1602A LED backlight ~4.2 V @ 120 mA typ from 5 V:
    # R = (5.0 - 4.2) / 0.12 = 6.7 -> 6.8R; P = 0.8 V * 0.12 A = ~0.1 W -> 1206.
    jp1x, jp1y = 215.0, 95.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "BACKLIGHT", SJ2, "",
        "Backlight enable, bridged by default; cut to kill the backlight (saves ~120 mA)",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("EXT_5V", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("BL_R", jp1x + 5.08, jp1y, "jp1/b")
    sch.passive(
        "Device:R", "R1", "6.8R", R1206, 235, 95, "BL_R", "BL_A",
        description="Backlight ballast: (5.0-4.2 V)/120 mA = 6.7 -> 6.8R, ~0.1 W (1206, 0.25 W)",
        fields=resistor_fields("RC1206FR-076R8L"),
    )

    # Decoupling.
    sch.text("DECOUPLING", 20, 178, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 192, "EXT_5V", "GND",
        description="74AHCT541 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 192, "EXT_5V", "GND",
        description="LCD VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 58, 192, "EXT_5V", "GND",
        description="Bulk reservoir on the external 5 V feed (backlight step load)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 76, 192)
    sch.power_flag("#FLG02", "GND", 90, 192)
    sch.power_flag("#FLG03", "EXT_5V", 104, 192)
    # BL_A sits between ballast resistor and the LED(+) power_in pin: mark it
    # as sourced so ERC sees the backlight feed as driven.
    sch.power_flag("#FLG04", "BL_A", 118, 192)

    sch.text(
        "PMOD PIN MAP (GPIO PARALLEL, HOST VIEWPOINT - ALL HOST-DRIVEN)\n"
        "1 RS   2 E   3 D4   4 D5   5 GND   6 3V3\n"
        "7 D6   8 D7  9 NC   10 NC  11 GND  12 3V3\n"
        "4-bit interface: two E-strobed nibbles per byte, high nibble first.\n"
        "No busy-flag read (write-only): use datasheet worst-case delays\n"
        "(>1.52 ms clear/home, >37 us other commands and data).",
        20, 214, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#5 LCD1602 character LCD, level L3, parallel 4-bit",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
