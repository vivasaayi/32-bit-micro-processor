#!/usr/bin/env python3
"""Generate the AXA-004 discrete H-bridge lab PMOD module design.

Catalog entry #4 (L4) in boards/actuator-modules/README.md. Four discrete
power FETs (2x AO3401A high-side, 2x AO3400A low-side) with NO driver IC and
NO hardware interlock: the FPGA fabric drives all four gate signals and must
guarantee dead time. Shoot-through is physically possible BY DESIGN - proving
(in a testbench) that your deadtime_gen makes it impossible is the lesson.

High-side topology, per half-bridge:
  PMOD HSx -100R-> small AO3400A level inverter (source GND) whose drain
  pulls the AO3401A gate low through a 10k series resistor, against a 10k
  pull-up to VM. Inverter ON -> gate at VM/2 -> Vsg = VM/2 (max 6 V at
  VM = 12 V, inside the AO3401A +/-12 V gate rating; 2.5 V at VM = 5 V,
  the AO3401A's specified enhancement point). The inversion is cancelled:
  HSx HIGH = high-side ON. LSx drives its AO3400A gate directly through
  100R: LSx HIGH = low-side ON. All four PMOD signals are ACTIVE-HIGH.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-004-hbridge-lab"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
AO3400A_DS = "https://aosmd.com/res/data_sheets/AO3400A.pdf"
AO3401A_DS = "https://aosmd.com/res/data_sheets/AO3401A.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-004 Discrete H-Bridge Lab PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #4 - level L4 (dead time the honest way)",
            "NO INTERLOCK: HSx+LSx high together = SHOOT-THROUGH. Fabric guarantees dead time",
            "Motor power VM 5-12 V on J2 screw terminal - NEVER through the PMOD",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    pfet = sch.use_symbol("Transistor_FET", "AO3401A")
    nfet = sch.use_symbol("Transistor_FET", "AO3400A")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("DISCRETE H-BRIDGE LAB - NO DRIVER IC, NO SAFETY NET", 20, 18, 2.5, "heading", True)
    sch.text(
        "Four power FETs, four gate signals, zero interlock silicon. The FPGA generates HS1/LS1/\n"
        "HS2/LS2 and the deadtime_gen core must PROVE (self-checking testbench: no overlap under\n"
        "any input sequence) that a high-side and its low-side are never on together. High-side\n"
        "gates go through small-NFET level inverters (an AO3401A gate must swing near VM, which\n"
        "the 3.3 V PMOD cannot reach), and the 10k/10k pull-up + series pair halves the swing so\n"
        "Vsg stays inside the +/-12 V gate rating at VM = 12 V. The inverter stage cancels the\n"
        "inversion: ALL FOUR PMOD SIGNALS ARE ACTIVE-HIGH (x = ON). The high-side path has one\n"
        "extra stage of delay - your dead time must cover the asymmetry (scope both gates!).",
        20, 30, 1.25, "heading-note",
    )
    sch.text(
        "SHOOT-THROUGH IS PHYSICALLY POSSIBLE BY DESIGN. HSx = LSx = 1 SHORTS VM TO\n"
        "GND THROUGH BOTH FETS. Bring the testbench proof before you bring a motor.\n"
        "VM RANGE 5-12 V (below 5 V the high-side barely enhances; above 12 V the\n"
        "divider exceeds the AO3401A gate rating). Flyback = FET body diodes only.",
        20, 55, 1.4, "shoot-warning", True,
    )

    # PMOD Type 1 (GPIO), all host-driven, all active-high.
    sch.pmod_plug("J1", 45.72, 95, {
        1: "HS1",
        2: "LS1",
        3: "HS2",
        4: "LS2",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Per-channel FETs. Symbol geometry: G left, S bottom point, D top point.
    for ch in (1, 2):
        base_y = 45.0 + 55.0 * (ch - 1)
        # High-side P-FET: S = VMOT, D = OUTx.
        qh_x, qh_y = 120.0, base_y
        sch.component(
            pfet, f"Q{3 * ch - 2}", "AO3401A", SOT23, AO3401A_DS,
            f"Channel {ch} high-side P-FET (-30 V -4 A)",
            ["1", "2", "3"], qh_x, qh_y,
            fields={"Manufacturer": "Alpha & Omega", "MPN": "AO3401A"},
        )
        sch.label(f"HG{ch}", qh_x - 5.08, qh_y, f"q{3 * ch - 2}/g", 180)
        sch.label("VMOT", qh_x + 2.54, qh_y + 5.08, f"q{3 * ch - 2}/s")
        sch.label(f"OUT{ch}", qh_x + 2.54, qh_y - 5.08, f"q{3 * ch - 2}/d")
        # Low-side N-FET: D = OUTx, S = GND.
        ql_x, ql_y = 120.0, base_y + 20.0
        sch.component(
            nfet, f"Q{3 * ch - 1}", "AO3400A", SOT23, AO3400A_DS,
            f"Channel {ch} low-side N-FET (30 V 5.7 A, logic level)",
            ["1", "2", "3"], ql_x, ql_y,
            fields={"Manufacturer": "Alpha & Omega", "MPN": "AO3400A"},
        )
        sch.label(f"LG{ch}", ql_x - 5.08, ql_y, f"q{3 * ch - 1}/g", 180)
        sch.label("GND", ql_x + 2.54, ql_y + 5.08, f"q{3 * ch - 1}/s")
        sch.label(f"OUT{ch}", ql_x + 2.54, ql_y - 5.08, f"q{3 * ch - 1}/d")
        # High-side level inverter N-FET: D pulls the P-FET gate low via 10k.
        qi_x, qi_y = 95.0, base_y + 10.0
        sch.component(
            nfet, f"Q{3 * ch}", "AO3400A", SOT23, AO3400A_DS,
            f"Channel {ch} high-side gate level inverter (cancels to active-high)",
            ["1", "2", "3"], qi_x, qi_y,
            fields={"Manufacturer": "Alpha & Omega", "MPN": "AO3400A"},
        )
        sch.label(f"IG{ch}", qi_x - 5.08, qi_y, f"q{3 * ch}/g", 180)
        sch.label("GND", qi_x + 2.54, qi_y + 5.08, f"q{3 * ch}/s")
        sch.label(f"HG{ch}_PD", qi_x + 2.54, qi_y - 5.08, f"q{3 * ch}/d")

    # Motor power input.
    j2x, j2y = 175.0, 45.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VM IN 5-12V", MKDS2,
        "", "Motor supply input: 1 VM (5-12 V - AO3401A gate divider limit), 2 GND",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VMOT", j2x - 5.08, j2y, "j2/vm", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Motor terminal.
    j3x, j3y = 175.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "MOTOR", MKDS2,
        "", "Bridge output: 1 OUT1, 2 OUT2",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("OUT1", j3x - 5.08, j3y, "j3/out1", 180)
    sch.label("OUT2", j3x - 5.08, j3y + 2.54, "j3/out2", 180)

    sch.text("GATE RESISTORS, LEVEL DIVIDERS, IDLE PULL-DOWNS, DECOUPLING", 20, 140, 2.5, "support-heading", True)
    for ch in (1, 2):
        x0 = 30.0 + 70.0 * (ch - 1)
        r = 6 * (ch - 1)
        sch.passive(
            "Device:R", f"R{r + 1}", "100R", R0603, x0, 155, f"HS{ch}", f"IG{ch}",
            description=f"HS{ch} inverter gate resistor",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
        sch.passive(
            "Device:R", f"R{r + 2}", "100R", R0603, x0 + 14, 155, f"LS{ch}", f"LG{ch}",
            description=f"LS{ch} gate resistor (damps gate ringing)",
            fields=resistor_fields("RC0603FR-07100RL"),
        )
        sch.passive(
            "Device:R", f"R{r + 3}", "10k", R0603, x0 + 28, 155, "VMOT", f"HG{ch}",
            description=f"HG{ch} pull-up to VM: high side OFF until the inverter conducts",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{r + 4}", "10k", R0603, x0 + 42, 155, f"HG{ch}", f"HG{ch}_PD",
            description=f"HG{ch} series half of the divider: Vsg = VM/2, gate rating safe to 12 V",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{r + 5}", "10k", R0603, x0, 170, f"HS{ch}", "GND",
            description=f"HS{ch} idle pull-down: unpowered host = bridge off",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{r + 6}", "10k", R0603, x0 + 14, 170, f"LS{ch}", "GND",
            description=f"LS{ch} idle pull-down: unpowered host = bridge off",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
    sch.passive(
        "Device:C", "C1", "10uF 25V X5R", C0805, 60, 170, "VMOT", "GND",
        description="VM bulk reservoir for bridge switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 25V X5R", C0805, 74, 170, "VMOT", "GND",
        description="VM bulk reservoir for bridge switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 50V X7R", C0603, 88, 170, "VMOT", "GND",
        description="VM high-frequency decoupling at the bridge",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )

    sch.power_flag("#FLG01", "3V3", 130, 170)
    sch.power_flag("#FLG02", "GND", 144, 170)
    sch.power_flag("#FLG03", "VMOT", 158, 170)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN, ALL ACTIVE-HIGH)\n"
        "1 HS1   2 LS1   3 HS2   4 LS2   5 GND   6 3V3\n"
        "7 NC    8 NC    9 NC    10 NC   11 GND  12 3V3\n"
        "Polarity per channel: HSx=1 -> inverter Q on -> P-FET gate at VM/2 -> HIGH SIDE ON\n"
        "(inversion cancelled). LSx=1 -> LOW SIDE ON (direct). Dead time is YOUR job.",
        20, 192, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#4 discrete H-bridge lab, level L4 (dead time in fabric)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
