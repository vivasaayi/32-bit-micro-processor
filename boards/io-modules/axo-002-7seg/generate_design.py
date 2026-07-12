#!/usr/bin/env python3
"""Generate the AXO-002 4-digit 7-segment direct-scan dual-PMOD module design.

Catalog entry #2 (L2, GPIO x12 multiplex) in boards/io-modules/README.md.
A Kingbright CA56-12SEKWA 4-digit COMMON-ANODE display with NOTHING between
the FPGA and the segments - the multiplexed scan (1 kHz refresh, per-digit
duty) is done in fabric, which is the whole point. Needs BOTH adjacent host
PMOD sockets, like the camera module (axs-050): J1 = segment cathodes,
J3 = digit enables.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-002-7seg"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

# CA56-12SEKWA stock symbol pin table (segment cathodes left, digit common
# anodes right). (display pin, segment name, local y) - label goes to
# (x - 27.94, y_sym - local_y).
SEGMENT_PINS = [
    ("11", "A", 7.62),
    ("7", "B", 5.08),
    ("4", "C", 2.54),
    ("2", "D", 0.0),
    ("1", "E", -2.54),
    ("10", "F", -5.08),
    ("5", "G", -7.62),
    ("3", "DP", -10.16),
]
DIGIT_PINS = [  # (display pin, digit index, local y) at x + 27.94
    ("12", 1, -2.54),
    ("9", 2, -5.08),
    ("8", 3, -7.62),
    ("6", 4, -10.16),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-002 4-Digit 7-Segment Direct-Scan Dual-PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #2 - level L2 (display multiplexing in fabric)",
            "Spans TWO adjacent host PMODs: J1 = SEG_A..G/DP cathodes, J3 = DIG1-4 enables",
            "Common anode: segments AND digit enables are ACTIVE-LOW at the PMOD pins",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # --- symbols -----------------------------------------------------------
    display = sch.use_symbol("Display_Character", "CA56-12SEKWA")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Transistor_FET", "AO3401A")

    # --- headings ------------------------------------------------------------
    sch.text("4-DIGIT 7-SEGMENT, DIRECT SCAN (DUAL PMOD)", 20, 18, 2.5, "heading", True)
    sch.text(
        "No controller chip ON PURPOSE: the FPGA scans the digits itself (seg7_scan core, ~1 kHz\n"
        "refresh, per-digit duty for dimming). COMMON-ANODE display, so everything is ACTIVE-LOW:\n"
        "a segment lights when its cathode is driven LOW through the 220R; a digit lights while its\n"
        "P-FET gate is driven LOW (10k gate pull-ups keep all digits OFF until the host drives them).\n"
        "Requires BOTH adjacent PMOD sockets on the ECP5 host, like the camera module.",
        20, 32, 1.25, "heading-note",
    )

    # --- PMOD A: segment cathodes ---------------------------------------------
    sch.pmod_plug("J1", 45.72, 62, {
        1: "SEG_A",
        2: "SEG_B",
        3: "SEG_C",
        4: "SEG_D",
        5: "GND",
        6: "3V3",
        7: "SEG_E",
        8: "SEG_F",
        9: "SEG_G",
        10: "SEG_DP",
        11: "GND",
        12: "3V3",
    }, value="PMOD A: SEGMENTS")

    # --- PMOD B: digit enables -------------------------------------------------
    sch.pmod_plug("J3", 45.72, 97, {
        1: "DIG1",
        2: "DIG2",
        3: "DIG3",
        4: "DIG4",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    }, value="PMOD B: DIGITS")

    # --- display ---------------------------------------------------------------
    u1x, u1y = 160.0, 70.0
    sch.component(
        display, "U1", "CA56-12SEKWA", "Display_7Segment:CA56-12SEKWA",
        "https://www.kingbrightusa.com/images/catalog/SPEC/CA56-12SEKWA.pdf",
        "4-digit 0.56in common-anode 7-segment display, super bright orange",
        [str(pin) for pin in range(1, 13)], u1x, u1y,
        fields={"Manufacturer": "Kingbright", "MPN": "CA56-12SEKWA"},
    )
    for pin, seg, local_y in SEGMENT_PINS:
        sch.label(f"SEG_{seg}_K", u1x - 27.94, u1y - local_y, f"u1/seg-{seg.lower()}", 180)
    for pin, digit, local_y in DIGIT_PINS:
        sch.label(f"DIG{digit}_A", u1x + 27.94, u1y - local_y, f"u1/dig{digit}")

    # --- segment ballast resistors ----------------------------------------------
    sch.text("SEGMENT BALLAST (FPGA SINKS THROUGH THESE - ACTIVE-LOW)", 20, 118, 2.5,
             "segment-heading", True)
    for i, (pin, seg, local_y) in enumerate(SEGMENT_PINS):
        sch.passive(
            "Device:R", f"R{i + 1}", "220R", R0603, 30 + 15.24 * i, 130,
            f"SEG_{seg}", f"SEG_{seg}_K",
            description=f"Segment {seg} cathode ballast (host pin sinks segment current)",
            fields=resistor_fields("RC0603FR-07220RL"),
        )

    # --- digit high-side P-FET switches -------------------------------------------
    sch.text("DIGIT HIGH-SIDE SWITCHES (P-FET, ACTIVE-LOW ENABLE)", 20, 148, 2.5,
             "digit-heading", True)
    for i in range(4):
        digit = i + 1
        qx = 40 + 40.64 * i
        sch.component(
            "Transistor_FET:AO3401A", f"Q{digit}", "AO3401A", SOT23,
            "http://www.aosmd.com/pdfs/datasheet/AO3401A.pdf",
            f"Digit {digit} common-anode high-side switch (P-channel, -4 A)",
            ["1", "2", "3"], qx, 162,
            fields={"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3401A"},
        )
        sch.label(f"DIG{digit}_G", qx - 5.08, 162, f"q{digit}/gate", 180)
        sch.label("3V3", qx + 2.54, 162 + 5.08, f"q{digit}/source")
        sch.label(f"DIG{digit}_A", qx + 2.54, 162 - 5.08, f"q{digit}/drain")
        sch.passive(
            "Device:R", f"R{9 + i}", "1k", R0603, qx + 12.7, 162,
            f"DIG{digit}", f"DIG{digit}_G",
            description=f"Digit {digit} gate series resistor from PMOD B",
            fields=resistor_fields("RC0603FR-071KL"),
        )
        sch.passive(
            "Device:R", f"R{13 + i}", "10k", R0603, qx + 22.86, 162,
            "3V3", f"DIG{digit}_G",
            description=f"Digit {digit} gate pull-up: digit OFF until the host drives DIG{digit} low",
            fields=resistor_fields("RC0603FR-0710KL"),
        )

    # --- decoupling and flags ------------------------------------------------------
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 210, 162, "3V3", "GND",
        description="Rail decoupling at the digit switches",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.power_flag("#FLG01", "3V3", 224, 162)
    sch.power_flag("#FLG02", "GND", 238, 162)

    sch.text(
        "PMOD PIN MAPS (HOST VIEWPOINT - ALL ACTIVE-LOW)\n"
        "J1 (PMOD A): 1 SEG_A  2 SEG_B  3 SEG_C  4 SEG_D  5 GND  6 3V3\n"
        "             7 SEG_E  8 SEG_F  9 SEG_G  10 SEG_DP  11 GND  12 3V3\n"
        "J3 (PMOD B): 1 DIG1  2 DIG2  3 DIG3  4 DIG4  5 GND  6 3V3  7-10 NC  11 GND  12 3V3\n"
        "Drive one DIGn low at a time, present that digit's segment pattern (low = lit),\n"
        "rotate at ~1 kHz. Per-digit on-time = brightness (PWM dimming lesson).",
        20, 186, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#2 4-digit 7-seg direct scan, level L2, GPIO x12 (dual PMOD)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
