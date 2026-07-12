#!/usr/bin/env python3
"""Generate the AXS-036 HX711 load-cell ADC PMOD module design.

Catalog entry #36 (L2): HX711 24-bit load-cell ADC in the datasheet's 3.3 V
no-external-regulator configuration; the 2-wire DOUT/PD_SCK protocol is a
bit-bang timing lesson.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-036-hx711"

HX711_DATASHEET = "https://cdn.sparkfun.com/datasheets/Sensors/ForceFlex/hx711_english.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SJ3 = "Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-036 HX711 Load Cell ADC PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #36 - level L2 (bit-bang 2-wire timing)",
            "HX711 in the datasheet 3.3 V no-regulator configuration (VFB to GND)",
            "Channel A only; RATE strap 10 Hz (default) / 80 Hz on JP1",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "HX711")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Jumper", "SolderJumper_3_Bridged12")
    sch.use_symbol("Connector_Generic", "Conn_01x04")

    sch.text("HX711 LOAD CELL ADC", 20, 20, 2.5, "heading", True)
    sch.text(
        "24-bit sigma-delta ADC for a Wheatstone-bridge load cell. No SPI, no I2C: PD_SCK clocks\n"
        "and DOUT answers - 25/26/27 total clocks select gain 128/32/64 and the next channel.\n"
        "Pulse widths, the 60 us power-down rule, and data-ready polling make a clean timing lesson.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO) custom map.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "DOUT",
        2: "PD_SCK",
        3: None,
        4: None,
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # HX711 in the 3.3 V no-external-regulator application: VSUP, AVDD and
    # DVDD all on 3V3, VFB grounded, BASE open, internal oscillator (XI low).
    u1x, u1y = 130.0, 70.0
    sch.component(
        adc, "U1", "HX711",
        "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", HX711_DATASHEET,
        "24-bit sigma-delta ADC for weigh scales, 2-wire interface",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "Avia Semiconductor", "MPN": "HX711"},
    )
    sch.label("3V3", u1x - 2.54, u1y - 20.32, "u1/vsup")
    sch.label("3V3", u1x + 2.54, u1y - 20.32, "u1/dvdd")
    sch.label("3V3", u1x - 12.7, u1y - 10.16, "u1/avdd", 180)
    sch.label("GND", u1x - 12.7, u1y - 7.62, "u1/vfb", 180)
    sch.no_connect(u1x - 12.7, u1y - 12.7, "u1/base")
    sch.label("GND", u1x, u1y + 20.32, "u1/agnd")
    sch.label("VBG", u1x - 12.7, u1y + 15.24, "u1/vbg", 180)
    sch.label("SIG_M", u1x - 12.7, u1y + 2.54, "u1/ina-", 180)
    sch.label("SIG_P", u1x - 12.7, u1y, "u1/ina+", 180)
    # Channel B unused: inputs grounded per datasheet practice.
    sch.label("GND", u1x - 12.7, u1y + 10.16, "u1/inb-", 180)
    sch.label("GND", u1x - 12.7, u1y + 7.62, "u1/inb+", 180)
    sch.label("PD_SCK", u1x + 12.7, u1y - 5.08, "u1/pdsck")
    sch.label("HX_DOUT", u1x + 12.7, u1y - 7.62, "u1/dout")
    sch.no_connect(u1x + 12.7, u1y, "u1/xo")
    sch.label("GND", u1x + 12.7, u1y + 2.54, "u1/xi")
    sch.label("RATE", u1x + 12.7, u1y + 10.16, "u1/rate")

    # Load cell terminal: excitation is the 3V3 rail (no-regulator mode).
    j2x, j2y = 180.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "LOAD CELL",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
        "", "Load cell terminal: 1 E+ (red), 2 E- (black), 3 A+ (green), 4 A- (white)",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "MKDS 1,5/4-5,08 (1715048)"},
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/e+", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/e-", 180)
    sch.label("SIG_P", j2x - 5.08, j2y + 2.54, "j2/a+", 180)
    sch.label("SIG_M", j2x - 5.08, j2y + 5.08, "j2/a-", 180)

    # Output data rate strap: 1-2 GND = 10 Hz (default), 2-3 VDD = 80 Hz.
    jp1x, jp1y = 180.0, 90.0
    sch.component(
        "Jumper:SolderJumper_3_Bridged12", "JP1", "RATE 10/80Hz", SJ3, "",
        "HX711 RATE strap: 1-2 GND 10 Hz (default), 2-3 DVDD 80 Hz",
        ["1", "2", "3"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("GND", jp1x - 5.08, jp1y, "jp1/gnd", 180)
    sch.label("3V3", jp1x + 5.08, jp1y, "jp1/vdd")
    sch.label("RATE", jp1x, jp1y + 3.81, "jp1/common")

    sch.text("REFERENCE, SERIES PROTECTION, AND DECOUPLING", 20, 115, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 130, "VBG", "GND",
        description="Band-gap reference bypass",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 44, 130, "3V3", "GND",
        description="AVDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C3", "10uF 10V X5R", C0805, 58, 130, "3V3", "GND",
        description="AVDD bulk decoupling (analog side, per datasheet)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 72, 130, "3V3", "GND",
        description="DVDD/VSUP decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 86, 130, "HX_DOUT", "DOUT",
        description="Series protection on the sensor-driven DOUT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 100, 130, "PD_SCK", "GND",
        description="PD_SCK pull-down: an unconfigured host must not float the part into power-down",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    sch.power_flag("#FLG01", "3V3", 118, 130)
    sch.power_flag("#FLG02", "GND", 132, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, CUSTOM)\n"
        "1 DOUT (module out)   2 PD_SCK (host out)   3 NC   4 NC    5 GND   6 3V3\n"
        "7 NC                  8 NC                  9 NC   10 NC   11 GND  12 3V3\n"
        "DOUT falling = data ready. 25 clocks: ch A gain 128; 26: ch B gain 32; 27: ch A gain 64.\n"
        "PD_SCK high > 60 us powers the part down; 3.3 V no-regulator mode, excitation = 3V3 rail.",
        20, 160, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#36 HX711 load cell ADC, level L2, bit-bang 2-wire",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
