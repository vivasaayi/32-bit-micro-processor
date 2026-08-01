#!/usr/bin/env python3
"""Generate the AXO-009 buzzer pack (active + passive) PMOD module design.

Catalog entry #9 (L2, GPIO/PWM) in boards/io-modules/README.md. Two sound
sources on one PMOD, and the CONTRAST is the lesson: the active magnetic
buzzer has its own oscillator (drive it high, it beeps at its fixed pitch),
the passive piezo is yours to drive (PWM frequency = pitch, duty = volume-ish).
Each has its own AO3400A low-side N-FET switch. The magnetic buzzer is an
inductive load and gets a flyback diode; the piezo is a capacitive load and
gets a bleed resistor instead - documented on the sheet.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import (
    SYMBOLS,
    SchematicBuilder,
    extract_symbol_block,
    generate_project_file,
)

PROJECT = "axo-009-buzzer"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def nfet(sch: SchematicBuilder, ref: str, x: float, y: float,
         gate_net: str, drain_net: str, what: str) -> None:
    sch.component(
        "Transistor_FET:AO3400A", ref, "AO3400A", SOT23,
        "http://www.aosmd.com/pdfs/datasheet/AO3400A.pdf", what,
        ["1", "2", "3"], x, y,
        fields={"Manufacturer": "Alpha & Omega Semiconductor", "MPN": "AO3400A"},
    )
    sch.label(gate_net, x - 5.08, y, f"{ref.lower()}/gate", 180)
    sch.label("GND", x + 2.54, y + 5.08, f"{ref.lower()}/source")
    sch.label(drain_net, x + 2.54, y - 5.08, f"{ref.lower()}/drain")


def buzzer(sch: SchematicBuilder, ref: str, value: str, footprint: str,
           mpn: str, low_net: str, x: float, y: float, what: str) -> None:
    sch.component(
        "Device:Buzzer", ref, value, footprint, "", what,
        ["1", "2"], x, y,
        fields={"Manufacturer": "TBD", "MPN": mpn},
    )
    sch.label("3V3", x - 2.54, y - 2.54, f"{ref.lower()}/plus", 180)
    sch.label(low_net, x - 2.54, y + 2.54, f"{ref.lower()}/minus", 180)


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-009 Buzzer Pack (Active + Passive) PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #9 - level L2 (on/off vs PWM pitch)",
            "PMOD Type 1: 1 BUZZ_ACT (active buzzer), 2 BUZZ_PWM (passive piezo)",
            "Low-side AO3400A switches; flyback diode on the magnetic buzzer only",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    # --- symbols -----------------------------------------------------------
    sch.use_symbol("Device", "Buzzer")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Transistor_FET", "AO3400A")
    sch.use_symbol("Diode", "1N4148WS")

    # --- headings ------------------------------------------------------------
    sch.text("BUZZER PACK: ACTIVE vs PASSIVE (THE CONTRAST IS THE LESSON)", 20, 18, 2.5,
             "heading", True)
    sch.text(
        "BZ1 is an ACTIVE magnetic buzzer: built-in oscillator, drive BUZZ_ACT high and it beeps\n"
        "at its fixed pitch (on/off lesson). BZ2 is a PASSIVE piezo: no oscillator - the FPGA IS\n"
        "the oscillator (PWM frequency = pitch, duty = loudness-ish; melodies, alarms, sirens).\n"
        "BZ1 is an inductive coil, so D1 clamps the turn-off flyback spike. BZ2 is a capacitive\n"
        "disc - no flyback needed; R5 bleeds its stored charge so it does not stay biased.",
        20, 32, 1.25, "heading-note",
    )

    # --- PMOD plug (Type 1 GPIO) ---------------------------------------------
    sch.pmod_plug("J1", 45.72, 62, {
        1: "BUZZ_ACT",
        2: "BUZZ_PWM",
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

    # --- active buzzer channel -------------------------------------------------
    sch.text("ACTIVE BUZZER (BUZZ_ACT = ON/OFF)", 110, 42, 2.5, "act-heading", True)
    buzzer(
        sch, "BZ1", "ACTIVE 3.3V", "Buzzer_Beeper:MagneticBuzzer_Kobitone_254-EMB84Q-RO",
        "TBD: 3.3 V active magnetic buzzer (Kobitone 254-EMB84Q-RO footprint)",
        "ACT_SW", 130, 55,
        "Active magnetic buzzer: built-in oscillator, fixed pitch",
    )
    dx, dy = 160.0, 55.0
    sch.component(
        "Diode:1N4148WS", "D1", "1N4148WS", "Diode_SMD:D_SOD-323",
        "https://assets.nexperia.com/documents/data-sheet/1N4148WS.pdf",
        "Flyback clamp across the magnetic buzzer coil (cathode to 3V3)",
        ["1", "2"], dx, dy,
        fields={"Manufacturer": "Nexperia", "MPN": "1N4148WS,115"},
    )
    sch.label("3V3", dx - 3.81, dy, "d1/k", 180)
    sch.label("ACT_SW", dx + 3.81, dy, "d1/a")
    nfet(sch, "Q1", 130, 80, "BUZZ_ACT_G", "ACT_SW",
         "Active-buzzer low-side switch")
    sch.passive(
        "Device:R", "R1", "1k", R0603, 155, 80, "BUZZ_ACT", "BUZZ_ACT_G",
        description="Q1 gate series resistor from PMOD pin 1",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 170, 80, "BUZZ_ACT_G", "GND",
        description="Q1 gate pull-down: buzzer silent until the host drives BUZZ_ACT",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    # --- passive piezo channel ---------------------------------------------------
    sch.text("PASSIVE PIEZO (BUZZ_PWM = YOUR OSCILLATOR)", 110, 102, 2.5, "pwm-heading", True)
    buzzer(
        sch, "BZ2", "PIEZO PASSIVE", "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
        "TBD: 12 mm passive piezo buzzer, 7.6 mm pin pitch",
        "PZ_SW", 130, 115,
        "Passive piezo disc: no oscillator, host PWM sets the pitch",
    )
    sch.passive(
        "Device:R", "R5", "1k", R0603, 160, 115, "3V3", "PZ_SW",
        description="Bleed resistor in parallel with the piezo (capacitive load: discharge path, no flyback)",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    nfet(sch, "Q2", 130, 140, "BUZZ_PWM_G", "PZ_SW",
         "Piezo low-side switch (PWM-driven)")
    sch.passive(
        "Device:R", "R3", "1k", R0603, 155, 140, "BUZZ_PWM", "BUZZ_PWM_G",
        description="Q2 gate series resistor from PMOD pin 2",
        fields=resistor_fields("RC0603FR-071KL"),
    )
    sch.passive(
        "Device:R", "R4", "10k", R0603, 170, 140, "BUZZ_PWM_G", "GND",
        description="Q2 gate pull-down: piezo silent until the host drives BUZZ_PWM",
        fields=resistor_fields("RC0603FR-0710KL"),
    )

    # --- decoupling and flags -------------------------------------------------------
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 100, "3V3", "GND",
        description="Rail decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.power_flag("#FLG01", "3V3", 30, 120)
    sch.power_flag("#FLG02", "GND", 44, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 BUZZ_ACT   2 BUZZ_PWM   3 NC   4 NC    5 GND   6 3V3\n"
        "7 NC         8 NC         9 NC   10 NC   11 GND  12 3V3",
        20, 168, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- Both lines host-driven; gates pulled down so an unconfigured FPGA stays silent.\n"
        "- BZ1 (inductive): flyback diode D1, cathode to 3V3. BZ2 (capacitive): bleed R5, no diode.\n"
        "- Piezo pitch range worth exploring: ~200 Hz to ~10 kHz; resonance near 4 kHz is loudest.",
        20, 186, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#9 buzzer pack (active + passive), level L2, GPIO/PWM",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
