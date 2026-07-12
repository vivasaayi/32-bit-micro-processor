#!/usr/bin/env python3
"""Generate the AXS-045 MQ-series combustible-gas carrier PMOD module design.

Catalog entry #45 (L3, SPI) in boards/sensor-modules/README.md. Carrier for a
common MQ-2 style breakout. The MQ heater needs 5 V (external screw terminal);
the breakout's 0-5 V analog output is divided to a 3.3 V range and digitized
by an on-carrier ADS7042. The breakout's DO comparator output pulls to 5 V on
cheap boards, so it passes a 10k series resistor and a BAT54S rail clamp.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-045-gas"

ADS7042_DATASHEET = "https://www.ti.com/lit/ds/symlink/ads7042.pdf"
BAT54S_DATASHEET = "https://assets.nexperia.com/documents/data-sheet/BAT54_SER.pdf"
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
        title="AXS-045 MQ-Series Combustible Gas Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #45 - level L3 (SPI ADC + 5 V domain handling)",
            "MQ-2 heater needs external 5 V on J3; GND common with the PMOD",
            "AO divided 10k/18k (5 V -> 3.21 V) then RC filtered into an ADS7042",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    adc = sch.use_symbol("Analog_ADC", "ADS7042xDCU")
    sch.use_symbol("Diode", "BAT54S")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("MQ-SERIES COMBUSTIBLE GAS CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "Hosts a common MQ-2 breakout (LPG/propane/smoke). Two outputs, two lessons:\n"
        "AO is a resistive-divider analog level read via the ADS7042 over SPI; DO is the\n"
        "breakout's comparator threshold output on PMOD pin 2. MQ sensors need a long heater\n"
        "warm-up (minutes) before readings settle.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "WARNING 1: THE MQ HEATER REQUIRES EXTERNAL 5 V ON J3 (~150 mA continuous).\n"
        "The PMOD 3V3 rail does not power the breakout; J3 ground is common with the PMOD.\n"
        "WARNING 2: breakout pin orders vary - verify VCC/GND/DO/AO against J2 before fitting.\n"
        "WARNING 3: DO on cheap breakouts pulls up to 5 V. It is clamped here (10k + BAT54S\n"
        "to 3V3/GND) - do not bypass R4/D1 when reworking.",
        20, 48, 1.4, "warnings", True,
    )

    # PMOD Type 2 (SPI) for the ADC, DO in the MOSI position as a GPIO input.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "ADC_CS_N",
        2: "GAS_DO",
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

    # ADS7042 12-bit SAR ADC, VSSOP-8 (DCU).
    u1x, u1y = 120.0, 85.0
    sch.component(
        adc, "U1", "ADS7042",
        "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", ADS7042_DATASHEET,
        "12-bit 1 MSPS SAR ADC, SPI, AVDD as reference",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ADS7042IDCUR"},
    )
    sch.label("3V3", u1x, u1y - 10.16, "u1/dvdd")            # pin 1 DVDD
    sch.label("3V3", u1x - 2.54, u1y - 10.16, "u1/avdd")     # pin 7 AVDD
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")             # pin 8 GND
    sch.label("SCK", u1x + 15.24, u1y, "u1/sclk")            # pin 2 SCLK
    sch.label("ADC_SDO", u1x + 15.24, u1y - 2.54, "u1/sdo")  # pin 3 SDO
    sch.label("ADC_CS_N", u1x + 15.24, u1y + 2.54, "u1/cs")  # pin 4 ~CS
    sch.label("GND", u1x - 15.24, u1y + 2.54, "u1/ainm", 180)       # pin 5 AINM
    sch.label("GAS_FILT", u1x - 15.24, u1y - 2.54, "u1/ainp", 180)  # pin 6 AINP

    # MQ-2 breakout socket: VCC, GND, DO, AO (order-check warning above).
    j2x, j2y = 170.0, 85.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "MQ-2 BREAKOUT SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical", "",
        "Socket for a common MQ-2 breakout: 1 VCC(5V), 2 GND, 3 DO, 4 AO",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x4 pin socket 2.54 mm",
            "PlugIn": "MQ-2 comparator breakout (5 V heater, 0-5 V AO)",
        },
    )
    sch.label("EXT_5V", j2x - 5.08, j2y - 2.54, "j2/vcc", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/gnd", 180)
    sch.label("GAS_DO_RAW", j2x - 5.08, j2y + 2.54, "j2/do", 180)
    sch.label("GAS_AO", j2x - 5.08, j2y + 5.08, "j2/ao", 180)

    # External 5 V entry.
    j3x, j3y = 170.0, 105.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN",
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "", "External 5 V for the MQ heater: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # DO rail clamp: series 10k then BAT54S to 3V3/GND at the PMOD side.
    d1x, d1y = 100.0, 110.0
    sch.component(
        "Diode:BAT54S", "D1", "BAT54S",
        "Package_TO_SOT_SMD:SOT-23", BAT54S_DATASHEET,
        "Series Schottky pair clamping GAS_DO between GND-0.3 V and 3V3+0.3 V",
        ["1", "2", "3"], d1x, d1y,
        fields={"Manufacturer": "Nexperia", "MPN": "BAT54S,215"},
    )
    sch.label("GND", d1x - 7.62, d1y, "d1/a", 180)   # pin 1 A (bottom diode)
    sch.label("3V3", d1x + 7.62, d1y, "d1/k")        # pin 2 K (top diode)
    sch.label("GAS_DO", d1x, d1y + 5.08, "d1/com")   # pin 3 COM (clamped node)

    sch.text("DIVIDER, FILTER, CLAMP, AND DECOUPLING", 20, 122, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 137, "GAS_AO", "GAS_DIV",
        description="AO divider top: 10k/18k scales 5 V full-scale to 3.21 V",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "18k", R0603, 44, 137, "GAS_DIV", "GND",
        description="AO divider bottom (5 V x 18/28 = 3.21 V < 3.3 V AVDD)",
        fields=resistor_fields("RC0603FR-0718KL"),
    )
    sch.passive(
        "Device:R", "R3", "1k", R0603, 58, 137, "GAS_DIV", "GAS_FILT",
        description="RC anti-alias / charge-bucket source resistor into the SAR input",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:C", "C3", "10nF 50V C0G", C0603, 72, 137, "GAS_FILT", "GND",
        description="RC filter / charge reservoir at the ADC input",
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H103JA01D"},
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 86, 137, "GAS_DO_RAW", "GAS_DO",
        description="DO series limiter into the BAT54S clamp (5 V pull-up on cheap breakouts)",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R5", "100R", R0603, 100, 137, "ADC_SDO", "MISO",
        description="Series protection on the ADC-driven data line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 114, 137, "3V3", "GND",
        description="ADS7042 AVDD/DVDD decoupling (place at the pins)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 16V X5R", C0603, 128, 137, "3V3", "GND",
        description="ADS7042 reference/bulk decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R61C105KA93D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 142, 137, "EXT_5V", "GND",
        description="MQ socket supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C5", "10uF 10V X5R", C0805, 156, 137, "EXT_5V", "GND",
        description="Heater bulk reservoir on the 5 V feed",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 30, 152)
    sch.power_flag("#FLG02", "GND", 44, 152)
    sch.power_flag("#FLG03", "EXT_5V", 58, 152)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI + DO ON PIN 2)\n"
        "1 ~CS   2 GAS_DO (input)   3 MISO   4 SCK   5 GND   6 3V3\n"
        "7 NC    8 NC               9 NC     10 NC   11 GND  12 3V3\n"
        "ADC full scale = 3.3 V; AO reading x 28/18 recovers the 0-5 V breakout level.\n"
        "GAS_DO is threshold-crossing only (set by the breakout's trimpot).",
        20, 168, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#45 MQ-series gas carrier + ADS7042, level L3, SPI",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
