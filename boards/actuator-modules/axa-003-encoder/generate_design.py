#!/usr/bin/env python3
"""Generate the AXA-003 motor encoder interface PMOD module design.

Catalog entry #3 (L2) in boards/actuator-modules/README.md. Six conditioned
digital inputs (2x quadrature pairs from N20/JGA25-class gearmotor encoders
plus two spare hall/limit inputs) through 10k pull-ups, 1k + 10nF RC filters
and a 74HC14 hex Schmitt inverter. Hardware quadrature decode at MHz rates in
fabric is the lesson; note every channel is INVERTED by the Schmitt stage.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axa-003-encoder"

HC14_DATASHEET = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


class MultiUnitSchematicBuilder(SchematicBuilder):
    """SchematicBuilder plus multi-unit symbol placement (74HC14 = 6 gates + power)."""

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


# Channel name -> (74HC14 unit, input pin, output pin).
CHANNELS = {
    "E1A": (1, "1", "2"),
    "E1B": (2, "3", "4"),
    "E2A": (3, "5", "6"),
    "E2B": (4, "9", "8"),
    "H1": (5, "11", "10"),
    "H2": (6, "13", "12"),
}

U1_FIELDS = {
    "Manufacturer": "Nexperia",
    "MPN": "74HC14D,653",
}
U1_FOOTPRINT = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
U1_DESCRIPTION = "Hex inverting Schmitt trigger"


def main() -> None:
    sch = MultiUnitSchematicBuilder(
        PROJECT,
        ROOT,
        title="AXA-003 Motor Encoder Interface PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX actuator line - catalog #3 - level L2 (MHz-rate quadrature decode)",
            "2x quadrature sockets (N20/JGA25 encoders) + 2 spare hall/limit inputs",
            "74HC14 Schmitt conditioning INVERTS every channel; decode does not care",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    hc14 = sch.use_symbol("74xx", "74HC14")
    sch.use_symbol("Connector_Generic", "Conn_01x04")
    sch.use_symbol("Connector_Generic", "Conn_01x03")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")

    sch.text("MOTOR ENCODER INTERFACE (2x QUADRATURE + 2 SPARE)", 20, 20, 2.5, "heading", True)
    sch.text(
        "The FPGA-beats-MCU demo: hardware quadrature decode at MHz edge rates. Each channel is\n"
        "pulled up 10k (encoder outputs are often open-collector), RC-filtered (1k + 10nF, fc ~16 kHz\n"
        "wire-noise filter), then squared up by a 74HC14 Schmitt inverter. ALL SIX CHANNELS ARE\n"
        "INVERTED at the PMOD - quadrature decoding is insensitive to inversion, but level-sensitive\n"
        "uses of H1/H2 (hall, limit switches) must account for it in fabric.",
        20, 32, 1.25, "heading-note",
    )
    sch.text(
        "SOCKET PIN ORDER IS 3V3 / GND / A / B - VERIFY YOUR ENCODER BREAKOUT WIRE ORDER.\n"
        "N20/JGA25 magnetic-encoder breakouts vary; miswiring 3V3/GND kills the hall sensors.",
        20, 52, 1.4, "socket-warning", True,
    )

    # PMOD Type 1 (GPIO), all module-driven through 100R series resistors.
    sch.pmod_plug("J1", 45.72, 85, {
        1: "E1A",
        2: "E1B",
        3: "E2A",
        4: "E2B",
        5: "GND",
        6: "3V3",
        7: "H1",
        8: "H2",
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # Encoder sockets: 1x04 pin sockets, pin order 3V3 / GND / A / B.
    j2x, j2y = 110.0, 50.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J2", "ENCODER 1 (3V3/GND/A/B)",
        "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
        "", "Motor 1 encoder socket: 1 3V3, 2 GND, 3 phase A, 4 phase B",
        ["1", "2", "3", "4"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin socket"},
    )
    sch.label("3V3", j2x - 5.08, j2y - 2.54, "j2/3v3", 180)
    sch.label("GND", j2x - 5.08, j2y, "j2/gnd", 180)
    sch.label("E1A_RAW", j2x - 5.08, j2y + 2.54, "j2/a", 180)
    sch.label("E1B_RAW", j2x - 5.08, j2y + 5.08, "j2/b", 180)

    j3x, j3y = 110.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x04", "J3", "ENCODER 2 (3V3/GND/A/B)",
        "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
        "", "Motor 2 encoder socket: 1 3V3, 2 GND, 3 phase A, 4 phase B",
        ["1", "2", "3", "4"], j3x, j3y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x4 2.54 mm pin socket"},
    )
    sch.label("3V3", j3x - 5.08, j3y - 2.54, "j3/3v3", 180)
    sch.label("GND", j3x - 5.08, j3y, "j3/gnd", 180)
    sch.label("E2A_RAW", j3x - 5.08, j3y + 2.54, "j3/a", 180)
    sch.label("E2B_RAW", j3x - 5.08, j3y + 5.08, "j3/b", 180)

    # Spare hall/limit inputs.
    j4x, j4y = 110.0, 90.0
    sch.component(
        "Connector_Generic:Conn_01x03", "J4", "SPARE IN (H1/H2/GND)",
        "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
        "", "Spare conditioned inputs: 1 H1, 2 H2, 3 GND (hall, limit switch, index)",
        ["1", "2", "3"], j4x, j4y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x3 2.54 mm pin header"},
    )
    sch.label("H1_RAW", j4x - 5.08, j4y - 2.54, "j4/h1", 180)
    sch.label("H2_RAW", j4x - 5.08, j4y, "j4/h2", 180)
    sch.label("GND", j4x - 5.08, j4y + 2.54, "j4/gnd", 180)

    # 74HC14 gate units 1-6, one per channel: <CH>_F in, <CH>_INV out.
    gate_x = 150.0
    for index, (name, (unit, pin_in, pin_out)) in enumerate(CHANNELS.items()):
        gy = 45.0 + 10.0 * index
        sch.unit_component(
            hc14, "U1", unit, "74HC14", U1_FOOTPRINT, HC14_DATASHEET,
            U1_DESCRIPTION, [pin_in, pin_out], gate_x, gy, fields=U1_FIELDS,
        )
        sch.label(f"{name}_F", gate_x - 7.62, gy, f"u1/{name.lower()}-in", 180)
        sch.label(f"{name}_INV", gate_x + 7.62, gy, f"u1/{name.lower()}-out")
    # Power unit.
    sch.unit_component(
        hc14, "U1", 7, "74HC14", U1_FOOTPRINT, HC14_DATASHEET,
        U1_DESCRIPTION, ["7", "14"], gate_x, 118.0, fields=U1_FIELDS,
    )
    sch.label("3V3", gate_x, 118.0 - 12.7, "u1/vcc")
    sch.label("GND", gate_x, 118.0 + 12.7, "u1/gnd")

    sch.text("PER-CHANNEL CONDITIONING: 10k PULL-UP, 1k+10nF FILTER, 100R SERIES", 20, 118, 2.5, "support-heading", True)
    xs = [30, 44, 58, 72, 86, 100]
    for index, name in enumerate(CHANNELS):
        x = xs[index]
        sch.passive(
            "Device:R", f"R{index + 1}", "10k", R0603, x, 130, "3V3", f"{name}_RAW",
            description=f"{name} pull-up (open-collector encoder output)",
            fields=resistor_fields("RC0603FR-0710KL"),
        )
        sch.passive(
            "Device:R", f"R{index + 7}", "1k", R0603, x, 145, f"{name}_RAW", f"{name}_F",
            description=f"{name} RC filter series element",
            fields=resistor_fields("RC0603FR-071KL"),
        )
        sch.passive(
            "Device:C", f"C{index + 1}", "10nF 50V X7R", C0603, x, 160, f"{name}_F", "GND",
            description=f"{name} RC filter capacitor (with 1k: fc ~16 kHz)",
            fields={"Manufacturer": "Murata", "MPN": "GRM188R71H103KA01D"},
        )
        sch.passive(
            "Device:R", f"R{index + 13}", "100R", R0603, x, 175, f"{name}_INV", name,
            description=f"Series protection on the module-driven {name} line",
            fields=resistor_fields("RC0603FR-07100RL"),
        )

    sch.passive(
        "Device:C", "C7", "100nF 16V X7R", C0603, 114, 130, "3V3", "GND",
        description="74HC14 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 128, 130)
    sch.power_flag("#FLG02", "GND", 142, 130)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO, ALL MODULE-DRIVEN, ALL INVERTED)\n"
        "1 E1A   2 E1B   3 E2A   4 E2B   5 GND   6 3V3\n"
        "7 H1    8 H2    9 NC    10 NC   11 GND  12 3V3\n"
        "Every line = NOT(input) through the 74HC14; quadrature decode is inversion-blind.",
        114, 155, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXA_CATALOG": "#3 motor encoder interface, level L2",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
