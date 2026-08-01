#!/usr/bin/env python3
"""Generate the AXS-006 DS18B20 1-Wire temperature PMOD module design.

Catalog entry #6 (L2, 1-Wire) in boards/sensor-modules/README.md: an onboard
DS18B20U plus an optional external-probe header on the same bus, so the
1-Wire lesson naturally extends to multi-drop enumeration (ROM search).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-006-ds18b20"

DS18B20_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/DS18B20.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-006 DS18B20 1-Wire Temperature PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #6 - level L2 (1-Wire pulse timing)",
            "Open-drain multi-drop bus: onboard DS18B20U plus optional probe header",
            "No series resistor on DQ: the 4.7k pull-up already limits bus current",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    ds18b20 = sch.use_symbol("Sensor_Temperature", "DS18B20U")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x03")

    sch.text("DS18B20 1-WIRE TEMPERATURE", 20, 20, 2.5, "heading", True)
    sch.text(
        "One shared open-drain data line (OW) carries reset pulses, presence pulses, and bit slots.\n"
        "J2 (DNP) accepts a second DS18B20 or a waterproof probe on the same bus for ROM-search exercises.",
        20, 32, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "OW",
        2: None,
        3: None,
        4: None,
        5: "GND",
        6: "3V3",
        7: "OW",
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    u1x, u1y = 120.0, 70.0
    sch.component(
        ds18b20, "U1", "DS18B20U",
        "Package_SO:MSOP-8_3x3mm_P0.65mm", DS18B20_DATASHEET,
        "Programmable-resolution 1-Wire digital thermometer",
        [str(pin) for pin in range(1, 9)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices", "MPN": "DS18B20U+"},
    )
    sch.label("OW", u1x + 7.62, u1y, "u1/dq")
    sch.label("3V3", u1x, u1y - 7.62, "u1/vdd")
    sch.label("GND", u1x, u1y + 7.62, "u1/gnd")

    # Optional external probe on the same bus (VDD / DQ / GND).
    j2x, j2y = 160.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "EXT PROBE (DNP)",
        "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "",
        "Optional external 1-Wire probe header", ["1", "2", "3"],
        j2x, j2y, dnp=True,
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/1", 180)
    sch.label("OW", j2x - 5.08, j2y, "j2/2", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/3", 180)

    sch.text("BUS PULL-UP AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "4.7k", R0603, 30, 120, "3V3", "OW",
        description="1-Wire bus pull-up (parasite power is not used; VDD is wired)",
        fields={"Manufacturer": "Yageo", "MPN": "RC0603FR-074K7L", "Datasheet": YAGEO},
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="Sensor decoupling at U1 VDD",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 58, 120)
    sch.power_flag("#FLG02", "GND", 72, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 OW    2 NC    3 NC    4 NC    5 GND   6 3V3\n"
        "7 OW    8 NC    9 NC    10 NC   11 GND  12 3V3\n"
        "Drive OW only as open-drain: output 0 or release to input, never drive 1.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#6 DS18B20 1-Wire temperature, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
