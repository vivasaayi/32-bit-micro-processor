#!/usr/bin/env python3
"""Generate the AXL-004 protocol breakout / exerciser PMOD module design.

Catalog entry #4 (L1, instruments) in boards/lab-modules/README.md. The
"sacrificial" first-lab board: PMOD plug -> 100R on all 8 signals -> PMOD
socket for the module under test, with every signal also landing on a
labeled 1x10 probe header. Cheapest board in the catalog; one in every kit.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import PMOD_TO_HEADER, SchematicBuilder, generate_project_file

PROJECT = "axl-004-breakout"

R0603 = "Resistor_SMD:R_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-004 Protocol Breakout / Exerciser PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #4 - level L1 (pass-through exerciser)",
            "Plug -> 100R x8 -> socket for the module under test; probe header taps DUT side",
            "3V3/GND pass straight through; series resistors survive shorts and miswires",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_02x06_Odd_Even")
    sch.use_symbol("Connector_Generic", "Conn_01x10")
    sch.use_symbol("Device", "R")

    sch.text("PROTOCOL BREAKOUT / EXERCISER (THE SACRIFICIAL FIRST-LAB BOARD)", 20, 18, 2.5, "heading", True)
    sch.text(
        "Plug it between the host and any module under test: every signal becomes visible on\n"
        "the J3 probe header (clip AXL-001 there), and every signal passes a 100R resistor so\n"
        "the first miswired lab survives. Plug (J1) and socket (J2) pin maps mirror per the\n"
        "PMOD spec (see ../../pmod-common/PMOD-SPEC-NOTES.md): module pin N meets host pin N,\n"
        "so J2's PMOD-logical map is identical to J1's.",
        20, 30, 1.25, "heading-note",
    )

    # Host-side plug.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "SIG1", 2: "SIG2", 3: "SIG3", 4: "SIG4", 5: "GND", 6: "3V3",
        7: "SIG5", 8: "SIG6", 9: "SIG7", 10: "SIG8", 11: "GND", 12: "3V3",
    })

    # Module-under-test socket: female 2x06, same PMOD-logical numbering
    # (host receptacle numbering mirrors the plug so pin N meets pin N).
    j2x, j2y = 110.0, 70.0
    sch.component(
        "Connector_Generic:Conn_02x06_Odd_Even", "J2", "PMOD SOCKET (DUT)",
        "Connector_PinSocket_2.54mm:PinSocket_2x06_P2.54mm_Vertical", "",
        "PMOD socket for the module under test (right-angle preferred at layout; vertical stock fp)",
        [str(pin) for pin in range(1, 13)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 2x6 female socket 2.54 mm (right-angle for edge mount)",
        },
    )
    j2_nets = {
        1: "DUT1", 2: "DUT2", 3: "DUT3", 4: "DUT4", 5: "GND", 6: "3V3",
        7: "DUT5", 8: "DUT6", 9: "DUT7", 10: "DUT8", 11: "GND", 12: "3V3",
    }
    for pmod_pin, net in j2_nets.items():
        header_pin = PMOD_TO_HEADER[pmod_pin]
        row = (header_pin - 1) // 2
        local_y = 5.08 - 2.54 * row
        if header_pin % 2 == 1:
            sch.label(net, j2x - 5.08, j2y - local_y, f"j2/pmod-{pmod_pin}", 180)
        else:
            sch.label(net, j2x + 7.62, j2y - local_y, f"j2/pmod-{pmod_pin}")

    # Probe header: 8 signals (DUT side) + GND + 3V3.
    j3x, j3y = 170.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x10", "J3", "PROBE HEADER",
        "Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical", "",
        "Labeled probe row: 1-8 = DUT1-DUT8, 9 = GND, 10 = 3V3",
        [str(pin) for pin in range(1, 11)], j3x, j3y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x10 vertical 2.54 mm male pin header"},
    )
    for i in range(8):
        sch.label(f"DUT{i + 1}", j3x - 5.08, j3y - 10.16 + 2.54 * i, f"j3/dut{i + 1}", 180)
    sch.label("GND", j3x - 5.08, j3y + 10.16, "j3/gnd", 180)
    sch.label("3V3", j3x - 5.08, j3y + 12.7, "j3/3v3", 180)

    sch.text("SERIES SURVIVABILITY RESISTORS (ALL 8 SIGNALS)", 20, 105, 2.5, "series-heading", True)
    for i in range(8):
        sch.passive(
            "Device:R", f"R{i + 1}", "100R", R0603, 26 + 13 * i, 120,
            f"SIG{i + 1}", f"DUT{i + 1}",
            description=f"Series protection between host SIG{i + 1} and DUT{i + 1} (shorts survive)",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    sch.power_flag("#FLG01", "3V3", 145, 120)
    sch.power_flag("#FLG02", "GND", 159, 120)

    sch.text(
        "PIN MAPS (PMOD LOGICAL NUMBERING ON BOTH J1 AND J2)\n"
        "J1 plug:   1 SIG1 2 SIG2 3 SIG3 4 SIG4 5 GND 6 3V3 7 SIG5 8 SIG6 9 SIG7 10 SIG8 11 GND 12 3V3\n"
        "J2 socket: 1 DUT1 2 DUT2 3 DUT3 4 DUT4 5 GND 6 3V3 7 DUT5 8 DUT6 9 DUT7 10 DUT8 11 GND 12 3V3\n"
        "J3 probe:  1-8 DUT1-DUT8, 9 GND, 10 3V3. No ICs on board - no decoupling needed.",
        20, 140, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#4 protocol breakout/exerciser, level L1, pass-through",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
