#!/usr/bin/env python3
"""Generate the AXL-008 breadboard adapter PMOD module design.

Catalog entry #8 (L1, adapters) in boards/lab-modules/README.md. PMOD plug
to two labeled 1x06 pin-header rows on 2.54 mm breadboard-DIP spacing; 100R
series on the 8 signals for survivability. Trivial board - the whole job is
getting the netlist (and therefore the silkscreen labels) exactly right.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-008-breadboard"

R0603 = "Resistor_SMD:R_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
SIG_PMOD = [1, 2, 3, 4, 7, 8, 9, 10]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-008 Breadboard Adapter PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #8 - level L1 (classroom adapter)",
            "All 12 PMOD positions pass to two 1x06 DIP rows; 100R series on the 8 signals",
            "Silkscreen labels = these schematic net names (B1-B4, B7-B10, GND, 3V3)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x06")
    sch.use_symbol("Device", "R")

    sch.text("BREADBOARD ADAPTER (PMOD -> LABELED DIP ROWS)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Straight pass-through of all 12 PMOD positions to two 1x06 pin-header rows placed at\n"
        "breadboard DIP spacing (0.3\" between rows at layout). Net names double as the\n"
        "silkscreen labels next to each pin: B<n> matches PMOD signal pin n so the breadboard\n"
        "row reads like the PMOD spec. The 8 signals pass 100R for survivability - a\n"
        "breadboard miswire burns nothing.",
        20, 30, 1.25, "heading-note",
    )

    sch.pmod_plug("J1", 45.72, 70, {
        1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "GND", 6: "3V3",
        7: "P7", 8: "P8", 9: "P9", 10: "P10", 11: "GND", 12: "3V3",
    })

    # Two DIP rows, mirroring the PMOD's own row split.
    j2x, j2y = 120.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x06", "J2", "ROW A (PMOD 1-6)",
        "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", "",
        "Breadboard row A: B1 B2 B3 B4 GND 3V3 (PMOD upper row order)",
        [str(pin) for pin in range(1, 7)], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x6 vertical 2.54 mm male pin header"},
    )
    for i, net in enumerate(["B1", "B2", "B3", "B4", "GND", "3V3"]):
        sch.label(net, j2x - 5.08, j2y - 5.08 + 2.54 * i, f"j2/{net.lower()}", 180)

    j3x, j3y = 160.0, 65.0
    sch.component(
        "Connector_Generic:Conn_01x06", "J3", "ROW B (PMOD 7-12)",
        "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", "",
        "Breadboard row B: B7 B8 B9 B10 GND 3V3 (PMOD lower row order)",
        [str(pin) for pin in range(1, 7)], j3x, j3y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x6 vertical 2.54 mm male pin header"},
    )
    for i, net in enumerate(["B7", "B8", "B9", "B10", "GND", "3V3"]):
        sch.label(net, j3x - 5.08, j3y - 5.08 + 2.54 * i, f"j3/{net.lower()}", 180)

    sch.text("SERIES SURVIVABILITY RESISTORS", 20, 100, 2.5, "series-heading", True)
    for i, p in enumerate(SIG_PMOD):
        sch.passive(
            "Device:R", f"R{i + 1}", "100R", R0603, 26 + 13 * i, 115,
            f"P{p}", f"B{p}",
            description=f"Series protection between PMOD pin {p} and breadboard row pin B{p}",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    sch.power_flag("#FLG01", "3V3", 145, 115)
    sch.power_flag("#FLG02", "GND", 159, 115)

    sch.text(
        "PIN MAP (PASS-THROUGH, PMOD LOGICAL NUMBERING)\n"
        "J1: 1 P1  2 P2  3 P3  4 P4  5 GND  6 3V3  7 P7  8 P8  9 P9  10 P10  11 GND  12 3V3\n"
        "J2 row A: B1 B2 B3 B4 GND 3V3     J3 row B: B7 B8 B9 B10 GND 3V3\n"
        "No ICs on board - no decoupling needed. GND/3V3 pass straight through.",
        20, 135, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#8 breadboard adapter, level L1, pass-through",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
