#!/usr/bin/env python3
"""Generate the AXS-004 vibration-sensor PMOD module design.

Catalog entry #4 (L1, GPIO) in boards/sensor-modules/README.md. An SW-420
spring vibration element (mounted on a generic 1x02 THT pad pair) feeds an
RC filter and an LMV7219 comparator with a trimmer-set threshold, so the
host sees a clean push-pull digital pulse per shake.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-004-vibration"

LMV7219_DATASHEET = "https://www.ti.com/lit/ds/symlink/lmv7219.pdf"
TC33X_DATASHEET = "https://www.bourns.com/docs/Product-Datasheets/TC33.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-004 Vibration Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #4 - level L1 (GPIO input)",
            "SW-420 spring element + LMV7219 comparator, trimmer-set threshold",
            "PMOD Type 1: pin 1 VIB (push-pull, pulses on shake), rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    sch.use_symbol("Connector_Generic", "Conn_01x02")
    comparator = sch.use_symbol("Comparator", "LMV7219M5")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Device", "C")

    sch.text("SW-420 VIBRATION SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: turning a noisy mechanical contact into events. The SW-420 spring element\n"
        "chatters open/closed under vibration; a 1M pull-up biases it, a 10k/100nF RC smooths the\n"
        "chatter, and the LMV7219 compares against the RV1 trimmer threshold. Count pulses in\n"
        "fabric and integrate over time to grade shake intensity.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "VIB",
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

    # SW-420 spring element on a generic 2-pad THT footprint.
    j2x, j2y = 110.0, 60.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "SW-420 ELEMENT",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "",
        "SW-420 spring vibration element soldered across two THT pads (non-polarized)",
        ["1", "2"], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: SW-420 spring vibration element",
        },
    )
    sch.label("VIB_ELEM", j2x - 5.08, j2y, "j2/elem", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Comparator: +in = filtered element node, -in = trimmer threshold.
    u1x, u1y = 150.0, 65.0
    sch.component(
        comparator, "U1", "LMV7219M5",
        "Package_TO_SOT_SMD:SOT-23-5",
        LMV7219_DATASHEET,
        "7 ns push-pull comparator, 2.7-5 V, SOT-23-5",
        ["1", "2", "3", "4", "5"], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "LMV7219M5X"},
    )
    sch.label("3V3", u1x - 2.54, u1y - 7.62, "u1/vplus")
    sch.label("GND", u1x - 2.54, u1y + 7.62, "u1/vminus")
    sch.label("VIB_FILT", u1x - 7.62, u1y - 2.54, "u1/inp", 180)
    sch.label("VIB_TH", u1x - 7.62, u1y + 2.54, "u1/inn", 180)
    sch.label("VIB_CMP", u1x + 7.62, u1y, "u1/out")

    # Threshold trimmer: full 3V3..GND span on the track, wiper to -in.
    rv1x, rv1y = 150.0, 90.0
    sch.component(
        "Device:R_Potentiometer", "RV1", "10k TRIM",
        "Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical",
        TC33X_DATASHEET,
        "Threshold-set trimmer, 10k, Bourns TC33X",
        ["1", "2", "3"], rv1x, rv1y,
        fields={"Manufacturer": "Bourns", "MPN": "TC33X-2-103E"},
    )
    sch.label("3V3", rv1x, rv1y - 3.81, "rv1/top")
    sch.label("VIB_TH", rv1x + 3.81, rv1y, "rv1/wiper")
    sch.label("GND", rv1x, rv1y + 3.81, "rv1/bottom")

    sch.text("BIAS, FILTER, SERIES PROTECTION, DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "1M", R0603, 30, 125, "3V3", "VIB_ELEM",
        description="Element bias pull-up: node sits high, dips while the spring contact closes",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 125, "VIB_ELEM", "VIB_FILT",
        description="RC filter series element (with C2) smoothing contact chatter",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C2", "100nF 16V X7R", C0603, 58, 125, "VIB_FILT", "GND",
        description="RC filter capacitor (with R2), ~1 ms time constant",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 72, 125, "VIB_CMP", "VIB",
        description="Series protection on the module-driven VIB line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 86, 125, "3V3", "GND",
        description="Comparator supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 125)
    sch.power_flag("#FLG02", "GND", 118, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 VIB    2 NC     3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "VIB pulses low while the filtered element node dips below the RV1 threshold.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#4 SW-420 vibration sensor, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
