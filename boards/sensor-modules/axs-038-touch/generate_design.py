#!/usr/bin/env python3
"""Generate the AXS-038 TTP223 capacitive-touch PMOD module design.

Catalog entry #38 (L1, GPIO) in boards/sensor-modules/README.md. The TTP223
has no stock KiCad symbol, so this generator embeds a custom symbol block
(same pattern as boards/usb-c-pd-trigger/generate_design.py) driven through
sensor_module_lib's use_custom_symbol().
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "pmod-common"))

from sensor_module_lib import SchematicBuilder, generate_project_file

PROJECT = "axs-038-touch"

TTP223_DATASHEET = "https://www.tontek.com.tw/uploads/product/106/TTP223-BA6_V1.0_EN.pdf"
TTP223_FOOTPRINT = "Package_TO_SOT_SMD:SOT-23-6"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SJO = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
YAGEO = "https://www.yageo.com/en/Product/Index/rchip/thick_film_general_purpose/rc"


def resistor_fields(mpn: str) -> dict[str, str]:
    return {"Manufacturer": "Yageo", "MPN": mpn, "Datasheet": YAGEO}


def _pin(number: str, name: str, pin_type: str, x: float, y: float, rotation: int) -> str:
    return f'''\t\t\t(pin {pin_type} line
\t\t\t\t(at {x} {y} {rotation})
\t\t\t\t(length 5.08)
\t\t\t\t(name "{name}" (effects (font (size 1.016 1.016))))
\t\t\t\t(number "{number}" (effects (font (size 1.016 1.016))))
\t\t\t)'''


# TTP223-BA6 (SOT-23-6) pin table, per the Tontek datasheet:
#   1 Q (output), 2 VSS, 3 I (sense input), 4 AHLB (output-polarity option),
#   5 VDD, 6 TOG (toggle-mode option). AHLB/TOG carry internal pull-downs
#   and are sampled at power-on, so they are drawn as passive option straps.
TTP223_PINS = [
    ("1", "Q", "output", 15.24, 2.54, 180),
    ("2", "VSS", "power_in", 0, -12.7, 90),
    ("3", "I", "passive", -15.24, 0, 0),
    ("4", "AHLB", "passive", 15.24, -2.54, 180),
    ("5", "VDD", "power_in", 0, 12.7, 270),
    ("6", "TOG", "passive", 15.24, -5.08, 180),
]


def ttp223_symbol_block(lib_id: str) -> str:
    name = lib_id.rsplit(":", 1)[-1]
    pin_text = "\n".join(_pin(*pin) for pin in TTP223_PINS)
    x1, y1, x2, y2 = -10.16, -7.62, 10.16, 7.62
    return f'''\t(symbol "{lib_id}"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "U" (at {x1} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "TTP223" (at {x1 + 10.16} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{TTP223_FOOTPRINT}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Datasheet" "{TTP223_DATASHEET}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Description" "Single-key capacitive touch detector" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(symbol "{name}_0_1"
\t\t\t(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "{name}_1_1"
{pin_text}
\t\t)
\t\t(embedded_fonts no)
\t)'''


def generate_symbol_library() -> None:
    """Emit the project-local library so ERC can resolve AruviX_AXS:TTP223."""
    (ROOT / "AruviX_AXS.kicad_sym").write_text(
        "\n".join([
            "(kicad_symbol_lib",
            "\t(version 20251024)",
            '\t(generator "aruvix-generate-design")',
            '\t(generator_version "10.0")',
            ttp223_symbol_block("TTP223"),
            ")",
            "",
        ]),
        encoding="utf-8",
    )
    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table\n  (lib (name "AruviX_AXS")(type "KiCad")'
        '(uri "${KIPRJMOD}/AruviX_AXS.kicad_sym")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )


def main() -> None:
    sch = SchematicBuilder(
        PROJECT,
        ROOT,
        title="AXS-038 TTP223 Capacitive Touch PMOD Module",
        rev="0.1-schematic",
        date="2026-07-12",
        comments=[
            "AruviX sensor line - catalog #38 - level L1 (single GPIO input)",
            "PMOD Type 1 GPIO: 1 TOUCH (active-high momentary by default)",
            "JP1/JP2 strap AHLB/TOG to 3V3 for active-low / toggle modes",
            "NOT RELEASED: ERC/DRC and design-review checklist must pass first",
        ],
    )

    ttp = "AruviX_AXS:TTP223"
    sch.use_custom_symbol(ttp223_symbol_block(ttp))
    sch.use_symbol("Device", "R")
    sch.use_symbol("Device", "C")
    sch.use_symbol("Connector_Generic", "Conn_01x01")
    sch.use_symbol("Jumper", "SolderJumper_2_Open")

    sch.text("TTP223 CAPACITIVE TOUCH KEY", 20, 20, 2.5, "heading", True)
    sch.text(
        "Tontek TTP223-BA6 single-key touch detector: the simplest sensor in the line - one debounced\n"
        "GPIO level. The lesson is input synchronizers, debouncing, and edge detection in the FPGA.\n"
        "The sense electrode is J2 (a wire/pad attachment point); C2 (DNP) tunes sensitivity 0-50 pF.\n"
        "AHLB/TOG have internal pull-downs: both open (default) = momentary, active-high output.",
        20, 32, 1.25, "heading-note",
    )

    # PMOD Type 1 (GPIO).
    sch.pmod_plug("J1", 45.72, 70, {
        1: "TOUCH",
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

    u1x, u1y = 120.0, 70.0
    sch.component(
        ttp, "U1", "TTP223-BA6", TTP223_FOOTPRINT, TTP223_DATASHEET,
        "Single-key capacitive touch detector, SOT-23-6",
        [str(pin) for pin in range(1, 7)], u1x, u1y,
        fields={"Manufacturer": "Tontek", "MPN": "TTP223-BA6"},
    )
    sch.label("TOUCH_PAD", u1x - 15.24, u1y, "u1/sense", 180)
    sch.label("TOUCH_Q", u1x + 15.24, u1y - 2.54, "u1/q")
    sch.label("AHLB", u1x + 15.24, u1y + 2.54, "u1/ahlb")
    sch.label("TOG", u1x + 15.24, u1y + 5.08, "u1/tog")
    sch.label("3V3", u1x, u1y - 12.7, "u1/vdd")
    sch.label("GND", u1x, u1y + 12.7, "u1/vss")

    # Sense-pad attachment: a single pin header pad for a wire/electrode.
    j2x, j2y = 160.0, 70.0
    sch.component(
        "Connector_Generic:Conn_01x01", "J2", "TOUCH PAD",
        "Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical",
        "", "Touch-electrode attachment point (wire, foil, or PCB pad)",
        ["1"], j2x, j2y,
        fields={"Manufacturer": "generic", "MPN": "TBD: 1x1 2.54 mm pin header"},
    )
    sch.label("TOUCH_PAD", j2x - 5.08, j2y, "j2/1", 180)

    sch.text("DECOUPLING, OPTIONS, AND SENSITIVITY", 20, 105, 2.5, "support-heading", True)

    sch.passive(
        "Device:C", "C1", "100nF 16V X7R", C0603, 30, 120, "3V3", "GND",
        description="U1 VDD decoupling",
        fields={"Manufacturer": "Murata", "MPN": "GRM188R71C104KA01D"},
    )
    # Sensitivity trim: 0-50 pF from the sense pin to GND lowers sensitivity.
    sch.passive(
        "Device:C", "C2", "10pF C0G (DNP)", C0603, 44, 120, "TOUCH_PAD", "GND",
        description="Sensitivity trim capacitor, 0-50 pF range; fit/adjust to tune (larger C = less sensitive)",
        dnp=True,
        fields={"Manufacturer": "Murata", "MPN": "GRM1885C1H100JA01D"},
    )
    sch.passive(
        "Device:R", "R1", "100R", R0603, 58, 120, "TOUCH_Q", "TOUCH",
        description="Series protection on the sensor-driven output line",
        fields=resistor_fields("RC0603FR-07100RL"),
    )

    # Mode straps: AHLB/TOG have internal pull-downs (default low). Bridge
    # the open jumpers to 3V3 to select the alternate modes.
    jp1x, jp1y = 130.0, 115.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP1", "AHLB MODE", SJO, "",
        "Open (default) = output active-high; bridge to 3V3 = active-low",
        ["1", "2"], jp1x, jp1y, in_bom=False, in_pos=False,
    )
    sch.label("AHLB", jp1x - 5.08, jp1y, "jp1/a", 180)
    sch.label("3V3", jp1x + 5.08, jp1y, "jp1/b")

    jp2x, jp2y = 130.0, 125.0
    sch.component(
        "Jumper:SolderJumper_2_Open", "JP2", "TOG MODE", SJO, "",
        "Open (default) = momentary output; bridge to 3V3 = toggle (latch) mode",
        ["1", "2"], jp2x, jp2y, in_bom=False, in_pos=False,
    )
    sch.label("TOG", jp2x - 5.08, jp2y, "jp2/a", 180)
    sch.label("3V3", jp2x + 5.08, jp2y, "jp2/b")

    sch.power_flag("#FLG01", "3V3", 30, 140)
    sch.power_flag("#FLG02", "GND", 44, 140)

    sch.text(
        "PMOD PIN MAP (TYPE 1 GPIO)\n"
        "1 TOUCH   2 NC   3 NC   4 NC    5 GND   6 3V3\n"
        "7 NC      8 NC   9 NC   10 NC   11 GND  12 3V3",
        20, 155, 1.15, "pinmap", True,
    )
    sch.text(
        "MODULE RULES\n"
        "- 3.3 V logic only; the PMOD host defines the rail.\n"
        "- Keep the J2 electrode trace short and away from the PMOD bus at layout.\n"
        "- C2 is DNP: fit 0-50 pF C0G to desensitize if the electrode is large or cabled.",
        20, 175, 1.15, "rules",
    )

    sch.write()
    generate_symbol_library()
    generate_project_file(PROJECT, ROOT, {
        "PROJECT_STATUS": "PROTOTYPE - NOT RELEASED",
        "AXS_CATALOG": "#38 TTP223 capacitive touch, level L1, GPIO",
    })
    print(f"PASS: generated {PROJECT}.kicad_sch and {PROJECT}.kicad_pro")


if __name__ == "__main__":
    main()
