#!/usr/bin/env python3
"""Generate the AXS-003 PIR motion-sensor carrier PMOD module design.

Catalog entry #3 (L1, GPIO) in boards/sensor-modules/README.md. Socketed
carrier (same pattern as axs-046-gps) for a 3.3 V mini PIR module such as
the AS312/AM312 breakouts: the pyro element and BISS0001-class controller
live on the plug-in board, the carrier conditions its digital OUT line.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-003-pir"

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
        title="AXS-003 PIR Motion Sensor Carrier PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #3 - level L1 (GPIO input)",
            "Carrier socket for a 3.3 V mini PIR breakout (AS312/AM312 class)",
            "PMOD Type 1: pin 1 PIR (active high on motion), rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("PIR MOTION SENSOR CARRIER", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: a slow, self-timed digital input. The mini PIR module holds OUT high for\n"
        "seconds per detection - poll it, debounce nothing, learn level- vs edge-sensitive inputs.\n"
        "J2 assumes pin order VCC / OUT / GND (AS312/AM312 style) - CHECK YOUR BREAKOUT'S PINOUT\n"
        "against the J2 silkscreen before plugging in; vendors do vary.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "PIR",
        2: None,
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

    # PIR breakout socket: VCC, OUT, GND (AS312/AM312 order).
    j2x, j2y = 120.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J2", "PIR BREAKOUT SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x03_P2.54mm_Vertical", "",
        "Socket for a 3.3 V mini PIR module, pin order VCC/OUT/GND",
        ["1", "2", "3"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x3 pin socket 2.54 mm",
            "PlugIn": "AS312/AM312-class 3.3 V mini PIR breakout",
        },
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/vcc", 180)
    sch.label("PIR_OUT", j2x - 5.08, j2y, "j2/out", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    sch.text("LINE CONDITIONING AND DECOUPLING", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "PIR_OUT", "PIR",
        description="Series protection on the module-driven PIR line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 120, "3V3", "GND",
        description="Socket decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 58, 120, "3V3", "GND",
        description="Bulk reservoir at the PIR socket (pyro front ends hate supply ripple)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )

    sch.power_flag("#FLG01", "3V3", 76, 120)
    sch.power_flag("#FLG02", "GND", 90, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 PIR    2 NC     3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "PIR is active high and self-timed by the breakout (~2 s hold).",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#3 PIR motion carrier, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
