#!/usr/bin/env python3
"""Generate the AXO-018 DS3231 RTC + coin cell PMOD module design.

Catalog entry #18 (L3, I2C) in boards/io-modules/README.md. Battery-backed
real-time clock: BCD registers, alarms, and state that survives power-off.

Part note: the stock symbol/orderable part is the DS3231MZ (SOIC-8, MEMS
resonator, +/-5 ppm). The catalog said "DS3231 (TCXO)"; the SO-16W TCXO
variant has no stock KiCad symbol, so the MZ is a documented substitution -
same registers, same I2C address 0x68, +/-5 ppm instead of +/-2 ppm.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-018-rtc"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
DS3231_DS = "https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231M.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-018 DS3231 RTC + Coin Cell PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #18 - level L3 (I2C, BCD, alarms, battery backup)",
            "PMOD Type 6 extended: 1 ~INT, 2 32kHz, 3 SCL, 4 SDA, 9/10 SCL/SDA chain",
            "DS3231MZ (MEMS +/-5 ppm) substituted for the catalog's TCXO variant - documented",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    rtc = sch.use_symbol("Timer_RTC", "DS3231MZ")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "Battery_Cell")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")

    sch.text("DS3231 REAL-TIME CLOCK + COIN CELL", 20, 18, 2.5, "heading", True)
    sch.text(
        "Battery-backed timekeeping: BCD date/time registers, two alarms on ~INT, and an\n"
        "optional 32.768 kHz output for frequency-measurement lessons. I2C address is FIXED\n"
        "at 0x68 (no address pins). CR2032 backup keeps time for years; the DS3231 swaps to\n"
        "VBAT automatically when VCC drops.\n"
        "PART NOTE: DS3231MZ+TRL = MEMS resonator, +/-5 ppm (catalog said TCXO +/-2 ppm; the\n"
        "SO-16W TCXO part has no stock KiCad symbol - documented substitution, same registers).",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 6 extended (I2C), bus repeated on 9/10 for daisy chaining.
    sch.pmod_plug("J1", 45.72, 78, {
        1: "RTC_INT_N",
        2: "CLK32K",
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

    # DS3231MZ. Pin connect points (symbol at x,y): SCL/SDA left, 32KHZ and
    # ~INT/SQW right, VCC/VBAT top, GND bottom, ~RST lower-left.
    u1x, u1y = 130.0, 78.0
    sch.component(
        rtc, "U1", "DS3231MZ",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        DS3231_DS,
        "I2C RTC, MEMS resonator +/-5 ppm, battery backup, 2 alarms, addr 0x68",
        [str(p) for p in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "DS3231MZ+TRL"},
    )
    sch.label("CLK32K_OC", u1x + 12.7, u1y - 5.08, "u1/32k")          # pin 1, open collector
    sch.label("3V3", u1x, u1y - 10.16, "u1/vcc")                      # pin 2
    sch.label("RTC_INT_OC", u1x + 12.7, u1y + 2.54, "u1/int")         # pin 3, open collector
    sch.no_connect(u1x - 12.7, u1y + 5.08, "u1/rst")                  # pin 4 ~RST: internal 50k pull-up, unused
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")                      # pin 5
    sch.label("VBAT", u1x - 2.54, u1y - 10.16, "u1/vbat")             # pin 6
    sch.label("SDA", u1x - 12.7, u1y - 2.54, "u1/sda", 180)           # pin 7
    sch.label("SCL", u1x - 12.7, u1y - 5.08, "u1/scl", 180)           # pin 8

    # Backup cell: CR2032 in a Keystone 3034 SMD holder.
    bt1x, bt1y = 170.0, 78.0
    sch.component(
        "Device:Battery_Cell", "BT1", "CR2032",
        "Battery:BatteryHolder_Keystone_3034_1x20mm",
        "https://www.keyelco.com/userAssets/file/M65p22.pdf",
        "CR2032 backup cell in Keystone 3034 SMD 20 mm coin-cell holder",
        ["1", "2"], bt1x, bt1y,
        fields={"Manufacturer": "Keystone", "MPN": "3034",
                "Note": "Cell (CR2032) ordered separately; holder only on the BOM"},
    )
    sch.label("VBAT", bt1x, bt1y - 5.08, "bt1/pos")
    sch.label("GND", bt1x, bt1y + 2.54, "bt1/neg")

    # --- support components -----------------------------------------------------
    sch.text("PULL-UPS, JUMPERS, AND DECOUPLING", 20, 108, 2.5, "support-heading", True)

    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 122, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 44, 122, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 58, 122, "3V3", "RTC_INT_OC",
        description="Pull-up for the open-drain ~INT/SQW output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 122, "RTC_INT_OC", "RTC_INT_N",
        description="Series protection on the module-driven ~INT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 86, 122, "3V3", "CLK32K_OC",
        description="Pull-up for the open-drain 32 kHz output (verified open collector in the symbol/datasheet)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R6", "100R", R0603, 100, 122, "CLK32K_OC", "CLK32K",
        description="Series protection on the module-driven 32 kHz line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 114, 122, "3V3", "GND",
        description="VCC decoupling at U1",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 128, 122, "VBAT", "GND",
        description="VBAT decoupling per DS3231 datasheet (0.1 uF close to pin 6)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    # Pull-up disconnect jumpers, bridged by default.
    jp1x, jp1y = 150.0, 118.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 150.0, 128.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # ERC source markers: PMOD host rails + the battery-driven VBAT net.
    sch.power_flag("#FLG01", "3V3", 30, 142)
    sch.power_flag("#FLG02", "GND", 44, 142)
    sch.power_flag("#FLG03", "VBAT", 58, 142)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED I2C)\n"
        "1 ~INT (RTC_INT_N)   2 32kHz (CLK32K)   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC                 8 NC               9 SCL   10 SDA   11 GND  12 3V3\n"
        "I2C address fixed 0x68. Both module-driven lines are open-drain with 10k pull-ups.",
        20, 158, 1.15, "pinmap", True,
    )
    sch.text(
        "NOTES\n"
        "- ~RST (pin 4) is a pushbutton-reset input/output with an internal 50k pull-up;\n"
        "  unused here and left open per datasheet.\n"
        "- 32 kHz output runs on VBAT too - enable bit EN32kHz; a scope on pin 2 shows the\n"
        "  clock ticking with the module unplugged from the host.\n"
        "- Lessons: BCD arithmetic, alarm interrupts, aging-offset trims, battery handover.",
        20, 178, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#18 DS3231 RTC + coin cell, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
