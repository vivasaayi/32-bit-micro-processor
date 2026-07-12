#!/usr/bin/env python3
"""Generate the AXS-046 GPS/GNSS carrier PMOD module design.

Catalog entry #46 (L3, UART) in boards/sensor-modules/README.md. Carrier
for an ATGM336H-class GPS breadboard module (3.3 V UART + PPS). A fully SMT
carrier with the castellated ATGM336H footprint is deferred until the
footprint is verified against the vendor drawing.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-046-gps"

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
        title="AXS-046 GPS/GNSS Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #46 - level L3 (UART, NMEA parsing, PPS)",
            "Carrier socket for a 3.3 V GPS breakout (ATGM336H-class): 3V3/RX/TX/PPS/GND",
            "PMOD Type 4 UART with PPS carried in the pin-1 CTS position",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x05")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("GPS/GNSS CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "UART lesson: receive 9600-baud NMEA sentences, parse them in fabric, and use the 1 Hz PPS\n"
        "edge as a precision time reference. J2 takes a 3.3 V ATGM336H-class breakout; check the\n"
        "breakout's pin order against the J2 silkscreen before plugging in.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 4 (UART). TXD/RXD are named from the host FPGA's viewpoint;
    # PPS rides in the CTS position.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "PPS",
        2: "TXD",
        3: "RXD",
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

    # GPS breakout socket: 3V3, RX, TX, PPS, GND.
    j2x, j2y = 120.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J2", "GPS BREAKOUT SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical", "",
        "Socket for a 3.3 V UART GPS breakout with PPS",
        ["1", "2", "3", "4", "5"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x5 pin socket 2.54 mm",
            "PlugIn": "ATGM336H-5N31 breakout or equivalent 3.3 V UART GPS",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 5.08, "j2/vcc", 180)
    sch.label("TXD", j2x - 5.08, j2y - 2.54, "j2/rx", 180)
    sch.label("GPS_TX", j2x - 5.08, j2y, "j2/tx", 180)
    sch.label("GPS_PPS", j2x - 5.08, j2y + 2.54, "j2/pps", 180)
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd", 180)

    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "GPS_TX", "RXD",
        description="Series protection on the module-driven UART TX line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 120, "GPS_PPS", "PPS",
        description="Series protection on the module-driven PPS line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 120, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 120, "3V3", "GND",
        description="Acquisition-current bulk reservoir at the GPS socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 120)
    sch.power_flag("#FLG02", "GND", 104, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 4 UART, HOST VIEWPOINT)\n"
        "1 PPS    2 TXD (host out)   3 RXD (host in)   4 NC   5 GND   6 3V3\n"
        "7 NC     8 NC               9 NC              10 NC  11 GND  12 3V3\n"
        "Default 9600 baud 8N1; PPS pulses once per second after fix.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#46 GPS/GNSS carrier, level L3, UART + PPS",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
