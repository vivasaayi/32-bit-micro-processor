#!/usr/bin/env python3
"""Generate the rev-0.1 KiCad schematic, local libraries, and project tables."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from qualified_parts import qualified_fields


ROOT = Path(__file__).resolve().parent
PROJECT = "usb-c-pd-trigger"
ROOT_UUID = "c8b195b2-ff5e-5e97-8405-815b1a966dd7"
SCHEMATIC = ROOT / f"{PROJECT}.kicad_sch"
SYMBOL_LIBRARY = ROOT / "AruviX_PD_Trigger.kicad_sym"
FOOTPRINT_LIBRARY = ROOT / "AruviX_PD_Trigger.pretty"
SCHEMATIC_GRID = 1.27

KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
SYMBOLS = KICAD / "symbols"
DEVICE_SYMBOLS = SYMBOLS / "Device.kicad_sym"
CONNECTOR_SYMBOLS = SYMBOLS / "Connector.kicad_sym"
GENERIC_CONNECTOR_SYMBOLS = SYMBOLS / "Connector_Generic.kicad_sym"
POWER_SYMBOLS = SYMBOLS / "power.kicad_sym"
POWER_PROTECTION_SYMBOLS = SYMBOLS / "Power_Protection.kicad_sym"

HUSB_DATASHEET = "https://www.hynetek.com/uploadfiles/site/219/news/24322c00-2276-4d74-98db-c74432318210.pdf"
HUSB_FOOTPRINT = "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm_ThermalVias"
TPS25947_DATASHEET = "https://www.ti.com/lit/ds/symlink/tps25947.pdf"
TPS25947_FOOTPRINT = "AruviX_PD_Trigger:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm"
DMP4015_DATASHEET = "https://www.diodes.com/datasheet/download/DMP4015SSS.pdf"
DMP4015_FOOTPRINT = "Package_SO:SO-8_3.9x4.9mm_P1.27mm"


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix/{PROJECT}/{name}"))


def grid(value: float) -> float:
    return round(round(value / SCHEMATIC_GRID) * SCHEMATIC_GRID, 4)


def extract_symbol_block(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    marker = f'\t(symbol "{name}"'
    start = text.index(marker)
    depth = 0
    quoted = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if escaped:
            escaped = False
            continue
        if char == "\\" and quoted:
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
            continue
        if quoted:
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    raise ValueError(f"could not extract {name} from {path}")


def embedded_symbol(path: Path, name: str, lib_id: str) -> str:
    block = extract_symbol_block(path, name)
    target_name = lib_id.rsplit(":", 1)[-1]
    if target_name != name:
        block = block.replace(f'"{name}', f'"{target_name}')
    block = block.replace(f'(symbol "{target_name}"', f'(symbol "{lib_id}"', 1)
    return "\n".join("\t" + line for line in block.splitlines())


def _pin(
    number: str,
    name: str,
    pin_type: str,
    x: float,
    y: float,
    rotation: int,
    hidden: bool = False,
) -> str:
    hidden_line = "\n\t\t\t\t(hide yes)" if hidden else ""
    return f'''\t\t\t(pin {pin_type} line
\t\t\t\t(at {x} {y} {rotation})
\t\t\t\t(length 5.08){hidden_line}
\t\t\t\t(name "{name}" (effects (font (size 1.016 1.016))))
\t\t\t\t(number "{number}" (effects (font (size 1.016 1.016))))
\t\t\t)'''


HUSB238A_PINS = [
    ("1", "D+", "bidirectional", -20.32, -10.16, 0, False),
    ("2", "D-", "bidirectional", -20.32, -7.62, 0, False),
    ("3", "CC1", "bidirectional", -20.32, -5.08, 0, False),
    ("4", "CC2", "bidirectional", -20.32, -2.54, 0, False),
    # VDD is intentionally left without an external supply in VBUS-powered
    # operation.  Mark it passive so ERC does not demand an absent rail.
    ("5", "VDD", "passive", -20.32, 2.54, 0, False),
    ("6", "DEBUG_N", "bidirectional", 20.32, -12.7, 180, False),
    ("7", "EN_HVDCP/OUT1", "bidirectional", 20.32, -10.16, 180, False),
    ("8", "ADDR/ORIENT", "bidirectional", 20.32, -7.62, 180, False),
    ("9", "SDA/SNK_VSET", "passive", -20.32, 7.62, 0, False),
    ("10", "SCL/SNK_ISET", "passive", -20.32, 10.16, 0, False),
    ("11", "INT_N", "open_collector", 20.32, -2.54, 180, False),
    ("12", "EN_N", "passive", 20.32, 0, 180, False),
    ("13", "FAULT/OUT2", "output", 20.32, 2.54, 180, False),
    ("14", "FLGIN", "input", 20.32, 5.08, 180, False),
    ("15", "GATE", "open_collector", 20.32, 7.62, 180, False),
    ("16", "VBUS", "power_in", -20.32, -12.7, 0, False),
    ("17", "GND", "power_in", 0, 22.86, 90, False),
]

TPS259470A_PINS = [
    ("1", "EN/UVLO", "input", -17.78, 2.54, 0, False),
    ("2", "OVLO", "input", -17.78, -2.54, 0, False),
    ("3", "AUXOFF", "open_collector", 17.78, -2.54, 180, False),
    ("4", "~{FLT}", "open_collector", 17.78, 2.54, 180, False),
    ("5", "IN", "power_in", -17.78, 7.62, 0, False),
    ("6", "OUT", "power_out", 17.78, 7.62, 180, False),
    ("7", "dVdt", "passive", -7.62, 17.78, 90, False),
    ("8", "GND", "power_in", 0, 17.78, 90, False),
    ("9", "ILM", "passive", 7.62, 17.78, 90, False),
    ("10", "ITIMER", "passive", 12.7, 17.78, 90, False),
]

DMP4015SSS_PINS = [
    ("1", "S", "passive", -15.24, -5.08, 0, False),
    ("2", "S", "passive", -15.24, -5.08, 0, True),
    ("3", "S", "passive", -15.24, -5.08, 0, True),
    ("4", "G", "input", -15.24, 5.08, 0, False),
    ("5", "D", "passive", 15.24, -5.08, 180, False),
    ("6", "D", "passive", 15.24, -5.08, 180, True),
    ("7", "D", "passive", 15.24, -5.08, 180, True),
    ("8", "D", "passive", 15.24, -5.08, 180, True),
]


def custom_symbol_block(name: str, embedded_name: str | None = None) -> str:
    if name == "HUSB238A":
        pins = HUSB238A_PINS
        body = (-15.24, -15.24, 15.24, 17.78)
        footprint = HUSB_FOOTPRINT
        datasheet = HUSB_DATASHEET
        description = "Autonomous USB Type-C and USB PD sink controller"
    elif name == "TPS259470A":
        pins = TPS259470A_PINS
        body = (-12.7, -10.16, 12.7, 12.7)
        footprint = TPS25947_FOOTPRINT
        datasheet = TPS25947_DATASHEET
        description = "23 V 5.5 A reverse-blocking active-current-limit eFuse"
    elif name == "DMP4015SSS":
        pins = DMP4015SSS_PINS
        body = (-10.16, -10.16, 10.16, 10.16)
        footprint = DMP4015_FOOTPRINT
        datasheet = DMP4015_DATASHEET
        description = "40 V low-resistance P-channel MOSFET"
    else:
        raise KeyError(name)
    lib_name = embedded_name or name
    pin_text = "\n".join(_pin(*pin) for pin in pins)
    x1, y1, x2, y2 = body
    return f'''\t(symbol "{lib_name}"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "U" (at {x1} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "{name}" (at {x1 + 10.16} {y1 - 3.81} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{footprint}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Datasheet" "{datasheet}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Description" "{description}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(symbol "{name}_0_1"
\t\t\t(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "{name}_1_1"
{pin_text}
\t\t)
\t\t(embedded_fonts no)
\t)'''


def generate_symbol_library() -> None:
    blocks = [custom_symbol_block(name) for name in ("HUSB238A", "TPS259470A", "DMP4015SSS")]
    SYMBOL_LIBRARY.write_text(
        "\n".join([
            "(kicad_symbol_lib",
            "\t(version 20251024)",
            '\t(generator "aruvix-generate-design")',
            '\t(generator_version "10.0")',
            *blocks,
            ")",
            "",
        ]),
        encoding="utf-8",
    )


def generate_footprint_library() -> None:
    FOOTPRINT_LIBRARY.mkdir(parents=True, exist_ok=True)
    source = ROOT.parent / "usb-c-5v-breakout" / "AruviX_USB_C_5V.pretty" / "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm.kicad_mod"
    target = FOOTPRINT_LIBRARY / "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm.kicad_mod"
    footprint = source.read_text(encoding="utf-8")

    def replace_custom_pad(text: str, number: str, replacement: str) -> str:
        """Replace one balanced custom-pad S-expression without a regex parser."""

        marker = f'  (pad "{number}" smd custom'
        start = text.index(marker)
        depth = 0
        for index in range(start, len(text)):
            if text[index] == "(":
                depth += 1
            elif text[index] == ")":
                depth -= 1
                if depth == 0:
                    return text[:start] + replacement + text[index + 1 :]
        raise ValueError(f"unterminated footprint pad {number}")

    # KiCad 10.0.4's library-parity checker has a known false-positive path for
    # custom-pad primitives.  Express the official L-shaped copper as two
    # overlapping same-number rectangles; their union is geometrically exact.
    split_pads = {
        "1": '''  (pad "1" smd rect (at -0.9 0.875) (size 0.6 0.475)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "8e21bf0a-f82d-4eaa-a644-cb52b732d022"))
  (pad "1" smd rect (at -0.725 0.875) (size 0.25 0.65)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "3ac1f42c-1f5e-4ca3-aadb-22f319726f4f"))''',
        "4": '''  (pad "4" smd rect (at -0.9 -0.875) (size 0.6 0.475)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "4ca8f4a7-9f44-4744-8900-1932a2dc1906"))
  (pad "4" smd rect (at -0.725 -0.875) (size 0.25 0.65)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "09910af2-cda7-4b61-8fb9-e0a93f84dc2f"))''',
        "7": '''  (pad "7" smd rect (at 0.9 -0.875) (size 0.6 0.475)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "69bfae99-6dac-4819-9eb3-d30a8e5601eb"))
  (pad "7" smd rect (at 0.725 -0.875) (size 0.25 0.65)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "e9f204f1-776e-48ea-9aee-3b2788c35412"))''',
        "10": '''  (pad "10" smd rect (at 0.9 0.875) (size 0.6 0.475)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "98b38386-b895-4e0b-aab1-b0f6f9573c15"))
  (pad "10" smd rect (at 0.725 0.875) (size 0.25 0.65)
    (layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin_ratio -0.07)
    (uuid "72c92a35-1524-4b79-a168-5fb3f829a761"))''',
    }
    for pad_number, replacement in split_pads.items():
        footprint = replace_custom_pad(footprint, pad_number, replacement)

    footprint = footprint.replace(
        '(property "Description" "TI TPS25947 RPW0010A 10-pin VQFN-HR land pattern"',
        '(property "Description" "Reverse-blocking active-current-limit eFuse"',
    )
    metadata = '''  (property "Manufacturer" "Texas Instruments"
    (at 0 0 0) (layer "F.Fab") (hide yes)
    (uuid "bf628793-34e4-4db5-9504-70cf4ea39e33")
    (effects (font (size 1.27 1.27) (thickness 0.15)))
  )
  (property "MPN" "TPS259470ARPWR"
    (at 0 0 0) (layer "F.Fab") (hide yes)
    (uuid "383b028e-18ea-453d-96c7-91edb334cbe5")
    (effects (font (size 1.27 1.27) (thickness 0.15)))
  )
  (property "Qualification" "DATASHEET_VERIFIED"
    (at 0 0 0) (layer "F.Fab") (hide yes)
    (uuid "6a7f2c88-c957-4a8a-9b08-17c2a4618ae3")
    (effects (font (size 1.27 1.27) (thickness 0.15)))
  )
  (property "AssemblyVariant" "CORE_SMT"
    (at 0 0 0) (layer "F.Fab") (hide yes)
    (uuid "d8e8ea9c-44de-4ac8-91a5-38c896eeac29")
    (effects (font (size 1.27 1.27) (thickness 0.15)))
  )
'''
    footprint = footprint.replace("  (attr smd)\n", metadata + "  (attr smd)\n")
    target.write_text(footprint, encoding="utf-8")
    (FOOTPRINT_LIBRARY / "CC_TestPoint_D0.6mm.kicad_mod").write_text(
        '''(footprint "CC_TestPoint_D0.6mm"
\t(version 20260306)
\t(generator "aruvix-generate-design")
\t(layer "F.Cu")
\t(descr "Low-capacitance 0.6 mm SMD USB-PD CC probe pad")
\t(property "Reference" "REF**" (at 0 -1 0) (layer "F.Fab") (hide yes) (effects (font (size 0.7 0.7))))
\t(property "Value" "CC_TestPoint_D0.6mm" (at 0 1 0) (layer "F.Fab") (hide yes) (effects (font (size 0.7 0.7))))
\t(fp_rect (start -0.55 -0.55) (end 0.55 0.55)
\t\t(stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
\t(attr smd exclude_from_pos_files exclude_from_bom)
\t(pad "1" smd circle (at 0 0) (size 0.6 0.6) (layers "F.Cu" "F.Mask"))
)\n''',
        encoding="utf-8",
    )

    # Dense analog-divider routing passes between several 0603 bodies. Use the
    # standard KiCad land pattern without assembly-side silkscreen bars; the
    # reference/value remain on F.Fab for AOI and assembly drawings.
    resistor_source = (
        KICAD / "footprints" / "Resistor_SMD.pretty" /
        "R_0603_1608Metric.kicad_mod"
    )
    quiet_resistor = resistor_source.read_text(encoding="utf-8").replace(
        '(footprint "R_0603_1608Metric"',
        '(footprint "R_0603_1608Metric_NoSilk"',
        1,
    )

    def remove_blocks(text: str, marker: str, required: str) -> str:
        search_at = 0
        while True:
            start = text.find(marker, search_at)
            if start < 0:
                return text
            depth = 0
            quoted = False
            escaped = False
            end = None
            for index in range(start, len(text)):
                char = text[index]
                if escaped:
                    escaped = False
                    continue
                if char == "\\" and quoted:
                    escaped = True
                    continue
                if char == '"':
                    quoted = not quoted
                    continue
                if quoted:
                    continue
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                    if depth == 0:
                        end = index + 1
                        break
            if end is None:
                raise ValueError(f"unterminated footprint block at {start}")
            if required in text[start:end]:
                if end < len(text) and text[end] == "\n":
                    end += 1
                text = text[:start] + text[end:]
                search_at = start
            else:
                search_at = end

    quiet_resistor = remove_blocks(
        quiet_resistor, '\t(fp_line', '(layer "F.SilkS")'
    )
    quiet_resistor = remove_blocks(
        quiet_resistor, '\t(property "KiLib_Generator"', 'KiLib_Generator'
    )
    quiet_resistor = quiet_resistor.replace('(layer "F.SilkS")', '(layer "F.Fab")')
    (FOOTPRINT_LIBRARY / "R_0603_1608Metric_NoSilk.kicad_mod").write_text(
        quiet_resistor,
        encoding="utf-8",
    )


def property_block(name: str, value: str, x: float, y: float, hidden: bool = False) -> list[str]:
    x, y = grid(x), grid(y)
    hide = "\n\t\t\t(hide yes)" if hidden else ""
    return [
        f'\t\t(property "{name}" "{value}"',
        f"\t\t\t(at {x} {y} 0){hide}",
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
        "\t\t\t(effects (font (size 1.27 1.27)))",
        "\t\t)",
    ]


def component(
    lib_id: str,
    reference: str,
    value: str,
    footprint: str,
    datasheet: str,
    description: str,
    pins: list[str],
    x: float,
    y: float,
    angle: int = 0,
    *,
    dnp: bool = False,
    in_bom: bool = True,
    in_pos: bool = True,
    fields: dict[str, str] | None = None,
) -> list[str]:
    x, y = grid(x), grid(y)
    key = reference.lower().replace("#", "flag-")
    resolved_fields = qualified_fields(reference, value)
    resolved_fields.update(fields or {})
    datasheet = resolved_fields.pop("Datasheet", datasheet)
    description = resolved_fields.pop("Description", description)
    lines = [
        "\t(symbol",
        f'\t\t(lib_id "{lib_id}")',
        f"\t\t(at {x} {y} {angle})",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        f"\t\t(in_bom {'yes' if in_bom else 'no'})",
        "\t\t(on_board yes)",
        f"\t\t(in_pos_files {'yes' if in_pos else 'no'})",
        f"\t\t(dnp {'yes' if dnp else 'no'})",
        f'\t\t(uuid "{stable_uuid(f"component/{key}")}")',
    ]
    lines.extend(property_block("Reference", reference, x + 2.54, y - 5.08))
    lines.extend(property_block("Value", value, x + 2.54, y - 2.54))
    lines.extend(property_block("Footprint", footprint, x, y, True))
    lines.extend(property_block("Datasheet", datasheet, x, y, True))
    lines.extend(property_block("Description", description, x, y, True))
    for field_name, field_value in resolved_fields.items():
        lines.extend(property_block(field_name, field_value, x, y, True))
    for pin in pins:
        lines.extend([
            f'\t\t(pin "{pin}"',
            f'\t\t\t(uuid "{stable_uuid(f"component/{key}/pin-{pin}")}")',
            "\t\t)",
        ])
    lines.extend([
        "\t\t(instances",
        f'\t\t\t(project "{PROJECT}"',
        f'\t\t\t\t(path "/{ROOT_UUID}"',
        f'\t\t\t\t\t(reference "{reference}")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ])
    return lines


def label(value: str, x: float, y: float, name: str, angle: int = 0) -> list[str]:
    x, y = grid(x), grid(y)
    justify = "right bottom" if angle == 180 else "left bottom"
    return [
        f'\t(label "{value}"',
        f"\t\t(at {x} {y} {angle})",
        "\t\t(effects",
        "\t\t\t(font (size 1.27 1.27))",
        f"\t\t\t(justify {justify})",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(f"label/{name}")}")',
        "\t)",
    ]


def no_connect(x: float, y: float, name: str) -> list[str]:
    return [
        "\t(no_connect",
        f"\t\t(at {grid(x)} {grid(y)})",
        f'\t\t(uuid "{stable_uuid(f"nc/{name}")}")',
        "\t)",
    ]


def text_item(value: str, x: float, y: float, size: float, name: str, bold: bool = False) -> list[str]:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    bold_line = "\n\t\t\t\t(bold yes)" if bold else ""
    return [
        f'\t(text "{escaped}"',
        "\t\t(exclude_from_sim no)",
        f"\t\t(at {grid(x)} {grid(y)} 0)",
        "\t\t(effects",
        f"\t\t\t(font (size {size} {size}){bold_line})",
        "\t\t\t(justify left bottom)",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(f"text/{name}")}")',
        "\t)",
    ]


def passive(
    lines: list[str],
    lib_id: str,
    reference: str,
    value: str,
    footprint: str,
    x: float,
    y: float,
    top_net: str,
    bottom_net: str,
    *,
    datasheet: str = "",
    description: str = "",
    angle: int = 0,
    dnp: bool = False,
    in_bom: bool = True,
    in_pos: bool = True,
    fields: dict[str, str] | None = None,
) -> None:
    lines.extend(component(
        lib_id, reference, value, footprint, datasheet, description,
        ["1", "2"], x, y, angle, dnp=dnp, in_bom=in_bom,
        in_pos=in_pos, fields=fields,
    ))
    if angle not in {0, 90, 270}:
        raise ValueError(f"unsupported passive angle {angle}")
    lines.extend(label(top_net, x, y - 3.81, f"{reference}/top"))
    lines.extend(label(bottom_net, x, y + 3.81, f"{reference}/bottom"))


def testpoint(lines: list[str], reference: str, net: str, x: float, y: float) -> None:
    cc = net in {"CC1", "CC2"}
    footprint = (
        "AruviX_PD_Trigger:CC_TestPoint_D0.6mm"
        if cc else "TestPoint:TestPoint_Plated_Hole_D2.0mm"
    )
    lines.extend(component(
        "Connector:TestPoint", reference, net, footprint, "",
        "Low-capacitance USB-PD CC probe pad" if cc else "Electrical test point",
        ["1"], x, y, dnp=True, in_bom=False, in_pos=False,
    ))
    lines.extend(label(net, x, y, f"{reference}/net"))


def generate_schematic() -> None:
    custom_symbols = [
        custom_symbol_block("HUSB238A", "AruviX_PD_Trigger:HUSB238A"),
        custom_symbol_block("TPS259470A", "AruviX_PD_Trigger:TPS259470A"),
        custom_symbol_block("DMP4015SSS", "AruviX_PD_Trigger:DMP4015SSS"),
    ]
    tvs2200_symbol = (
        embedded_symbol(POWER_PROTECTION_SYMBOLS, "TVS0500DRV", "Power_Protection:TVS2200DRV")
        .replace(
            "http://www.ti.com/lit/ds/symlink/tvs0500.pdf",
            "http://www.ti.com/lit/ds/symlink/tvs2200.pdf",
        )
        .replace(
            "Flat-Clamp Surge Protection Device. 5Vrwm, WSON-6",
            "Flat-Clamp Surge Protection Device. 22Vrwm, WSON-6",
        )
    )
    standard_symbols = [
        embedded_symbol(DEVICE_SYMBOLS, "R", "Device:R"),
        embedded_symbol(DEVICE_SYMBOLS, "C", "Device:C"),
        embedded_symbol(DEVICE_SYMBOLS, "LED", "Device:LED"),
        embedded_symbol(DEVICE_SYMBOLS, "D_Zener", "Device:D_Zener"),
        embedded_symbol(DEVICE_SYMBOLS, "D_Schottky", "Device:D_Schottky"),
        tvs2200_symbol,
        embedded_symbol(
            CONNECTOR_SYMBOLS,
            "USB_C_Receptacle_USB2.0_16P",
            "Connector:USB_C_Receptacle_USB2.0_16P",
        ),
        embedded_symbol(CONNECTOR_SYMBOLS, "TestPoint", "Connector:TestPoint"),
        embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_01x02", "Connector_Generic:Conn_01x02"),
        embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_01x04", "Connector_Generic:Conn_01x04"),
        embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_01x12", "Connector_Generic:Conn_01x12"),
        embedded_symbol(
            GENERIC_CONNECTOR_SYMBOLS,
            "Conn_02x06_Odd_Even",
            "Connector_Generic:Conn_02x06_Odd_Even",
        ),
        embedded_symbol(POWER_SYMBOLS, "PWR_FLAG", "power:PWR_FLAG"),
    ]
    lines = [
        "(kicad_sch",
        "\t(version 20260306)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{ROOT_UUID}")',
        '\t(paper "A2")',
        "\t(title_block",
        '\t\t(title "Selectable USB-C PD Trigger")',
        '\t\t(date "2026-07-11")',
        '\t\t(rev "0.1-schematic")',
        '\t\t(company "AruviX Platform")',
        '\t\t(comment 1 "5/9/12/15/20 V preferred ceiling; 3 A request")',
        '\t\t(comment 2 "Fail-safe dual-pole selector and contract-controlled disconnect")',
        '\t\t(comment 3 "Breadboard interface is light-load only <=0.5 A")',
        '\t\t(comment 4 "NOT FOR PRODUCT USE UNTIL BENCH AND COMPLIANCE GATES CLOSE")',
        "\t)",
        "\t(lib_symbols",
        *custom_symbols,
        *standard_symbols,
        "\t)",
    ]

    lines.extend(text_item("USB-C INPUT AND PD CONTROLLER", 20, 20, 2.5, "input-heading", True))
    lines.extend(text_item(
        "HUSB238A-BB001 runs in GPIO mode from VBUS.  D+/D- are used only for legacy charger detection.\n"
        "A second rotary pole opens EN_N between detents; the PMOS therefore disconnects before a new voltage is sampled.",
        20, 32, 1.25, "input-note",
    ))

    # USB-C receptacle and all four duplicated USB 2.0 data contacts.
    j1x, j1y = 45.72, 90.0
    lines.extend(component(
        "Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB4105-GF-A-120",
        "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        "https://gct.co/files/drawings/usb4105.pdf", "USB Type-C USB2.0 receptacle",
        ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12", "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH"],
        j1x, j1y,
    ))
    lines.extend(label("VBUS_RAW", j1x + 15.24, j1y - 15.24, "j1/vbus"))
    lines.extend(label("CC1", j1x + 15.24, j1y - 10.16, "j1/cc1"))
    lines.extend(label("CC2", j1x + 15.24, j1y - 7.62, "j1/cc2"))
    lines.extend(label("USB_DM", j1x + 15.24, j1y - 2.54, "j1/dm-a"))
    lines.extend(label("USB_DM", j1x + 15.24, j1y, "j1/dm-b"))
    lines.extend(label("USB_DP", j1x + 15.24, j1y + 2.54, "j1/dp-a"))
    lines.extend(label("USB_DP", j1x + 15.24, j1y + 5.08, "j1/dp-b"))
    lines.extend(no_connect(j1x + 15.24, j1y + 12.7, "j1/sbu1"))
    lines.extend(no_connect(j1x + 15.24, j1y + 15.24, "j1/sbu2"))
    lines.extend(label("GND", j1x, j1y + 22.86, "j1/gnd"))
    lines.extend(label("USB_SHIELD", j1x - 7.62, j1y + 22.86, "j1/shield", 180))

    # Autonomous PD sink controller.
    u1x, u1y = 120.0, 90.0
    lines.extend(component(
        "AruviX_PD_Trigger:HUSB238A", "U1", "HUSB238A-BB001",
        HUSB_FOOTPRINT, HUSB_DATASHEET, "Autonomous USB PD sink controller",
        [pin[0] for pin in HUSB238A_PINS], u1x, u1y,
    ))
    for net, dx, dy, angle, name in (
        ("VBUS_RAW", -20.32, -12.7, 180, "vbus"),
        ("USB_DP", -20.32, -10.16, 180, "dp"),
        ("USB_DM", -20.32, -7.62, 180, "dm"),
        ("CC1", -20.32, -5.08, 180, "cc1"),
        ("CC2", -20.32, -2.54, 180, "cc2"),
        ("HUSB_VDD", -20.32, 2.54, 180, "vdd"),
        ("SNK_VSET", -20.32, 7.62, 180, "vset"),
        ("SNK_ISET", -20.32, 10.16, 180, "iset"),
        ("DEBUG_N", 20.32, -12.7, 0, "debug"),
        ("EN_HVDCP", 20.32, -10.16, 0, "hvdcp"),
        ("HUSB_EN_N", 20.32, 0, 0, "enable"),
        ("PD_FAULT", 20.32, 2.54, 0, "fault"),
        ("GND", 20.32, 5.08, 0, "flgin"),
        ("HUSB_GATE", 20.32, 7.62, 0, "gate"),
        ("GND", 0, 22.86, 0, "gnd"),
    ):
        lines.extend(label(net, u1x + dx, u1y - dy, f"u1/{name}", angle))
    lines.extend(no_connect(u1x + 20.32, u1y + 7.62, "u1/addr-orient"))
    lines.extend(no_connect(u1x + 20.32, u1y + 2.54, "u1/int"))

    r0603 = "Resistor_SMD:R_0603_1608Metric"
    r0603_quiet = "AruviX_PD_Trigger:R_0603_1608Metric_NoSilk"
    c0603 = "Capacitor_SMD:C_0603_1608Metric"
    c0805 = "Capacitor_SMD:C_0805_2012Metric"
    c1206 = "Capacitor_SMD:C_1206_3216Metric"

    passive(lines, "Device:C", "C2", "1uF 10V X7R", c0603, 78, 135, "HUSB_VDD", "GND")
    passive(lines, "Device:R", "R1", "900k 1%", r0603, 90, 135, "DEBUG_N", "GND")
    passive(lines, "Device:R", "R2", "900k 1%", r0603, 102, 135, "EN_HVDCP", "GND")
    passive(lines, "Device:R", "R3", "21.0k 1%", r0603, 114, 135, "SNK_ISET", "GND")
    passive(lines, "Device:R", "R4", "2.2k", r0603, 126, 135, "PD_FAULT", "PD_FAULT_LED_A")
    passive(
        lines, "Device:LED", "D4", "PD FAULT RED", "LED_SMD:LED_0603_1608Metric",
        138, 135, "PD_FAULT_LED_A", "GND", angle=90,
    )
    passive(lines, "Device:R", "R22", "1M", r0603, 150, 135, "USB_SHIELD", "GND")
    passive(lines, "Device:C", "C8", "4.7nF 50V C0G", c0603, 162, 135, "USB_SHIELD", "GND")
    passive(
        lines, "Device:R", "R23", "0R SHIELD LINK", r0603, 174, 135,
        "USB_SHIELD", "GND", dnp=True,
        fields={"BuildOption": "DNP default; evaluate EMC/ESD before populating"},
    )

    # ERC source markers.  PD_VBUS is conditional in hardware, but the marker
    # documents that Q1 is the intended source for the eFuse input.
    for reference, net, x, y in (
        ("#FLG01", "VBUS_RAW", 66, 122),
        ("#FLG02", "GND", 66, 128),
        ("#FLG03", "PD_VBUS", 66, 134),
    ):
        lines.extend(component(
            "power:PWR_FLAG", reference, "PWR_FLAG", "", "", "ERC source marker",
            ["1"], x, y, in_bom=False, in_pos=False,
        ))
        lines.extend(label(net, x, y, f"{reference}/net"))

    lines.extend(text_item("FAIL-SAFE 2-POLE SELECTOR", 220, 20, 2.5, "selector-heading", True))
    lines.extend(text_item(
        "J2 is the production SMT harness; J3 is the DNP breadboard header.\n"
        "Odd/first path selects resistance.  The linked second pole grounds EN_N only at a valid detent.",
        220, 32, 1.25, "selector-note",
    ))

    j2x, j2y = 292.0, 84.0
    lines.extend(component(
        "Connector_Generic:Conn_01x12", "J2", "DP5T SELECTOR HARNESS",
        "Connector_JST:JST_SH_SM12B-SRSS-TB_1x12-1MP_P1.00mm_Horizontal",
        "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf", "SMT panel-selector harness connector",
        [str(pin) for pin in range(1, 13)], j2x, j2y,
    ))
    selector_nets = (
        "SNK_VSET", "HUSB_EN_N", "VSET_5", "GND", "VSET_9", "GND",
        "VSET_12", "GND", "VSET_15", "GND", "VSET_20", "GND",
    )
    j2_local_y = (12.7, 10.16, 7.62, 5.08, 2.54, 0, -2.54, -5.08, -7.62, -10.16, -12.7, -15.24)
    for pin, (net, local_y) in enumerate(zip(selector_nets, j2_local_y), 1):
        lines.extend(label(net, j2x - 5.08, j2y - local_y, f"j2/{pin}", 180))

    j3x, j3y = 350.0, 84.0
    lines.extend(component(
        "Connector_Generic:Conn_02x06_Odd_Even", "J3", "DP5T SELECTOR DEV",
        "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical", "",
        "Optional selector breadboard header", [str(pin) for pin in range(1, 13)],
        j3x, j3y, dnp=True,
    ))
    row_y = (5.08, 2.54, 0, -2.54, -5.08, -7.62)
    for row, local_y in enumerate(row_y):
        odd, even = 1 + row * 2, 2 + row * 2
        lines.extend(label(selector_nets[odd - 1], j3x - 5.08, j3y - local_y, f"j3/{odd}", 180))
        lines.extend(label(selector_nets[even - 1], j3x + 7.62, j3y - local_y, f"j3/{even}"))

    for reference, value, net, x in (
        ("R7", "0R 1%", "VSET_5", 244),
        ("R8", "3.00k 1%", "VSET_9", 256),
        ("R9", "6.04k 1%", "VSET_12", 268),
        ("R10", "11.0k 1%", "VSET_15", 280),
        ("R11", "19.1k 1%", "VSET_20", 292),
    ):
        passive(lines, "Device:R", reference, value, r0603, x, 132, net, "GND")

    lines.extend(text_item(
        "J2/J3 PIN MAP\n1 VSET common   2 EN_N common\n3/4 5 V         5/6 9 V\n"
        "7/8 12 V       9/10 15 V\n11/12 20 V\nEven throw pins are all GND.",
        320, 125, 1.15, "selector-map", True,
    ))

    lines.extend(text_item("CONTRACT SWITCH, SURGE CLAMP, AND eFUSE", 20, 165, 2.5, "path-heading", True))
    lines.extend(text_item(
        "TVS2200 clamps raw VBUS.  HUSB238A GATE authorizes Q1 only after negotiation.\n"
        "TPS259470A adds reverse blocking, inrush, current-limit, short, thermal, UVLO, and OVLO protection.",
        20, 177, 1.25, "path-note",
    ))

    # Connector-side surge network.
    lines.extend(component(
        "Power_Protection:TVS2200DRV", "D1", "TVS2200",
        "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
        "https://www.ti.com/lit/ds/symlink/tvs2200.pdf",
        "22 V flat-clamp VBUS surge protector", ["1", "2", "3", "4", "5", "6", "7"],
        48, 212,
    ))
    lines.extend(label("VBUS_RAW", 48, 204.38, "d1/in"))
    lines.extend(label("GND", 48, 219.62, "d1/gnd"))
    passive(
        lines, "Device:D_Schottky", "D2", "B340A", "Diode_SMD:D_SMA",
        64, 212, "VBUS_RAW", "GND", angle=270,
        description="Negative VBUS transient clamp",
    )
    passive(lines, "Device:C", "C1", "2.2uF 50V X7R", c1206, 78, 212, "VBUS_RAW", "GND")

    # HUSB238A contract switch and gate protection.
    q1x, q1y = 116.0, 212.0
    lines.extend(component(
        "AruviX_PD_Trigger:DMP4015SSS", "Q1", "DMP4015SSS-13",
        DMP4015_FOOTPRINT, DMP4015_DATASHEET, "40 V P-channel contract switch",
        [pin[0] for pin in DMP4015SSS_PINS], q1x, q1y,
    ))
    lines.extend(label("VBUS_RAW", q1x - 15.24, q1y + 5.08, "q1/source", 180))
    lines.extend(label("PD_VBUS", q1x + 15.24, q1y + 5.08, "q1/drain"))
    lines.extend(label("PMOS_GATE", q1x - 15.24, q1y - 5.08, "q1/gate", 180))
    passive(lines, "Device:R", "R5", "10k", r0603, 92, 244, "HUSB_GATE", "PMOS_GATE")
    passive(lines, "Device:R", "R6", "100k", r0603, 106, 244, "VBUS_RAW", "PMOS_GATE")
    passive(
        lines, "Device:D_Zener", "D3", "BZT52H-C10", "Diode_SMD:D_SOD-123F",
        120, 244, "VBUS_RAW", "PMOS_GATE", angle=270,
        description="10 V PMOS gate-source clamp",
    )

    # Reverse-blocking eFuse and its timing/divider network.
    u2x, u2y = 184.0, 212.0
    lines.extend(component(
        "AruviX_PD_Trigger:TPS259470A", "U2", "TPS259470A",
        TPS25947_FOOTPRINT, TPS25947_DATASHEET,
        "Reverse-blocking active-current-limit eFuse",
        [pin[0] for pin in TPS259470A_PINS], u2x, u2y,
    ))
    for net, dx, dy, angle, name in (
        ("PD_VBUS", -17.78, 7.62, 180, "in"),
        ("VOUT", 17.78, 7.62, 0, "out"),
        ("EN_UVLO", -17.78, 2.54, 180, "uvlo"),
        ("EFUSE_OVLO", -17.78, -2.54, 180, "ovlo"),
        ("EFUSE_FLT_N", 17.78, 2.54, 0, "fault"),
        ("EFUSE_DVDT", -7.62, 17.78, 0, "dvdt"),
        ("GND", 0, 17.78, 0, "gnd"),
        ("EFUSE_ILM", 7.62, 17.78, 0, "ilm"),
        ("EFUSE_ITIMER", 12.7, 17.78, 0, "timer"),
    ):
        lines.extend(label(net, u2x + dx, u2y - dy, f"u2/{name}", angle))
    lines.extend(no_connect(u2x + 17.78, u2y + 2.54, "u2/auxoff"))

    passive(lines, "Device:C", "C5", "1uF 50V X7R", c0805, 142, 266, "PD_VBUS", "GND")
    passive(lines, "Device:C", "C3", "330pF 50V C0G", c0603, 154, 266, "EFUSE_DVDT", "GND")
    passive(lines, "Device:C", "C4", "2.2nF 50V C0G", c0603, 166, 266, "EFUSE_ITIMER", "GND")
    passive(lines, "Device:R", "R17", "976R 1%", r0603, 178, 266, "EFUSE_ILM", "GND")
    passive(lines, "Device:C", "C6", "10uF 50V X7R", "Capacitor_SMD:C_1210_3225Metric", 214, 266, "VOUT", "GND")
    passive(
        lines, "Device:D_Schottky", "D5", "PMEG4010EH", "Diode_SMD:D_SOD-123F",
        228, 266, "VOUT", "GND", angle=270,
        description="Negative output transient clamp",
    )

    passive(lines, "Device:R", "R12", "470k 1%", r0603_quiet, 246, 205, "PD_VBUS", "EN_UVLO")
    passive(lines, "Device:R", "R14", "1.74M 1%", r0603_quiet, 260, 205, "PD_VBUS", "EFUSE_OVLO")
    passive(lines, "Device:R", "R15", "100k 1%", r0603_quiet, 260, 221, "EFUSE_OVLO", "GND")
    passive(
        lines, "Device:R", "R16", "47k", r0603_quiet, 274, 205,
        "VOUT", "EFUSE_FLT_N", dnp=True,
        fields={"Warning": "DO NOT POPULATE: FLT PULL-UP MUST BE <=5V"},
    )

    # Output indication and high-impedance measurement divider.
    passive(lines, "Device:R", "R18", "187k 1%", r0603_quiet, 292, 205, "VOUT", "VOUT_SENSE")
    passive(lines, "Device:R", "R19", "33.0k 1%", r0603_quiet, 292, 221, "VOUT_SENSE", "GND")
    passive(lines, "Device:R", "R20", "4.7k", r0603_quiet, 308, 205, "VOUT", "VOUT_LED_A")
    passive(
        lines, "Device:LED", "D6", "OUTPUT GREEN", "LED_SMD:LED_0603_1608Metric",
        308, 221, "VOUT_LED_A", "GND", angle=90,
    )
    passive(
        lines, "Device:R", "R21", "10k", r0603_quiet, 324, 205,
        "VOUT", "EFUSE_LED_A", dnp=True,
        fields={"Warning": "DO NOT POPULATE: LEGACY HV FAULT-LED PATH"},
    )
    passive(
        lines, "Device:LED", "D7", "EFUSE FAULT RED", "LED_SMD:LED_0603_1608Metric",
        324, 221, "EFUSE_LED_A", "EFUSE_FLT_N", angle=90, dnp=True,
        fields={"Warning": "DO NOT POPULATE: LEGACY HV FAULT-LED PATH"},
    )

    # Output and status interfaces.
    j4x, j4y = 354.0, 196.0
    lines.extend(component(
        "Connector_Generic:Conn_01x02", "J4", "FULL LOAD SMT POWER OUT",
        "Connector_Molex:Molex_Micro-Fit_3.0_43650-0210_1x02-1MP_P3.00mm_Horizontal_PnP",
        "https://www.molex.com/en-us/products/part-detail/436500210",
        "Tape-and-reel Micro-Fit 3.0 full-load output", ["1", "2"], j4x, j4y,
        fields={"Warning": "USE 18-20 AWG HARNESS FOR 3A LOAD TESTS"},
    ))
    lines.extend(label("VOUT", j4x - 5.08, j4y, "j4/1", 180))
    lines.extend(label("GND", j4x - 5.08, j4y + 2.54, "j4/2", 180))

    j5x, j5y = 354.0, 220.0
    lines.extend(component(
        "Connector_Generic:Conn_01x04", "J5", "BREADBOARD LIGHT LOAD <=0.5A",
        "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "",
        "Optional duplicated light-load header", ["1", "2", "3", "4"],
        j5x, j5y, dnp=True,
    ))
    for pin, (net, local_y) in enumerate(zip(("VOUT", "VOUT", "GND", "GND"), (2.54, 0, -2.54, -5.08)), 1):
        lines.extend(label(net, j5x - 5.08, j5y - local_y, f"j5/{pin}", 180))

    j6x, j6y = 354.0, 250.0
    lines.extend(component(
        "Connector_Generic:Conn_01x04", "J6", "STATUS / MEASURE",
        "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "",
        "Optional status header", ["1", "2", "3", "4"], j6x, j6y, dnp=True,
    ))
    for pin, (net, local_y) in enumerate(zip(("VOUT_SENSE", "PD_FAULT", "EFUSE_FLT_N", "GND"), (2.54, 0, -2.54, -5.08)), 1):
        lines.extend(label(net, j6x - 5.08, j6y - local_y, f"j6/{pin}", 180))

    for reference, net, x, y in (
        ("TP1", "VBUS_RAW", 30, 292),
        ("TP2", "PD_VBUS", 52, 292),
        ("TP3", "VOUT", 74, 292),
        ("TP4", "VOUT_SENSE", 96, 292),
        ("TP5", "CC1", 118, 292),
        ("TP6", "CC2", 140, 292),
        ("TP7", "GND", 162, 292),
        ("TP8", "SNK_VSET", 184, 292),
        ("TP9", "HUSB_EN_N", 206, 292),
        ("TP10", "PMOS_GATE", 228, 292),
    ):
        testpoint(lines, reference, net, x, y)

    lines.extend(text_item(
        "PROTOTYPE SAFETY BOUNDARY\n"
        "• The selector is a preferred-voltage ceiling; measure VOUT before attaching a sensitive load.\n"
        "• Do not rotate a mechanically damaged selector or bypass the EN_N interlock.\n"
        "• Use J4 and suitable wire for 3 A; J5 and solderless breadboards are limited to 0.5 A.\n"
        "• Complete hot-plug, unsupported-PDO, short, reverse, thermal, ESD, and surge tests before product use.\n"
        "• EFUSE_FLT_N is open-drain: R16/R21/D7 are DNP; use only an external pull-up <=5 V.\n"
        "• This SELV-side module is not a USB-IF, FCC, CE, UL, or NRTL certified product.",
        252, 282, 1.25, "safety-boundary", True,
    ))

    lines.extend(["\t(embedded_fonts no)", ")", ""])
    SCHEMATIC.write_text("\n".join(lines), encoding="utf-8")


def generate_tables_and_project() -> None:
    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table\n  (lib (name "AruviX_PD_Trigger")(type "KiCad")(uri "${KIPRJMOD}/AruviX_PD_Trigger.kicad_sym")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )
    (ROOT / "fp-lib-table").write_text(
        '(fp_lib_table\n  (lib (name "AruviX_PD_Trigger")(type "KiCad")(uri "${KIPRJMOD}/AruviX_PD_Trigger.pretty")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )
    template = ROOT.parent / "usb-c-5v-breakout" / "usb-c-5v-breakout.kicad_pro"
    project_data = json.loads(template.read_text(encoding="utf-8"))
    project_data.setdefault("meta", {})["filename"] = f"{PROJECT}.kicad_pro"
    pcb_severities = (
        project_data.setdefault("board", {})
        .setdefault("design_settings", {})
        .setdefault("rule_severities", {})
    )
    # These geometric checks were disabled in the seed project.  Release QA
    # deliberately restores them so a zero-result DRC also proves that every
    # footprint has a courtyard and every routed via endpoint is centered.
    pcb_severities["missing_courtyard"] = "warning"
    pcb_severities["track_not_centered_on_via"] = "warning"
    project_data.setdefault("text_variables", {}).update({
        "PROJECT_STATUS": "PROTOTYPE - BENCH VALIDATION REQUIRED",
        "PD_SELECTION": "5/9/12/15/20V @ 3A preferred",
    })
    (ROOT / f"{PROJECT}.kicad_pro").write_text(
        json.dumps(project_data, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    generate_symbol_library()
    generate_footprint_library()
    generate_schematic()
    generate_tables_and_project()
    print(f"PASS: generated {SCHEMATIC.name}, project libraries, and project tables")


if __name__ == "__main__":
    main()
