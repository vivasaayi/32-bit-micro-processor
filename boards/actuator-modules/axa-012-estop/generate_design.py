#!/usr/bin/env python3
"""Generate the AXA-012 e-stop / power gate PMOD module design.

Catalog entry #12 (L2) in boards/actuator-modules/README.md. High-side P-FET
power gate: VIN (5-24 V) passes to VOUT only while BOTH the normally-closed
mushroom-button loop is intact AND the host drives EN high. The series
loop + NFET pull-down path is a discrete AND gate; the no-auto-relatch policy
is enforced in fabric (the safety lesson), not in silicon.

Gate network: R1 10k VIN->PGATE (default OFF), pull-down path
PGATE -> R2 10k -> NC loop -> 2N7002 -> GND, D1 10 V zener clamps Vsg so the
AO3401A +/-12 V gate limit survives a 24 V rail (divider alone gives VIN/2).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-012-estop"

R0603 = "Resistor_SMD:R_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-012 E-Stop / Power Gate PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #12 - level L2 (safety-themed power gating)",
            "Power ON requires: NC loop closed AND host EN high - anything else = OFF",
            "SAFETY-THEMED LESSON ONLY - NOT A CERTIFIED SAFETY DEVICE",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    pfet = sch.use_symbol("Transistor_FET", "AO3401A")
    nfet = sch.use_symbol("Transistor_FET", "2N7002")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "D_Zener")

    sch.text("E-STOP / HIGH-SIDE POWER GATE", 20, 20, 2.5, "heading", True)
    sch.text(
        "Discrete AND gate in the power path. The P-FET gate only gets pulled low (= VOUT on)\n"
        "through a SERIES chain: R2 -> normally-closed mushroom loop (J4) -> Q2 (2N7002) -> GND.\n"
        "TRUTH TABLE: loop closed AND EN high -> ON; loop open (button hit / wire cut) -> OFF;\n"
        "EN low or host unpowered (R3 pull-down) -> OFF. The hardware is combinational - if the\n"
        "loop recloses while EN is still high, power RETURNS. The no-auto-relatch rule is the\n"
        "FABRIC lesson: your HDL must latch a STATUS drop and require a deliberate EN toggle.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "NOT A CERTIFIED SAFETY DEVICE. This is a teaching module: no redundancy, no\n"
        "monitored contacts, no rated stop category. Never make a person's safety depend\n"
        "on it. VIN 5-24 V, AO3401A: -30 V / -4 A abs max - derate to 2 A continuous.",
        20, 56, 1.4, "safety-warning", True,
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 95, {
        1: "EN",
        2: "STATUS",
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

    # Q1: high-side P-FET. Symbol geometry: G left, S bottom point, D top point;
    # electrically S = VIN rail, D = switched VOUT.
    q1x, q1y = 120.0, 55.0
    sch.component(
        pfet, "Q1", "AO3401A", SOT23, "https://aosmd.com/res/data_sheets/AO3401A.pdf",
        "P-channel MOSFET -30 V -4 A, SOT-23, high-side power switch",
        ["1", "2", "3"], q1x, q1y,
        fields={"Manufacturer": "Alpha & Omega", "MPN": "AO3401A"},
    )
    sch.label("PGATE", q1x - 5.08, q1y, "q1/g", 180)
    sch.label("VIN", q1x + 2.54, q1y + 5.08, "q1/s")
    sch.label("VOUT", q1x + 2.54, q1y - 5.08, "q1/d")

    # Q2: EN low-side switch in the gate pull-down chain.
    q2x, q2y = 120.0, 95.0
    sch.component(
        nfet, "Q2", "2N7002", SOT23, "https://www.onsemi.com/pdf/datasheet/2n7002-d.pdf",
        "N-channel MOSFET 60 V 115 mA, SOT-23, EN gate switch",
        ["1", "2", "3"], q2x, q2y,
        fields={"Manufacturer": "onsemi", "MPN": "2N7002LT1G"},
    )
    sch.label("EN", q2x - 5.08, q2y, "q2/g", 180)
    sch.label("GND", q2x + 2.54, q2y + 5.08, "q2/s")
    sch.label("LOOP_B", q2x + 2.54, q2y - 5.08, "q2/d")

    # Power terminals.
    j2x, j2y = 175.0, 45.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VIN 5-24V", MKDS2,
        "", "Gated supply input: 1 VIN (5-24 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VIN", j2x - 5.08, j2y, "j2/vin", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    j3x, j3y = 175.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "VOUT (GATED)", MKDS2,
        "", "Gated supply output: 1 VOUT, 2 GND",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VOUT", j3x - 5.08, j3y, "j3/vout", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    j4x, j4y = 175.0, 95.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J4", "E-STOP LOOP (NC)", MKDS2,
        "", "Normally-closed e-stop loop: wire a NC mushroom button (or a wire link) across 1-2; opening the loop kills VOUT",
        ["1", "2"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("LOOP_A", j4x - 5.08, j4y, "j4/a", 180)
    sch.label("LOOP_B", j4x - 5.08, j4y + 2.54, "j4/b", 180)

    sch.text("GATE NETWORK, EN PULL-DOWN, STATUS DIVIDER", 20, 120, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 135, "VIN", "PGATE",
        description="Gate pull-up: P-FET OFF unless the pull-down chain conducts",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R2", "10k", R0603, 44, 135, "PGATE", "LOOP_A",
        description="Gate series/divider resistor: with R1 sets Vsg = VIN/2 before the zener clamp",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    # D1 zener clamps Vsg to 10 V so 24 V rails stay inside the AO3401A +/-12 V gate rating.
    d1x, d1y = 58.0, 135.0
    sch.component(
        "Device:D_Zener", "D1", "10V zener", "Diode_SMD:D_SOD-123",
        "https://www.diodes.com/assets/Datasheets/ds30084.pdf",
        "Gate-source zener clamp: Vsg <= 10 V at any VIN in range",
        ["1", "2"], d1x, d1y,
        fields={"Manufacturer": "Diodes Inc.", "MPN": "TBD: BZT52C10-7-F"},
    )
    sch.label("VIN", d1x - 3.81, d1y, "d1/k", 180)
    sch.label("PGATE", d1x + 3.81, d1y, "d1/a")
    sch.passive(
        "Device:R", "R3", "10k", R0603, 72, 135, "EN", "GND",
        description="EN pull-down: unpowered/unconfigured host = OUTPUT OFF",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R4", "100k", R0603, 86, 135, "VOUT", "ST_DIV",
        description="STATUS divider top (sized for 24 V; repopulate for lower VIN - see README)",
        fields=resistor_fields("RC0603FR-07100KL"),
    )
    sch.passive(
        "Device:R", "R5", "10k", R0603, 100, 135, "ST_DIV", "GND",
        description="STATUS divider bottom: 24 V -> 2.18 V at the tap",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:R", "R6", "100R", R0603, 114, 135, "ST_DIV", "STATUS",
        description="Series protection on the module-driven STATUS line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    sch.power_flag("#FLG01", "3V3", 132, 135)
    sch.power_flag("#FLG02", "GND", 146, 135)
    sch.power_flag("#FLG03", "VIN", 160, 135)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 EN (host-driven)   2 STATUS (module-driven via 100R)   3-4/7-10 NC   5/11 GND   6/12 3V3\n"
        "STATUS tap = VOUT/11 (100k/10k): reads logic-high near 24 V rails only; repopulate\n"
        "R4 (12 V -> 39k, 5 V -> 10k) to keep the tap near 2.5 V on lower rails.",
        20, 158, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#12 e-stop / power gate, level L2 (NOT a certified safety device)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
