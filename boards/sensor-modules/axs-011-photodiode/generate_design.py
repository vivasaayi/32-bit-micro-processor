#!/usr/bin/env python3
"""Generate the AXS-011 photodiode light-sensor PMOD module design.

Catalog entry #11 (L1, GPIO) in boards/sensor-modules/README.md. A BPW34S
photodiode reverse-biased into a 1M load resistor; the analog node feeds an
LMV7219 comparator against a trimmer threshold for a digital LIGHT output,
and is also brought out raw on PMOD pin 2 for probing.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-011-photodiode"

BPW34_DATASHEET = (
    "https://ams-osram.com/products/photodetectors/photodiodes/osram-bpw-34-s"
)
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
        title="AXS-011 Photodiode Light Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #11 - level L1 (GPIO input)",
            "BPW34S photodiode, photoconductive mode into a 1M load",
            "PMOD Type 1: 1 LIGHT (comparator), 2 LIGHT_RAW (analog node), rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    photodiode = sch.use_symbol("Sensor_Optical", "BPW34-SMD")
    comparator = sch.use_symbol("Comparator", "LMV7219M5")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "R_Potentiometer")
    sch.use_symbol("Device", "C")

    sch.text("BPW34S PHOTODIODE LIGHT SENSOR", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: an analog quantity squeezed through a comparator. D1 is reverse biased\n"
        "(cathode on 3V3); its photocurrent develops a light-proportional voltage across the 1M\n"
        "load R1, so the node rises with brightness. U1 slices it against the RV1 threshold ->\n"
        "LIGHT. The raw node is on PMOD pin 2 through R3 - scope it, see the analog truth.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "LIGHT",
        2: "LIGHT_RAW",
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

    # Photodiode: cathode (pin 1) to 3V3 = reverse bias; anode into the load.
    d1x, d1y = 115.0, 60.0
    sch.component(
        photodiode, "D1", "BPW34S",
        "OptoDevice:Osram_BPW34S-SMD",
        BPW34_DATASHEET,
        "Silicon PIN photodiode, 850 nm peak, SMD",
        ["1", "2"], d1x, d1y,
        fields={"Manufacturer": "ams-OSRAM", "MPN": "BPW34S"},
    )
    sch.label("3V3", d1x - 5.08, d1y, "d1/k", 180)
    sch.label("LIGHT_NODE", d1x + 2.54, d1y, "d1/a")

    # Comparator: +in = photodiode node, -in = trimmer threshold.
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
    sch.label("LIGHT_NODE", u1x - 7.62, u1y - 2.54, "u1/inp", 180)
    sch.label("LIGHT_TH", u1x - 7.62, u1y + 2.54, "u1/inn", 180)
    sch.label("LIGHT_CMP", u1x + 7.62, u1y, "u1/out")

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
    sch.label("LIGHT_TH", rv1x + 3.81, rv1y, "rv1/wiper")
    sch.label("GND", rv1x, rv1y + 3.81, "rv1/bottom")

    sch.text("LOAD, SERIES PROTECTION, DECOUPLING", 20, 110, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "1M", R0603, 30, 125, "LIGHT_NODE", "GND",
        description="Photoconductive load: photocurrent x 1M = node voltage",
        fields=resistor_fields("RC0603FR-071ML"),
    )
    sch.passive(
        "Device:R", "R2", "100R", R0603, 44, 125, "LIGHT_CMP", "LIGHT",
        description="Series protection on the module-driven LIGHT line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 58, 125, "LIGHT_NODE", "LIGHT_RAW",
        description="Series protection on the raw analog node brought out for probing",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 72, 125, "3V3", "GND",
        description="Comparator supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 125)
    sch.power_flag("#FLG02", "GND", 104, 125)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 LIGHT   2 LIGHT_RAW   3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC      8 NC          9 NC    10 NC   11 GND  12 3V3\n"
        "LIGHT is high when brightness exceeds the RV1 threshold; LIGHT_RAW is analog.",
        20, 150, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#11 BPW34S photodiode, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
