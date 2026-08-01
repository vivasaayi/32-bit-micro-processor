#!/usr/bin/env python3
"""Generate the AXA-001 TB6612FNG dual DC motor driver PMOD module design.

Catalog entry #1 (L2) in boards/actuator-modules/README.md. Toshiba TB6612FNG
dual H-bridge: two DC motors, PWM + direction per channel, STBY gate. Motor
power (VM, 2.5-13.5 V) enters on a screw terminal and never touches the PMOD;
the PMOD carries 3.3 V logic only and grounds join on the module.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-001-dc-motor"

TB6612_DATASHEET = "https://toshiba.semicon-storage.com/info/TB6612FNG_datasheet_en_20141001.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-001 TB6612FNG Dual DC Motor Driver PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #1 - level L2 (PWM + direction H-bridge)",
            "Motor power VM 2.5-13.5 V on J3 screw terminal - NEVER through the PMOD",
            "STBY pulled down 10k: drivers stay disabled until the host enables them",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    tb6612 = sch.use_symbol("Driver_Motor", "TB6612FNG")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("TB6612FNG DUAL DC MOTOR DRIVER", 20, 20, 2.5, "heading", True)
    sch.text(
        "PWM lesson: two H-bridges, each driven by PWMx + xIN1/xIN2 (CW/CCW/brake/stop truth\n"
        "table) at up to 100 kHz PWM. Pairs with AXA-003 (encoder interface) for the closed-loop\n"
        "PID lab. STBY idles LOW through R1, so both bridges stay safely disabled until the host\n"
        "FPGA deliberately drives PMOD pin 9 high. All PMOD lines here are host-driven.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "MOTOR POWER: VM = 2.5-13.5 V ON J3 ONLY (TB6612FNG absolute limits).\n"
        "The PMOD never carries motor current; grounds join on this module.\n"
        "NOTE: the TB6612FNG has no fault or current-sense output - documented\n"
        "exception to the actuator-line feedback rule.",
        20, 50, 1.4, "vm-warning", True,
    )

    # PMOD Type 1 (GPIO), all host-driven.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "PWMA",
        2: "AIN1",
        3: "AIN2",
        4: "PWMB",
        5: "GND",
        6: "3V3",
        7: "BIN1",
        8: "BIN2",
        9: "STBY",
        10: None,
        11: "GND",
        12: "3V3",
    })

    # TB6612FNG. Pin geometry: control inputs on the left, outputs right,
    # VM1/VM2/VM3 + VCC on top, GND/PGND1/PGND2 on the bottom.
    u1x, u1y = 120.0, 85.0
    sch.component(
        tb6612, "U1", "TB6612FNG",
        "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm",
        TB6612_DATASHEET,
        "Dual DC motor driver H-bridge, 1.2 A per channel, VM 2.5-13.5 V",
        [str(pin) for pin in range(1, 25)], u1x, u1y,
        fields={"Manufacturer": "Toshiba", "MPN": "TB6612FNG,C,8"},
    )
    # Supplies. VM1/VM2/VM3 and PGND1/PGND2 are separate points, one label each.
    sch.label("VMOT", u1x + 2.54, u1y - 25.4, "u1/vm1")
    sch.label("VMOT", u1x + 5.08, u1y - 25.4, "u1/vm2")
    sch.label("VMOT", u1x + 7.62, u1y - 25.4, "u1/vm3")
    sch.label("3V3", u1x - 7.62, u1y - 25.4, "u1/vcc")
    sch.label("GND", u1x - 7.62, u1y + 25.4, "u1/gnd")
    sch.label("GND", u1x + 2.54, u1y + 25.4, "u1/pgnd1")
    sch.label("GND", u1x + 7.62, u1y + 25.4, "u1/pgnd2")
    # Control inputs, host side on the left.
    sch.label("STBY", u1x - 15.24, u1y - 10.16, "u1/stby", 180)
    sch.label("PWMA", u1x - 15.24, u1y - 5.08, "u1/pwma", 180)
    sch.label("PWMB", u1x - 15.24, u1y - 2.54, "u1/pwmb", 180)
    sch.label("AIN1", u1x - 15.24, u1y + 2.54, "u1/ain1", 180)
    sch.label("AIN2", u1x - 15.24, u1y + 5.08, "u1/ain2", 180)
    sch.label("BIN1", u1x - 15.24, u1y + 7.62, "u1/bin1", 180)
    sch.label("BIN2", u1x - 15.24, u1y + 10.16, "u1/bin2", 180)
    # Motor outputs on the right (stacked output/passive pin pairs: one label each).
    sch.label("AO1", u1x + 15.24, u1y - 10.16, "u1/ao1")
    sch.label("AO2", u1x + 15.24, u1y - 5.08, "u1/ao2")
    sch.label("BO1", u1x + 15.24, u1y + 2.54, "u1/bo1")
    sch.label("BO2", u1x + 15.24, u1y + 7.62, "u1/bo2")

    # Motor power input.
    j3x, j3y = 175.0, 45.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "VM IN 2.5-13.5V", MKDS2,
        "", "Motor supply input: 1 VM (2.5-13.5 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VMOT", j3x - 5.08, j3y, "j3/vm", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # Motor terminals.
    j4x, j4y = 175.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J4", "MOTOR A", MKDS2,
        "", "Motor A output: 1 AO1, 2 AO2",
        ["1", "2"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("AO1", j4x - 5.08, j4y, "j4/ao1", 180)
    sch.label("AO2", j4x - 5.08, j4y + 2.54, "j4/ao2", 180)

    j5x, j5y = 175.0, 95.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J5", "MOTOR B", MKDS2,
        "", "Motor B output: 1 BO1, 2 BO2",
        ["1", "2"], j5x, j5y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("BO1", j5x - 5.08, j5y, "j5/bo1", 180)
    sch.label("BO2", j5x - 5.08, j5y + 2.54, "j5/bo2", 180)

    sch.text("STANDBY PULL-DOWN AND DECOUPLING", 20, 125, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "10k", R0603, 30, 140, "STBY", "GND",
        description="STBY pull-down: both bridges disabled until the host drives STBY high",
        fields=resistor_fields("RC0603FR-0710KL"),
    )
    sch.passive(
        "Device:C", "C1", "10uF 25V X5R", C0805, 44, 140, "VMOT", "GND",
        description="VM bulk reservoir for motor switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 25V X5R", C0805, 58, 140, "VMOT", "GND",
        description="VM bulk reservoir for motor switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 72, 140, "VMOT", "GND",
        description="VM high-frequency decoupling at the driver",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C4", "100nF 16V X7R", C0603, 86, 140, "3V3", "GND",
        description="VCC logic decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 104, 140)
    sch.power_flag("#FLG02", "GND", 118, 140)
    sch.power_flag("#FLG03", "VMOT", 132, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN)\n"
        "1 PWMA   2 AIN1   3 AIN2   4 PWMB   5 GND   6 3V3\n"
        "7 BIN1   8 BIN2   9 STBY   10 NC    11 GND  12 3V3\n"
        "Motor power on J3 only; internal H-bridge body diodes provide the flyback path.",
        20, 165, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#1 TB6612FNG dual DC motor driver, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
