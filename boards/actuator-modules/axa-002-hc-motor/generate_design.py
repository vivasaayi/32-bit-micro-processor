#!/usr/bin/env python3
"""Generate the AXA-002 DRV8871 high-current DC motor driver PMOD module design.

Catalog entry #2 (L2) in boards/actuator-modules/README.md. TI DRV8871 single
H-bridge, 3.6 A peak, with a resistor-programmed current limit (the feature the
TB6612 slot lacks). Motor power (VM, 6.5-45 V) enters on a screw terminal and
never touches the PMOD; the PMOD carries 3.3 V logic only.

Current limit: DRV8871 datasheet, I_TRIP (A) = 64 V / R_ILIM (kOhm).
R_ILIM = 30.9 kOhm (E96) -> I_TRIP = 64 / 30.9 = 2.07 A.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-002-hc-motor"

DRV8871_DATASHEET = "https://www.ti.com/lit/ds/symlink/drv8871.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-002 DRV8871 High-Current DC Motor Driver PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #2 - level L2 (high-current PWM H-bridge)",
            "Motor power VM 6.5-45 V on J2 screw terminal - NEVER through the PMOD",
            "ILIM 30.9k sets I_TRIP = 64/30.9 = 2.07 A (DRV8871 datasheet formula)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    drv = sch.use_symbol("Driver_Motor", "DRV8871DDA")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("DRV8871 HIGH-CURRENT DC MOTOR DRIVER", 20, 20, 2.5, "heading", True)
    sch.text(
        "Single H-bridge, 3.6 A peak, driven by the IN1/IN2 PWM pair (forward / reverse /\n"
        "brake / coast truth table - both-low coasts, both-high brakes). The lesson this slot\n"
        "adds over AXA-001: hardware current regulation. When the winding current reaches\n"
        "I_TRIP the bridge chops automatically, so stall current is bounded by R1, not by luck.\n"
        "I_TRIP = 64 V / R_ILIM(kOhm) = 64 / 30.9 = 2.07 A with the fitted 30.9k.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "MOTOR POWER: VM = 6.5-45 V ON J2 ONLY. DRV8871 UVLO SITS AT ~6.5 V -\n"
        "THE MODULE WILL NOT RUN FROM A 5 V USB BRICK. Grounds join on this module.\n"
        "NOTE: the DRV8871 has no fault output pin - documented exception to the\n"
        "actuator-line feedback rule (same as AXA-001; current limit is internal).",
        20, 52, 1.4, "vm-warning", True,
    )

    # PMOD Type 1 (GPIO), both lines host-driven.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "IN1",
        2: "IN2",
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

    # DRV8871DDA. Inputs left, outputs + ILIM right, VM top, GND (1/7/pad) bottom.
    u1x, u1y = 120.0, 85.0
    sch.component(
        drv, "U1", "DRV8871DDA",
        "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",
        DRV8871_DATASHEET,
        "Brushed DC motor driver, 3.6 A peak, 6.5-45 V, resistor-set current limit",
        [str(pin) for pin in range(1, 10)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "DRV8871DDA"},
    )
    sch.label("VMOT", u1x, u1y - 10.16, "u1/vm")
    sch.label("GND", u1x, u1y + 10.16, "u1/gnd")  # pins 1, 7, 9 (pad) stacked
    sch.label("IN1", u1x - 10.16, u1y - 5.08, "u1/in1", 180)
    sch.label("IN2", u1x - 10.16, u1y - 2.54, "u1/in2", 180)
    sch.label("OUT1", u1x + 10.16, u1y - 5.08, "u1/out1")
    sch.label("OUT2", u1x + 10.16, u1y - 2.54, "u1/out2")
    sch.label("ILIM", u1x + 10.16, u1y + 5.08, "u1/ilim")

    # Motor power input.
    j2x, j2y = 175.0, 55.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "VM IN 6.5-45V", MKDS2,
        "", "Motor supply input: 1 VM (6.5-45 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VMOT", j2x - 5.08, j2y, "j2/vm", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Motor output terminal.
    j3x, j3y = 175.0, 85.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "MOTOR", MKDS2,
        "", "Motor output: 1 OUT1, 2 OUT2",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("OUT1", j3x - 5.08, j3y, "j3/out1", 180)
    sch.label("OUT2", j3x - 5.08, j3y + 2.54, "j3/out2", 180)

    sch.text("CURRENT LIMIT AND DECOUPLING", 20, 125, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "30.9k 1%", R0603, 30, 140, "ILIM", "GND",
        description="Current-limit set: I_TRIP = 64 V / R_ILIM(kOhm) = 2.07 A",
        fields=resistor_fields("RC0603FR-0730K9L"),
    )
    sch.passive(
        "Device:C", "C1", "10uF 50V X7R", C1210, 44, 140, "VMOT", "GND",
        description="VM bulk reservoir for motor switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM31CR71H106KA12L"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 50V X7R", C1210, 58, 140, "VMOT", "GND",
        description="VM bulk reservoir for motor switching current",
        fields={"Manufacturer": "Murata", "MPN": "GRM31CR71H106KA12L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 50V X7R", C0603, 72, 140, "VMOT", "GND",
        description="VM high-frequency decoupling at the driver (50 V rated for the 45 V rail)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 140)
    sch.power_flag("#FLG02", "GND", 104, 140)
    sch.power_flag("#FLG03", "VMOT", 118, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN)\n"
        "1 IN1    2 IN2    3 NC     4 NC     5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "IN1/IN2 PWM pair: 01 reverse, 10 forward, 11 brake, 00 coast (sleep after 1 ms).\n"
        "Flyback: internal H-bridge body diodes. Current limit chops at 2.07 A (R1 30.9k).",
        20, 165, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#2 DRV8871 high-current DC motor driver, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
