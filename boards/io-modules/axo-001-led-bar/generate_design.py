#!/usr/bin/env python3
"""Generate the AXO-001 LED bar + traffic light PMOD module design.

Catalog entry #1 (L1, GPIO) in boards/io-modules/README.md - the first-blinky
board of the output line. Eight discrete 0603 green LEDs form the bar; the
three traffic LEDs (red/yellow/green) are wired IN PARALLEL with bar segments
1-3 through their own ballast resistors, so PMOD pins 1-3 drive the traffic
light AND the bar LSBs at the same time - two lessons on one 8-pin PMOD.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-001-led-bar"

R0603 = "Resistor_SMD:R_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
KINGBRIGHT = "https://www.kingbrightusa.com/images/catalog/SPEC/APT1608SGC.pdf"

BAR_LEDS = [  # (ref, colour value, MPN, anode net, driven-from net)
    (f"D{i + 1}", "GREEN", "APT1608SGC", f"BAR{i}_A", f"BAR{i}") for i in range(8)
]
TRAFFIC_LEDS = [
    ("D9", "RED", "APT1608SURCK", "TRAF_R_A", "BAR0"),
    ("D10", "YELLOW", "APT1608SYCK", "TRAF_Y_A", "BAR1"),
    ("D11", "GREEN", "APT1608SGC", "TRAF_G_A", "BAR2"),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def led(sch: SchematicBuilder, ref: str, colour: str, mpn: str,
        anode_net: str, x: float, y: float, what: str) -> None:
    sch.component(
        "Device:LED", ref, colour, LED0603, KINGBRIGHT, what,
        ["1", "2"], x, y,
        fields={"Manufacturer": "Kingbright", "MPN": mpn},
    )
    sch.label("GND", x - 3.81, y, f"{ref.lower()}/k", 180)
    sch.label(anode_net, x + 3.81, y, f"{ref.lower()}/a")


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-001 LED Bar + Traffic Light PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #1 - level L1 (first blinky, GPIO)",
            "PMOD Type 1: 1-4 BAR0-3, 7-10 BAR4-7; BAR0-2 double as traffic R/Y/G",
            "All lines host-driven: pin -> 330R -> LED -> GND; no module-driven lines",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # --- symbols -----------------------------------------------------------
    sch.use_symbol("Device", "LED")
    sch.use_symbol("Device", "R")

    # --- headings ------------------------------------------------------------
    sch.text("LED BAR + TRAFFIC LIGHT (ONE PMOD, TWO LESSONS)", 20, 18, 2.5, "heading", True)
    sch.text(
        "DESIGN DECISION: 8 discrete 0603 green LEDs form the bar (no 10-seg bar-graph package -\n"
        "discrete 0603s are stock-footprint, cheaper, and panel-trivial). The 3 traffic LEDs (R/Y/G)\n"
        "are wired IN PARALLEL with bar segments 0-2 through their OWN 330R ballast resistors, so\n"
        "PMOD pins 1-3 light the traffic head AND the bar LSBs together: 8 pins, 11 LEDs, 2 lessons.\n"
        "Every line is host-driven (pin -> 330R -> LED -> GND); ~3-5 mA per LED at 3.3 V.",
        20, 32, 1.25, "heading-note",
    )

    # --- PMOD plug (Type 1 GPIO) ---------------------------------------------
    sch.pmod_plug("J1", 45.72, 62, {
        1: "BAR0",
        2: "BAR1",
        3: "BAR2",
        4: "BAR3",
        5: "GND",
        6: "3V3",
        7: "BAR4",
        8: "BAR5",
        9: "BAR6",
        10: "BAR7",
        11: "GND",
        12: "3V3",
    })

    # --- bar: 8x (330R + green LED) ------------------------------------------
    sch.text("BAR SEGMENTS 0-7 (GREEN)", 20, 88, 2.5, "bar-heading", True)
    for i, (ref, colour, mpn, anode, pin_net) in enumerate(BAR_LEDS):
        x = 30 + 15.24 * i
        sch.passive(
            "Device:R", f"R{i + 1}", "330R", R0603, x, 100, pin_net, anode,
            description=f"Ballast for bar segment {i}",
            fields=resistor_fields("RC0603FR-07330RL"),
        )
        led(sch, ref, colour, mpn, anode, x, 112, f"Bar segment {i} (green 0603)")

    # --- traffic light: R/Y/G in parallel with BAR0-2 -------------------------
    sch.text("TRAFFIC LIGHT (PARALLEL WITH BAR0-2)", 20, 126, 2.5, "traffic-heading", True)
    for i, (ref, colour, mpn, anode, pin_net) in enumerate(TRAFFIC_LEDS):
        x = 30 + 15.24 * i
        sch.passive(
            "Device:R", f"R{9 + i}", "330R", R0603, x, 138, pin_net, anode,
            description=f"Ballast for traffic {colour.lower()} LED (shares {pin_net} with the bar)",
            fields=resistor_fields("RC0603FR-07330RL"),
        )
        led(sch, ref, colour, mpn, anode, x, 150,
            f"Traffic {colour.lower()} LED, parallel with bar segment {i}")

    # ERC source markers: the PMOD host supplies both rails.
    sch.power_flag("#FLG01", "3V3", 110, 138)
    sch.power_flag("#FLG02", "GND", 124, 138)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 BAR0+TRAF_R   2 BAR1+TRAF_Y   3 BAR2+TRAF_G   4 BAR3   5 GND   6 3V3\n"
        "7 BAR4          8 BAR5          9 BAR6          10 BAR7  11 GND  12 3V3",
        20, 168, 1.15, "pinmap", True,
    )
    sch.text(
        "LESSON IDEAS\n"
        "- First blinky, binary up/down counters on the bar, PWM dimming, Knight Rider chaser.\n"
        "- Traffic-light state machine on pins 1-3 (the bar LSBs mirror it - that IS the lesson:\n"
        "  one net, two loads, each with its own ballast so brightness stays independent).",
        20, 186, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#1 LED bar + traffic light, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
