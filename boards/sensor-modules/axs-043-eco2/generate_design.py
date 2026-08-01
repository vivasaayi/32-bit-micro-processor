#!/usr/bin/env python3
"""Generate the AXS-043 CCS811 eCO2/TVOC PMOD module design.

Catalog entry #43 (L3, I2C) in boards/sensor-modules/README.md. The catalog
originally named the ENS160 (no stock KiCad assets); this module uses the
CCS811 - the stock-supported eCO2/TVOC metal-oxide gas sensor teaching the
same lesson (baseline management, wake/interrupt handshaking, eCO2 math).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-043-eco2"

CCS811_DATASHEET = "https://cdn.sparkfun.com/assets/2/c/c/6/5/CN04-2019_attachment_CCS811_Datasheet_v1-06.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-043 CCS811 eCO2/TVOC Gas Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #43 - level L3 (I2C protocol FSM)",
            "PMOD Type 6 extended: 1 ~INT, 2 ~WAKE (via JP3), 3 SCL, 4 SDA, 9/10 chain",
            "JP3 default grounds ~WAKE (always awake); JP4 selects 0x5A/0x5B",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    gas = sch.use_symbol("Sensor_Gas", "CCS811")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("CCS811 eCO2 / TVOC GAS SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "ams CCS811 metal-oxide gas sensor: equivalent-CO2 and total-VOC readings over I2C, with\n"
        "baseline save/restore and a data-ready interrupt - a stateful driver lesson beyond raw reads.\n"
        "SUBSTITUTION: the catalog named the ENS160 (no stock KiCad assets); the CCS811 teaches the\n"
        "same eCO2/TVOC lesson. JP1/JP2 carry the 4.7k bus pull-ups; cut when the chain provides them.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "ECO2_INT_N",
        2: "ECO2_WAKE_N",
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

    # CCS811 pin table: 1 ADDR (-10.16,7.62), 2 ~RESET (-10.16,-5.08),
    # 3 ~INT (-10.16,5.08), 4 PWM (10.16,5.08), 5 Sense (10.16,2.54),
    # 6 VDD (0,12.7), 7 ~WAKE (-10.16,-7.62), 8 AUX (10.16,-2.54),
    # 9 SDA (-10.16,2.54), 10 SCL (-10.16,0), 11 GND/EP (0,-12.7).
    u1x, u1y = 120.0, 70.0
    sch.component(
        gas, "U1", "CCS811",
        "Package_LGA:AMS_LGA-10-1EP_2.7x4mm_P0.6mm", CCS811_DATASHEET,
        "Digital eCO2 and TVOC gas sensor, I2C, on-chip MCU with baseline engine",
        [str(pin) for pin in range(1, 12)], u1x, u1y,
        fields={"Manufacturer": "ams (ScioSense)", "MPN": "CCS811B-JOPD500"},
    )
    sch.label("ADDR", u1x - 10.16, u1y - 7.62, "u1/addr", 180)
    sch.label("CCS_INT_N", u1x - 10.16, u1y - 5.08, "u1/int", 180)
    sch.label("SDA", u1x - 10.16, u1y - 2.54, "u1/sda", 180)
    sch.label("SCL", u1x - 10.16, u1y, "u1/scl", 180)
    sch.label("RESET_N", u1x - 10.16, u1y + 5.08, "u1/reset", 180)
    sch.label("WAKE_N", u1x - 10.16, u1y + 7.62, "u1/wake", 180)
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("GND", u1x, u1y + 12.7, "u1/gnd")
    # PWM/Sense drive the optional external NTC network; AUX is a test pin.
    # All three must float in this application per the datasheet.
    sch.no_connect(u1x + 10.16, u1y - 5.08, "u1/pwm")
    sch.no_connect(u1x + 10.16, u1y - 2.54, "u1/sense")
    sch.no_connect(u1x + 10.16, u1y + 2.54, "u1/aux")

    sch.text("DECOUPLING, PULL-UPS, AND OPTIONS", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 44, 120, "3V3", "GND",
        description="Bulk reservoir for the pulsed MOX heater supply",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 58, 120, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R2", "4.7k", R0603, 72, 120, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R3", "10k", R0603, 86, 120, "3V3", "CCS_INT_N",
        description="Pull-up for the open-drain ~INT output",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 100, 120, "CCS_INT_N", "ECO2_INT_N",
        description="Series protection on the sensor-driven ~INT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 114, 120, "3V3", "RESET_N",
        description="~RESET pull-up (on-module only; not routed to the PMOD - use I2C SW_RESET)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    jp1x, jp1y = 132.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 132.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    # ~WAKE: default bridged 1-2 to GND (always awake, simplest bring-up);
    # move to 2-3 to hand ~WAKE to the host on PMOD pin 2.
    jp3x, jp3y = 162.0, 115.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "~WAKE SEL", SJ3, "",
        "~WAKE source: 1-2 GND always awake (default), 2-3 host-driven ECO2_WAKE_N on PMOD pin 2",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/gnd", 180)
    sch.label("ECO2_WAKE_N", jp3x + 5.08, jp3y, "jp3/host")
    sch.label("WAKE_N", jp3x, jp3y + 3.81, "jp3/common")

    # I2C address select, default bridged 1-2 = ADDR low = 0x5A.
    jp4x, jp4y = 162.0, 127.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP4", "ADDR 0x5A/0x5B", SJ3, "",
        "I2C address select: 1-2 ADDR low 0x5A (default), 2-3 ADDR high 0x5B",
        ["1", "2", "3"], jp4x, jp4y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp4x - 5.08, jp4y, "jp4/low", 180)
    sch.label("3V3", jp4x + 5.08, jp4y, "jp4/high")
    sch.label("ADDR", jp4x, jp4y + 3.81, "jp4/common")

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 ~INT   2 ~WAKE (JP3 2-3 only)   3 SCL   4 SDA    5 GND   6 3V3\n"
        "7 NC     8 NC                     9 SCL   10 SDA   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- ~INT is open-drain: 10k pull-up on-module (R3), 100R series (R4) to the host.\n"
        "- ~RESET is pulled up on-module and not routed out; use the I2C SW_RESET mailbox instead.\n"
        "- PWM/Sense (NTC option) and AUX are left floating per the datasheet.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#43 CCS811 eCO2/TVOC, level L3, I2C",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
