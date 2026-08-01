#!/usr/bin/env python3
"""Generate the AXL-001 8-channel logic-analyzer pod PMOD module design.

Catalog entry #1 (L3, instruments) in boards/lab-modules/README.md. Eight
probe inputs on a 2x05 pod header pass 100k idle pull-downs and 1k series
resistors into a SN74LVC245APW buffer (VCC = 3.3 V, inputs 5 V-tolerant, so
the pod survives probing 5 V DUTs), then 100R series to the PMOD.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axl-001-la-pod"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"
LVC245_DS = "https://www.ti.com/lit/ds/symlink/sn74lvc245a.pdf"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXL-001 8-Channel Logic Analyzer Pod PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX lab line - catalog #1 - level L3 (BRAM capture, trigger FSM, UART dump)",
            "Probe -> 100k pull-down -> 1k series -> 74LVC245 (3.3 V, 5 V-tolerant in) -> 100R -> PMOD",
            "DIR tied low (B->A: probes on B, PMOD on A); ~OE tied low (always enabled)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    lvc245 = sch.use_symbol("Logic_LevelTranslator", "SN74LVC245APW")
    sch.use_symbol("Connector_Generic", "Conn_02x05_Odd_Even")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("8-CHANNEL LOGIC ANALYZER POD", 20, 18, 2.5, "heading", True)
    sch.text(
        "The platform's debug workhorse: 8 buffered probe inputs captured by the la_capture\n"
        "HDL core (trigger FSM + BRAM ring buffer), dumped over UART in SUMP protocol\n"
        "(sump_uart core) so PulseView connects directly. 74LVC245 inputs are 5 V-tolerant at\n"
        "VCC = 3.3 V - the pod probes 5 V DUTs safely. 100k pull-downs give floating probes a\n"
        "defined idle level; 1k series resistors limit fault current from hot or miswired DUTs.",
        20, 30, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO): CH0-7 on 1-4/7-10, all module-driven.
    sch.pmod_plug("J1", 45.72, 70, {
        1: "CH0",
        2: "CH1",
        3: "CH2",
        4: "CH3",
        5: "GND",
        6: "3V3",
        7: "CH4",
        8: "CH5",
        9: "CH6",
        10: "CH7",
        11: "GND",
        12: "3V3",
    })

    # Probe pod header: 2x05, pins 1-8 = CH0-CH7 probes, 9/10 = probe grounds.
    j2x, j2y = 110.0, 70.0
    sch.component(
        "Connector_Generic:Conn_02x05_Odd_Even", "J2", "PROBE POD (2x5)",
        "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical", "",
        "Logic-analyzer probe header: pins 1-8 = CH0-CH7, pins 9/10 = GND",
        [str(pin) for pin in range(1, 11)], j2x, j2y,
        fields={
            "Manufacturer": "generic",
            "MPN": "TBD: 2x5 vertical 2.54 mm male pin header (shrouded preferred)",
        },
    )
    # Odd pins left (x-5.08), even pins right (x+7.62), rows top-down.
    for i in range(8):
        header_pin = i + 1
        row = (header_pin - 1) // 2
        y = j2y - 5.08 + 2.54 * row
        if header_pin % 2 == 1:
            sch.label(f"PROBE{i}", j2x - 5.08, y, f"j2/probe{i}", 180)
        else:
            sch.label(f"PROBE{i}", j2x + 7.62, y, f"j2/probe{i}")
    sch.label("GND", j2x - 5.08, j2y + 5.08, "j2/gnd9", 180)
    sch.label("GND", j2x + 7.62, j2y + 5.08, "j2/gnd10")

    # Buffer: probes into the B port, PMOD out of the A port (DIR low = B->A).
    u1x, u1y = 180.0, 75.0
    sch.component(
        lvc245, "U1", "SN74LVC245APW",
        "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", LVC245_DS,
        "Octal bus transceiver, VCC 3.3 V, inputs 5 V-tolerant",
        [str(pin) for pin in range(1, 21)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "SN74LVC245APWR"},
    )
    for i in range(8):
        # B1..B8 = pins 18..11 at (x+12.7, y-5.08+2.54*i); A1..A8 opposite.
        sch.label(f"CH{i}_IN", u1x + 12.7, u1y - 5.08 + 2.54 * i, f"u1/b{i}")
        sch.label(f"CH{i}_BUF", u1x - 12.7, u1y - 5.08 + 2.54 * i, f"u1/a{i}", 180)
    sch.label("GND", u1x - 12.7, u1y - 10.16, "u1/dir", 180)   # DIR low: B -> A
    sch.label("GND", u1x + 12.7, u1y - 10.16, "u1/oe")          # ~OE low: enabled
    sch.label("3V3", u1x, u1y - 17.78, "u1/vcc")
    sch.label("GND", u1x, u1y + 17.78, "u1/gnd")

    sch.text("PROBE CONDITIONING (PER CHANNEL: 100k PULL-DOWN, 1k SERIES, 100R OUT)",
             20, 105, 2.5, "support-heading", True)
    for i in range(8):
        x = 26 + 12 * i
        sch.passive(
            "Device:R", f"R{i + 1}", "100k", R0603, x, 118, f"PROBE{i}", "GND",
            description=f"Probe {i} idle pull-down (defined level when floating)",
            fields=resistor_fields("RC0603FR-07100KL"),
        )
        sch.passive(
            "Device:R", f"R{i + 9}", "1k", R0603, x, 133, f"PROBE{i}", f"CH{i}_IN",
            description=f"Probe {i} series fault-current limit into the 5 V-tolerant buffer input",
            fields=resistor_fields("RC0603FR-071KL"),
        )
        sch.passive(
            "Device:R", f"R{i + 17}", "100R", R0603, x, 148, f"CH{i}_BUF", f"CH{i}",
            description=f"Series protection on the module-driven CH{i} output",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 130, 118, "3V3", "GND",
        description="U1 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "1uF 10V X7R", C0603, 144, 118, "3V3", "GND",
        description="Module bulk decoupling at the PMOD plug",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71A105KA61D"},
    )

    sch.power_flag("#FLG01", "3V3", 160, 118)
    sch.power_flag("#FLG02", "GND", 174, 118)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL MODULE-DRIVEN)\n"
        "1 CH0   2 CH1   3 CH2   4 CH3   5 GND   6 3V3\n"
        "7 CH4   8 CH5   9 CH6   10 CH7  11 GND  12 3V3\n"
        "J2 probe pod: 1-8 = CH0-CH7 probe tips, 9/10 = probe grounds.",
        20, 168, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- Probe inputs tolerate 5 V DUT logic (LVC inputs are 5 V-tolerant at VCC 3.3 V).\n"
        "- DIR is hardwired low: data flows B (probe) -> A (PMOD) only.\n"
        "- HDL: la_capture (trigger FSM + BRAM ring buffer) + sump_uart (PulseView/SUMP).",
        20, 185, 1.15, "rules",
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXL_CATALOG": "#1 logic analyzer pod, level L3, 8x GPIO in",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
