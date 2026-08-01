#!/usr/bin/env python3
"""Generate the AXS-022 dual IR reflective sensor PMOD module design.

Catalog entry #22 (L1, GPIO) in boards/sensor-modules/README.md. Two
QRE1113GR reflective pairs (IR LED + phototransistor) for edge/line
detection: each collector is pulled up to 3V3 and goes low over a
reflective surface.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file


def relax_open_emitter_vs_power_out(root: Path, project: str) -> None:
    """Downgrade the ERC pin matrix cell open_emitter <-> power_out to OK.

    The QRE1113 phototransistor emitters tie straight to the GND rail, which
    also carries the mandatory PWR_FLAG (a power-output pin). That is a
    perfectly valid common-emitter hookup, but KiCad's default conflict
    matrix marks open-emitter-to-power-output as an error. Relax exactly that
    one cell (indices 10 = open emitter, 8 = power output) for this project.
    """
    import json

    pro = root / f"{project}.kicad_pro"
    data = json.loads(pro.read_text(encoding="utf-8"))
    pin_map = data["erc"]["pin_map"]
    pin_map[10][8] = 0
    pin_map[8][10] = 0
    pro.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

PROJECT = "axs-022-ir-reflective"

QRE1113_DATASHEET = "https://www.onsemi.com/pdf/datasheet/qre1113-d.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def qre1113(sch, lib_id: str, reference: str, x: float, y: float, index: int) -> None:
    """One QRE1113GR: A/K on the left, phototransistor C/E on the right."""
    sch.component(
        lib_id, reference, "QRE1113GR",
        "OptoDevice:OnSemi_CASE100CY",
        QRE1113_DATASHEET,
        "Reflective object sensor, IR LED + phototransistor, SMD",
        ["1", "2", "3", "4"], x, y,
        fields={"Manufacturer": "onsemi", "MPN": "QRE1113GR"},
    )
    key = reference.lower()
    sch.label(f"IR{index}_LED", x - 7.62, y - 2.54, f"{key}/anode", 180)
    sch.label("GND", x - 7.62, y + 2.54, f"{key}/cathode", 180)
    sch.label(f"IR{index}_SENSE", x + 7.62, y - 2.54, f"{key}/collector")
    sch.label("GND", x + 7.62, y + 2.54, f"{key}/emitter")


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-022 Dual IR Reflective Sensor PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #22 - level L1 (GPIO input)",
            "2x QRE1113GR reflective pairs for edge/line detection",
            "PMOD Type 1: 1 IR1, 2 IR2 (low over a reflective surface), rest NC",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    qre = sch.use_symbol("Sensor_Proximity", "QRE1113GR")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("DUAL QRE1113 IR REFLECTIVE SENSORS", 20, 20, 2.5, "heading", True)
    sch.text(
        "GPIO lesson: line following / edge detection. Each QRE1113 shines an IR LED at the\n"
        "surface ~3 mm away; a reflective (white) surface bounces light into the phototransistor,\n"
        "which pulls the 10k-loaded collector low. Two sensors give left/right line sensing.\n"
        "Nominal LED current is ~28 mA at 100R; see README on the 100R-vs-82R choice.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "IR1",
        2: "IR2",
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

    qre1113(sch, qre, "U1", 120.0, 60.0, 1)
    qre1113(sch, qre, "U2", 120.0, 85.0, 2)

    sch.text("LED BALLAST, PULL-UPS, SERIES PROTECTION", 20, 105, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 120, "3V3", "IR1_LED",
        description="IR1 LED ballast, ~28 mA from 3.3 V",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 120, "3V3", "IR1_SENSE",
        description="IR1 phototransistor collector load",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R3", "100R", R0603, 58, 120, "IR1_SENSE", "IR1",
        description="Series protection on the module-driven IR1 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R4", "100R", R0603, 72, 120, "3V3", "IR2_LED",
        description="IR2 LED ballast, ~28 mA from 3.3 V",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 86, 120, "3V3", "IR2_SENSE",
        description="IR2 phototransistor collector load",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R6", "100R", R0603, 100, 120, "IR2_SENSE", "IR2",
        description="Series protection on the module-driven IR2 line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 114, 120, "3V3", "GND",
        description="Local decoupling for the switched LED currents",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 132, 120)
    sch.power_flag("#FLG02", "GND", 146, 120)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 IR1    2 IR2    3 NC    4 NC    5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC    10 NC   11 GND  12 3V3\n"
        "IR1/IR2 idle high; low over a reflective surface at ~3 mm.",
        20, 145, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#22 dual QRE1113 IR reflective, level L1, GPIO",
    })
    relax_open_emitter_vs_power_out(ROOT, PROJECT)
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
