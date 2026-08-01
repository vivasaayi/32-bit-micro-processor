#!/usr/bin/env python3
"""Generate the AXL-009 GPIO expander lab PMOD module design.

Catalog entry #9 (L3, adapters) in boards/lab-modules/README.md. MCP23017
16-bit I2C GPIO expander: port A drives 8 LEDs (instantly visible outputs),
port B reads 8 tactile buttons on the chip's internal pull-ups - the I2C
register-map lesson (IODIR/GPPU/GPIO/OLAT) with results you can see.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-009-gpio-expander"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SJ2 = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
MCP_DS = "https://ww1.microchip.com/downloads/en/devicedoc/20001952c.pdf"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-009 GPIO Expander Lab PMOD Module (MCP23017)",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #9 - level L3 (I2C register-map lesson)",
            "GPA0-7 -> 330R -> LED (visible outputs); GPB0-7 <- buttons to GND (internal pull-ups)",
            "INTA/INTB open-drain to PMOD 1/2 via 10k pull-up + 100R series",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
        paper="A3",
    )

    mcp = sch.use_symbol("Interface_Expansion", "MCP23017x-x-SS")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "LED")
    sch.use_symbol("Switch", "SW_Push")
    sch.use_symbol("Jumper", "SolderJumper_2_Bridged")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")

    sch.text("GPIO EXPANDER LAB - MCP23017 (16 CHANNELS, LEDS + BUTTONS)", 20, 16, 2.5, "heading", True)
    sch.text(
        "The register-map lesson with instantly visible results: write IODIRA=0x00 and OLATA\n"
        "walks the LED bar; write GPPUB=0xFF (internal ~100k pull-ups) and GPB reads the\n"
        "buttons - active low, no external resistors needed. Configure INTB mirroring/\n"
        "open-drain via IOCON: both INT lines carry on-module 10k pull-ups per the line's\n"
        "open-drain rule. Doubles as pin multiplication for big projects: 16 IO for 2 PMOD pins.",
        20, 28, 1.25, "heading-note",
    )

    # PMOD Type 6 extended: INTA/INTB on 1/2.
    sch.pmod_plug("J1", 45.72, 80, {
        1: "INTA", 2: "INTB", 3: "SCL", 4: "SDA", 5: "GND", 6: "3V3",
        7: None, 8: None, 9: "SCL", 10: "SDA", 11: "GND", 12: "3V3",
    })

    # MCP23017 (SSOP-28).
    u1x, u1y = 130.0, 90.0
    sch.component(
        mcp, "U1", "MCP23017-E/SS", "Package_SO:SSOP-28_5.3x10.2mm_P0.65mm", MCP_DS,
        "16-bit I2C GPIO expander with interrupts, SSOP-28",
        [str(pin) for pin in range(1, 29)], u1x, u1y,
        fields={"Manufacturer": "Microchip", "MPN": "MCP23017-E/SS"},
    )
    sch.label("SCL", u1x - 12.7, u1y - 20.32, "u1/scl", 180)
    sch.label("SDA", u1x - 12.7, u1y - 17.78, "u1/sda", 180)
    sch.label("EXP_INTA", u1x - 12.7, u1y - 5.08, "u1/inta", 180)
    sch.label("EXP_INTB", u1x - 12.7, u1y - 2.54, "u1/intb", 180)
    sch.label("RESET_N", u1x - 12.7, u1y + 2.54, "u1/reset", 180)
    sch.label("ADDR0", u1x - 12.7, u1y + 15.24, "u1/a0", 180)
    sch.label("GND", u1x - 12.7, u1y + 17.78, "u1/a1", 180)
    sch.label("GND", u1x - 12.7, u1y + 20.32, "u1/a2", 180)
    sch.label("3V3", u1x, u1y - 25.4, "u1/vdd")
    sch.label("GND", u1x, u1y + 25.4, "u1/vss")
    for k in range(8):
        sch.label(f"GPA{k}", u1x + 12.7, u1y - 20.32 + 2.54 * k, f"u1/gpa{k}")
        sch.label(f"GPB{k}", u1x + 12.7, u1y + 2.54 + 2.54 * k, f"u1/gpb{k}")

    # Port A: 8x LED with 330R ballast.
    sch.text("PORT A: 8 LEDS (GPA -> 330R -> LED -> GND)", 20, 130, 2.5, "leds-heading", True)
    for k in range(8):
        x = 26 + 15 * k
        sch.passive(
            "Device:R", f"R{k + 1}", "330R", R0603, x, 145, f"GPA{k}", f"LED{k}_A",
            description=f"Ballast for the GPA{k} LED (~5 mA at 3.3 V)",
            fields=resistor_fields("RC0603FR-07330RL"),
        )
        dx, dy = x, 160.0
        sch.component(
            "Device:LED", f"D{k + 1}", "GREEN", LED0603, KINGBRIGHT,
            f"GPA{k} indicator LED", ["1", "2"], dx, dy,
            fields={"Manufacturer": "Kingbright", "MPN": "APT1608SGC"},
        )
        sch.label("GND", dx - 3.81, dy, f"d{k + 1}/k", 180)
        sch.label(f"LED{k}_A", dx + 3.81, dy, f"d{k + 1}/a")

    # Port B: 8x tactile button to GND (internal pull-ups).
    sch.text("PORT B: 8 BUTTONS TO GND (ENABLE GPPUB INTERNAL PULL-UPS)", 20, 175, 2.5, "btn-heading", True)
    for k in range(8):
        x = 28 + 15 * k
        swx, swy = x, 190.0
        sch.component(
            "Switch:SW_Push", f"SW{k + 1}", "SKQG 5.2mm",
            "Button_Switch_SMD:SW_SPST_SKQG_WithoutStem",
            "https://tech.alpsalpine.com/e/products/detail/SKQGABE010/",
            f"GPB{k} tactile button (active low, internal pull-up)", ["1", "2"], swx, swy,
            fields={"Manufacturer": "Alps Alpine", "MPN": "SKQGABE010"},
        )
        sch.label(f"GPB{k}", swx - 5.08, swy, f"sw{k + 1}/a", 180)
        sch.label("GND", swx + 5.08, swy, f"sw{k + 1}/b")

    # I2C, interrupts, reset, address, decoupling.
    sch.text("I2C PULL-UPS, INTERRUPTS, RESET, ADDRESS, DECOUPLING", 20, 205, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R9", "4.7k", R0603, 26, 220, "3V3", "SDA_PU",
        description="I2C SDA pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    sch.passive(
        "Device:R", "R10", "4.7k", R0603, 39, 220, "3V3", "SCL_PU",
        description="I2C SCL pull-up", fields=resistor_fields("RC0603FR-074K7L"),
    )
    jp1x, jp1y = 55.0, 216.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP1", "SDA PULL-UP", SJ2, "",
        "Cut to remove the SDA pull-up when chaining modules", ["1", "2"],
        jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("SDA_PU", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("SDA", jp1x + 5.08, jp1y, "jp1/b")
    jp2x, jp2y = 55.0, 224.0
    sch.component(
        "Jumper:SolderJumper_2_Bridged", "JP2", "SCL PULL-UP", SJ2, "",
        "Cut to remove the SCL pull-up when chaining modules", ["1", "2"],
        jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("SCL_PU", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("SCL", jp2x + 5.08, jp2y, "jp2/b")

    sch.passive(
        "Device:R", "R11", "10k", R0603, 72, 220, "3V3", "EXP_INTA",
        description="INTA pull-up (configure IOCON open-drain; line rule for open-drain outputs)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R12", "100R", R0603, 85, 220, "EXP_INTA", "INTA",
        description="Series protection on the module-driven INTA line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R13", "10k", R0603, 98, 220, "3V3", "EXP_INTB",
        description="INTB pull-up",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R14", "100R", R0603, 111, 220, "EXP_INTB", "INTB",
        description="Series protection on the module-driven INTB line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R15", "10k", R0603, 124, 220, "3V3", "RESET_N",
        description="~RESET pull-up: expander always out of reset (no host reset line)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    jp3x, jp3y = 140.0, 217.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP3", "ADDR 0x20/0x21", SJ3, "",
        "I2C address: 1-2 A0 low 0x20 (default), 2-3 A0 high 0x21 (A1/A2 fixed low)",
        ["1", "2", "3"], jp3x, jp3y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp3x - 5.08, jp3y, "jp3/low", 180)
    sch.label("3V3", jp3x + 5.08, jp3y, "jp3/high")
    sch.label("ADDR0", jp3x, jp3y + 3.81, "jp3/common")

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 156, 220, "3V3", "GND",
        description="U1 decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 169, 220, "3V3", "GND",
        description="Module bulk (8 LEDs switching)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 185, 220)
    sch.power_flag("#FLG02", "GND", 199, 220)

    sch.text(
        "PMOD PIN MAP (TYPE 6 EXTENDED)\n"
        "1 INTA   2 INTB   3 SCL   4 SDA   5 GND   6 3V3\n"
        "7 NC     8 NC     9 SCL   10 SDA  11 GND  12 3V3\n"
        "Address 0x20 (JP3 default) or 0x21. Register map: IODIR/GPPU/GPIO/OLAT x2 ports.",
        200, 80, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#9 GPIO expander lab (MCP23017), level L3, I2C + INT",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
