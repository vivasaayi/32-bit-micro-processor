#!/usr/bin/env python3
"""Generate the AXA-009 WS2812 LED strip driver PMOD module design.

Catalog entry #9 (L2) in boards/actuator-modules/README.md. One 74AHCT125
buffer gate shifts the host's 3.3 V single-wire WS2812 data stream to 5 V
(AHCT inputs are TTL-threshold, so 3.3 V drives them cleanly at VCC = 5 V).
Strip power (5 V) enters on a screw terminal and never touches the PMOD.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-009-ws2812"

AHCT125_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
MKDS3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


class MultiUnitSchematicBuilder(SchematicBuilder):
    """SchematicBuilder plus multi-unit symbol placement (74AHCT125 = 4 gates + power)."""

    def unit_component(
        self,
        lib_id: str,
        reference: str,
        unit: int,
        value: str,
        footprint: str,
        datasheet: str,
        description: str,
        pins: list[str],
        x: float,
        y: float,
        *,
        fields: dict[str, str] | None = None,
    ) -> None:
        x, y = self.grid(x), self.grid(y)
        key = f"{reference.lower()}-unit{unit}"
        resolved_fields = dict(fields or {})
        datasheet = resolved_fields.pop("Datasheet", datasheet)
        description = resolved_fields.pop("Description", description)
        lines = [
            "\t(symbol",
            f'\t\t(lib_id "{lib_id}")',
            f"\t\t(at {x} {y} 0)",
            f"\t\t(unit {unit})",
            "\t\t(body_style 1)",
            "\t\t(exclude_from_sim no)",
            "\t\t(in_bom yes)",
            "\t\t(on_board yes)",
            "\t\t(in_pos_files yes)",
            "\t\t(dnp no)",
            f'\t\t(uuid "{self.stable_uuid(f"component/{key}")}")',
        ]
        lines.extend(self._property_block("Reference", reference, x + 2.54, y - 5.08))
        lines.extend(self._property_block("Value", value, x + 2.54, y - 2.54))
        lines.extend(self._property_block("Footprint", footprint, x, y, True))
        lines.extend(self._property_block("Datasheet", datasheet, x, y, True))
        lines.extend(self._property_block("Description", description, x, y, True))
        for field_name, field_value in resolved_fields.items():
            lines.extend(self._property_block(field_name, field_value, x, y, True))
        for pin in pins:
            lines.extend([
                f'\t\t(pin "{pin}"',
                f'\t\t\t(uuid "{self.stable_uuid(f"component/{key}/pin-{pin}")}")',
                "\t\t)",
            ])
        lines.extend([
            "\t\t(instances",
            f'\t\t\t(project "{self.project}"',
            f'\t\t\t\t(path "/{self.root_uuid}"',
            f'\t\t\t\t\t(reference "{reference}")',
            f"\t\t\t\t\t(unit {unit})",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ])
        self.lines.extend(lines)


U1_FIELDS = {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT125PW"}
U1_FOOTPRINT = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
U1_DESCRIPTION = "Quad buffer, 3-state, TTL-threshold inputs (3.3 V -> 5 V level shift)"


def main() -> None:
    sch = MultiUnitSchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-009 WS2812 LED Strip Driver PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #9 - level L2 (800 kHz single-wire timing)",
            "Strip power 5 V on J2 screw terminal (V5_LED) - NEVER through the PMOD",
            "74AHCT125 gate 1 shifts DATA 3.3 V -> 5 V; unused gates parked to GND",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    ahct = sch.use_symbol("74xx", "74AHCT125")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Device", "C_Polarized")

    sch.text("WS2812 LED STRIP DRIVER (3.3V -> 5V LEVEL SHIFT)", 20, 20, 2.5, "heading", True)
    sch.text(
        "The WS2812 timing lesson: one wire, 800 kHz, bit period 1.25 us, 0/1 encoded by\n"
        "pulse width (T0H 400 ns / T1H 800 ns, +/-150 ns) - generate it in fabric with the\n"
        "shared ws2812_tx HDL core (pmod-common/hdl). The 74AHCT125 solves the level problem\n"
        "properly: TTL-threshold inputs accept 3.3 V while VCC runs at the strip's 5 V, so\n"
        "DOUT swings the full 5 V the first pixel wants (line rule: never drive 5 V loads\n"
        "directly from a 3.3 V pin).",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "STRIP POWER: 5 V ON J2 ONLY (60 mA/pixel white!). FIT EXTERNAL BULK\n"
        "(>=470 uF) AT THE STRIP HEAD FOR LONG RUNS - C3 IS A DNP PLACEHOLDER.\n"
        "Grounds join on this module; inject 5 V every ~100 pixels on big strips.",
        20, 55, 1.4, "power-warning", True,
    )

    # PMOD Type 1 (GPIO): single host-driven data line.
    sch.pmod_plug("J1", 45.72, 90, {
        1: "DATA",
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

    # 74AHCT125 gate 1: the level shifter. ~OE (pin 1) to GND = always enabled.
    g1x, g1y = 120.0, 75.0
    sch.unit_component(
        ahct, "U1", 1, "74AHCT125", U1_FOOTPRINT, AHCT125_DATASHEET,
        U1_DESCRIPTION, ["1", "2", "3"], g1x, g1y, fields=U1_FIELDS,
    )
    sch.label("DATA", g1x - 7.62, g1y, "u1/g1-in", 180)
    sch.label("DOUT_BUF", g1x + 7.62, g1y, "u1/g1-out")
    sch.label("GND", g1x, g1y + 6.35, "u1/g1-oe")
    # Unused gates 2-4: ~OE and input to GND (output drives low, left open).
    for unit, (oe, a, y_pin) in {2: ("4", "5", "6"), 3: ("10", "9", "8"), 4: ("13", "12", "11")}.items():
        gy = 75.0 + 17.78 * (unit - 1)
        sch.unit_component(
            ahct, "U1", unit, "74AHCT125", U1_FOOTPRINT, AHCT125_DATASHEET,
            U1_DESCRIPTION, [oe, a, y_pin], g1x, gy, fields=U1_FIELDS,
        )
        sch.label("GND", g1x - 7.62, gy, f"u1/g{unit}-in", 180)
        sch.label("GND", g1x, gy + 6.35, f"u1/g{unit}-oe")
        sch.no_connect(g1x + 7.62, gy, f"u1/g{unit}-out")
    # Power unit: VCC from the 5 V strip rail.
    sch.unit_component(
        ahct, "U1", 5, "74AHCT125", U1_FOOTPRINT, AHCT125_DATASHEET,
        U1_DESCRIPTION, ["7", "14"], g1x, 150.0, fields=U1_FIELDS,
    )
    sch.label("V5_LED", g1x, 150.0 - 12.7, "u1/vcc")
    sch.label("GND", g1x, 150.0 + 12.7, "u1/gnd")

    # 5 V strip supply input.
    j2x, j2y = 175.0, 50.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J2", "5V IN (STRIP SUPPLY)", MKDS2,
        "", "LED strip supply input: 1 V5_LED (5 V), 2 GND (joins PMOD GND here)",
        ["1", "2"], j2x, j2y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("V5_LED", j2x - 5.08, j2y, "j2/v5", 180)
    sch.label("GND", j2x - 5.08, j2y + 2.54, "j2/gnd", 180)

    # Strip connector: V5 / DOUT / GND.
    j3x, j3y = 175.0, 75.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J3", "STRIP (5V/DOUT/GND)", MKDS3,
        "", "WS2812 strip: 1 V5_LED, 2 DOUT (5 V data), 3 GND",
        ["1", "2", "3"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/3-5,08 or equivalent"},
    )
    sch.label("V5_LED", j3x - 5.08, j3y - 2.54, "j3/v5", 180)
    sch.label("DOUT", j3x - 5.08, j3y, "j3/dout", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    sch.text("SERIES DAMPING AND DECOUPLING", 20, 130, 2.5, "support-heading", True)
    sch.passive(
        "Device:R", "R1", "100R", R0603, 30, 145, "DOUT_BUF", "DOUT",
        description="Series damping at the strip connector (kills reflections on the strip lead)",
        fields=resistor_fields("RC0603FR-07100RL"),
    )
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 44, 145, "V5_LED", "GND",
        description="74AHCT125 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 25V X5R", C0805, 58, 145, "V5_LED", "GND",
        description="Local 5 V reservoir (fitted); big bulk belongs at the strip",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61E106KA73L"},
    )
    sch.passive(
        "Device:C_Polarized", "C3", "1000uF 10V (DNP)",
        "Capacitor_SMD:CP_Elec_8x10", 72, 145, "V5_LED", "GND",
        description="DNP placeholder for on-module electrolytic bulk; README: fit external bulk at the strip",
        dnp=True,
        fields={"Manufacturer": "TBD", "MPN": "TBD: 1000uF 10V SMD electrolytic, 8x10 mm can"},
    )

    sch.power_flag("#FLG01", "3V3", 90, 145)
    sch.power_flag("#FLG02", "GND", 104, 145)
    sch.power_flag("#FLG03", "V5_LED", 118, 145)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, HOST-DRIVEN)\n"
        "1 DATA   2 NC     3 NC     4 NC     5 GND   6 3V3\n"
        "7 NC     8 NC     9 NC     10 NC    11 GND  12 3V3\n"
        "DATA -> 74AHCT125 gate 1 -> 100R -> J3.2 DOUT (5 V). Unused gates: ~OE + input\n"
        "to GND (outputs drive low, left open). HDL: pmod-common/hdl ws2812_tx core.",
        20, 170, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#9 WS2812 LED strip driver, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
