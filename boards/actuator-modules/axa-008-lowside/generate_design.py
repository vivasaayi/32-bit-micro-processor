#!/usr/bin/env python3
"""Generate the AXA-008 ULN2003A low-side driver pack PMOD module design.

Catalog entry #8 (L1) in boards/actuator-modules/README.md. Four low-side
Darlington channels for solenoids, relays, pumps, and vibration motors - the
cheapest useful module in the line. The load supply (up to 24 V) enters on a
screw terminal and never touches the PMOD; the ULN2003A COM pin ties to VLOAD
so its internal clamp diodes provide the flyback path for inductive loads.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-008-lowside"

ULN2003_DATASHEET = "https://www.ti.com/lit/ds/symlink/uln2003a.pdf"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
MKDS4 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal"


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-008 ULN2003A Low-Side Driver Pack PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #8 - level L1 (GPIO switching + flyback)",
            "Load supply VLOAD (up to 24 V) on J3 screw terminal - NEVER through the PMOD",
            "COM tied to VLOAD: the internal clamp diodes are the flyback path",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    uln = sch.use_symbol("Transistor_Array", "ULN2003A")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Device", "C")

    sch.text("ULN2003A LOW-SIDE DRIVER PACK (4 CHANNELS)", 20, 20, 2.5, "heading", True)
    sch.text(
        "Switching lesson: four open-collector Darlington channels sink up to ~500 mA each\n"
        "(derate when ganging) for solenoids, relays, pumps, and vibration motors. Loads wire\n"
        "from VLOAD to an OUTx terminal; the channel pulls the low side to GND. Internal base\n"
        "resistors let the host's 3.3 V GPIO drive the inputs directly - no external parts.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "FLYBACK / KICKBACK: an inductive load stores energy in its magnetic field. At turn-off\n"
        "the coil current cannot stop instantly - the collapsing field drives the output pin\n"
        "voltage ABOVE VLOAD until something conducts. COM ties to VLOAD, so the ULN2003A's\n"
        "internal clamp diodes freewheel that current back into the supply instead of avalanching\n"
        "the Darlingtons. VLOAD on J3 only, up to 24 V; grounds join on this module.",
        20, 48, 1.4, "flyback-note", True,
    )

    # PMOD Type 1 (GPIO), channels 1-4 host-driven, rest NC.
    sch.pmod_plug("J1", 45.72, 90, {
        1: "CH1",
        2: "CH2",
        3: "CH3",
        4: "CH4",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # ULN2003A: inputs I1-I7 left, outputs O1-O7 + COM right, GND bottom.
    u1x, u1y = 120.0, 90.0
    sch.component(
        uln, "U1", "ULN2003A",
        "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
        ULN2003_DATASHEET,
        "7-channel Darlington sink driver with internal clamp diodes",
        [str(pin) for pin in range(1, 17)], u1x, u1y,
        fields={"Manufacturer": "Texas Instruments", "MPN": "ULN2003ADR"},
    )
    sch.label("CH1", u1x - 10.16, u1y - 5.08, "u1/i1", 180)
    sch.label("CH2", u1x - 10.16, u1y - 2.54, "u1/i2", 180)
    sch.label("CH3", u1x - 10.16, u1y, "u1/i3", 180)
    sch.label("CH4", u1x - 10.16, u1y + 2.54, "u1/i4", 180)
    # Unused inputs tied to GND so the spare Darlingtons stay hard off.
    sch.label("GND", u1x - 10.16, u1y + 5.08, "u1/i5", 180)
    sch.label("GND", u1x - 10.16, u1y + 7.62, "u1/i6", 180)
    sch.label("GND", u1x - 10.16, u1y + 10.16, "u1/i7", 180)
    sch.label("GND", u1x, u1y + 15.24, "u1/gnd")
    sch.label("VLOAD", u1x + 10.16, u1y - 10.16, "u1/com")
    sch.label("OUT1", u1x + 10.16, u1y - 5.08, "u1/o1")
    sch.label("OUT2", u1x + 10.16, u1y - 2.54, "u1/o2")
    sch.label("OUT3", u1x + 10.16, u1y, "u1/o3")
    sch.label("OUT4", u1x + 10.16, u1y + 2.54, "u1/o4")
    # Unused outputs stay open.
    sch.no_connect(u1x + 10.16, u1y + 5.08, "u1/o5")
    sch.no_connect(u1x + 10.16, u1y + 7.62, "u1/o6")
    sch.no_connect(u1x + 10.16, u1y + 10.16, "u1/o7")

    # Load supply input.
    j3x, j3y = 175.0, 60.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "VLOAD IN (MAX 24V)", MKDS2,
        "", "Load supply input: 1 VLOAD (up to 24 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("VLOAD", j3x - 5.08, j3y, "j3/vload", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # Output terminals.
    j4x, j4y = 175.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J4", "OUT1-OUT4", MKDS4,
        "", "Low-side outputs: load wires from VLOAD to OUTx; channel sinks to GND",
        ["1", "2", "3", "4"], j4x, j4y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/4-5,08 or equivalent"},
    )
    sch.label("OUT1", j4x - 5.08, j4y - 2.54, "j4/out1", 180)
    sch.label("OUT2", j4x - 5.08, j4y, "j4/out2", 180)
    sch.label("OUT3", j4x - 5.08, j4y + 2.54, "j4/out3", 180)
    sch.label("OUT4", j4x - 5.08, j4y + 5.08, "j4/out4", 180)

    sch.text("DECOUPLING (THE ARRAY'S SUPPLY IS THE LOAD RAIL VIA COM)", 20, 125, 2.5, "support-heading", True)
    sch.passive(
        "Device:C", "C1", "100nF 50V X7R", C0603, 30, 140, "VLOAD", "GND",
        description="VLOAD-GND decoupling at the array: snubs the clamp-diode recovery edge",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71H104KA93D"},
    )

    sch.power_flag("#FLG01", "3V3", 48, 140)
    sch.power_flag("#FLG02", "GND", 62, 140)
    sch.power_flag("#FLG03", "VLOAD", 76, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL HOST-DRIVEN)\n"
        "1 CH1   2 CH2   3 CH3   4 CH4   5 GND   6 3V3\n"
        "7 NC    8 NC    9 NC    10 NC   11 GND  12 3V3\n"
        "Load power on J3 only (max 24 V). Inputs 5-7 grounded, outputs 5-7 open.",
        20, 160, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#8 ULN2003A low-side driver pack, level L1",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
