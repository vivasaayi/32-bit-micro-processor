#!/usr/bin/env python3
"""Generate the AXS-021 ultrasonic ranger carrier PMOD module design.

Catalog entry #21 (L2, pulse timing) in boards/sensor-modules/README.md.
Carrier for a 3.3 V HC-SR04-form-factor transceiver (Adafruit RCWL-1601):
the transducer pair stays a plug-in module, the carrier adds the PMOD
interface, decoupling, and line conditioning.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-021-ultrasonic"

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
        title="AXS-021 Ultrasonic Ranger Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #21 - level L2 (trigger/echo pulse timing)",
            "Carrier socket for a 3.3 V HC-SR04-form-factor ranger (RCWL-1601)",
            "5 V-only HC-SR04 modules must not be fitted: 3.3 V rail and logic only",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("ULTRASONIC RANGER CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "Timing lesson: send a 10 us TRIG pulse, then measure the ECHO high time (58 us per cm).\n"
        "J2 accepts an Adafruit RCWL-1601 (3.3 V HC-SR04 form factor). The transducer module plugs in\n"
        "upright; C2 buffers the ~10 us transmit-burst current draw.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "TRIG",
        2: "ECHO",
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

    # Ranger socket, HC-SR04 pin order: VCC, Trig, Echo, GND.
    j2x, j2y = 120.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "RCWL-1601 SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical", "",
        "Socket for a 3.3 V HC-SR04-form-factor ultrasonic ranger",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x4 pin socket 2.54 mm",
            "PlugIn": "Adafruit RCWL-1601 (3.3 V)",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/vcc", 180)
    sch.label("TRIG", j2x - 5.08, j2y, "j2/trig", 180)
    sch.label("ECHO_RAW", j2x - 5.08, j2y + 2.54, "j2/echo", 180)
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd", 180)

    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "ECHO_RAW", "ECHO",
        description="Series protection on the ranger-driven ECHO line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 120, "TRIG", "GND",
        description="TRIG pull-down so an unconfigured host pin cannot false-trigger a burst",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 58, 120, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 72, 120, "3V3", "GND",
        description="Transmit-burst bulk reservoir at the ranger socket",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 120)
    sch.power_flag("#FLG02", "GND", 104, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 TRIG   2 ECHO   3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "TRIG is host-driven (10 us high starts a measurement); ECHO high time encodes distance.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - PILOT MODULE, NOT RELEASED",
        "AXS_CATALOG": "#21 ultrasonic ranger carrier, level L2, pulse timing",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
