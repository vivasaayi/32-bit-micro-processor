#!/usr/bin/env python3
"""Generate the AXS-025 LD2410C mmWave presence carrier PMOD module design.

Catalog entry #25 (L4, UART) in boards/sensor-modules/README.md. Carrier for
the HiLink LD2410C 24 GHz presence radar. Target the LD2410C specifically:
it accepts a 3.3 V supply, while the plain LD2410 wants 5 V.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-025-mmwave"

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
        title="AXS-025 LD2410C mmWave Presence Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #25 - level L4 (UART protocol + presence output)",
            "Carrier for the HiLink LD2410C (3.3 V variant); plain LD2410 needs 5 V - do not fit",
            "OUT and TX are module-driven: series 100R to the host",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x05")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("LD2410C mmWAVE PRESENCE CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "24 GHz FMCW presence radar. Two lessons in one: the OUT pin is a simple presence\n"
        "GPIO (pin 1), and the UART carries the full binary protocol (distance gates, energy\n"
        "values, engineering mode) at 256000 baud - a meatier frame parser than NMEA.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: FIT AN LD2410C ONLY (3.3 V SUPPLY VARIANT).\n"
        "The plain LD2410 requires 5 V and must not be plugged into this carrier. LD2410C\n"
        "header pin order VCC/GND/OUT/RX/TX is taken from the vendor drawing - verify it\n"
        "against your purchased module before soldering the socket.",
        20, 50, 1.4, "variant-warning", True,
    )

    # PMOD Type 4 (UART) with the presence output in the pin-1 CTS position.
    sch.pmod_plug("J1", 45.72, 80, {
        1: "PRESENCE",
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

    # LD2410C 1.27 mm header: VCC, GND, OUT, RX, TX.
    j2x, j2y = 120.0, 80.0
    sch.component(
        "Connector_Generic:Conn_01x05", "J2", "LD2410C HEADER",
        "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical", "",
        "LD2410C 1.27 mm header: 1 VCC(3V3), 2 GND, 3 OUT, 4 RX (host TXD), 5 TX",
        ["1", "2", "3", "4", "5"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x5 pin header/socket 1.27 mm",
            "PlugIn": "HiLink LD2410C (3.3 V; NOT the 5 V LD2410)",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 5.08, "j2/vcc", 180)
    sch.label("GND", j2x - 5.08, j2y - 2.54, "j2/gnd", 180)
    sch.label("LD_OUT", j2x - 5.08, j2y, "j2/out", 180)
    sch.label("TXD", j2x - 5.08, j2y + 2.54, "j2/rx", 180)
    sch.label("LD_TX", j2x - 5.08, j2y + 5.08, "j2/tx", 180)

    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 125, "LD_OUT", "PRESENCE",
        description="Series protection on the module-driven presence output",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 125, "LD_TX", "RXD",
        description="Series protection on the module-driven UART TX line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 125, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 125, "3V3", "GND",
        description="Radar chirp-current bulk reservoir at the socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 125)
    sch.power_flag("#FLG02", "GND", 104, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 4 UART + PIN-1 PRESENCE, HOST VIEWPOINT)\n"
        "1 PRESENCE   2 TXD (host out)   3 RXD (host in)   4 NC   5 GND   6 3V3\n"
        "7 NC         8 NC               9 NC              10 NC  11 GND  12 3V3\n"
        "Default 256000 baud 8N1. OUT is high while presence is detected.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#25 LD2410C mmWave presence carrier, level L4, UART",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
