#!/usr/bin/env python3
"""Generate the AXO-003 shift-register lab PMOD module design.

Catalog entry #3 (L2, serial shift) in boards/io-modules/README.md. Two
cascaded 74HC595 shift registers: the first drives a single-digit 7-segment
display, the second drives 8 discrete LEDs. The QH' -> SER cascade IS the
lesson: bit-bang the chain first, then recognise you just invented SPI.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-003-shift-lab"

HC595_DATASHEET = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

# KCSC02-105 (single-digit 0.2in COMMON-CATHODE) segment pin table:
# (segment, display pin, local y at x-7.62).
KCSC_SEGMENTS = [
    ("A", "7", 7.62),
    ("B", "6", 5.08),
    ("C", "4", 2.54),
    ("D", "2", 0.0),
    ("E", "1", -2.54),
    ("F", "9", -5.08),
    ("G", "10", -7.62),
    ("DP", "5", -10.16),
]

# 74HC595 output pin table: (Q name, pin, local y at x+10.16).
HC595_OUTPUTS = [
    ("QA", "15", 10.16),
    ("QB", "1", 7.62),
    ("QC", "2", 5.08),
    ("QD", "3", 2.54),
    ("QE", "4", 0.0),
    ("QF", "5", -2.54),
    ("QG", "6", -5.08),
    ("QH", "7", -7.62),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def place_hc595(sch: SchematicBuilder, lib_id: str, ref: str, x: float, y: float,
                ser_net: str, out_nets: list[str]) -> None:
    sch.component(
        lib_id, ref, "74HC595", SOIC16, HC595_DATASHEET,
        "8-bit serial-in parallel-out shift register with output latch",
        [str(p) for p in range(1, 17)], x, y,
        fields={"Manufacturer": "Nexperia", "MPN": "74HC595D,118"},
    )
    key = ref.lower()
    sch.label(ser_net, x - 10.16, y - 10.16, f"{key}/ser", 180)
    sch.label("SRCLK", x - 10.16, y - 5.08, f"{key}/srclk", 180)
    sch.label("SRCLR_N", x - 10.16, y - 2.54, f"{key}/srclr", 180)
    sch.label("RCLK", x - 10.16, y + 2.54, f"{key}/rclk", 180)
    sch.label("GND", x - 10.16, y + 5.08, f"{key}/oe", 180)  # ~OE grounded
    sch.label("3V3", x, y - 15.24, f"{key}/vcc")
    sch.label("GND", x, y + 17.78, f"{key}/gnd")
    for (qname, pin, local_y), net in zip(HC595_OUTPUTS, out_nets):
        sch.label(net, x + 10.16, y - local_y, f"{key}/{qname.lower()}")


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-003 Shift-Register Lab PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #3 - level L2 (roll-your-own SPI)",
            "2x 74HC595 cascade: U1 -> 7-seg digit, U2 -> 8 LEDs, QH' chains U1 to U2",
            "PMOD: 1 SER, 2 SRCLK, 3 RCLK, 4 ~SRCLR (10k pull-up); ~OE hard-wired low",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    hc595 = sch.use_symbol("74xx", "74HC595")
    display = sch.use_symbol("Display_Character", "KCSC02-105")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "LED")

    sch.text("SHIFT-REGISTER LAB (2x 74HC595 CASCADE)", 20, 18, 2.5, "heading", True)
    sch.text(
        "What SPI IS, taught by building it: clock SER data in on SRCLK edges, then pulse RCLK to\n"
        "latch all 16 bits at once. U1's QH' overflow feeds U2's SER - one 16-bit shift chain, the\n"
        "exact topology SPI daisy-chaining uses. U1 lights a single 7-seg digit (hex decode lesson),\n"
        "U2 lights 8 LEDs (bit-order lesson: watch your byte crawl through the chain).\n"
        "~SRCLR is pulled up (registers run by default); drive PMOD pin 4 low to blank the chain.",
        20, 34, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO) - bit-banged shift interface.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "SER",
        2: "SRCLK",
        3: "RCLK",
        4: "SRCLR_N",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # First 74HC595: segment driver (QA..QG = A..G, QH = DP).
    seg_nets = [f"SEG_{seg}" for seg, _, _ in KCSC_SEGMENTS]
    place_hc595(sch, hc595, "U1", 110, 70, "SER", seg_nets)
    sch.label("CASCADE", 110 + 10.16, 70 + 12.7, "u1/qh-prime")

    # Second 74HC595: LED driver.
    led_nets = [f"LED{i + 1}" for i in range(8)]
    place_hc595(sch, hc595, "U2", 110, 130, "CASCADE", led_nets)
    sch.no_connect(110 + 10.16, 130 + 12.7, "u2/qh-prime")

    # Single-digit common-cathode 7-segment display.
    u3x, u3y = 170.0, 65.0
    sch.component(
        display, "U3", "KCSC02-105", "Display_7Segment:KCSC02-105",
        "https://www.kingbrightusa.com/images/catalog/SPEC/KCSC02-105.pdf",
        "Single-digit 0.2in common-cathode 7-segment display, super bright orange",
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"], u3x, u3y,
        fields={"Manufacturer": "Kingbright", "MPN": "KCSC02-105"},
    )
    for seg, pin, local_y in KCSC_SEGMENTS:
        sch.label(f"SEG_{seg}_S", u3x - 7.62, u3y - local_y, f"u3/seg-{seg.lower()}", 180)
    sch.label("GND", u3x + 7.62, u3y + 7.62, "u3/cc1")   # CC pin 3
    sch.label("GND", u3x + 7.62, u3y + 10.16, "u3/cc2")  # CC pin 8

    # Segment ballast resistors: (3.3 - 2.0) V / 220R = ~6 mA per segment.
    sch.text("SEGMENT BALLAST (220R, ~6 mA/SEGMENT)", 20, 158, 2.5, "seg-heading", True)
    for i, (seg, pin, local_y) in enumerate(KCSC_SEGMENTS):
        sch.passive(
            "Device:R", f"R{i + 1}", "220R", R0603, 30 + 14 * i, 170,
            f"SEG_{seg}", f"SEG_{seg}_S",
            description=f"Segment {seg} ballast from U1 {HC595_OUTPUTS[i][0]}",
            fields=resistor_fields("RC0603FR-07220RL"),
        )

    # LED chain: 330R ballast + green 0603 LED per bit.
    sch.text("LED BANK (330R, ~4 mA/LED)", 20, 186, 2.5, "led-heading", True)
    for i in range(8):
        rx = 30 + 14 * i
        sch.passive(
            "Device:R", f"R{9 + i}", "330R", R0603, rx, 198,
            f"LED{i + 1}", f"LED{i + 1}_A",
            description=f"LED {i + 1} ballast from U2 {HC595_OUTPUTS[i][0]}",
            fields=resistor_fields("RC0603FR-07330RL"),
        )
        dx = 150 + 12 * i
        sch.component(
            "Device:LED", f"D{i + 1}", "GREEN", LED0603, KINGBRIGHT,
            f"LED bank bit {i + 1} (lit = logic 1 in U2 bit {HC595_OUTPUTS[i][0]})",
            ["1", "2"], dx, 198,
            fields={"Manufacturer": "Kingbright", "MPN": "APT1608SGC"},
        )
        sch.label("GND", dx - 3.81, 198, f"d{i + 1}/k", 180)
        sch.label(f"LED{i + 1}_A", dx + 3.81, 198, f"d{i + 1}/a")

    # ~SRCLR pull-up and decoupling.
    sch.passive(
        "Device:R", "R17", "10k", R0603, 150, 170, "3V3", "SRCLR_N",
        description="~SRCLR pull-up: shift chain runs even if the host leaves PMOD pin 4 floating",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 164, 170, "3V3", "GND",
        description="U1 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 178, 170, "3V3", "GND",
        description="U2 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 196, 170)
    sch.power_flag("#FLG02", "GND", 210, 170)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, HOST VIEWPOINT)\n"
        "1 SER   2 SRCLK   3 RCLK   4 ~SRCLR   5 GND   6 3V3\n"
        "7 NC    8 NC      9 NC     10 NC      11 GND  12 3V3\n"
        "Shift 16 bits MSB-first: first 8 land in U2 (LEDs), last 8 stay in U1 (7-seg).\n"
        "U1 QA..QG = segments A..G, QH = DP; U2 QA..QH = LED1..LED8. All outputs active-HIGH\n"
        "(common-cathode display, LED cathodes grounded). Both ~OE are hard-wired low.",
        20, 226, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#3 shift-register lab, level L2, serial shift chain",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
