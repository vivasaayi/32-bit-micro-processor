#!/usr/bin/env python3
"""Generate the AXO-012 4x4 matrix keypad interface PMOD module design.

Catalog entry #12 (L2, row/col scan GPIO) in boards/io-modules/README.md.
Interface board for the ubiquitous 8-pin 4x4 membrane keypad (ribbon
plugs into J2). Scan in fabric with the keypad_scan HDL core: drive one
ROW low at a time, read the COL lines (10k pull-ups) - a low column =
key at (row, col) pressed; debounce reuses the sensor-line debounce core.

ALL 8 lines get 100R series resistors, not just the module-driven
columns: a membrane keypad is an unkeyed ribbon a student can plug in
shifted or reversed, which can connect a host-driven ROW output straight
to another driven line. 100R both ways bounds any miswire current.

TVS: stock 4-channel array Power_Protection:CDSOT236-0504C (SRV05-4
family, SOT-23-6) IS available, so two footprints are placed DNP (D1
rows, D2 cols) on the keypad side of the series resistors - fit for a
harsh-ESD classroom build.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-012-keypad"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-012 4x4 Matrix Keypad Interface PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #12 - level L2 (row/col scan + debounce in fabric)",
            "J2 socket takes the common 8-pin 4x4 membrane keypad ribbon (ROW1-4, COL1-4)",
            "100R on ALL 8 lines (miswire tolerance); 10k pull-ups on columns; TVS arrays DNP",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x08")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Power_Protection", "CDSOT236-0504C")

    sch.text("4x4 MATRIX KEYPAD INTERFACE", 20, 18, 2.5, "heading", True)
    sch.text(
        "Matrix scanning (keypad_scan HDL core): drive one ROW low, read the four COL lines -\n"
        "a low column identifies the key; rotate rows at ~1 kHz and debounce in fabric (reuse the\n"
        "debounce core - membrane domes bounce for milliseconds). 10k pull-ups keep idle columns\n"
        "high. 100R sits in ALL 8 lines: the keypad ribbon is unkeyed, so a shifted/reversed plug-in\n"
        "can short a driven row to another driven line - the resistors bound the fault current.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO): rows host-driven, columns keypad-driven reads.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "ROW1",
        2: "ROW2",
        3: "ROW3",
        4: "ROW4",
        5: "GND",
        6: "3V3",
        7: "COL1",
        8: "COL2",
        9: "COL3",
        10: "COL4",
        11: "GND",
        12: "3V3",
    })

    # Keypad ribbon socket: the common 4x4 membrane pinout is ROW1-4 then COL1-4.
    j2x, j2y = 130.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x08", "J2", "KEYPAD 1x8 SOCKET",
        "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "",
        "Socket for the common 8-pin 4x4 membrane keypad ribbon",
        [str(pin) for pin in range(1, 9)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 1x8 pin socket 2.54 mm",
            "PlugIn": "4x4 membrane keypad, 8-pin ribbon (ROW1-4, COL1-4)",
        },
    )
    j2_nets = ["ROW1_K", "ROW2_K", "ROW3_K", "ROW4_K",
               "COL1_K", "COL2_K", "COL3_K", "COL4_K"]
    for pin, net in enumerate(j2_nets, 1):
        sch.label(net, j2x - 5.08, j2y - 7.62 + 2.54 * (pin - 1), f"j2/{pin}", 180)

    sch.text("SERIES 100R ON ALL LINES + COLUMN PULL-UPS", 20, 108, 2.5,
             "series-heading", True)
    for i in range(4):
        sch.passive(
            "Device:R", f"R{i + 1}", "100R", R0603, 30 + 14 * i, 122,
            f"ROW{i + 1}", f"ROW{i + 1}_K",
            description=f"Row {i + 1} series resistor (host-driven; miswire current bound)",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
        sch.passive(
            "Device:R", f"R{i + 5}", "100R", R0603, 86 + 14 * i, 122,
            f"COL{i + 1}_K", f"COL{i + 1}",
            description=f"Column {i + 1} series resistor (keypad-driven read line)",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
        sch.passive(
            "Device:R", f"R{i + 9}", "10k", R0603, 142 + 14 * i, 122,
            "3V3", f"COL{i + 1}_K",
            description=f"Column {i + 1} pull-up: idle high, pressed key pulls low via the row",
            fields=resistor_fields("RC0603FR-0710KL"),
        )

    sch.text("OPTIONAL ESD ARRAYS (DNP) AND DECOUPLING", 20, 140, 2.5, "esd-heading", True)
    for index, (ref, prefix) in enumerate((("D1", "ROW"), ("D2", "COL"))):
        dx, dy = 45 + 45 * index, 160.0
        sch.component(
            "Power_Protection:CDSOT236-0504C", ref, "CDSOT236-0504C",
            "Package_TO_SOT_SMD:SOT-23-6",
            "https://www.bourns.com/pdfs/cdsot236-0504.pdf",
            f"4-channel ESD/TVS array on the keypad-side {prefix} lines (fit for harsh ESD)",
            ["1", "2", "3", "4", "5", "6"], dx, dy, dnp=True,
            fields={"Manufacturer": "Bourns", "MPN": "CDSOT236-0504C"},
        )
        sch.label(f"{prefix}1_K", dx - 12.7, dy - 2.54, f"{ref.lower()}/io1", 180)
        sch.label(f"{prefix}2_K", dx - 12.7, dy + 2.54, f"{ref.lower()}/io2", 180)
        sch.label(f"{prefix}3_K", dx + 12.7, dy - 2.54, f"{ref.lower()}/io3")
        sch.label(f"{prefix}4_K", dx + 12.7, dy + 2.54, f"{ref.lower()}/io4")
        sch.label("3V3", dx, dy - 12.7, f"{ref.lower()}/vp")
        sch.label("GND", dx, dy + 12.7, f"{ref.lower()}/vn")
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 145, 160, "3V3", "GND",
        description="Rail decoupling for the pull-ups / TVS rail clamp",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 163, 160)
    sch.power_flag("#FLG02", "GND", 177, 160)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 ROW1  2 ROW2  3 ROW3  4 ROW4  5 GND  6 3V3\n"
        "7 COL1  8 COL2  9 COL3  10 COL4  11 GND  12 3V3\n"
        "Rows are host outputs (drive one low at a time), columns are host inputs (10k pulled up).\n"
        "J2, pin 1 leftmost with the keypad face up: ROW1..ROW4 then COL1..COL4.",
        20, 190, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#12 4x4 matrix keypad interface, level L2, GPIO scan",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
