#!/usr/bin/env python3
"""Generate the AXS-030 piezo contact-mic PMOD module design.

Catalog entry #30 (L4): a piezo disc (external, on a 2-pin header) biased to
mid-rail and clamped to the rails, sampled by an ADS7042 12-bit 1 MSPS SPI
ADC. The lesson is streaming acquisition and envelope detection in fabric.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-030-piezo"

ADS7042_DATASHEET = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-030 Piezo Contact Mic PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #30 - level L4 (streaming acquisition)",
            "Piezo disc on J2, mid-rail biased and BAT54S-clamped into an ADS7042",
            "12-bit 1 MSPS SPI ADC, cs-framed read-only frame (no MOSI)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "ADS7042xDCU")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Diode", "BAT54S")
    sch.use_symbol("Connector_Generic", "Conn_01x02")

    sch.text("PIEZO CONTACT MIC ACQUISITION", 20, 20, 2.5, "heading", True)
    sch.text(
        "A piezo disc is a charge source: R1 references it to the R2/R3 mid-rail so both swing\n"
        "polarities digitize, and D1 clamps knock transients (tens of volts open-circuit) to the rails.\n"
        "The ADS7042 streams 12-bit samples at up to 1 MSPS; do envelope detection in fabric.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 2 (SPI); the ADS7042 has no data input, so MOSI stays NC.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CS_N",
        2: None,
        3: "MISO",
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Piezo disc header.
    j2x, j2y = 90.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "PIEZO DISC",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "",
        "Piezo contact-mic disc terminal: 1 = signal, 2 = GND (disc brass)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 27 mm piezo disc + 1x2 header"},
    )
    sch.label("PIEZO", j2x - 5.08, j2y, "j2/sig", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Rail clamp: BAT54S series pair, A to GND, K to 3V3, common to the node.
    d1x, d1y = 90.0, 90.0
    sch.component(
        "Diode:BAT54S", "D1", "BAT54S",
        "Package_TO_SOT_SMD:SOT-23", "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf",
        "Schottky clamp of the piezo node to the rails",
        ["1", "2", "3"], d1x, d1y,
        fields={"Manufacturer": "Nexperia", "MPN": "BAT54S,215"},
    )
    sch.label("GND", d1x - 7.62, d1y, "d1/a", 180)
    sch.label("3V3", d1x + 7.62, d1y, "d1/k")
    sch.label("PIEZO", d1x, d1y + 5.08, "d1/com")

    # ADS7042 12-bit 1 MSPS SPI ADC.
    u1x, u1y = 150.0, 70.0
    sch.component(
        adc, "U1", "ADS7042",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", ADS7042_DATASHEET,
        "12-bit 1 MSPS SAR ADC, SPI-compatible cs-framed interface",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR"},
    )
    sch.label("3V3", u1x, u1y - 10.16, "u1/dvdd")
    sch.label("3V3", u1x - 2.54, u1y - 10.16, "u1/avdd")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")
    sch.label("SCK", u1x + 15.24, u1y, "u1/sclk")
    sch.label("ADC_SDO", u1x + 15.24, u1y - 2.54, "u1/sdo")
    sch.label("CS_N", u1x + 15.24, u1y + 2.54, "u1/cs")
    sch.label("PIEZO", u1x - 15.24, u1y - 2.54, "u1/ainp", 180)
    sch.label("GND", u1x - 15.24, u1y + 2.54, "u1/ainm", 180)

    sch.text("BIAS, PROTECTION, AND DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "1M", R0603, 30, 125, "PIEZO", "VMID",
        description="References the piezo charge source to mid-rail",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R2", "1M", R0603, 44, 125, "3V3", "VMID",
        description="Mid-rail divider, upper leg",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R3", "1M", R0603, 58, 125, "VMID", "GND",
        description="Mid-rail divider, lower leg",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 125, "ADC_SDO", "MISO",
        description="Series protection on the ADC-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 86, 125, "3V3", "CS_N",
        description="~CS idle pull-up so the output stays released until the host selects it",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 100, 125, "3V3", "GND",
        description="AVDD/DVDD high-frequency decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 10V X7R", C0603, 114, 125, "3V3", "GND",
        description="AVDD/DVDD bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 125)
    sch.power_flag("#FLG02", "GND", 146, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI, READ-ONLY)\n"
        "1 ~CS   2 NC (no MOSI)   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 NC             9 NC     10 NC   11 GND  12 3V3\n"
        "Each ~CS-framed 16-clock burst returns one 12-bit sample; AVDD is the reference (3V3).",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#30 piezo contact mic, level L4, SPI ADC streaming",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
