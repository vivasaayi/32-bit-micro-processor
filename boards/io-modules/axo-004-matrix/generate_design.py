#!/usr/bin/env python3
"""Generate the AXO-004 MAX7219 8x8 LED matrix PMOD module design.

Catalog entry #4 (L3, SPI) in boards/io-modules/README.md. The same display-
refresh job axo-002/axo-003 do in fabric, done by a dedicated controller.
The MAX7219 is a 5 V part (VIH = 3.5 V min at 5 V supply), so it runs from an
external 5 V terminal and DIN/CLK/LOAD are level-shifted through a 74AHCT125
(TTL-threshold inputs accept 3.3 V, outputs swing to 5 V).

No stock 8x8 matrix footprint exists in KiCad 9 (verified: nothing in
Display.pretty / Display_7Segment.pretty matches), so the matrix mounts in
two 1x8 pin-socket rows (J4 = matrix pins 1-8, J5 = matrix pins 9-16) wired
for the common 1088AS-class common-cathode package.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axo-004-matrix"

MAX7219_DATASHEET = "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX7219-MAX7221.pdf"
AHCT125_DATASHEET = "https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOIC14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
SOIC24W = "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm"
SOCKET8 = "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical"
MKDS2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"

# MAX7219 SEG outputs -> matrix column anodes: (net, pin, local y at x+10.16).
SEG_PINS = [
    ("COL1", "14", 20.32),  # SEG_A
    ("COL2", "16", 17.78),  # SEG_B
    ("COL3", "20", 15.24),  # SEG_C
    ("COL4", "23", 12.7),   # SEG_D
    ("COL5", "21", 10.16),  # SEG_E
    ("COL6", "15", 7.62),   # SEG_F
    ("COL7", "17", 5.08),   # SEG_G
    ("COL8", "22", 2.54),   # SEG_DP
]
# MAX7219 DIG outputs -> matrix row cathodes: (net, pin, local y).
DIG_PINS = [
    ("ROW1", "2", 0.0),      # DIG_0
    ("ROW2", "11", -2.54),   # DIG_1
    ("ROW3", "6", -5.08),    # DIG_2
    ("ROW4", "7", -7.62),    # DIG_3
    ("ROW5", "3", -10.16),   # DIG_4
    ("ROW6", "10", -12.7),   # DIG_5
    ("ROW7", "5", -15.24),   # DIG_6
    ("ROW8", "8", -17.78),   # DIG_7
]
# Common 1088AS/788BS-class 16-pin matrix pinout (rows = cathodes on the
# common-cathode 1088AS). Matrix pins 1-8 land on J4, 9-16 on J5.
MATRIX_PINOUT = ["ROW5", "ROW7", "COL2", "COL3", "ROW8", "COL5", "ROW6", "ROW3",
                 "ROW1", "COL4", "COL6", "ROW4", "COL1", "ROW2", "COL7", "COL8"]

# 74AHCT125 gate units: (unit, in pin, out pin, enable pin, in net, out net).
GATES = [
    (1, "2", "3", "1", "CS_N", "LOAD_5V"),
    (2, "5", "6", "4", "MOSI", "DIN_5V"),
    (3, "9", "8", "10", "SCK", "CLK_5V"),
]


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


class MultiUnitSchematicBuilder(SchematicBuilder):
    """SchematicBuilder plus multi-unit symbol placement (74AHCT125 = 4 gates + power)."""

    def unit_component(self, lib_id, reference, unit, value, footprint, datasheet,
                       description, pins, x, y, *, fields=None):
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


def main() -> None:
    sch = MultiUnitSchematicBuilder(
        PROJECT,
        ROOT,
        title="AXO-004 MAX7219 8x8 LED Matrix PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX output line - catalog #4 - level L3 (SPI-driven display controller)",
            "MAX7219 is 5 V (VIH 3.5 V): powered from J3 EXT 5V, host lines via 74AHCT125",
            "PMOD Type 2: 1 ~CS(LOAD), 2 MOSI(DIN), 3 NC (no MISO on MAX7219), 4 SCK(CLK)",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    max7219 = sch.use_symbol("Driver_LED", "MAX7219")
    ahct125 = sch.use_symbol("74xx", "74AHCT125")
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x02")
    sch.use_symbol("Connector_Generic", "Conn_01x08")

    sch.text("MAX7219 8x8 LED MATRIX DRIVER", 20, 18, 2.5, "heading", True)
    sch.text(
        "The controller counterpart to axo-002/axo-003: the MAX7219 does the scan/refresh/ballast\n"
        "job in silicon - the host just writes 8 row registers over SPI (16-bit frames, LOAD latches).\n"
        "The MAX7219 is NOT a MISO device: write-only, so PMOD pin 3 is NC (documented deviation\n"
        "from a full Type 2 port). It is also NOT a 3.3 V part: VIH = 3.5 V min at 5 V supply, hence\n"
        "the 74AHCT125 level shifter (TTL 2.0 V threshold accepts 3.3 V, outputs swing to 5 V).",
        20, 34, 1.25, "heading-note",
    )
    sch.text(
        "WARNING: EXTERNAL 5 V ON J3 REQUIRED. The matrix can draw >300 mA at full\n"
        "brightness - far beyond the PMOD budget. J3 GND is common with the PMOD ground.\n"
        "Never feed 5 V into any PMOD pin: the only 5 V nets are EXT_5V and the shifted\n"
        "DIN/CLK/LOAD lines, none of which touch the plug.",
        20, 52, 1.4, "5v-warning", True,
    )

    # PMOD Type 2 (SPI), write-only device.
    sch.pmod_plug("J1", 45.72, 80, {
        1: "CS_N",
        2: "MOSI",
        3: None,
        4: "SCK",
        5: "GND",
        6: "3V3",
        7: None,
        8: None,
        9: None,
        10: None,
        11: "GND",
        12: "3V3",
    })

    # External 5 V entry.
    j3x, j3y = 40.0, 105.0
    sch.component(
        "Connector_Generic:Conn_01x02", "J3", "EXT 5V IN", MKDS2,
        "", "External 5 V for the MAX7219 and matrix: 1 +5V, 2 GND (common with PMOD GND)",
        ["1", "2"], j3x, j3y,
        fields={"Manufacturer": "Phoenix Contact", "MPN": "TBD: MKDS 1,5/2-5,08 or equivalent"},
    )
    sch.label("EXT_5V", j3x - 5.08, j3y, "j3/5v", 180)
    sch.label("GND", j3x - 5.08, j3y + 2.54, "j3/gnd", 180)

    # 74AHCT125 level shifter: 3 gates used, gate 4 parked.
    sch.text("LEVEL SHIFT 3V3 -> 5V (74AHCT125, RUNS FROM EXT 5V)", 20, 122, 2.5,
             "shift-heading", True)
    u2_fields = {"Manufacturer": "Texas Instruments", "MPN": "SN74AHCT125D"}
    for unit, pin_in, pin_out, pin_en, net_in, net_out in GATES:
        ux, uy = 40.0 + 45 * (unit - 1), 135.0
        sch.unit_component(
            ahct125, "U2", unit, "74AHCT125", SOIC14, AHCT125_DATASHEET,
            "Quad 3-state buffer, TTL-threshold inputs (3.3 V -> 5 V level shift)",
            [pin_in, pin_out, pin_en], ux, uy, fields=u2_fields,
        )
        sch.label(net_in, ux - 7.62, uy, f"u2/g{unit}-in", 180)
        sch.label(net_out, ux + 7.62, uy, f"u2/g{unit}-out")
        sch.label("GND", ux, uy + 6.35, f"u2/g{unit}-oe")
    # Gate 4 parked: input and enable grounded, output open.
    u4x, u4y = 175.0, 135.0
    sch.unit_component(
        ahct125, "U2", 4, "74AHCT125", SOIC14, AHCT125_DATASHEET,
        "Quad 3-state buffer, TTL-threshold inputs (unused gate parked)",
        ["12", "11", "13"], u4x, u4y, fields=u2_fields,
    )
    sch.label("GND", u4x - 7.62, u4y, "u2/g4-in", 180)
    sch.no_connect(u4x + 7.62, u4y, "u2/g4-out")
    sch.label("GND", u4x, u4y + 6.35, "u2/g4-oe")
    # Power unit.
    u5x, u5y = 210.0, 135.0
    sch.unit_component(
        ahct125, "U2", 5, "74AHCT125", SOIC14, AHCT125_DATASHEET,
        "Quad 3-state buffer, TTL-threshold inputs (power unit)",
        ["7", "14"], u5x, u5y, fields=u2_fields,
    )
    sch.label("EXT_5V", u5x, u5y - 12.7, "u2/vcc")
    sch.label("GND", u5x, u5y + 12.7, "u2/gnd")

    # MAX7219 display driver.
    u1x, u1y = 170.0, 65.0
    sch.component(
        max7219, "U1", "MAX7219", SOIC24W, MAX7219_DATASHEET,
        "Serially interfaced 8-digit/8x8 LED display driver, 5 V",
        [str(p) for p in range(1, 25)], u1x, u1y,
        fields={"Manufacturer": "Analog Devices (Maxim)", "MPN": "MAX7219CWG+"},
    )
    sch.label("DIN_5V", u1x - 10.16, u1y + 20.32, "u1/din", 180)
    sch.label("LOAD_5V", u1x - 10.16, u1y + 15.24, "u1/load", 180)
    sch.label("CLK_5V", u1x - 10.16, u1y + 17.78, "u1/clk", 180)
    sch.label("ISET", u1x - 10.16, u1y - 20.32, "u1/iset", 180)
    sch.label("EXT_5V", u1x, u1y - 25.4, "u1/vplus")
    sch.label("GND", u1x, u1y + 25.4, "u1/gnd")  # pins 4 + 9 stacked
    sch.no_connect(u1x + 10.16, u1y + 20.32, "u1/dout")  # write-only here
    for net, pin, local_y in SEG_PINS + DIG_PINS:
        sch.label(net, u1x + 10.16, u1y - local_y, f"u1/{net.lower()}")

    # ISET: per MAX7219 datasheet Table 11, RSET = 28.0k gives ISEG = 20 mA at
    # VLED = 2.0 V (red matrix). RSET connects V+ to ISET.
    sch.passive(
        "Device:R", "R1", "28k", R0603, 130, 40, "EXT_5V", "ISET",
        description="Segment current set: RSET 28k -> ISEG ~20 mA at VLED 2.0 V (datasheet Table 11)",
        fields=resistor_fields("RC0603FR-0728KL"),
    )

    # Matrix socket: two 1x8 rows for the 16-pin 1088AS-class package.
    sch.text("MATRIX SOCKET (1088AS-CLASS, TWO 1x8 ROWS)", 200, 34, 2.5,
             "socket-heading", True)
    for jref, first_pin, jy in (("J4", 1, 65.0), ("J5", 9, 100.0)):
        jx = 230.0
        sch.component(
            f"Connector_Generic:Conn_01x08", jref,
            f"MATRIX PINS {first_pin}-{first_pin + 7}", SOCKET8, "",
            f"8x8 matrix socket row: matrix pins {first_pin}-{first_pin + 7} "
            "(1088AS-class common-cathode pinout)",
            [str(p) for p in range(1, 9)], jx, jy,
            fields={"Manufacturer": "generic", "MPN": "TBD: 1x8 2.54 mm pin socket"},
        )
        for p in range(8):
            net = MATRIX_PINOUT[first_pin - 1 + p]
            sch.label(net, jx - 5.08, jy - (7.62 - 2.54 * p), f"{jref.lower()}/{p + 1}", 180)
    sch.text(
        "ORIENTATION WARNING: no stock 8x8 matrix footprint exists, so J4/J5 are\n"
        "1x8 sockets wired for the COMMON 1088AS pinout (rows = cathodes). Matrix\n"
        "vendors are NOT consistent: check your part's datasheet before plugging,\n"
        "and mind pin 1 - a rotated matrix lights garbage (or nothing). A common-\n"
        "anode 788BS also works ELECTRICALLY TRANSPOSED: swap rows/columns in HDL.",
        200, 122, 1.25, "orient-warning", True,
    )

    # Decoupling.
    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 165, "EXT_5V", "GND",
        description="MAX7219 supply decoupling (datasheet-required, close to V+)",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    sch.passive(
        "Device:C", "C2", "10uF 10V X5R", C0805, 44, 165, "EXT_5V", "GND",
        description="Bulk reservoir for matrix scan current (datasheet-required)",
        fields={"Manufacturer": "Murata", "MPN": "GRM21BR61A106KE19L"},
    )
    sch.passive(
        "Device:C", "C3", "100nF 16V X7R", C0603, 58, 165, "EXT_5V", "GND",
        description="74AHCT125 supply decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )

    sch.power_flag("#FLG01", "3V3", 76, 165)
    sch.power_flag("#FLG02", "GND", 90, 165)
    sch.power_flag("#FLG03", "EXT_5V", 104, 165)

    sch.text(
        "PMOD PIN MAP (TYPE 2 SPI, HOST VIEWPOINT)\n"
        "1 ~CS (LOAD)   2 MOSI (DIN)   3 NC (MAX7219 has no MISO - write-only)   4 SCK (CLK)\n"
        "5 GND   6 3V3   7-10 NC   11 GND   12 3V3\n"
        "16-bit frames, address 0x1-0x8 = rows, 0x9 decode, 0xA intensity, 0xB scan limit,\n"
        "0xC shutdown, 0xF display test. LOAD (~CS) rising edge latches the frame.\n"
        "CLK max 10 MHz. COLn = SEG A..G,DP anodes; ROWn = DIG0..7 cathodes.",
        20, 190, 1.15, "pinmap", True,
    )

    sch.write()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXO_CATALOG": "#4 MAX7219 8x8 LED matrix, level L3, SPI (write-only)",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
