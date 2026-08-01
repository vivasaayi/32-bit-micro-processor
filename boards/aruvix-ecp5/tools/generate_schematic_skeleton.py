#!/usr/bin/env python3
"""Generate the initial hierarchical KiCad schematic sheets for rev-A."""

from __future__ import annotations

import csv
import os
import re
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PART = "LFE5UM5G-85F-8BG554I"
PROJECT = "aruvix-ecp5"
PROJECT_ROOT_UUID = "bc8a17bd-301f-5fb2-8cc5-b795d462405b"
SYMBOL = ROOT / "AruviX_ECP5.kicad_sym"
PIN_SOURCE = ROOT / "source" / "ecp5um5g-85-cabga554-pins.csv"
FOOTPRINT = "AruviX_ECP5:Lattice_caBGA-554_23x23mm_Layout26x24_P0.8mm"
DATASHEET = "https://www.latticesemi.com/view_document?document_id=50461"
POWER_SYMBOL = ROOT / "AruviX_Power.kicad_sym"
USB_POWER_SYMBOL = ROOT / "AruviX_USB_Power.kicad_sym"
KICAD_SYMBOLS = Path(os.environ.get(
    "KICAD_SYMBOL_DIR",
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols",
))
DEVICE_SYMBOLS = KICAD_SYMBOLS / "Device.kicad_sym"
CONNECTOR_SYMBOLS = KICAD_SYMBOLS / "Connector.kicad_sym"
OPTICAL_SYMBOLS = KICAD_SYMBOLS / "Interface_Optical.kicad_sym"
OSCILLATOR_SYMBOLS = KICAD_SYMBOLS / "Oscillator.kicad_sym"
FLASH_SYMBOLS = KICAD_SYMBOLS / "Memory_Flash.kicad_sym"
GENERIC_CONNECTOR_SYMBOLS = KICAD_SYMBOLS / "Connector_Generic.kicad_sym"
SWITCH_SYMBOLS = KICAD_SYMBOLS / "Switch.kicad_sym"
USB_SYMBOLS = KICAD_SYMBOLS / "Interface_USB.kicad_sym"
EEPROM_SYMBOLS = KICAD_SYMBOLS / "Memory_EEPROM.kicad_sym"
PROTECTION_SYMBOLS = KICAD_SYMBOLS / "Power_Protection.kicad_sym"
REGULATOR_SYMBOLS = KICAD_SYMBOLS / "Regulator_Switching.kicad_sym"
POWER_KICAD_SYMBOLS = KICAD_SYMBOLS / "power.kicad_sym"
TPS_PART = "TPS62A03A"
TPS_MPN = "TPS62A03ADRLR"
TPS_DATASHEET = "https://www.ti.com/lit/ds/symlink/tps62a03a.pdf"
INPUT_CAP_MPN = "GRM21BR71A475KA73L"
OUTPUT_CAP_MPN = "GRM21BZ71A226KE15L"
FPGA_BYPASS_MPN = "GRM155R71A104KA01D"
FPGA_LOCAL_BYPASS_MPN = "GRM033Z71A104KE14D"
FPGA_BULK_MPN = "GRM21BR71A106KE51L"
SERDES_BEAD_MPN = "BLM21PG121SZ1D"
TPS25751A_MPN = "TPS25751ADREFR"
TPS25751A_DATASHEET = "https://www.ti.com/lit/ds/symlink/tps25751a.pdf"
TPS25751A_FOOTPRINT = "Package_DFN_QFN:Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4"
PD_EEPROM_DATASHEET = "https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/24AA512-24LC512-24FC512-512-Kbit-I2C-Serial-EEPROM-DS20001754.pdf"
TVS2200_DATASHEET = "https://www.ti.com/lit/ds/symlink/tvs2200.pdf"

ROWS = [
    "A", "B", "C", "D", "E", "F", "H", "J", "K", "L", "M", "N",
    "P", "R", "T", "U", "V", "W", "AA", "AB", "AC", "AD", "AE", "AF",
]
ROW_INDEX = {name: index for index, name in enumerate(ROWS)}

SHEETS = {
    "power": {
        "filename": "power.kicad_sch",
        "uuid": "8ed69546-05a8-516e-80c6-54d4336925b5",
        "page": 2,
        "title": "Power, Rails, and U1 Power Balls",
        "paper": "A2",
        "units": [(12, 393.7, 210.82)],
        "notes": [
            "Capture USB-C input protection and the 5 V distribution first.",
            "Required FPGA rails: VCC 1.2 V, VCCAUX 2.5 V, VCCIO 3.3 V.",
            "DCU0 channel-0 analog rails remain filtered and independently reviewed.",
            "Unused-DCU straps follow FPGA-TN-02038-2.1; P0 populates R8 and R12 only.",
            "Digital supply balls, decoupling, DCU filters, and P0 options are captured.",
        ],
    },
    "fpga_banks": {
        "filename": "fpga_banks.kicad_sch",
        "uuid": "86a59fb9-eef6-5d02-8bc0-711b4c4f7ffb",
        "page": 3,
        "title": "FPGA I/O Banks",
        "paper": "A1",
        "units": [
            (1, 101.6, 152.4), (2, 279.4, 152.4),
            (3, 457.2, 152.4), (4, 635.0, 152.4),
            (5, 190.5, 393.7), (6, 368.3, 393.7), (7, 546.1, 393.7),
        ],
        "notes": [
            "Units 1-7 contain banks 0, 1, 2, 3, 4, 6, and 7.",
            "Use global labels to connect these pins to clocks and connector sheets.",
            "Freeze connector placement before finalizing currently available I/O balls.",
        ],
    },
    "config_debug": {
        "filename": "config_debug.kicad_sch",
        "uuid": "c0bda348-6dfd-54a9-8d32-c7f08a096078",
        "page": 4,
        "title": "sysCONFIG, JTAG, and FT2232H",
        "paper": "A3",
        "units": [(8, 114.3, 152.4), (9, 304.8, 152.4)],
        "notes": [
            "Unit 8 contains Bank 8 and dedicated sysCONFIG functions.",
            "Unit 9 contains dedicated JTAG pins.",
            "Capture SPI NOR, mode straps, reset/program controls, and FT2232H here.",
        ],
    },
    "clocks": {
        "filename": "clocks.kicad_sch",
        "uuid": "00085a8d-54e3-597c-85ea-9bd6c554895e",
        "page": 5,
        "title": "System and SERDES Reference Clocks",
        "paper": "A3",
        "units": [],
        "notes": [
            "25 MHz LVCMOS system oscillator and its filtered 3.3 V supply are captured.",
            "125 MHz LVDS DCU0 reference oscillator and its filtered 2.5 V supply are captured.",
            "Reference-clock frequency remains tied to the first DCUA loopback design.",
            "Connect to U1 with global labels matching pinout/assignments.csv.",
        ],
    },
    "serdes_sfp": {
        "filename": "serdes_sfp.kicad_sch",
        "uuid": "99353133-d3af-590f-9b48-0f35765c89b3",
        "page": 6,
        "title": "DCU0/DCU1 and SFP+",
        "paper": "A3",
        "units": [(10, 114.3, 152.4), (11, 304.8, 152.4)],
        "notes": [
            "Unit 10 is DCU0; channel 0 routes to the SFP+ cage.",
            "Unit 11 is DCU1 and remains disabled with population options preserved.",
            "Route high-speed pairs at 100 ohm differential without probing stubs.",
            "SFP_TX_DISABLE defaults high through an external pull-up.",
        ],
    },
    "sfp": {
        "filename": "sfp.kicad_sch",
        "uuid": "6a77c364-d830-5f38-9a69-2aa0dde21f25",
        "page": 8,
        "title": "SFP+ Connector, Management, and Module Power",
        "paper": "A3",
        "units": [],
        "notes": [
            "Amphenol ExpressPort connector/cage family supports rates beyond the FPGA's 5 Gb/s ceiling.",
            "High-speed pairs connect directly; standard SFP/SFP+ modules provide internal AC coupling.",
            "VccT and VccR use separate filtered 3.3 V branches.",
            "Cage contacts use CHASSIS_GND pending the enclosure/EMC bond decision.",
            "Connector/cage footprint remains provisional until the Amphenol drawing audit.",
        ],
    },
    "debug_bridge": {
        "filename": "debug_bridge.kicad_sch",
        "uuid": "0bd70ff2-bd4c-50d4-9de7-86256bd79067",
        "page": 9,
        "title": "FT2232H USB JTAG and UART Bridge",
        "paper": "A2",
        "units": [],
        "notes": [
            "Channel A is MPSSE JTAG; channel B is the FPGA console UART.",
            "Direct JTAG recovery remains available with USB disconnected.",
            "Series resistors isolate FTDI and target-side interfaces during bring-up.",
            "USB connector, ESD, EEPROM, and 12 MHz clock are captured on this sheet.",
        ],
    },
    "usb_power": {
        "filename": "usb_power.kicad_sch",
        "uuid": "f0d0fda1-c2df-5f0d-bf3a-24fc1fce857c",
        "page": 10,
        "title": "USB-C PD Power Input",
        "paper": "A3",
        "units": [],
        "notes": [
            "J3 is the shared USB 2.0 debug-data and board-power receptacle.",
            "TPS25751AD is a sink-only UFP with a 5 V / 3 A-only PD image.",
            "SafeMode holds PPHV off until the EEPROM configuration is loaded.",
            "USB_VBUS_RAW and USB_C_CC1/2 originate on the debug-bridge sheet.",
            "The generated EEPROM image remains a fabrication-release gate.",
        ],
    },
    "io_connectors": {
        "filename": "io_connectors.kicad_sch",
        "uuid": "8f6afc8a-d84b-5d67-ab80-28253688a784",
        "page": 7,
        "title": "Video, Storage, Keyboard, UI, and Expansion",
        "paper": "A2",
        "units": [],
        "notes": [
            "HDMI, microSD, keyboard, local UI, and both PMOD sockets are captured.",
            "Use global labels matching the frozen HDL and LPF signal names.",
            "Bank-voltage compatibility must be checked before connector pin freeze.",
        ],
    },
}


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix-ecp5/schematic/{name}"))


def read_rows() -> list[dict[str, str]]:
    with PIN_SOURCE.open(newline="", encoding="ascii") as handle:
        return list(csv.DictReader(handle))


def unit_for(row: dict[str, str]) -> int:
    bank = row["Bank"]
    if bank in {"0", "1", "2", "3", "4"}:
        return int(bank) + 1
    if bank in {"6", "7", "8"}:
        return int(bank)
    if bank == "40":
        return 9
    if bank == "50":
        return 10
    if bank == "51":
        return 11
    return 12


def ball_key(ball: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Z]+)(\d+)", ball)
    if not match:
        raise ValueError(f"invalid ball {ball}")
    row, column = match.groups()
    return ROW_INDEX[row], int(column)


def extract_symbol_block(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    marker = f'\t(symbol "{name}"'
    start = text.index(marker)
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
        raise ValueError(f"could not extract symbol {name} from {path}")
    return text[start:end]


def embedded_symbol(path: Path, name: str, lib_id: str) -> str:
    block = extract_symbol_block(path, name).replace(
        f'(symbol "{name}"', f'(symbol "{lib_id}"', 1
    )
    return "\n".join("\t" + line for line in block.splitlines())


def rebrand_symbol_block(
    path: Path,
    source: str,
    target: str,
    value: str,
    datasheet: str,
    description: str,
) -> str:
    block = extract_symbol_block(path, source)
    block = block.replace(f'(symbol "{source}"', f'(symbol "{target}"', 1)
    block = block.replace(f'"{source}_', f'"{target}_')
    for property_name, replacement in (
        ("Value", value),
        ("Datasheet", datasheet),
        ("Description", description),
    ):
        block = re.sub(
            rf'\(property "{property_name}" "[^"]*"',
            f'(property "{property_name}" "{replacement}"',
            block,
            count=1,
        )
    return block


def generate_power_symbol_library() -> None:
    block = extract_symbol_block(REGULATOR_SYMBOLS, "TPS62A01DRL")
    block = block.replace("TPS62A01DRL", TPS_PART)
    block = re.sub(
        r'\(property "Datasheet" "[^"]*"',
        f'(property "Datasheet" "{TPS_DATASHEET}"',
        block,
        count=1,
    )
    block = re.sub(
        r'\(property "Description" "[^"]*"',
        '(property "Description" "3 A forced-PWM synchronous buck converter, SOT-563"',
        block,
        count=1,
    )
    lines = [
        "(kicad_symbol_lib",
        "\t(version 20251024)",
        '\t(generator "aruvix-generate-schematic-skeleton")',
        '\t(generator_version "10.0")',
        block,
        ")",
        "",
    ]
    POWER_SYMBOL.write_text("\n".join(lines), encoding="ascii")


TPS25751_PIN_LAYOUT = [
    ("1", "LDO_3V3", "power_out", -22.86, -24.13, 0),
    ("2", "ADCIN1", "input", -22.86, -21.59, 0),
    ("3", "ADCIN2", "input", -22.86, -19.05, 0),
    ("4", "LDO_1V5", "power_out", -22.86, -16.51, 0),
    ("5", "GPIO0/LD1", "passive", -22.86, -13.97, 0),
    ("6", "GPIO1", "passive", -22.86, -11.43, 0),
    ("7", "GPIO2/LD2", "passive", -22.86, -8.89, 0),
    ("8", "I2Ct_SDA", "passive", -22.86, -6.35, 0),
    ("9", "I2Ct_SCL", "input", -22.86, -3.81, 0),
    ("10", "I2Ct_IRQ", "passive", -22.86, -1.27, 0),
    ("13", "GPIO11", "passive", -22.86, 1.27, 0),
    ("16", "I2Cc_SDA", "bidirectional", -22.86, 3.81, 0),
    ("17", "I2Cc_SCL", "open_collector", -22.86, 6.35, 0),
    ("18", "I2Cc_IRQ", "input", -22.86, 8.89, 0),
    ("19", "GPIO3", "passive", -22.86, 11.43, 0),
    ("26", "GPIO4/USB_P", "passive", -22.86, 13.97, 0),
    ("27", "GPIO5/USB_N", "passive", -22.86, 16.51, 0),
    ("36", "GPIO7", "passive", -22.86, 19.05, 0),
    ("37", "GPIO6", "passive", -22.86, 21.59, 0),
    ("38", "VIN_3V3", "power_in", -22.86, 24.13, 0),
    ("20", "PPHV", "power_out", 22.86, -15.24, 180),
    ("21", "PPHV", "passive", 22.86, -12.7, 180),
    ("22", "PPHV", "passive", 22.86, -10.16, 180),
    ("23", "VBUS_IN", "power_in", 22.86, -5.08, 180),
    ("24", "VBUS_IN", "power_in", 22.86, -2.54, 180),
    ("25", "VBUS_IN", "power_in", 22.86, 0, 180),
    ("28", "CC1", "bidirectional", 22.86, 5.08, 180),
    ("29", "CC2", "bidirectional", 22.86, 7.62, 180),
    ("32", "VBUS", "power_in", 22.86, 12.7, 180),
    ("33", "VBUS", "power_in", 22.86, 15.24, 180),
    ("34", "PP5V", "power_in", 22.86, 20.32, 180),
    ("35", "PP5V", "power_in", 22.86, 22.86, 180),
    ("11", "GND", "power_in", -12.7, -30.48, 90),
    ("12", "GND", "power_in", -10.16, -30.48, 90),
    ("14", "GND", "power_in", -7.62, -30.48, 90),
    ("31", "GND", "power_in", -5.08, -30.48, 90),
    ("39", "GND_PAD", "power_in", -2.54, -30.48, 90),
    ("15", "DRAIN", "passive", 5.08, -30.48, 90),
    ("30", "DRAIN", "passive", 7.62, -30.48, 90),
    ("40", "DRAIN_PAD", "passive", 10.16, -30.48, 90),
]
TPS25751_PIN_ENDPOINTS = {
    number: (x, y, rotation) for number, _, _, x, y, rotation in TPS25751_PIN_LAYOUT
}


def _symbol_pin(number: str, name: str, pin_type: str, x: float, y: float, rotation: int) -> str:
    return f'''\t\t\t(pin {pin_type} line
\t\t\t\t(at {x} {y} {rotation})
\t\t\t\t(length 2.54)
\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))
\t\t\t\t(number "{number}" (effects (font (size 1.27 1.27))))
\t\t\t)'''


def generate_usb_power_symbol_library() -> None:
    pins = "\n".join(_symbol_pin(*pin) for pin in TPS25751_PIN_LAYOUT)
    block = f'''\t(symbol "TPS25751AD"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "U" (at -20.32 -31.75 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "TPS25751AD" (at -12.7 -31.75 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{TPS25751A_FOOTPRINT}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Datasheet" "{TPS25751A_DATASHEET}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "Description" "USB PD3.2 controller with integrated protected sink path" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "ki_keywords" "USB Type-C PD sink" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(property "ki_fp_filters" "Texas*REF0038A*WQFN*38*" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t(symbol "TPS25751AD_0_1"
\t\t\t(rectangle (start -20.32 -27.94) (end 20.32 27.94) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "TPS25751AD_1_1"
{pins}
\t\t)
\t\t(embedded_fonts no)
\t)'''
    eeprom_block = rebrand_symbol_block(
        EEPROM_SYMBOLS,
        "24LC16",
        "PD_EEPROM_24LC512",
        "24LC512",
        PD_EEPROM_DATASHEET,
        "I2C Serial EEPROM, 512Kb, DIP-8/SOIC-8/TSSOP-8",
    )
    tvs_block = rebrand_symbol_block(
        PROTECTION_SYMBOLS,
        "TVS0500DRV",
        "TVS2200DRV",
        "TVS2200DRV",
        TVS2200_DATASHEET,
        "Flat-Clamp Surge Protection Device. 22Vrwm, WSON-6",
    )
    USB_POWER_SYMBOL.write_text(
        "\n".join([
            "(kicad_symbol_lib",
            "\t(version 20251024)",
            '\t(generator "aruvix-generate-schematic-skeleton")',
            '\t(generator_version "10.0")',
            block,
            eeprom_block,
            tvs_block,
            ")",
            "",
        ]),
        encoding="ascii",
    )


def ensure_additional_root_sheets() -> None:
    root_path = ROOT / f"{PROJECT}.kicad_sch"
    text = root_path.read_text(encoding="utf-8")
    marker = "\t(sheet_instances\n"
    if marker not in text:
        raise ValueError("root schematic has no sheet_instances marker")
    additions = [
        ("sfp", "SFP+ INTERFACE", 310, 210),
        ("debug_bridge", "FT2232H DEBUG BRIDGE", 310, 250),
        ("usb_power", "USB-C PD POWER INPUT", 200, 250),
    ]
    for sheet_key, display_name, x, y in additions:
        sheet = SHEETS[sheet_key]
        if sheet["uuid"] in text:
            continue
        block = f'''\t(sheet
\t\t(at {x} {y})
\t\t(size 100 24)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(fields_autoplaced yes)
\t\t(stroke (width 0.1524) (type solid))
\t\t(fill (color 0 0 0 0))
\t\t(uuid "{sheet['uuid']}")
\t\t(property "Sheetname" "{display_name}"
\t\t\t(at {x} {y - 0.7116} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)) (justify left bottom))
\t\t)
\t\t(property "Sheetfile" "{sheet['filename']}"
\t\t\t(at {x} {y + 24.9846} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)) (justify left top))
\t\t)
\t\t(instances
\t\t\t(project "{PROJECT}"
\t\t\t\t(path "/{PROJECT_ROOT_UUID}" (page "{sheet['page']}"))
\t\t\t)
\t\t)
\t)
'''
        text = text.replace(marker, block + marker, 1)
    root_path.write_text(text, encoding="utf-8")


def text_item(value: str, x: float, y: float, size: float, name: str, bold: bool = False) -> list[str]:
    bold_line = "\n\t\t\t\t(bold yes)" if bold else ""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return [
        f'\t(text "{escaped}"',
        "\t\t(exclude_from_sim no)",
        f"\t\t(at {x} {y} 0)",
        "\t\t(effects",
        "\t\t\t(font",
        f"\t\t\t\t(size {size} {size}){bold_line}",
        "\t\t\t)",
        "\t\t\t(justify left bottom)",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(name)}")',
        "\t)",
    ]


def property_block(name: str, value: str, x: float, y: float, hidden: bool = False) -> list[str]:
    hide = "\n\t\t\t(hide yes)" if hidden else ""
    return [
        f'\t\t(property "{name}" "{value}"',
        f"\t\t\t(at {x} {y} 0){hide}",
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
        "\t\t\t(effects",
        "\t\t\t\t(font",
        "\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
    ]


def component_instance(
    sheet_key: str,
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
    dnp: bool = False,
    fields: dict[str, str] | None = None,
) -> list[str]:
    sheet = SHEETS[sheet_key]
    key = reference.lower().replace("#", "power-")
    lines = [
        "\t(symbol",
        f'\t\t(lib_id "{lib_id}")',
        f"\t\t(at {x} {y} {angle})",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        f"\t\t(dnp {'yes' if dnp else 'no'})",
        f'\t\t(uuid "{stable_uuid(f"{sheet_key}/{key}")}")',
    ]
    lines.extend(property_block("Reference", reference, x + 2.54, y - 6.35))
    lines.extend(property_block("Value", value, x + 2.54, y - 3.81))
    lines.extend(property_block("Footprint", footprint, x, y, True))
    lines.extend(property_block("Datasheet", datasheet, x, y, True))
    lines.extend(property_block("Description", description, x, y, True))
    for name, field_value in (fields or {}).items():
        lines.extend(property_block(name, field_value, x, y, True))
    for pin in pins:
        lines.extend(
            [
                f'\t\t(pin "{pin}"',
                f'\t\t\t(uuid "{stable_uuid(f"{sheet_key}/{key}/pin-{pin}")}")',
                "\t\t)",
            ]
        )
    lines.extend(
        [
            "\t\t(instances",
            f'\t\t\t(project "{PROJECT}"',
            f'\t\t\t\t(path "/{PROJECT_ROOT_UUID}/{sheet["uuid"]}"',
            f'\t\t\t\t\t(reference "{reference}")',
            "\t\t\t\t\t(unit 1)",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ]
    )
    return lines


def wire(x1: float, y1: float, x2: float, y2: float, name: str) -> list[str]:
    return [
        "\t(wire",
        "\t\t(pts",
        f"\t\t\t(xy {x1} {y1}) (xy {x2} {y2})",
        "\t\t)",
        "\t\t(stroke",
        "\t\t\t(width 0)",
        "\t\t\t(type default)",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(name)}")',
        "\t)",
    ]


def local_label(value: str, x: float, y: float, angle: int, name: str) -> list[str]:
    justify = "right bottom" if angle == 180 else "left bottom"
    return [
        f'\t(label "{value}"',
        f"\t\t(at {x} {y} {angle})",
        "\t\t(effects",
        "\t\t\t(font",
        "\t\t\t\t(size 1.27 1.27)",
        "\t\t\t)",
        f"\t\t\t(justify {justify})",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(name)}")',
        "\t)",
    ]


def global_label(
    value: str, shape: str, x: float, y: float, angle: int, name: str
) -> list[str]:
    justify = "right" if angle == 180 else "left"
    return [
        f'\t(global_label "{value}"',
        f"\t\t(shape {shape})",
        f"\t\t(at {x} {y} {angle})",
        "\t\t(effects",
        "\t\t\t(font",
        "\t\t\t\t(size 1.27 1.27)",
        "\t\t\t)",
        f"\t\t\t(justify {justify})",
        "\t\t)",
        f'\t\t(uuid "{stable_uuid(name)}")',
        '\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}"',
        f"\t\t\t(at {x} {y} 0)",
        "\t\t\t(hide yes)",
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
        "\t\t\t(effects",
        "\t\t\t\t(font",
        "\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]


def no_connect(x: float, y: float, name: str) -> list[str]:
    return [
        "\t(no_connect",
        f"\t\t(at {x} {y})",
        f'\t\t(uuid "{stable_uuid(name)}")',
        "\t)",
    ]


def junction(x: float, y: float, name: str) -> list[str]:
    return [
        "\t(junction",
        f"\t\t(at {x} {y})",
        "\t\t(diameter 0)",
        "\t\t(color 0 0 0 0)",
        f'\t\t(uuid "{stable_uuid(name)}")',
        "\t)",
    ]


def symbol_instance(
    rows: list[dict[str, str]], sheet_key: str, unit: int, x: float, y: float
) -> list[str]:
    sheet = SHEETS[sheet_key]
    pins = sorted((row["Ball"] for row in rows if unit_for(row) == unit), key=ball_key)
    per_side = (len(pins) + 1) // 2
    half_height = max(900, per_side * 50 + 250) * 0.0254
    lines = [
        "\t(symbol",
        f'\t\t(lib_id "AruviX_ECP5:{PART}")',
        f"\t\t(at {x} {y} 0)",
        f"\t\t(unit {unit})",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        f'\t\t(uuid "{stable_uuid(f"{sheet_key}/u1-unit-{unit}")}")',
    ]
    lines.extend(property_block("Reference", "U1", x - 12, y - half_height - 5))
    lines.extend(property_block("Value", PART, x - 12, y - half_height - 2.5))
    lines.extend(property_block("Footprint", FOOTPRINT, x, y, True))
    lines.extend(property_block("Datasheet", DATASHEET, x, y, True))
    lines.extend(property_block("Description", "Lattice ECP5-5G FPGA", x, y, True))
    for ball in pins:
        lines.extend(
            [
                f'\t\t(pin "{ball}"',
                f'\t\t\t(uuid "{stable_uuid(f"{sheet_key}/u1-unit-{unit}/pin-{ball}")}")',
                "\t\t)",
            ]
        )
    lines.extend(
        [
            "\t\t(instances",
            f'\t\t\t(project "{PROJECT}"',
            f'\t\t\t\t(path "/{PROJECT_ROOT_UUID}/{sheet["uuid"]}"',
            '\t\t\t\t\t(reference "U1")',
            f"\t\t\t\t\t(unit {unit})",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ]
    )
    return lines


def fpga_pin_endpoint(
    rows: list[dict[str, str]], unit: int, ball: str, x: float, y: float
) -> tuple[float, float, int]:
    pins = sorted((row["Ball"] for row in rows if unit_for(row) == unit), key=ball_key)
    index = pins.index(ball)
    per_side = (len(pins) + 1) // 2
    side_index = index if index < per_side else index - per_side
    half_height_mil = max(900, per_side * 50 + 250)
    local_y = -(half_height_mil - 250 - side_index * 100) * 0.0254
    if index < per_side:
        return x - 41.91, y + local_y, 180
    return x + 41.91, y + local_y, 0


def fpga_power_connections(
    rows: list[dict[str, str]], sheet_key: str, unit: int, x: float, y: float
) -> list[str]:
    lines: list[str] = []
    standard_nets = {"VCC": "+1V2", "VCCAUX": "+2V5", "GND": "GND"}
    serdes_nets = {
        "VCCA0": "DCU0_VCCA_1V2_FILT",
        "VCCAUXA0": "DCU0_VCCAUXA_2V5_FILT",
        "VCCHTX0_D0CH0": "DCU0_CH0_TX_1V2_FILT",
        "VCCHRX0_D0CH0": "DCU0_CH0_RX_1V2_FILT",
        "VCCHTX1_D0CH1": "DCU0_CH1_TX_OPTION",
        "VCCHRX1_D0CH1": "DCU0_CH1_RX_OPTION",
        "VCCA1": "DCU1_VCCA_OPTION",
        "VCCAUXA1": "DCU1_VCCAUXA_OPTION",
        "VCCHTX0_D1CH0": "DCU1_CH0_TX_OPTION",
        "VCCHRX0_D1CH0": "DCU1_CH0_RX_OPTION",
        "VCCHTX1_D1CH1": "DCU1_CH1_TX_OPTION",
        "VCCHRX1_D1CH1": "DCU1_CH1_RX_OPTION",
    }
    for row in sorted((item for item in rows if unit_for(item) == unit), key=lambda item: ball_key(item["Ball"])):
        function = row["Function"]
        if function.startswith("VCCIO"):
            net = "+3V3"
        else:
            net = standard_nets.get(function) or serdes_nets.get(function)
        pin_x, pin_y, angle = fpga_pin_endpoint(rows, unit, row["Ball"], x, y)
        name = f'{sheet_key}/u1/{row["Ball"]}-{function}'
        if net:
            lines.extend(global_label(net, "bidirectional", pin_x, pin_y, angle, name))
        elif row["Ball"] in INTENTIONALLY_OPEN_FPGA_BALLS or function in {"NC", "RESERVED"} or (
            row["Bank"] in {"0", "1", "2", "3", "6", "7"}
            and row["Ball"] not in FPGA_SIGNAL_NETS
        ):
            lines.extend(no_connect(pin_x, pin_y, name))
    return lines


FPGA_SIGNAL_NETS = {
    "A2": "CLK_25MHZ",
    "C2": "HDMI_D0_P", "C1": "HDMI_D0_N",
    "D4": "HDMI_D1_P", "D3": "HDMI_D1_N",
    "D2": "HDMI_D2_P", "E1": "HDMI_D2_N",
    "F2": "HDMI_CLK_P", "F1": "HDMI_CLK_N",
    "D23": "SD_CLK_RAW", "D24": "SD_CMD",
    "B26": "SD_D0", "B24": "SD_D3",
    "E24": "PS2_CLK", "E26": "PS2_DAT",
    "A4": "RESET_N", "A5": "USER_BTN_N",
    "A14": "LED0", "A15": "LED1", "A16": "LED2", "A17": "LED3",
    "A18": "LED4", "A19": "LED5", "A21": "LED6", "A22": "LED7",
    "AB26": "PMOD_A1", "AA26": "PMOD_A2", "AD26": "PMOD_A3", "AC26": "PMOD_A4",
    "AE25": "PMOD_A7", "AD25": "PMOD_A8", "AF25": "PMOD_A9", "AE26": "PMOD_A10",
    "L24": "PMOD_B1", "L25": "PMOD_B2", "L26": "PMOD_B3", "M24": "PMOD_B4",
    "M26": "PMOD_B7", "N23": "PMOD_B8", "N24": "PMOD_B9", "N26": "PMOD_B10",
    "AD7": "SFP_TX_P", "AD8": "SFP_TX_N",
    "AF6": "SFP_RX_P", "AF7": "SFP_RX_N",
    "AF12": "SERDES_REFCLK_P", "AF13": "SERDES_REFCLK_N",
    "AA22": "SFP_TX_DISABLE", "AA23": "SFP_TX_FAULT",
    "AB24": "SFP_RX_LOS", "AA24": "SFP_MOD_ABS",
    "AB25": "SFP_I2C_SCL", "AA25": "SFP_I2C_SDA",
    "AB2": "FLASH_CS_N", "AD2": "FLASH_MISO", "AE2": "FLASH_MOSI",
    "AE3": "FPGA_MCLK_RAW", "AA2": "FLASH_IO3_HOLD_N", "AF2": "FLASH_IO2_WP_N",
    "AB4": "FPGA_PROGRAMN", "AC4": "FPGA_DONE", "AF3": "FPGA_INITN",
    "AD4": "FPGA_CFG2", "AE4": "FPGA_CFG1", "AF4": "FPGA_CFG0",
    "AB5": "JTAG_TDO", "AC5": "JTAG_TDI", "AD5": "JTAG_TCK", "AE5": "JTAG_TMS",
    "C23": "FTDI_RXD", "C24": "FTDI_TXD",
}


# FPGA-TN-02038-2.1 and FPGA-TN-02206-1.8 permit these unused
# sysCONFIG/SERDES signal pins to remain open in the Rev-A topology.
INTENTIONALLY_OPEN_FPGA_BALLS = {
    "AA1", "AB1", "AB3", "AC1", "AC2", "AD1", "AD3", "AE1",
    "AD10", "AD11", "AF9", "AF10",
    "AD16", "AD17", "AD19", "AD20",
    "AF15", "AF16", "AF18", "AF19", "AF21", "AF22",
}


def fpga_signal_connections(
    rows: list[dict[str, str]], sheet_key: str, unit: int, x: float, y: float
) -> list[str]:
    lines: list[str] = []
    unit_balls = {row["Ball"] for row in rows if unit_for(row) == unit}
    for ball, net in FPGA_SIGNAL_NETS.items():
        if ball not in unit_balls:
            continue
        pin_x, pin_y, angle = fpga_pin_endpoint(rows, unit, ball, x, y)
        lines.extend(global_label(net, "bidirectional", pin_x, pin_y, angle, f"{sheet_key}/u1/{ball}-{net}"))
    return lines


def fpga_decoupling(rows: list[dict[str, str]], sheet_key: str) -> list[str]:
    lines: list[str] = []
    decoupled = [
        row for row in rows
        if row["Function"] in {"VCC", "VCCAUX"} or row["Function"].startswith("VCCIO")
    ]
    decoupled.sort(key=lambda row: (row["Function"], ball_key(row["Ball"])))
    groups: list[tuple[str, str, list[str], int]] = [
        ("VCC core", "+1V2", [row["Ball"] for row in decoupled if row["Function"] == "VCC"], 3),
        ("VCCAUX", "+2V5", [row["Ball"] for row in decoupled if row["Function"] == "VCCAUX"], 1),
    ]
    for bank in ("0", "1", "2", "3", "4", "6", "7", "8"):
        function = f"VCCIO{bank}"
        groups.append((function, "+3V3", [row["Ball"] for row in decoupled if row["Function"] == function], 1))

    cap_index = 13
    entries: list[tuple[str, str, str, str, str]] = []
    for group_name, net, balls, bulk_count in groups:
        for ball in balls:
            entries.append((f"C{cap_index}", net, "100nF 10V X7R", FPGA_LOCAL_BYPASS_MPN, f"U1 {ball} {group_name} bypass"))
            cap_index += 1
        for number in range(1, bulk_count + 1):
            entries.append((f"C{cap_index}", net, "10uF 10V X7R", FPGA_BULK_MPN, f"U1 {group_name} bulk {number}/{bulk_count}"))
            cap_index += 1

    lines.extend(text_item("U1 DIGITAL-SUPPLY DECOUPLING", 448, 20, 2.0, "power/decoupling-heading", True))
    lines.extend(text_item(
        "57 x 100 nF: one per VCC, VCCAUX, and VCCIO ball.\n"
        "12 x 10 uF: three core, one auxiliary, one per populated I/O bank.\n"
        "SERDES filtered-rail decoupling is captured with the DCU filters.",
        448, 32, 1.1, "power/decoupling-notes",
    ))
    cap_footprints = {
        "100nF 10V X7R": "Capacitor_SMD:C_0201_0603Metric",
        "10uF 10V X7R": "Capacitor_SMD:C_0805_2012Metric",
    }
    for index, (reference, net, value, mpn, description) in enumerate(entries):
        column, row_index = divmod(index, 18)
        x = 452.12 + column * 33.02
        y = 60.96 + row_index * 19.05
        lines.extend(component_instance(
            sheet_key, "Device:C", reference, value, cap_footprints[value], "",
            description, ["1", "2"], x, y,
            fields={"Manufacturer": "Murata", "MPN": mpn, "FPGA association": description},
        ))
        lines.extend(global_label(net, "bidirectional", x, y - 3.81, 270, f"power/decoupling/{reference}-rail"))
        lines.extend(global_label("GND", "bidirectional", x, y + 3.81, 90, f"power/decoupling/{reference}-ground"))
    return lines


def serdes_power_filters(sheet_key: str) -> list[str]:
    lines: list[str] = []
    filters = [
        ("FB1", "+1V2", "DCU0_VCCA_1V2_FILT", 207.01, list(range(82, 89)), "DCU0 VCCA0 (6 balls)"),
        ("FB2", "+2V5", "DCU0_VCCAUXA_2V5_FILT", 224.79, list(range(89, 92)), "DCU0 VCCAUXA0 (2 balls)"),
        ("FB3", "+1V2", "DCU0_CH0_TX_1V2_FILT", 242.57, list(range(92, 94)), "DCU0 channel 0 VCCHTX"),
        ("FB4", "+1V2", "DCU0_CH0_RX_1V2_FILT", 260.35, list(range(94, 96)), "DCU0 channel 0 VCCHRX"),
    ]
    lines.extend(text_item("DCU0 CHANNEL-0 POPULATED SUPPLY FILTERS", 20, 190.5, 1.8, "serdes/filter-heading", True))
    for filter_index, (bead_ref, source_net, filtered_net, y, cap_refs, description) in enumerate(filters):
        lines.extend(component_instance(
            sheet_key, "Device:FerriteBead", bead_ref, "120R@100MHz 3A",
            "Inductor_SMD:L_0805_2012Metric", "",
            f"{description} ferrite filter", ["1", "2"], 63.5, y, 90,
            fields={"Manufacturer": "Murata", "MPN": SERDES_BEAD_MPN},
        ))
        lines.extend(global_label(source_net, "input", 25.4, y, 180, f"serdes/{bead_ref}/source"))
        lines.extend(wire(25.4, y, 59.69, y, f"serdes/{bead_ref}/source-wire"))
        lines.extend(wire(67.31, y, 215.9, y, f"serdes/{bead_ref}/filtered-wire"))
        lines.extend(global_label(filtered_net, "output", 215.9, y, 0, f"serdes/{bead_ref}/filtered-label"))
        lines.extend(global_label("GND", "bidirectional", 25.4, y + 7.62, 180, f"serdes/{bead_ref}/ground-label"))
        last_cap_x = 91.44 + (len(cap_refs) - 1) * 17.78
        lines.extend(wire(25.4, y + 7.62, last_cap_x, y + 7.62, f"serdes/{bead_ref}/ground-wire"))
        lines.extend(component_instance(
            sheet_key, "power:PWR_FLAG", f"#FLG{6 + filter_index:02d}", "PWR_FLAG", "", "",
            f"ERC source marker for {filtered_net}", ["1"], 190.5, y,
        ))
        lines.extend(junction(190.5, y, f"serdes/{bead_ref}/power-flag"))
        for cap_offset, cap_number in enumerate(cap_refs):
            is_bulk = cap_offset == 0
            x = 91.44 + cap_offset * 17.78
            value = "10uF 10V X7R" if is_bulk else "100nF 10V X7R"
            footprint = "Capacitor_SMD:C_0805_2012Metric" if is_bulk else "Capacitor_SMD:C_0402_1005Metric"
            mpn = FPGA_BULK_MPN if is_bulk else FPGA_BYPASS_MPN
            association = f"{description} {'bulk' if is_bulk else f'bypass {cap_offset}/{len(cap_refs) - 1}'}"
            lines.extend(component_instance(
                sheet_key, "Device:C", f"C{cap_number}", value, footprint, "",
                association, ["1", "2"], x, y + 3.81,
                fields={"Manufacturer": "Murata", "MPN": mpn, "FPGA association": association},
            ))
            lines.extend(junction(x, y, f"serdes/{bead_ref}/cap-{cap_number}-rail"))
            lines.extend(junction(x, y + 7.62, f"serdes/{bead_ref}/cap-{cap_number}-ground"))

    options = [
        ("DCU0_CH1_TX_OPTION", "+1V2", "DCU0 channel 1 VCCHTX"),
        ("DCU0_CH1_RX_OPTION", "+1V2", "DCU0 channel 1 VCCHRX"),
        ("DCU1_VCCA_OPTION", "+1V2", "DCU1 VCCA1"),
        ("DCU1_VCCAUXA_OPTION", "+2V5", "DCU1 VCCAUXA1"),
        ("DCU1_CH0_TX_OPTION", "+1V2", "DCU1 channel 0 VCCHTX"),
        ("DCU1_CH0_RX_OPTION", "+1V2", "DCU1 channel 0 VCCHRX"),
        ("DCU1_CH1_TX_OPTION", "+1V2", "DCU1 channel 1 VCCHTX"),
        ("DCU1_CH1_RX_OPTION", "+1V2", "DCU1 channel 1 VCCHRX"),
    ]
    populated_power_options = {"DCU0_CH1_TX_OPTION", "DCU1_VCCA_OPTION"}
    lines.extend(text_item(
        "UNUSED DCU OPTIONS - P0 POPULATES R8/R12 ONLY",
        225, 60.96, 1.8, "serdes/options-heading", True,
    ))
    for index, (option_net, power_net, description) in enumerate(options):
        column, row_index = divmod(index, 4)
        base_x = 224.79 + column * 95.25
        y = 76.2 + row_index * 15.24
        power_ref = f"R{8 + index * 2}"
        ground_ref = f"R{9 + index * 2}"
        populate_power = option_net in populated_power_options
        lines.extend(global_label(option_net, "bidirectional", base_x, y, 180, f"serdes/options/{index}-net"))
        lines.extend(wire(base_x, y, base_x + 80.01, y, f"serdes/options/{index}-bus"))
        lines.extend(component_instance(
            sheet_key, "Device:R", power_ref, "0R" if populate_power else "0R DNP",
            "Resistor_SMD:R_0603_1608Metric", "",
            (
                f"P0 populated power strap for {description}; mutually exclusive with {ground_ref}"
                if populate_power
                else f"DNP power option for {description}; mutually exclusive with {ground_ref}"
            ),
            ["1", "2"], base_x + 41.91, y, 90, dnp=not populate_power,
        ))
        lines.extend(global_label(power_net, "bidirectional", base_x + 45.72, y, 0, f"serdes/options/{index}-power"))
        lines.extend(component_instance(
            sheet_key, "Device:R", ground_ref, "0R DNP", "Resistor_SMD:R_0603_1608Metric", "",
            f"DNP ground option for {description}; mutually exclusive with {power_ref}", ["1", "2"], base_x + 83.82, y, 90, dnp=True,
        ))
        lines.extend(global_label("GND", "bidirectional", base_x + 87.63, y, 0, f"serdes/options/{index}-ground"))
        lines.extend(junction(base_x + 38.1, y, f"serdes/options/{index}-power-junction"))
        lines.extend(junction(base_x + 80.01, y, f"serdes/options/{index}-ground-junction"))
        if populate_power:
            lines.extend(component_instance(
                sheet_key, "power:PWR_FLAG", f"#FLG{40 + index:02d}",
                "PWR_FLAG", "", "",
                f"P0 populated-strap ERC marker for {option_net}",
                ["1"], base_x + 19.05, y,
            ))
            lines.extend(junction(
                base_x + 19.05, y, f"serdes/options/{index}-p0-power-flag"
            ))
    return lines


def sfp_interface(sheet_key: str) -> list[str]:
    lines: list[str] = []
    sfp_x, sfp_y = 250.19, 137.16
    lines.extend(component_instance(
        sheet_key, "Interface_Optical:SFP+", "J1", "UE76A205000T + U77A1618200T",
        "Connector:Connector_SFP_and_Cage", "https://www.amphenol-cs.com/product/ue76a205000t.html",
        "Amphenol 16 Gb/s SFP+ connector and 1x1 cage; footprint provisional",
        [str(pin) for pin in range(1, 21)] + ["CAGE"], sfp_x, sfp_y,
        fields={
            "Manufacturer": "Amphenol Communications Solutions",
            "MPN": "UE76A205000T",
            "Cage MPN": "U77A1618200T",
            "Footprint status": "PROVISIONAL - audit against Amphenol drawings",
        },
    ))
    pin_labels = [
        (2, "SFP_TX_FAULT", 12.7, -10.16, 0),
        (3, "SFP_TX_DISABLE", -12.7, -7.62, 180),
        (4, "SFP_I2C_SDA", -12.7, 7.62, 180),
        (5, "SFP_I2C_SCL", -12.7, 5.08, 180),
        (6, "SFP_MOD_ABS", -12.7, 2.54, 180),
        (7, "SFP_RS0", -12.7, -2.54, 180),
        (8, "SFP_RX_LOS", 12.7, 10.16, 0),
        (9, "SFP_RS1", -12.7, -5.08, 180),
        (12, "SFP_RX_N", 12.7, 2.54, 0),
        (13, "SFP_RX_P", 12.7, 5.08, 0),
        (15, "SFP_VCCR_3V3_FILT", 0, 17.78, 270),
        (16, "SFP_VCCT_3V3_FILT", -2.54, 17.78, 270),
        (18, "SFP_TX_P", 12.7, -2.54, 0),
        (19, "SFP_TX_N", 12.7, -5.08, 0),
    ]
    for pin, net, dx, dy, angle in pin_labels:
        lines.extend(global_label(net, "bidirectional", sfp_x + dx, sfp_y - dy, angle, f"sfp/j1-pin-{pin}"))
    lines.extend(global_label("GND", "bidirectional", sfp_x - 2.54, sfp_y + 17.78, 90, "sfp/j1-veet"))
    lines.extend(global_label("GND", "bidirectional", sfp_x, sfp_y + 17.78, 90, "sfp/j1-veer"))
    lines.extend(global_label("CHASSIS_GND", "bidirectional", sfp_x - 5.08, sfp_y + 17.78, 90, "sfp/j1-cage"))

    for index, (bead_ref, filtered_net, y) in enumerate((
        ("FB5", "SFP_VCCT_3V3_FILT", 210.82),
        ("FB6", "SFP_VCCR_3V3_FILT", 246.38),
    )):
        lines.extend(component_instance(
            sheet_key, "Device:FerriteBead", bead_ref, "120R@100MHz 3A", "Inductor_SMD:L_0805_2012Metric", "",
            f"SFP+ {'transmitter' if index == 0 else 'receiver'} 3.3 V filter", ["1", "2"], 63.5, y, 90,
            fields={"Manufacturer": "Murata", "MPN": SERDES_BEAD_MPN},
        ))
        lines.extend(global_label("+3V3", "input", 25.4, y, 180, f"sfp/{bead_ref}/source"))
        lines.extend(wire(25.4, y, 59.69, y, f"sfp/{bead_ref}/source-wire"))
        lines.extend(wire(67.31, y, 190.5, y, f"sfp/{bead_ref}/filtered-wire"))
        lines.extend(global_label(filtered_net, "output", 190.5, y, 0, f"sfp/{bead_ref}/filtered"))
        lines.extend(global_label("GND", "bidirectional", 25.4, y + 7.62, 180, f"sfp/{bead_ref}/ground"))
        lines.extend(wire(25.4, y + 7.62, 121.92, y + 7.62, f"sfp/{bead_ref}/ground-wire"))
        lines.extend(component_instance(
            sheet_key, "power:PWR_FLAG", f"#FLG{10 + index:02d}", "PWR_FLAG", "", "",
            f"ERC source marker for {filtered_net}", ["1"], 175.26, y,
        ))
        lines.extend(junction(175.26, y, f"sfp/{bead_ref}/flag"))
        for cap_offset, (cap_ref, value, mpn, footprint) in enumerate((
            (f"C{96 + index * 2}", "10uF 10V X7R", FPGA_BULK_MPN, "Capacitor_SMD:C_0805_2012Metric"),
            (f"C{97 + index * 2}", "100nF 10V X7R", FPGA_BYPASS_MPN, "Capacitor_SMD:C_0402_1005Metric"),
        )):
            x = 101.6 + cap_offset * 20.32
            lines.extend(component_instance(
                sheet_key, "Device:C", cap_ref, value, footprint, "", f"{filtered_net} local bypass",
                ["1", "2"], x, y + 3.81, fields={"Manufacturer": "Murata", "MPN": mpn},
            ))
            lines.extend(junction(x, y, f"sfp/{bead_ref}/{cap_ref}-rail"))
            lines.extend(junction(x, y + 7.62, f"sfp/{bead_ref}/{cap_ref}-ground"))

    pullups = ["SFP_TX_DISABLE", "SFP_TX_FAULT", "SFP_RX_LOS", "SFP_MOD_ABS", "SFP_I2C_SCL", "SFP_I2C_SDA"]
    lines.extend(text_item("MODULE MANAGEMENT DEFAULTS", 225, 190.5, 1.8, "sfp/pull-heading", True))
    for index, net in enumerate(pullups):
        x = 236.22 + index * 25.4
        lines.extend(component_instance(
            sheet_key, "Device:R", f"R{24 + index}", "4.7k 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"SFP+ management pull-up for {net}", ["1", "2"], x, 218.44,
        ))
        lines.extend(global_label("+3V3", "bidirectional", x, 214.63, 270, f"sfp/pulls/{net}-rail"))
        lines.extend(global_label(net, "bidirectional", x, 222.25, 90, f"sfp/pulls/{net}-signal"))
    for index, net in enumerate(("SFP_RS0", "SFP_RS1")):
        x = 261.62 + index * 50.8
        lines.extend(component_instance(
            sheet_key, "Device:R", f"R{30 + index}", "10k 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"SFP+ rate-select default-low pull-down for {net}", ["1", "2"], x, 261.62,
        ))
        lines.extend(global_label(net, "bidirectional", x, 257.81, 270, f"sfp/rate/{net}-signal"))
        lines.extend(global_label("GND", "bidirectional", x, 265.43, 90, f"sfp/rate/{net}-ground"))
    return lines


def serdes_reference_clock(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("25 MHZ SYSTEM CLOCK", 30, 82, 1.8, "clocks/system-heading", True))
    sys_x, sys_y = 99.06, 119.38
    sys_mpn = "SIT1602BI-22-33E-25.000000"
    lines.extend(component_instance(
        sheet_key, "Oscillator:ASDMB-xxxMHz", "Y3", "25MHz SiT1602",
        "Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_2.5x2.0mm",
        "https://www.sitime.com/parts/sit1602bi-22-33e-25000000-0",
        "25 MHz 3.3 V LVCMOS primary FPGA clock", ["1", "2", "3", "4"], sys_x, sys_y,
        fields={"Manufacturer": "SiTime", "MPN": sys_mpn, "Symbol basis": "Pin-compatible generic 4-pin oscillator"},
    ))
    lines.extend(global_label("SYS_CLK_3V3_FILT", "input", sys_x + 2.54, sys_y - 7.62, 270, "clocks/y3-vdd"))
    lines.extend(global_label("GND", "bidirectional", sys_x + 2.54, sys_y + 7.62, 90, "clocks/y3-ground"))
    lines.extend(global_label("SYS_CLK_3V3_FILT", "input", sys_x - 10.16, sys_y, 180, "clocks/y3-oe"))
    lines.extend(global_label("CLK_25MHZ_RAW", "output", sys_x + 10.16, sys_y, 0, "clocks/y3-output"))
    lines.extend(component_instance(
        sheet_key, "Device:R", "R62", "33R 1%", "Resistor_SMD:R_0603_1608Metric", "",
        "25 MHz source-series damping; place beside Y3", ["1", "2"], 149.86, sys_y, 90,
    ))
    lines.extend(global_label("CLK_25MHZ_RAW", "bidirectional", 146.05, sys_y, 180, "clocks/r62-source"))
    lines.extend(global_label("CLK_25MHZ", "output", 153.67, sys_y, 0, "clocks/r62-fpga"))

    sys_filter_y = 200.66
    lines.extend(component_instance(
        sheet_key, "Device:FerriteBead", "FB8", "120R@100MHz 3A", "Inductor_SMD:L_0805_2012Metric", "",
        "System oscillator 3.3 V filter", ["1", "2"], 69.85, sys_filter_y, 90,
        fields={"Manufacturer": "Murata", "MPN": SERDES_BEAD_MPN},
    ))
    lines.extend(global_label("+3V3", "input", 30.48, sys_filter_y, 180, "clocks/sys-filter-source"))
    lines.extend(wire(30.48, sys_filter_y, 66.04, sys_filter_y, "clocks/sys-filter-source-wire"))
    lines.extend(wire(73.66, sys_filter_y, 180.34, sys_filter_y, "clocks/sys-filter-output-wire"))
    lines.extend(global_label("SYS_CLK_3V3_FILT", "output", 180.34, sys_filter_y, 0, "clocks/sys-filter-output"))
    lines.extend(global_label("GND", "bidirectional", 30.48, sys_filter_y + 7.62, 180, "clocks/sys-filter-ground"))
    lines.extend(wire(30.48, sys_filter_y + 7.62, 129.54, sys_filter_y + 7.62, "clocks/sys-filter-ground-wire"))
    lines.extend(component_instance(
        sheet_key, "power:PWR_FLAG", "#FLG13", "PWR_FLAG", "", "",
        "ERC source marker for SYS_CLK_3V3_FILT", ["1"], 165.1, sys_filter_y,
    ))
    lines.extend(junction(165.1, sys_filter_y, "clocks/sys-filter-flag"))
    for cap_ref, value, mpn, footprint, x in (
        ("C116", "10uF 10V X7R", FPGA_BULK_MPN, "Capacitor_SMD:C_0805_2012Metric", 109.22),
        ("C117", "100nF 10V X7R", FPGA_BYPASS_MPN, "Capacitor_SMD:C_0402_1005Metric", 129.54),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, value, footprint, "", "System oscillator bypass",
            ["1", "2"], x, sys_filter_y + 3.81, fields={"Manufacturer": "Murata", "MPN": mpn},
        ))
        lines.extend(junction(x, sys_filter_y, f"clocks/{cap_ref}-rail"))
        lines.extend(junction(x, sys_filter_y + 7.62, f"clocks/{cap_ref}-ground"))

    lines.extend(text_item("125 MHZ SERDES REFERENCE", 230, 82, 1.8, "clocks/serdes-heading", True))
    osc_x, osc_y = 299.72, 119.38
    osc_mpn = "SIT9121AI-2B3-25S125.000000"
    lines.extend(component_instance(
        sheet_key, "Oscillator:SiT9365xx-xBx-xxN", "Y1", "125MHz LVDS SiT9121",
        "Oscillator:Oscillator_SMD_SiTime_SiT9121-6Pin_3.2x2.5mm",
        "https://www.sitime.com/parts/sit9121ai-2b3-25s125000000",
        "125 MHz 2.5 V LVDS differential SERDES reference oscillator", ["1", "2", "3", "4", "5", "6"],
        osc_x, osc_y,
        fields={"Manufacturer": "SiTime", "MPN": osc_mpn, "Symbol basis": "Pin-compatible generic differential oscillator"},
    ))
    lines.extend(no_connect(osc_x - 7.62, osc_y, "clocks/y1-pin1-nc"))
    lines.extend(no_connect(osc_x - 7.62, osc_y - 2.54, "clocks/y1-pin2-nc"))
    lines.extend(global_label("GND", "bidirectional", osc_x, osc_y + 7.62, 90, "clocks/y1-ground"))
    lines.extend(global_label("SERDES_REFCLK_P", "output", osc_x + 10.16, osc_y - 2.54, 0, "clocks/y1-out-p"))
    lines.extend(global_label("SERDES_REFCLK_N", "output", osc_x + 10.16, osc_y + 2.54, 0, "clocks/y1-out-n"))
    lines.extend(global_label("SERDES_CLK_2V5_FILT", "input", osc_x, osc_y - 7.62, 270, "clocks/y1-vdd"))

    y = 200.66
    lines.extend(component_instance(
        sheet_key, "Device:FerriteBead", "FB7", "120R@100MHz 3A", "Inductor_SMD:L_0805_2012Metric", "",
        "SERDES reference oscillator 2.5 V filter", ["1", "2"], 269.24, y, 90,
        fields={"Manufacturer": "Murata", "MPN": SERDES_BEAD_MPN},
    ))
    lines.extend(global_label("+2V5", "input", 228.6, y, 180, "clocks/refclk-filter-source"))
    lines.extend(wire(228.6, y, 265.43, y, "clocks/refclk-filter-source-wire"))
    lines.extend(wire(273.05, y, 388.62, y, "clocks/refclk-filter-output-wire"))
    lines.extend(global_label("SERDES_CLK_2V5_FILT", "output", 388.62, y, 0, "clocks/refclk-filter-output"))
    lines.extend(global_label("GND", "bidirectional", 228.6, y + 7.62, 180, "clocks/refclk-filter-ground"))
    lines.extend(wire(228.6, y + 7.62, 330.2, y + 7.62, "clocks/refclk-filter-ground-wire"))
    lines.extend(component_instance(
        sheet_key, "power:PWR_FLAG", "#FLG12", "PWR_FLAG", "", "",
        "ERC source marker for SERDES_CLK_2V5_FILT", ["1"], 375.92, y,
    ))
    lines.extend(junction(375.92, y, "clocks/refclk-filter-flag"))
    for cap_ref, value, mpn, footprint, x in (
        ("C100", "10uF 10V X7R", FPGA_BULK_MPN, "Capacitor_SMD:C_0805_2012Metric", 309.88),
        ("C101", "100nF 10V X7R", FPGA_BYPASS_MPN, "Capacitor_SMD:C_0402_1005Metric", 330.2),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, value, footprint, "", "SERDES reference oscillator bypass",
            ["1", "2"], x, y + 3.81, fields={"Manufacturer": "Murata", "MPN": mpn},
        ))
        lines.extend(junction(x, y, f"clocks/{cap_ref}-rail"))
        lines.extend(junction(x, y + 7.62, f"clocks/{cap_ref}-ground"))
    lines.extend(text_item(
        "Configure DCU0 refck_rterm = 100 ohm. Route REFCLK P/N as a 100 ohm differential pair; no stubs.",
        230, 245, 1.3, "clocks/refclk-note",
    ))
    lines.extend(text_item(
        "Route CLK_25MHZ directly to A2 (ULC_GPLL1T_IN). Keep R62 at Y3 and avoid branches or test-point stubs.",
        30, 245, 1.3, "clocks/system-note",
    ))
    return lines


def configuration_and_jtag(sheet_key: str) -> list[str]:
    lines: list[str] = []
    flash_x, flash_y = 210.82, 137.16
    lines.extend(component_instance(
        sheet_key, "Memory_Flash:W25Q32JVSS", "U5", "W25Q128JVSIQ",
        "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "https://www.winbond.com/hq/product/code-storage-flash-memory/serial-nor-flash/",
        "128 Mbit 2.7-3.6 V SPI/QSPI NOR boot flash", [str(pin) for pin in range(1, 9)], flash_x, flash_y,
        fields={"Manufacturer": "Winbond", "MPN": "W25Q128JVSIQ"},
    ))
    flash_pins = [
        (1, "FLASH_CS_N", -10.16, 7.62, 180),
        (2, "FLASH_MISO", -10.16, 0, 180),
        (3, "FLASH_IO2_WP_N", -10.16, -2.54, 180),
        (5, "FLASH_MOSI", -10.16, 2.54, 180),
        (6, "FLASH_SCK", -10.16, 5.08, 180),
        (7, "FLASH_IO3_HOLD_N", -10.16, -5.08, 180),
        (8, "+3V3", 0, 12.7, 270),
    ]
    for pin, net, dx, dy, angle in flash_pins:
        lines.extend(global_label(net, "bidirectional", flash_x + dx, flash_y - dy, angle, f"config/u5-pin-{pin}"))
    lines.extend(global_label("GND", "bidirectional", flash_x, flash_y + 12.7, 90, "config/u5-ground"))

    lines.extend(component_instance(
        sheet_key, "Device:C", "C102", "100nF 10V X7R", "Capacitor_SMD:C_0402_1005Metric", "",
        "Boot flash local bypass", ["1", "2"], 238.76, 137.16,
        fields={"Manufacturer": "Murata", "MPN": FPGA_BYPASS_MPN},
    ))
    lines.extend(global_label("+3V3", "bidirectional", 238.76, 133.35, 270, "config/c102-rail"))
    lines.extend(global_label("GND", "bidirectional", 238.76, 140.97, 90, "config/c102-ground"))

    lines.extend(component_instance(
        sheet_key, "Device:R", "R40", "33R 1%", "Resistor_SMD:R_0603_1608Metric", "",
        "MCLK source-series damping; place close to FPGA", ["1", "2"], 210.82, 177.8, 90,
    ))
    lines.extend(global_label("FPGA_MCLK_RAW", "bidirectional", 207.01, 177.8, 180, "config/mclk-raw"))
    lines.extend(global_label("FLASH_SCK", "bidirectional", 214.63, 177.8, 0, "config/mclk-flash"))

    pull_specs = [
        ("R33", "FPGA_CFG2", "499R 1%", False, "CFG2=0 master SPI strap"),
        ("R34", "FPGA_CFG1", "4.7k 1%", True, "CFG1=1 master SPI strap"),
        ("R35", "FPGA_CFG0", "499R 1%", False, "CFG0=0 master SPI strap"),
        ("R36", "FPGA_PROGRAMN", "10k 1%", True, "PROGRAMN pull-up"),
        ("R37", "FPGA_INITN", "10k 1%", True, "INITN pull-up"),
        ("R38", "FPGA_DONE", "10k 1%", True, "DONE pull-up"),
        ("R39", "FPGA_MCLK_RAW", "1k 1%", True, "MCLK required pull-up"),
        ("R41", "FLASH_MOSI", "10k 1%", True, "MOSI pull-up"),
        ("R42", "FLASH_MISO", "10k 1%", True, "MISO pull-up"),
        ("R43", "FLASH_IO3_HOLD_N", "4.7k 1%", True, "CSSPIN/HOLD pull-up"),
        ("R44", "FLASH_IO2_WP_N", "10k 1%", True, "WP/IO2 pull-up"),
        ("R45", "JTAG_TDI", "4.7k 1%", True, "JTAG TDI pull-up"),
        ("R46", "JTAG_TMS", "4.7k 1%", True, "JTAG TMS pull-up"),
        ("R47", "JTAG_TDO", "4.7k 1%", True, "JTAG TDO pull-up"),
        ("R48", "JTAG_TCK", "4.7k 1%", False, "JTAG TCK pull-down"),
        ("R49", "FLASH_CS_N", "10k 1%", True, "Boot-flash chip-select idle pull-up"),
    ]
    lines.extend(text_item("MASTER SPI 010 STRAPS AND REQUIRED PULLS", 20, 195.58, 1.8, "config/pulls-heading", True))
    for index, (reference, net, value, pull_up, description) in enumerate(pull_specs):
        column, row_index = divmod(index, 6)
        x = 60.96 + column * 129.54
        y = 210.82 + row_index * 13.97
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, value, "Resistor_SMD:R_0603_1608Metric", "",
            description, ["1", "2"], x, y, 90,
        ))
        source_net = "+3V3" if pull_up else "GND"
        lines.extend(global_label(net, "bidirectional", x - 3.81, y, 180, f"config/pulls/{reference}-signal"))
        lines.extend(global_label(source_net, "bidirectional", x + 3.81, y, 0, f"config/pulls/{reference}-source"))

    lines.extend(component_instance(
        sheet_key, "Switch:SW_Push", "SW1", "PROGRAM", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", "",
        "Manual active-low FPGA reconfiguration button", ["1", "2"], 365.76, 274.32,
        fields={"Manufacturer": "C&K", "MPN": "PTS645SL43SMTR92 LFS"},
    ))
    lines.extend(global_label("FPGA_PROGRAMN", "bidirectional", 360.68, 274.32, 180, "config/program-button-signal"))
    lines.extend(global_label("GND", "bidirectional", 370.84, 274.32, 0, "config/program-button-ground"))

    header_x, header_y = 393.7, 167.64
    lines.extend(component_instance(
        sheet_key, "Connector_Generic:Conn_02x05_Odd_Even", "J2", "JTAG_RECOVERY",
        "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical", "",
        "Direct FPGA JTAG and recovery header", [str(pin) for pin in range(1, 11)], header_x, header_y,
    ))
    header_pins = [
        (1, "+3V3", -5.08, 5.08, 180), (2, "GND", 7.62, 5.08, 0),
        (3, "JTAG_TCK", -5.08, 2.54, 180), (4, "GND", 7.62, 2.54, 0),
        (5, "JTAG_TDO", -5.08, 0, 180), (6, "GND", 7.62, 0, 0),
        (7, "JTAG_TMS", -5.08, -2.54, 180), (8, "GND", 7.62, -2.54, 0),
        (9, "JTAG_TDI", -5.08, -5.08, 180), (10, "FPGA_PROGRAMN", 7.62, -5.08, 0),
    ]
    for pin, net, dx, dy, angle in header_pins:
        lines.extend(global_label(net, "bidirectional", header_x + dx, header_y - dy, angle, f"config/j2-pin-{pin}"))
    return lines


def hdmi_video_output(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("DVI-COMPATIBLE HDMI OUTPUT", 20, 82, 1.8, "io/hdmi-heading", True))
    connector_x, connector_y = 350.52, 157.48
    lines.extend(component_instance(
        sheet_key, "Connector:HDMI_A", "J4", "HDMI_OUT",
        "Connector_Video:HDMI_A_Amphenol_10029449-x01xLF_Horizontal",
        "https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10029449.pdf",
        "HDMI Type-A receptacle used for DVI-compatible video output",
        [str(pin) for pin in range(1, 20)] + ["SH"], connector_x, connector_y,
        fields={"Manufacturer": "Amphenol ICC", "MPN": "10029449-111RLF"},
    ))
    connector_signals = {
        1: ("HDMI_C_D2P", 20.32), 3: ("HDMI_C_D2N", 17.78),
        4: ("HDMI_C_D1P", 15.24), 6: ("HDMI_C_D1N", 12.7),
        7: ("HDMI_C_D0P", 10.16), 9: ("HDMI_C_D0N", 7.62),
        10: ("HDMI_C_CLKP", 5.08), 12: ("HDMI_C_CLKN", 2.54),
    }
    for pin, (net, local_y) in connector_signals.items():
        lines.extend(global_label(net, "bidirectional", connector_x - 10.16, connector_y - local_y, 180, f"io/j4-pin-{pin}"))
    for pin, dx in ((2, -5.08), (5, -2.54), (8, 0), (11, 2.54), (17, 5.08)):
        lines.extend(global_label("GND", "bidirectional", connector_x + dx, connector_y + 27.94, 90, f"io/j4-pin-{pin}-ground"))
    lines.extend(global_label("CHASSIS_GND", "bidirectional", connector_x + 7.62, connector_y + 27.94, 90, "io/j4-shield"))
    lines.extend(global_label("HDMI_5V", "input", connector_x, connector_y - 27.94, 270, "io/j4-pin18-5v"))
    for pin, local_y in ((13, -2.54), (14, -15.24), (15, -7.62), (16, -10.16), (19, -17.78)):
        lines.extend(no_connect(connector_x - 10.16, connector_y - local_y, f"io/j4-pin-{pin}-nc"))

    pairs = [
        ("D2_P", "HDMI_D2_P", "HDMI_C_D2P"), ("D2_N", "HDMI_D2_N", "HDMI_C_D2N"),
        ("D1_P", "HDMI_D1_P", "HDMI_C_D1P"), ("D1_N", "HDMI_D1_N", "HDMI_C_D1N"),
        ("D0_P", "HDMI_D0_P", "HDMI_C_D0P"), ("D0_N", "HDMI_D0_N", "HDMI_C_D0N"),
        ("CLK_P", "HDMI_CLK_P", "HDMI_C_CLKP"), ("CLK_N", "HDMI_CLK_N", "HDMI_C_CLKN"),
    ]
    for index, (name, fpga_net, connector_net) in enumerate(pairs):
        column, row = divmod(index, 4)
        x = 129.54 + column * 88.9
        y = 114.3 + row * 27.94
        cap_ref = f"C{118 + index}"
        diode_ref = f"D{1 + index}"
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, "22nF 50V C0G", "Capacitor_SMD:C_0603_1608Metric", "",
            f"ULX3S-derived AC coupling for HDMI {name}", ["1", "2"], x, y, 90,
        ))
        lines.extend(global_label(fpga_net, "bidirectional", x - 3.81, y, 180, f"io/{cap_ref}-fpga"))
        lines.extend(global_label(connector_net, "bidirectional", x + 3.81, y, 0, f"io/{cap_ref}-connector"))
        esd_x, esd_y = x + 40.64, y + 10.16
        lines.extend(component_instance(
            sheet_key, "Device:D_TVS", diode_ref, "TPD1E05U06DYA", "Diode_SMD:D_SOD-523", 
            "https://www.ti.com/lit/ds/symlink/tpd1e05u06.pdf", f"Low-capacitance HDMI ESD for {name}",
            ["1", "2"], esd_x, esd_y, 90,
            fields={"Manufacturer": "Texas Instruments", "MPN": "TPD1E05U06DYA"},
        ))
        lines.extend(global_label(connector_net, "bidirectional", esd_x, esd_y - 3.81, 270, f"io/{diode_ref}-signal"))
        lines.extend(global_label("GND", "bidirectional", esd_x, esd_y + 3.81, 90, f"io/{diode_ref}-ground"))

    lines.extend(component_instance(
        sheet_key, "Device:Fuse", "F2", "100mA PTC", "Fuse:Fuse_1206_3216Metric", "",
        "HDMI +5 V source current protection", ["1", "2"], 292.1, 99.06, 90,
        fields={"Manufacturer": "Bourns", "MPN": "MF-PSMF010X-2"},
    ))
    lines.extend(global_label("+5V_PROTECTED", "input", 288.29, 99.06, 180, "io/hdmi-5v-source"))
    lines.extend(global_label("HDMI_5V", "output", 295.91, 99.06, 0, "io/hdmi-5v-output"))
    lines.extend(component_instance(
        sheet_key, "power:PWR_FLAG", "#FLG14", "PWR_FLAG", "", "",
        "ERC source marker for fused HDMI_5V", ["1"], 304.8, 99.06,
    ))
    lines.extend(global_label("HDMI_5V", "bidirectional", 304.8, 99.06, 180, "io/hdmi-5v-flag"))
    lines.extend(component_instance(
        sheet_key, "Device:C", "C126", "100nF 10V X7R", "Capacitor_SMD:C_0402_1005Metric", "",
        "HDMI connector 5 V local bypass", ["1", "2"], 320.04, 99.06,
        fields={"Manufacturer": "Murata", "MPN": FPGA_BYPASS_MPN},
    ))
    lines.extend(global_label("HDMI_5V", "bidirectional", 320.04, 95.25, 270, "io/c126-rail"))
    lines.extend(global_label("GND", "bidirectional", 320.04, 102.87, 90, "io/c126-ground"))
    lines.extend(text_item(
        "DDC, CEC, utility, and HPD are intentionally omitted for fixed-mode DVI bring-up. Route each pair at 100 ohm differential.",
        25, 255, 1.3, "io/hdmi-note",
    ))
    return lines


def microsd_spi(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("MICROSD SPI STORAGE", 300, 285, 1.8, "io/sd-heading", True))
    socket_x, socket_y = 495.3, 342.9
    lines.extend(component_instance(
        sheet_key, "Connector:Micro_SD_Card_Det1", "J5", "MICROSD",
        "Connector_Card:microSD_HC_Molex_104031-0811",
        "https://www.molex.com/en-us/products/part-detail/1040310811",
        "Push-pull microSD socket with card-detect switch", [str(pin) for pin in range(1, 10)] + ["SH"],
        socket_x, socket_y, fields={"Manufacturer": "Molex", "MPN": "104031-0811"},
    ))
    socket_nets = {
        1: ("SD_D2_UNUSED", 10.16), 2: ("SD_D3", 7.62), 3: ("SD_CMD", 5.08),
        4: ("SD_3V3_FILT", 2.54), 5: ("SD_CLK", 0), 6: ("GND", -2.54),
        7: ("SD_D0", -5.08), 8: ("SD_D1_UNUSED", -7.62),
    }
    for pin, (net, local_y) in socket_nets.items():
        lines.extend(global_label(net, "bidirectional", socket_x - 22.86, socket_y - local_y, 180, f"io/j5-pin-{pin}"))
    lines.extend(no_connect(socket_x - 22.86, socket_y + 12.7, "io/j5-detect-nc"))
    lines.extend(global_label("GND", "bidirectional", socket_x + 20.32, socket_y + 12.7, 0, "io/j5-shield"))

    lines.extend(component_instance(
        sheet_key, "Device:R", "R63", "33R 1%", "Resistor_SMD:R_0603_1608Metric", "",
        "microSD clock source damping; place beside FPGA", ["1", "2"], 391.16, 309.88, 90,
    ))
    lines.extend(global_label("SD_CLK_RAW", "bidirectional", 387.35, 309.88, 180, "io/r63-fpga"))
    lines.extend(global_label("SD_CLK", "bidirectional", 394.97, 309.88, 0, "io/r63-card"))

    pull_nets = ["SD_D3", "SD_CMD", "SD_D0", "SD_D1_UNUSED", "SD_D2_UNUSED"]
    for index, net in enumerate(pull_nets):
        x = 248.92 + index * 25.4
        lines.extend(component_instance(
            sheet_key, "Device:R", f"R{64 + index}", "47k 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"microSD idle pull-up for {net}", ["1", "2"], x, 375.92,
        ))
        lines.extend(global_label("SD_3V3_FILT", "bidirectional", x, 372.11, 270, f"io/r{64 + index}-rail"))
        lines.extend(global_label(net, "bidirectional", x, 379.73, 90, f"io/r{64 + index}-signal"))

    protected_nets = ["SD_CLK", "SD_CMD", "SD_D0", "SD_D3"]
    for index, net in enumerate(protected_nets):
        x = 269.24 + index * 33.02
        lines.extend(component_instance(
            sheet_key, "Device:D_TVS", f"D{9 + index}", "TPD1E05U06DYA", "Diode_SMD:D_SOD-523",
            "https://www.ti.com/lit/ds/symlink/tpd1e05u06.pdf", f"Low-capacitance microSD ESD for {net}",
            ["1", "2"], x, 342.9, 90, fields={"Manufacturer": "Texas Instruments", "MPN": "TPD1E05U06DYA"},
        ))
        lines.extend(global_label(net, "bidirectional", x, 339.09, 270, f"io/d{9 + index}-signal"))
        lines.extend(global_label("GND", "bidirectional", x, 346.71, 90, f"io/d{9 + index}-ground"))

    filter_y = 365.76
    lines.extend(component_instance(
        sheet_key, "Device:FerriteBead", "FB9", "120R@100MHz 3A", "Inductor_SMD:L_0805_2012Metric", "",
        "microSD 3.3 V supply filter", ["1", "2"], 69.85, filter_y, 90,
        fields={"Manufacturer": "Murata", "MPN": SERDES_BEAD_MPN},
    ))
    lines.extend(global_label("+3V3", "input", 30.48, filter_y, 180, "io/sd-filter-source"))
    lines.extend(wire(30.48, filter_y, 66.04, filter_y, "io/sd-filter-input-wire"))
    lines.extend(wire(73.66, filter_y, 200.66, filter_y, "io/sd-filter-output-wire"))
    lines.extend(global_label("SD_3V3_FILT", "output", 200.66, filter_y, 0, "io/sd-filter-output"))
    lines.extend(global_label("GND", "bidirectional", 30.48, filter_y + 7.62, 180, "io/sd-filter-ground"))
    lines.extend(wire(30.48, filter_y + 7.62, 129.54, filter_y + 7.62, "io/sd-filter-ground-wire"))
    lines.extend(component_instance(
        sheet_key, "power:PWR_FLAG", "#FLG15", "PWR_FLAG", "", "",
        "ERC source marker for SD_3V3_FILT", ["1"], 185.42, filter_y,
    ))
    lines.extend(junction(185.42, filter_y, "io/sd-filter-flag"))
    for reference, value, mpn, footprint, x in (
        ("C127", "10uF 10V X7R", FPGA_BULK_MPN, "Capacitor_SMD:C_0805_2012Metric", 109.22),
        ("C128", "100nF 10V X7R", FPGA_BYPASS_MPN, "Capacitor_SMD:C_0402_1005Metric", 129.54),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:C", reference, value, footprint, "", "microSD supply bypass",
            ["1", "2"], x, filter_y + 3.81, fields={"Manufacturer": "Murata", "MPN": mpn},
        ))
        lines.extend(junction(x, filter_y, f"io/{reference}-rail"))
        lines.extend(junction(x, filter_y + 7.62, f"io/{reference}-ground"))
    lines.extend(text_item(
        "SPI mode uses DAT3=CS, CMD=MOSI, DAT0=MISO, and CLK. DAT1/DAT2 are pulled high and otherwise unused.",
        25, 397, 1.3, "io/sd-note",
    ))
    return lines


def ps2_keyboard_port(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("PS/2-FALLBACK KEYBOARD PORT", 420, 82, 1.8, "io/ps2-heading", True))
    connector_x, connector_y = 538.48, 172.72
    lines.extend(component_instance(
        sheet_key, "Connector:USB_A", "J6", "PS2_KEYBOARD_ONLY",
        "Connector_USB:USB_A_Wuerth_614004134726_Horizontal",
        "https://www.we-online.com/components/products/datasheet/614004134726.pdf",
        "USB-A receptacle wired only for legacy PS/2 keyboard fallback", ["1", "2", "3", "4", "SH"],
        connector_x, connector_y,
        fields={"Manufacturer": "Wurth Elektronik", "MPN": "614004134726", "Protocol": "PS/2 only - not USB"},
    ))
    lines.extend(global_label("PS2_5V", "input", connector_x + 7.62, connector_y - 5.08, 0, "io/j6-vbus"))
    lines.extend(global_label("PS2_DAT_PORT", "bidirectional", connector_x + 7.62, connector_y + 2.54, 0, "io/j6-dminus"))
    lines.extend(global_label("PS2_CLK_PORT", "bidirectional", connector_x + 7.62, connector_y, 0, "io/j6-dplus"))
    lines.extend(global_label("GND", "bidirectional", connector_x, connector_y + 10.16, 90, "io/j6-ground"))
    lines.extend(global_label("CHASSIS_GND", "bidirectional", connector_x - 2.54, connector_y + 10.16, 90, "io/j6-shield"))

    for index, (port_net, fpga_net, y) in enumerate((
        ("PS2_CLK_PORT", "PS2_CLK", 152.4),
        ("PS2_DAT_PORT", "PS2_DAT", 190.5),
    )):
        resistor_ref = f"R{71 + index}"
        diode_ref = f"D{13 + index}"
        lines.extend(component_instance(
            sheet_key, "Device:R", resistor_ref, "100R 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"PS/2 input damping for {fpga_net}", ["1", "2"], 454.66, y, 90,
        ))
        lines.extend(global_label(port_net, "bidirectional", 450.85, y, 180, f"io/{resistor_ref}-port"))
        lines.extend(global_label(fpga_net, "bidirectional", 458.47, y, 0, f"io/{resistor_ref}-fpga"))
        lines.extend(component_instance(
            sheet_key, "Device:D_TVS", diode_ref, "TPD1E05U06DYA", "Diode_SMD:D_SOD-523",
            "https://www.ti.com/lit/ds/symlink/tpd1e05u06.pdf", f"Low-capacitance PS/2 ESD for {port_net}",
            ["1", "2"], 492.76, y, 90, fields={"Manufacturer": "Texas Instruments", "MPN": "TPD1E05U06DYA"},
        ))
        lines.extend(global_label(port_net, "bidirectional", 492.76, y - 3.81, 270, f"io/{diode_ref}-signal"))
        lines.extend(global_label("GND", "bidirectional", 492.76, y + 3.81, 90, f"io/{diode_ref}-ground"))

    for reference, net, x in (("R69", "PS2_CLK", 421.64), ("R70", "PS2_DAT", 431.8)):
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, "4.7k 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"External 3.3 V PS/2 pull-up for {net}", ["1", "2"], x, 218.44,
        ))
        lines.extend(global_label("+3V3", "bidirectional", x, 214.63, 270, f"io/{reference}-rail"))
        lines.extend(global_label(net, "bidirectional", x, 222.25, 90, f"io/{reference}-signal"))

    lines.extend(component_instance(
        sheet_key, "Device:Fuse", "F3", "500mA PTC", "Fuse:Fuse_1206_3216Metric", "",
        "PS/2 keyboard 5 V overcurrent protection", ["1", "2"], 477.52, 111.76, 90,
        fields={"Manufacturer": "Bourns", "MPN": "MF-PSMF050X-2"},
    ))
    lines.extend(global_label("+5V_PROTECTED", "input", 473.71, 111.76, 180, "io/ps2-5v-source"))
    lines.extend(global_label("PS2_5V", "output", 481.33, 111.76, 0, "io/ps2-5v-output"))
    lines.extend(component_instance(
        sheet_key, "power:PWR_FLAG", "#FLG16", "PWR_FLAG", "", "",
        "ERC source marker for PS2_5V", ["1"], 495.3, 111.76,
    ))
    lines.extend(global_label("PS2_5V", "bidirectional", 495.3, 111.76, 180, "io/ps2-5v-flag"))
    for reference, value, mpn, footprint, x in (
        ("C129", "10uF 10V X7R", FPGA_BULK_MPN, "Capacitor_SMD:C_0805_2012Metric", 510.54),
        ("C130", "100nF 10V X7R", FPGA_BYPASS_MPN, "Capacitor_SMD:C_0402_1005Metric", 525.78),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:C", reference, value, footprint, "", "PS/2 keyboard 5 V bypass",
            ["1", "2"], x, 111.76, fields={"Manufacturer": "Murata", "MPN": mpn},
        ))
        lines.extend(global_label("PS2_5V", "bidirectional", x, 107.95, 270, f"io/{reference}-rail"))
        lines.extend(global_label("GND", "bidirectional", x, 115.57, 90, f"io/{reference}-ground"))
    lines.extend(text_item(
        "NOT USB: D- is PS/2 DATA and D+ is PS/2 CLOCK. Use only a keyboard explicitly verified for passive PS/2 fallback.",
        410, 245, 1.3, "io/ps2-warning", True,
    ))
    return lines


def local_user_interface(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("LOCAL STATUS AND CONTROLS", 20, 285, 1.8, "io/ui-heading", True))
    for index in range(8):
        column, row = divmod(index, 4)
        x = 48.26 + row * 38.1
        y = 309.88 + column * 30.48
        resistor_ref = f"R{73 + index}"
        led_ref = f"D{15 + index}"
        net = f"LED{index}"
        lines.extend(component_instance(
            sheet_key, "Device:R", resistor_ref, "330R 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"Status LED {index} current limit", ["1", "2"], x, y, 90,
        ))
        lines.extend(global_label(net, "bidirectional", x - 3.81, y, 180, f"io/{resistor_ref}-fpga"))
        lines.extend(global_label(f"LED{index}_A", "bidirectional", x + 3.81, y, 0, f"io/{resistor_ref}-led"))
        lines.extend(component_instance(
            sheet_key, "Device:LED", led_ref, "GREEN", "LED_SMD:LED_0805_2012Metric", "",
            f"Green status LED {index}", ["1", "2"], x + 17.78, y, 180,
            fields={"Manufacturer": "Kingbright", "MPN": "APHCM2012CGCK"},
        ))
        lines.extend(global_label(f"LED{index}_A", "bidirectional", x + 13.97, y, 180, f"io/{led_ref}-anode"))
        lines.extend(global_label("GND", "bidirectional", x + 21.59, y, 0, f"io/{led_ref}-cathode"))

    for index, (switch_ref, pull_ref, cap_ref, net, label, y) in enumerate((
        ("SW2", "R81", "C131", "RESET_N", "RESET", 309.88),
        ("SW3", "R82", "C132", "USER_BTN_N", "USER", 342.9),
    )):
        x = 228.6
        lines.extend(component_instance(
            sheet_key, "Switch:SW_Push", switch_ref, label,
            "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", "",
            f"Active-low {label.lower()} pushbutton", ["1", "2"], x, y,
            fields={"Manufacturer": "C&K", "MPN": "PTS645SL43SMTR92 LFS"},
        ))
        lines.extend(global_label(net, "bidirectional", x - 5.08, y, 180, f"io/{switch_ref}-signal"))
        lines.extend(global_label("GND", "bidirectional", x + 5.08, y, 0, f"io/{switch_ref}-ground"))
        lines.extend(component_instance(
            sheet_key, "Device:R", pull_ref, "10k 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"{label} external pull-up", ["1", "2"], 193.04, y, 90,
        ))
        lines.extend(global_label("+3V3", "bidirectional", 189.23, y, 180, f"io/{pull_ref}-rail"))
        lines.extend(global_label(net, "bidirectional", 196.85, y, 0, f"io/{pull_ref}-signal"))
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, "100nF 10V X7R", "Capacitor_SMD:C_0402_1005Metric", "",
            f"{label} hardware debounce/filter", ["1", "2"], 208.28, y,
            fields={"Manufacturer": "Murata", "MPN": FPGA_BYPASS_MPN},
        ))
        lines.extend(global_label(net, "bidirectional", 208.28, y - 3.81, 270, f"io/{cap_ref}-signal"))
        lines.extend(global_label("GND", "bidirectional", 208.28, y + 3.81, 90, f"io/{cap_ref}-ground"))
    lines.extend(text_item(
        "LED0-LED7 are active high. RESET_N resets runtime logic only; SW1/PROGRAM remains the FPGA reconfiguration control.",
        20, 390, 1.3, "io/ui-note",
    ))
    return lines


def pmod_expansion(sheet_key: str) -> list[str]:
    lines: list[str] = []
    lines.extend(text_item("3.3 V PMOD EXPANSION", 275, 225, 1.8, "io/pmod-heading", True))
    for index, (reference, prefix, x) in enumerate((
        ("J7", "PMOD_A", 314.96),
        ("J8", "PMOD_B", 388.62),
    )):
        lines.extend(component_instance(
            sheet_key, "Connector_Generic:Conn_02x06_Top_Bottom", reference, prefix,
            "Connector_PinSocket_2.54mm:PinSocket_2x06_P2.54mm_Vertical", "",
            f"Standard 12-pin 3.3 V {prefix} expansion header", [str(pin) for pin in range(1, 13)], x, 254.0,
        ))
        pin_nets = {
            1: f"{prefix}1", 2: f"{prefix}2", 3: f"{prefix}3", 4: f"{prefix}4",
            5: "GND", 6: f"{prefix}_3V3",
            7: f"{prefix}7", 8: f"{prefix}8", 9: f"{prefix}9", 10: f"{prefix}10",
            11: "GND", 12: f"{prefix}_3V3",
        }
        for pin in range(1, 7):
            local_y = 5.08 - (pin - 1) * 2.54
            lines.extend(global_label(pin_nets[pin], "bidirectional", x - 5.08, 254.0 - local_y, 180, f"io/{reference}-pin-{pin}"))
        for pin in range(7, 13):
            local_y = 5.08 - (pin - 7) * 2.54
            lines.extend(global_label(pin_nets[pin], "bidirectional", x + 7.62, 254.0 - local_y, 0, f"io/{reference}-pin-{pin}"))

        fuse_ref = f"F{4 + index}"
        cap_ref = f"C{133 + index}"
        rail = f"{prefix}_3V3"
        y = 207.01
        lines.extend(component_instance(
            sheet_key, "Device:Fuse", fuse_ref, "500mA PTC", "Fuse:Fuse_1206_3216Metric", "",
            f"{prefix} 3.3 V overcurrent protection", ["1", "2"], x, y, 90,
            fields={"Manufacturer": "Bourns", "MPN": "MF-PSMF050X-2"},
        ))
        lines.extend(global_label("+3V3", "input", x - 3.81, y, 180, f"io/{fuse_ref}-source"))
        lines.extend(global_label(rail, "output", x + 3.81, y, 0, f"io/{fuse_ref}-output"))
        lines.extend(component_instance(
            sheet_key, "power:PWR_FLAG", f"#FLG{17 + index}", "PWR_FLAG", "", "",
            f"ERC source marker for {rail}", ["1"], x + 15.24, y,
        ))
        lines.extend(global_label(rail, "bidirectional", x + 15.24, y, 180, f"io/{reference}-rail-flag"))
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, "10uF 10V X7R", "Capacitor_SMD:C_0805_2012Metric", "",
            f"{prefix} connector bulk bypass", ["1", "2"], x + 27.94, y,
            fields={"Manufacturer": "Murata", "MPN": FPGA_BULK_MPN},
        ))
        lines.extend(global_label(rail, "bidirectional", x + 27.94, y - 3.81, 270, f"io/{cap_ref}-rail"))
        lines.extend(global_label("GND", "bidirectional", x + 27.94, y + 3.81, 90, f"io/{cap_ref}-ground"))
    lines.extend(text_item(
        "Both headers are fixed 3.3 V only. Signals are unbuffered and not 5 V tolerant; add external protection for off-board cabling.",
        275, 277, 1.3, "io/pmod-note", True,
    ))
    return lines


def ft2232_debug_bridge(sheet_key: str) -> list[str]:
    lines: list[str] = []
    chip_x, chip_y = 200.66, 210.82
    lines.extend(component_instance(
        sheet_key, "Interface_USB:FT2232HL", "U6", "FT2232HL",
        "Package_QFP:LQFP-64_10x10mm_P0.5mm", "https://ftdichip.com/wp-content/uploads/2024/05/DS_FT2232H.pdf",
        "Dual-channel USB 2.0 high-speed MPSSE/UART bridge", [str(pin) for pin in range(1, 65)], chip_x, chip_y,
        fields={"Manufacturer": "FTDI", "MPN": "FT2232HL-REEL"},
    ))
    pin_nets = [
        (2, "FTDI_OSCI", -30.48, -30.48, 180), (3, "FTDI_OSCO", -30.48, -40.64, 180),
        (6, "FTDI_REF", -30.48, 15.24, 180), (7, "FTDI_USB_DM_RAW", -30.48, 22.86, 180),
        (8, "FTDI_USB_DP_RAW", -30.48, 20.32, 180), (14, "FTDI_RESET_N", -30.48, 10.16, 180),
        (16, "FTDI_JTAG_TCK_RAW", 30.48, 48.26, 0), (17, "FTDI_JTAG_TDI_RAW", 30.48, 45.72, 0),
        (18, "FTDI_JTAG_TDO_RAW", 30.48, 43.18, 0), (19, "FTDI_JTAG_TMS_RAW", 30.48, 40.64, 0),
        (38, "FTDI_UART_TX_RAW", 30.48, 2.54, 0), (39, "FTDI_UART_RX_RAW", 30.48, 0, 0),
        (49, "FTDI_1V8", -30.48, 43.18, 180), (50, "+3V3", -30.48, 48.26, 180),
        (61, "FTDI_EEDATA", -30.48, -22.86, 180), (62, "FTDI_EECLK", -30.48, -20.32, 180),
        (63, "FTDI_EECS", -30.48, -17.78, 180),
    ]
    for pin, net, dx, dy, angle in pin_nets:
        lines.extend(global_label(net, "bidirectional", chip_x + dx, chip_y - dy, angle, f"debug/u6-pin-{pin}"))
    unused_bus_pins = {
        21: 172.72, 22: 175.26, 23: 177.8, 24: 180.34,
        26: 185.42, 27: 187.96, 28: 190.5, 29: 193.04,
        30: 195.58, 32: 198.12, 33: 200.66, 34: 203.2,
        40: 213.36, 41: 215.9, 43: 218.44, 44: 220.98,
        45: 223.52, 46: 226.06, 48: 231.14, 52: 233.68,
        53: 236.22, 54: 238.76, 55: 241.3, 57: 243.84,
        58: 246.38, 59: 248.92, 60: 254.0, 36: 256.54,
    }
    for pin, y in unused_bus_pins.items():
        lines.extend(no_connect(chip_x + 30.48, y, f"debug/u6-pin-{pin}-nc"))
    for pin, dx in ((4, -12.7), (9, -10.16), (20, 5.08), (31, 7.62), (42, 10.16), (56, 12.7)):
        lines.extend(global_label("+3V3", "bidirectional", chip_x + dx, chip_y - 55.88, 270, f"debug/u6-pin-{pin}-3v3"))
    for pin, dx in ((12, -5.08), (37, -2.54), (64, 0)):
        lines.extend(global_label("FTDI_1V8", "bidirectional", chip_x + dx, chip_y - 55.88, 270, f"debug/u6-pin-{pin}-1v8"))
    for pin, dx in ((1, -10.16), (5, -7.62), (10, -15.24), (11, -5.08), (15, -2.54), (25, 0), (35, 2.54), (47, 5.08), (51, 7.62)):
        lines.extend(global_label("GND", "bidirectional", chip_x + dx, chip_y + 55.88, 90, f"debug/u6-pin-{pin}-ground"))
    lines.extend(global_label("GND", "bidirectional", chip_x - 30.48, chip_y + 45.72, 180, "debug/u6-test-ground"))

    series = [
        ("R50", "FTDI_JTAG_TCK_RAW", "JTAG_TCK", 104.14),
        ("R51", "FTDI_JTAG_TDI_RAW", "JTAG_TDI", 121.92),
        ("R52", "FTDI_JTAG_TDO_RAW", "JTAG_TDO", 139.7),
        ("R53", "FTDI_JTAG_TMS_RAW", "JTAG_TMS", 157.48),
        ("R54", "FTDI_UART_TX_RAW", "FTDI_TXD", 193.04),
        ("R55", "FTDI_UART_RX_RAW", "FTDI_RXD", 210.82),
    ]
    lines.extend(text_item("TARGET INTERFACE SERIES ISOLATION", 285, 75, 1.8, "debug/series-heading", True))
    for reference, raw_net, target_net, y in series:
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, "33R 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"FTDI target isolation for {target_net}", ["1", "2"], 335.28, y, 90,
        ))
        lines.extend(global_label(raw_net, "bidirectional", 331.47, y, 180, f"debug/series/{reference}-raw"))
        lines.extend(global_label(target_net, "bidirectional", 339.09, y, 0, f"debug/series/{reference}-target"))

    lines.extend(component_instance(
        sheet_key, "Device:R", "R56", "12k 1%", "Resistor_SMD:R_0603_1608Metric", "",
        "FT2232H USB PHY reference resistor", ["1", "2"], 96.52, 190.5, 90,
    ))
    lines.extend(global_label("FTDI_REF", "bidirectional", 92.71, 190.5, 180, "debug/ref-signal"))
    lines.extend(global_label("GND", "bidirectional", 100.33, 190.5, 0, "debug/ref-ground"))
    lines.extend(component_instance(
        sheet_key, "Device:R", "R57", "10k 1%", "Resistor_SMD:R_0603_1608Metric", "",
        "FT2232H reset pull-up", ["1", "2"], 96.52, 218.44, 90,
    ))
    lines.extend(global_label("FTDI_RESET_N", "bidirectional", 92.71, 218.44, 180, "debug/reset-signal"))
    lines.extend(global_label("+3V3", "bidirectional", 100.33, 218.44, 0, "debug/reset-rail"))

    usb_x, usb_y = 48.26, 238.76
    lines.extend(text_item("USB-C DEBUG + POWER PORT", 20, 195.58, 1.8, "debug/usb-heading", True))
    lines.extend(component_instance(
        sheet_key, "Connector:USB_C_Receptacle_USB2.0_16P", "J3", "USB_DEBUG_POWER",
        "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        "https://gct.co/connector/usb4105", "Shared USB 2.0 debug and USB-C PD power receptacle",
        ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12", "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH"],
        usb_x, usb_y, fields={"Manufacturer": "GCT", "MPN": "USB4105-GF-A"},
    ))
    connector_pins = [
        ("A4", "USB_VBUS_RAW", 15.24, -15.24, 0),
        ("A5", "USB_C_CC1", 20.32, -10.16, 0),
        ("B5", "USB_C_CC2", 20.32, -7.62, 0),
        ("A7", "USB_CONN_DM", 15.24, -2.54, 0),
        ("B7", "USB_CONN_DM", 15.24, 0, 0),
        ("A6", "USB_CONN_DP", 15.24, 2.54, 0),
        ("B6", "USB_CONN_DP", 15.24, 5.08, 0),
    ]
    for pin, net, dx, dy, angle in connector_pins:
        lines.extend(global_label(net, "bidirectional", usb_x + dx, usb_y + dy, angle, f"debug/j3-pin-{pin}"))
    lines.extend(wire(usb_x + 15.24, usb_y - 10.16, usb_x + 20.32, usb_y - 10.16, "debug/j3-cc1-wire"))
    lines.extend(wire(usb_x + 15.24, usb_y - 7.62, usb_x + 20.32, usb_y - 7.62, "debug/j3-cc2-wire"))
    lines.extend(global_label("GND", "bidirectional", usb_x, usb_y + 22.86, 90, "debug/j3-ground"))
    lines.extend(global_label("CHASSIS_GND", "bidirectional", usb_x - 7.62, usb_y + 22.86, 90, "debug/j3-shield"))
    lines.extend(no_connect(usb_x + 15.24, usb_y + 12.7, "debug/j3-a8-nc"))
    lines.extend(no_connect(usb_x + 15.24, usb_y + 15.24, "debug/j3-b8-nc"))

    esd_x, esd_y = 104.14, 246.38
    lines.extend(component_instance(
        sheet_key, "Power_Protection:USBLC6-2P6", "U8", "USBLC6-2SC6",
        "Package_TO_SOT_SMD:SOT-23-6", "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
        "Low-capacitance USB D+/D- ESD protection", ["1", "2", "3", "4", "5", "6"], esd_x, esd_y,
        fields={"Manufacturer": "STMicroelectronics", "MPN": "USBLC6-2SC6"},
    ))
    for pin, net, dx, dy, angle in (
        (1, "USB_CONN_DM", -5.08, 0, 180), (6, "USB_DEBUG_DM", 5.08, 0, 0),
        (3, "USB_CONN_DP", -5.08, 2.54, 180), (4, "USB_DEBUG_DP", 5.08, 2.54, 0),
        (5, "USB_VBUS_RAW", 0, -5.08, 270), (2, "GND", 0, 7.62, 90),
    ):
        lines.extend(global_label(net, "bidirectional", esd_x + dx, esd_y + dy, angle, f"debug/u8-pin-{pin}"))

    for reference, protected_net, raw_net, y in (
        ("R60", "USB_DEBUG_DM", "FTDI_USB_DM_RAW", 251.46),
        ("R61", "USB_DEBUG_DP", "FTDI_USB_DP_RAW", 266.7),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, "27R 1%", "Resistor_SMD:R_0603_1608Metric", "",
            "FT2232H USB PHY series termination; place at U6", ["1", "2"], 139.7, y, 90,
        ))
        lines.extend(global_label(protected_net, "bidirectional", 135.89, y, 180, f"debug/{reference}-protected"))
        lines.extend(global_label(raw_net, "bidirectional", 143.51, y, 0, f"debug/{reference}-raw"))

    eeprom_x, eeprom_y = 86.36, 119.38
    lines.extend(component_instance(
        sheet_key, "Memory_EEPROM:93LCxxA", "U7", "93LC56B-I/SN", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/21794G.pdf",
        "2 Kbit Microwire EEPROM, fixed 16-bit organization", [str(pin) for pin in range(1, 9)], eeprom_x, eeprom_y,
        fields={"Manufacturer": "Microchip", "MPN": "93LC56B-I/SN"},
    ))
    for pin, net, dx, dy, angle in (
        (1, "FTDI_EECS", -10.16, 2.54, 180), (2, "FTDI_EECLK", 10.16, 2.54, 0),
        (3, "FTDI_EEDATA", 10.16, 0, 0), (4, "FTDI_EEDATA", 10.16, -2.54, 0),
        (8, "+3V3", 0, 7.62, 270),
    ):
        lines.extend(global_label(net, "bidirectional", eeprom_x + dx, eeprom_y - dy, angle, f"debug/u7-pin-{pin}"))
    lines.extend(global_label("GND", "bidirectional", eeprom_x, eeprom_y + 7.62, 90, "debug/u7-ground"))
    lines.extend(no_connect(eeprom_x - 7.62, eeprom_y, "debug/u7-pin6-nc"))
    lines.extend(no_connect(eeprom_x - 7.62, eeprom_y + 2.54, "debug/u7-pin7-nc"))

    crystal_x, crystal_y = 96.52, 162.56
    lines.extend(component_instance(
        sheet_key, "Device:Crystal_GND24", "Y2", "12MHz ABM8", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "",
        "12 MHz FT2232H crystal", ["1", "2", "3", "4"], crystal_x, crystal_y,
        fields={"Manufacturer": "Abracon", "MPN": "ABM8-12.000MHZ-B2-T"},
    ))
    lines.extend(global_label("FTDI_OSCI", "bidirectional", crystal_x - 3.81, crystal_y, 180, "debug/y2-osci"))
    lines.extend(global_label("FTDI_OSCO", "bidirectional", crystal_x + 3.81, crystal_y, 0, "debug/y2-osco"))
    lines.extend(global_label("GND", "bidirectional", crystal_x, crystal_y + 5.08, 90, "debug/y2-case-ground"))
    for cap_ref, net, x in (("C114", "FTDI_OSCI", 76.2), ("C115", "FTDI_OSCO", 116.84)):
        lines.extend(component_instance(
            sheet_key, "Device:C", cap_ref, "27pF C0G", "Capacitor_SMD:C_0402_1005Metric", "",
            "FT2232H crystal load capacitor; verify against crystal CL and layout", ["1", "2"], x, 171.45,
        ))
        lines.extend(global_label(net, "bidirectional", x, 167.64, 270, f"debug/{cap_ref}-clock"))
        lines.extend(global_label("GND", "bidirectional", x, 175.26, 90, f"debug/{cap_ref}-ground"))

    decoupling = []
    for index in range(6):
        decoupling.append((f"C{103 + index}", "+3V3", "100nF 10V X7R", FPGA_BYPASS_MPN))
    decoupling.append(("C109", "+3V3", "4.7uF 10V X7R", INPUT_CAP_MPN))
    for index in range(3):
        decoupling.append((f"C{110 + index}", "FTDI_1V8", "100nF 10V X7R", FPGA_BYPASS_MPN))
    decoupling.append(("C113", "FTDI_1V8", "4.7uF 10V X7R", INPUT_CAP_MPN))
    lines.extend(text_item("FTDI POWER DECOUPLING", 250, 300, 1.8, "debug/decoupling-heading", True))
    for index, (reference, net, value, mpn) in enumerate(decoupling):
        x = 255.27 + (index % 6) * 38.1
        y = 322.58 + (index // 6) * 38.1
        footprint = "Capacitor_SMD:C_0805_2012Metric" if value.startswith("4.7uF") else "Capacitor_SMD:C_0402_1005Metric"
        lines.extend(component_instance(
            sheet_key, "Device:C", reference, value, footprint, "", f"FT2232H {net} bypass",
            ["1", "2"], x, y, fields={"Manufacturer": "Murata", "MPN": mpn},
        ))
        lines.extend(global_label(net, "bidirectional", x, y - 3.81, 270, f"debug/{reference}-rail"))
        lines.extend(global_label("GND", "bidirectional", x, y + 3.81, 90, f"debug/{reference}-ground"))
    lines.extend(text_item(
        "J3 CC1/CC2 and raw VBUS continue on the USB-C PD power sheet. Only the managed PPHV output feeds +5V_PROTECTED.",
        40, 320, 1.3, "debug/interface-note",
    ))
    return lines


def usb_c_pd_power_input(sheet_key: str) -> list[str]:
    lines: list[str] = []
    chip_x, chip_y = 190.5, 152.4
    lines.extend(component_instance(
        sheet_key, "AruviX_USB_Power:TPS25751AD", "U9", TPS25751A_MPN,
        TPS25751A_FOOTPRINT, TPS25751A_DATASHEET,
        "USB PD3.2 controller with integrated protected sink path",
        [pin[0] for pin in TPS25751_PIN_LAYOUT], chip_x, chip_y,
        fields={"Manufacturer": "Texas Instruments", "MPN": TPS25751A_MPN},
    ))

    def pin_label(pin: str, net: str, shape: str = "bidirectional") -> None:
        dx, dy, rotation = TPS25751_PIN_ENDPOINTS[pin]
        angle = 180 if rotation == 0 else 0 if rotation == 180 else 90
        lines.extend(global_label(
            net, shape, chip_x + dx, chip_y - dy, angle, f"usb-power/u9-pin-{pin}-{net}",
        ))

    pin_nets = {
        "1": "PD_LDO_3V3", "2": "PD_ADCIN1", "3": "PD_ADCIN2", "4": "PD_LDO_1V5",
        "5": "GND", "6": "GND", "7": "GND", "8": "GND", "9": "GND", "10": "GND",
        "13": "GND", "16": "PD_EEPROM_SDA", "17": "PD_EEPROM_SCL",
        "18": "PD_I2CC_IRQ", "19": "GND", "26": "GND", "27": "GND",
        "36": "GND", "37": "GND", "38": "GND",
        "20": "+5V_PROTECTED", "21": "+5V_PROTECTED", "22": "+5V_PROTECTED",
        "23": "USB_VBUS_RAW", "24": "USB_VBUS_RAW", "25": "USB_VBUS_RAW",
        "28": "USB_C_CC1", "29": "USB_C_CC2",
        "32": "USB_VBUS_RAW", "33": "USB_VBUS_RAW",
        "11": "GND", "12": "GND", "14": "GND", "31": "GND", "39": "GND",
        "15": "PD_INTERNAL_DRAIN", "30": "PD_INTERNAL_DRAIN", "40": "PD_INTERNAL_DRAIN",
    }
    for pin, net in pin_nets.items():
        pin_label(pin, net)
    for pin in ("34", "35"):
        dx, dy, _ = TPS25751_PIN_ENDPOINTS[pin]
        lines.extend(no_connect(chip_x + dx, chip_y - dy, f"usb-power/u9-pin-{pin}-pp5v-nc"))

    lines.extend(text_item("SAFE-MODE BOOT STRAPS", 30, 190.5, 1.8, "usb-power/strap-heading", True))
    for reference, source, target, y, description in (
        ("R83", "PD_LDO_3V3", "PD_ADCIN1", 208.28, "ADCIN1 decoded value 7"),
        ("R84", "GND", "PD_ADCIN2", 223.52, "ADCIN2 decoded value 0"),
    ):
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, "0R 1%", "Resistor_SMD:R_0603_1608Metric", "",
            f"TPS25751A SafeMode strap: {description}", ["1", "2"], 91.44, y, 90,
        ))
        lines.extend(global_label(source, "bidirectional", 87.63, y, 180, f"usb-power/{reference}-source"))
        lines.extend(global_label(target, "bidirectional", 95.25, y, 0, f"usb-power/{reference}-target"))

    lines.extend(text_item("PD CONFIGURATION EEPROM", 270, 100, 1.8, "usb-power/eeprom-heading", True))
    eeprom_x, eeprom_y = 309.88, 152.4
    lines.extend(component_instance(
        sheet_key, "AruviX_USB_Power:PD_EEPROM_24LC512", "U10", "24LC512-I/SN",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", PD_EEPROM_DATASHEET,
        "64-Kbyte I2C EEPROM for TPS25751A patch and application configuration",
        [str(pin) for pin in range(1, 9)], eeprom_x, eeprom_y,
        fields={"Manufacturer": "Microchip", "MPN": "24LC512-I/SN", "I2C address": "0x50"},
    ))
    for pin, net, dx, dy, angle in (
        (1, "GND", -10.16, 2.54, 180), (2, "GND", -10.16, 0, 180),
        (3, "GND", -10.16, -2.54, 180), (4, "GND", 0, -7.62, 90),
        (5, "PD_EEPROM_SDA", 10.16, 2.54, 0), (6, "PD_EEPROM_SCL", 10.16, 0, 0),
        (7, "GND", 10.16, -2.54, 0), (8, "PD_LDO_3V3", 0, 7.62, 270),
    ):
        lines.extend(global_label(net, "bidirectional", eeprom_x + dx, eeprom_y - dy, angle, f"usb-power/u10-pin-{pin}"))

    for reference, net, y in (
        ("R85", "PD_EEPROM_SDA", 198.12),
        ("R86", "PD_EEPROM_SCL", 213.36),
        ("R87", "PD_I2CC_IRQ", 228.6),
    ):
        value = "10k 1%" if reference == "R87" else "2.2k 1%"
        lines.extend(component_instance(
            sheet_key, "Device:R", reference, value, "Resistor_SMD:R_0603_1608Metric", "",
            f"TPS25751A {net} pull-up", ["1", "2"], 309.88, y, 90,
        ))
        lines.extend(global_label("PD_LDO_3V3", "bidirectional", 306.07, y, 180, f"usb-power/{reference}-rail"))
        lines.extend(global_label(net, "bidirectional", 313.69, y, 0, f"usb-power/{reference}-signal"))

    programmer_x, programmer_y = 373.38, 213.36
    lines.extend(component_instance(
        sheet_key, "Connector_Generic:Conn_01x03", "J9", "PD_EEPROM_PROG",
        "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "",
        "TPS25751A EEPROM programming header: SCL, SDA, and GND",
        ["1", "2", "3"], programmer_x, programmer_y,
    ))
    for pin, net, dy in (
        (1, "PD_EEPROM_SCL", 2.54),
        (2, "PD_EEPROM_SDA", 0),
        (3, "GND", -2.54),
    ):
        lines.extend(global_label(
            net, "bidirectional", programmer_x - 5.08, programmer_y + dy, 180,
            f"usb-power/j9-pin-{pin}-{net}",
        ))
    lines.extend(text_item(
        "J9 = SCL / SDA / GND. Apply USB-C power before attaching a 3.3 V I2C programmer; J9 carries no power.",
        20, 252, 1.2, "usb-power/programming-note",
    ))

    lines.extend(component_instance(
        sheet_key, "AruviX_USB_Power:TVS2200DRV", "U11", "TVS2200DRVR",
        "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm", TVS2200_DATASHEET,
        "22 V flat-clamp protection for raw USB-C VBUS", [str(pin) for pin in range(1, 8)], 63.5, 139.7,
        fields={"Manufacturer": "Texas Instruments", "MPN": "TVS2200DRVR"},
    ))
    lines.extend(global_label("USB_VBUS_RAW", "bidirectional", 63.5, 132.08, 270, "usb-power/u11-vbus"))
    lines.extend(global_label("GND", "bidirectional", 63.5, 147.32, 90, "usb-power/u11-ground"))

    capacitors = [
        ("C135", "USB_VBUS_RAW", "4.7uF 25V X7R", "Capacitor_SMD:C_0805_2012Metric", 30.48, 167.64, "TPS25751A VBUS bypass"),
        ("C136", "PD_LDO_3V3", "10uF 6.3V X7R", "Capacitor_SMD:C_0805_2012Metric", 55.88, 167.64, "TPS25751A LDO_3V3 bypass"),
        ("C137", "PD_LDO_1V5", "10uF 4V X7R", "Capacitor_SMD:C_0805_2012Metric", 81.28, 167.64, "TPS25751A LDO_1V5 bypass"),
        ("C138", "USB_C_CC1", "330pF 6.3V C0G", "Capacitor_SMD:C_0402_1005Metric", 106.68, 167.64, "CC1 filter; place at U9"),
        ("C139", "USB_C_CC2", "330pF 6.3V C0G", "Capacitor_SMD:C_0402_1005Metric", 132.08, 167.64, "CC2 filter; place at U9"),
        ("C140", "+5V_PROTECTED", "22uF 25V X7R", "Capacitor_SMD:C_1206_3216Metric", 243.84, 167.64, "PPHV bulk 1/2"),
        ("C141", "+5V_PROTECTED", "22uF 25V X7R", "Capacitor_SMD:C_1206_3216Metric", 269.24, 167.64, "PPHV bulk 2/2"),
        ("C142", "+5V_PROTECTED", "100nF 25V X7R", "Capacitor_SMD:C_0402_1005Metric", 294.64, 167.64, "PPHV high-frequency bypass"),
        ("C143", "PD_LDO_3V3", "100nF 10V X7R", "Capacitor_SMD:C_0402_1005Metric", 335.28, 167.64, "U10 EEPROM bypass"),
    ]
    for reference, net, value, footprint, x, y, description in capacitors:
        lines.extend(component_instance(
            sheet_key, "Device:C", reference, value, footprint, "", description, ["1", "2"], x, y,
        ))
        lines.extend(global_label(net, "bidirectional", x, y - 3.81, 270, f"usb-power/{reference}-rail"))
        lines.extend(global_label("GND", "bidirectional", x, y + 3.81, 90, f"usb-power/{reference}-ground"))

    for reference, net, x, description in (
        ("#FLG20", "USB_VBUS_RAW", 116.84, "external USB-C VBUS source"),
    ):
        lines.extend(component_instance(
            sheet_key, "power:PWR_FLAG", reference, "PWR_FLAG", "", "", description, ["1"], x, 114.3,
        ))
        lines.extend(global_label(net, "bidirectional", x, 114.3, 180, f"usb-power/{reference}-net"))

    lines.extend(text_item(
        "PP5V is intentionally unpowered in this sink-only baseline. The EEPROM image must disable source mode and advertise only 5 V / 3 A before fabrication release.",
        175, 245, 1.3, "usb-power/release-note", True,
    ))
    return lines


def generate_power_sheet(
    rows: list[dict[str, str]], fpga_symbol: str, support_symbols: list[str]
) -> None:
    sheet_key = "power"
    sheet = SHEETS[sheet_key]
    lines = [
        "(kicad_sch",
        "\t(version 20260306)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{stable_uuid("power/root")}")',
        '\t(paper "A2")',
        "\t(title_block",
        '\t\t(title "AruviX Rev-A - Power, Rails, and U1 Power Balls")',
        '\t\t(date "2026-07-10")',
        '\t\t(rev "0.2-buck-tree")',
        '\t\t(company "AruviX Platform")',
        '\t\t(comment 1 "TPS62A03A forced-PWM 3 A bucks from +5V_PROTECTED")',
        '\t\t(comment 2 "3.3 V starts first; PG_3V3 releases 1.2 V and 2.5 V enables")',
        '\t\t(comment 3 "Digital decoupling captured; DCU filters and population options remain")',
        '\t\t(comment 4 "NOT FOR FABRICATION")',
        "\t)",
        "\t(lib_symbols",
        fpga_symbol,
        *support_symbols,
        "\t)",
    ]
    lines.extend(text_item("POWER, RAILS, AND U1 POWER BALLS", 20, 20, 3.0, "power/heading", True))
    lines.extend(
        text_item(
            "- Input interface is +5V_PROTECTED; USB-C current qualification is captured separately.\n"
            "- U2 generates +3V3 first; its open-drain PG drives SEQ_EN.\n"
            "- U3 and U4 generate +1V2 and +2V5 after +3V3 is valid.\n"
            "- All three regulators use 1 uH shielded inductors and 2 x 22 uF output capacitance.\n"
            "- CFF footprints are DNP pending loop/phase-margin review.\n"
            "- Final current sign-off requires the Lattice Power Calculator.",
            20,
            62,
            1.4,
            "power/notes",
        )
    )

    rails = [
        {
            "key": "3v3", "row": 106.68, "u": "U2", "l": "L1",
            "cin": "C1", "cout1": "C2", "cout2": "C3", "cff": "C10",
            "rtop": "R1", "rbot": "R2", "rtop_value": "453k 1%",
            "cff_value": "10pF DNP", "net": "+3V3", "tp": "TP2", "flag": "#FLG03",
        },
        {
            "key": "1v2", "row": 200.66, "u": "U3", "l": "L2",
            "cin": "C4", "cout1": "C5", "cout2": "C6", "cff": "C11",
            "rtop": "R3", "rbot": "R4", "rtop_value": "100k 1%",
            "cff_value": "22pF DNP", "net": "+1V2", "tp": "TP3", "flag": "#FLG04",
        },
        {
            "key": "2v5", "row": 294.64, "u": "U4", "l": "L3",
            "cin": "C7", "cout1": "C8", "cout2": "C9", "cff": "C12",
            "rtop": "R5", "rbot": "R6", "rtop_value": "316k 1%",
            "cff_value": "12pF DNP", "net": "+2V5", "tp": "TP4", "flag": "#FLG05",
        },
    ]

    tps_footprint = "Package_TO_SOT_SMD:SOT-563"
    cap_footprint = "Capacitor_SMD:C_0805_2012Metric"
    cff_footprint = "Capacitor_SMD:C_0603_1608Metric"
    resistor_footprint = "Resistor_SMD:R_0603_1608Metric"
    inductor_footprint = "Inductor_SMD:L_Coilcraft_XxL4020"
    testpoint_footprint = "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"
    input_label_x = 60.96
    input_tp_x = 64.77
    input_cap_x = 80.01
    en_branch_x = 105.41
    regulator_x = 120.65
    regulator_left_x = 113.03
    regulator_right_x = 128.27
    inductor_x = 144.78
    inductor_left_x = 140.97
    inductor_right_x = 148.59
    output_cap_x = (160.02, 175.26)
    feedback_x = 190.5
    feedback_elbow_x = 184.15
    cff_x = 203.2
    output_tp_x = 215.9
    output_label_x = 226.06

    for rail in rails:
        key = rail["key"]
        y = rail["row"]
        vin_y = y - 2.54
        fb_y = y + 5.08
        gnd_y = y + 12.7
        lines.extend(text_item(f'{rail["net"]} / 3 A', 55, y - 20, 1.8, f"power/{key}/title", True))
        lines.extend(
            component_instance(
                sheet_key, f"AruviX_Power:{TPS_PART}", rail["u"], TPS_PART,
                tps_footprint, TPS_DATASHEET,
                "3 A forced-PWM synchronous buck converter", ["1", "2", "3", "4", "5", "6"],
                regulator_x, y, fields={"Manufacturer": "Texas Instruments", "MPN": TPS_MPN},
            )
        )
        lines.extend(
            component_instance(
                sheet_key, "Device:L", rail["l"], "XGL4020-102MEC 1uH",
                inductor_footprint,
                "https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xgl/xgl4020/xgl4020-102/",
                "1 uH shielded power inductor", ["1", "2"], inductor_x, vin_y, 270,
                fields={"Manufacturer": "Coilcraft", "MPN": "XGL4020-102MEC"},
            )
        )
        for reference, x, value, footprint, dnp, fields in (
            (rail["cin"], input_cap_x, "4.7uF 10V X7R", cap_footprint, False,
             {"Manufacturer": "Murata", "MPN": INPUT_CAP_MPN}),
            (rail["cout1"], output_cap_x[0], "22uF 10V X7R", cap_footprint, False,
             {"Manufacturer": "Murata", "MPN": OUTPUT_CAP_MPN}),
            (rail["cout2"], output_cap_x[1], "22uF 10V X7R", cap_footprint, False,
             {"Manufacturer": "Murata", "MPN": OUTPUT_CAP_MPN}),
            (rail["cff"], cff_x, rail["cff_value"], cff_footprint, True, {}),
        ):
            lines.extend(
                component_instance(
                    sheet_key, "Device:C", reference, value, footprint, "",
                    "Ceramic capacitor", ["1", "2"], x, y + 1.27, dnp=dnp,
                    fields=fields,
                )
            )
        lines.extend(
            component_instance(
                sheet_key, "Device:R", rail["rtop"], rail["rtop_value"],
                resistor_footprint, "", "Feedback upper resistor", ["1", "2"],
                feedback_x, y + 1.27,
            )
        )
        lines.extend(
            component_instance(
                sheet_key, "Device:R", rail["rbot"], "100k 1%",
                resistor_footprint, "", "Feedback lower resistor", ["1", "2"],
                feedback_x, y + 8.89,
            )
        )
        lines.extend(
            component_instance(
                sheet_key, "Connector:TestPoint", rail["tp"], rail["net"],
                testpoint_footprint, "", "Rail test point", ["1"], output_tp_x, vin_y,
            )
        )
        lines.extend(
            component_instance(
                sheet_key, "power:PWR_FLAG", rail["flag"], "PWR_FLAG", "", "",
                f'ERC source marker for {rail["net"]}', ["1"], 220.98, vin_y,
            )
        )

        lines.extend(global_label("+5V_PROTECTED", "input", input_label_x, vin_y, 180, f"power/{key}/vin-label"))
        lines.extend(wire(input_label_x, vin_y, regulator_left_x, vin_y, f"power/{key}/vin"))
        lines.extend(wire(input_cap_x, y + 5.08, input_cap_x, gnd_y, f"power/{key}/cin-ground"))
        lines.extend(wire(regulator_x, y + 7.62, regulator_x, gnd_y, f"power/{key}/u-ground"))
        lines.extend(wire(regulator_right_x, vin_y, inductor_left_x, vin_y, f"power/{key}/sw-to-l"))
        lines.extend(wire(inductor_right_x, vin_y, output_label_x, vin_y, f"power/{key}/output"))
        for x in output_cap_x:
            lines.extend(wire(x, y + 5.08, x, gnd_y, f"power/{key}/cout-ground-{x}"))
        lines.extend(wire(feedback_x, fb_y, feedback_elbow_x, fb_y, f"power/{key}/fb-bottom"))
        lines.extend(wire(feedback_elbow_x, fb_y, feedback_elbow_x, y, f"power/{key}/fb-vertical"))
        lines.extend(wire(feedback_elbow_x, y, regulator_right_x, y, f"power/{key}/fb-to-u"))
        lines.extend(wire(cff_x, y + 5.08, feedback_x, y + 5.08, f"power/{key}/cff-bottom"))
        lines.extend(wire(cff_x, y - 2.54, feedback_x, y - 2.54, f"power/{key}/cff-top"))
        lines.extend(wire(input_label_x, gnd_y, feedback_x, gnd_y, f"power/{key}/ground-bus"))
        lines.extend(global_label("GND", "bidirectional", input_label_x, gnd_y, 180, f"power/{key}/gnd-label"))
        lines.extend(global_label(rail["net"], "output", output_label_x, vin_y, 0, f"power/{key}/vout-label"))
        for x, branch in (
            (input_cap_x, "cin"),
            (regulator_x, "regulator-ground"),
            (output_cap_x[0], "cout1"),
            (output_cap_x[1], "cout2"),
            (feedback_x, "feedback-lower"),
        ):
            lines.extend(junction(x, gnd_y, f"power/{key}/{branch}-ground-junction"))
        for x, branch in (
            (input_cap_x, "cin"),
            (output_cap_x[0], "cout1"),
            (output_cap_x[1], "cout2"),
            (feedback_x, "feedback-top"),
            (cff_x, "cff-top"),
            (output_tp_x, "testpoint"),
            (220.98, "power-flag"),
        ):
            lines.extend(junction(x, vin_y, f"power/{key}/{branch}-rail-junction"))
        lines.extend(junction(feedback_x, fb_y, f"power/{key}/feedback-junction"))

        if key == "3v3":
            lines.extend(wire(en_branch_x, vin_y, en_branch_x, y, "power/3v3/en-vertical"))
            lines.extend(wire(en_branch_x, y, regulator_left_x, y, "power/3v3/en-to-u"))
            lines.extend(junction(en_branch_x, vin_y, "power/3v3/en-junction"))
            lines.extend(local_label("SEQ_EN", regulator_right_x, y + 2.54, 0, "power/3v3/seq-label"))
            lines.extend(junction(input_tp_x, vin_y, "power/3v3/input-testpoint-junction"))
        else:
            lines.extend(local_label("SEQ_EN", regulator_left_x, y, 180, f"power/{key}/seq-label"))
            lines.extend(no_connect(regulator_right_x, y + 2.54, f"power/{key}/pg-nc"))

    lines.extend(
        component_instance(
            sheet_key, "Device:R", "R7", "100k 1%", resistor_footprint, "",
            "3.3 V power-good pull-up", ["1", "2"], 250.19, 105.41,
        )
    )
    lines.extend(global_label("+5V_PROTECTED", "input", 250.19, 101.6, 270, "power/seq/vin"))
    lines.extend(local_label("SEQ_EN", 250.19, 109.22, 0, "power/seq/label"))
    lines.extend(
        component_instance(
            sheet_key, "Connector:TestPoint", "TP5", "SEQ_EN",
            testpoint_footprint, "", "Power-sequencing test point", ["1"], 265.43, 109.22,
        )
    )
    lines.extend(wire(250.19, 109.22, 265.43, 109.22, "power/seq/testpoint"))
    lines.extend(
        component_instance(
            sheet_key, "Connector:TestPoint", "TP1", "+5V_PROTECTED",
            testpoint_footprint, "", "Protected 5 V input test point", ["1"], input_tp_x, 104.14,
        )
    )
    lines.extend(
        component_instance(
            sheet_key, "power:PWR_FLAG", "#FLG02", "PWR_FLAG", "", "",
            "ERC ground source marker", ["1"], 69.85, 119.38,
        )
    )
    lines.extend(junction(69.85, 119.38, "power/ground-power-flag-junction"))

    lines.extend(symbol_instance(rows, sheet_key, 12, 393.7, 210.82))
    lines.extend(fpga_power_connections(rows, sheet_key, 12, 393.7, 210.82))
    lines.extend(fpga_decoupling(rows, sheet_key))
    lines.extend(["\t(embedded_fonts no)", ")", ""])
    (ROOT / sheet["filename"]).write_text("\n".join(lines), encoding="ascii")


def generate_sheet(sheet_key: str, rows: list[dict[str, str]], fpga_symbol: str) -> None:
    sheet = SHEETS[sheet_key]
    root_uuid = stable_uuid(f"{sheet_key}/root")
    lines = [
        "(kicad_sch",
        "\t(version 20260306)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{root_uuid}")',
        f'\t(paper "{sheet["paper"]}")',
        "\t(title_block",
        f'\t\t(title "AruviX Rev-A - {sheet["title"]}")',
        '\t\t(date "2026-07-10")',
        '\t\t(rev "0.1-device-placement")',
        '\t\t(company "AruviX Platform")',
        '\t\t(comment 1 "Generated FPGA units; subsystem capture in progress")',
        '\t\t(comment 2 "Use pinout/u1-ball-map.csv as the package-ball authority")',
        '\t\t(comment 3 "Cross-check every connection against the final LPF")',
        '\t\t(comment 4 "NOT FOR FABRICATION")',
        "\t)",
    ]
    sheet_symbols: list[str] = [fpga_symbol] if sheet["units"] else []
    if sheet_key in {"serdes_sfp", "sfp", "clocks", "config_debug", "debug_bridge", "usb_power", "io_connectors"}:
        sheet_symbols.extend([
            embedded_symbol(DEVICE_SYMBOLS, "R", "Device:R"),
            embedded_symbol(DEVICE_SYMBOLS, "C", "Device:C"),
            embedded_symbol(DEVICE_SYMBOLS, "FerriteBead", "Device:FerriteBead"),
            embedded_symbol(POWER_KICAD_SYMBOLS, "PWR_FLAG", "power:PWR_FLAG"),
        ])
    if sheet_key == "sfp":
        sheet_symbols.append(embedded_symbol(OPTICAL_SYMBOLS, "SFP+", "Interface_Optical:SFP+"))
    elif sheet_key == "clocks":
        sheet_symbols.extend([
            embedded_symbol(OSCILLATOR_SYMBOLS, "SiT9365xx-xBx-xxN", "Oscillator:SiT9365xx-xBx-xxN"),
            embedded_symbol(OSCILLATOR_SYMBOLS, "ASDMB-xxxMHz", "Oscillator:ASDMB-xxxMHz"),
        ])
    elif sheet_key == "config_debug":
        sheet_symbols.extend([
            embedded_symbol(FLASH_SYMBOLS, "W25Q32JVSS", "Memory_Flash:W25Q32JVSS"),
            embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_02x05_Odd_Even", "Connector_Generic:Conn_02x05_Odd_Even"),
            embedded_symbol(SWITCH_SYMBOLS, "SW_Push", "Switch:SW_Push"),
        ])
    elif sheet_key == "debug_bridge":
        sheet_symbols.extend([
            embedded_symbol(USB_SYMBOLS, "FT2232HL", "Interface_USB:FT2232HL"),
            embedded_symbol(EEPROM_SYMBOLS, "93LCxxA", "Memory_EEPROM:93LCxxA"),
            embedded_symbol(DEVICE_SYMBOLS, "Crystal_GND24", "Device:Crystal_GND24"),
            embedded_symbol(CONNECTOR_SYMBOLS, "USB_C_Receptacle_USB2.0_16P", "Connector:USB_C_Receptacle_USB2.0_16P"),
            embedded_symbol(PROTECTION_SYMBOLS, "USBLC6-2P6", "Power_Protection:USBLC6-2P6"),
        ])
    elif sheet_key == "usb_power":
        sheet_symbols.extend([
            embedded_symbol(USB_POWER_SYMBOL, "TPS25751AD", "AruviX_USB_Power:TPS25751AD"),
            embedded_symbol(USB_POWER_SYMBOL, "PD_EEPROM_24LC512", "AruviX_USB_Power:PD_EEPROM_24LC512"),
            embedded_symbol(USB_POWER_SYMBOL, "TVS2200DRV", "AruviX_USB_Power:TVS2200DRV"),
            embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_01x03", "Connector_Generic:Conn_01x03"),
        ])
    elif sheet_key == "io_connectors":
        sheet_symbols.extend([
            embedded_symbol(CONNECTOR_SYMBOLS, "HDMI_A", "Connector:HDMI_A"),
            embedded_symbol(CONNECTOR_SYMBOLS, "Micro_SD_Card_Det1", "Connector:Micro_SD_Card_Det1"),
            embedded_symbol(CONNECTOR_SYMBOLS, "USB_A", "Connector:USB_A"),
            embedded_symbol(GENERIC_CONNECTOR_SYMBOLS, "Conn_02x06_Top_Bottom", "Connector_Generic:Conn_02x06_Top_Bottom"),
            embedded_symbol(DEVICE_SYMBOLS, "D_TVS", "Device:D_TVS"),
            embedded_symbol(DEVICE_SYMBOLS, "LED", "Device:LED"),
            embedded_symbol(DEVICE_SYMBOLS, "Fuse", "Device:Fuse"),
            embedded_symbol(SWITCH_SYMBOLS, "SW_Push", "Switch:SW_Push"),
        ])
    if sheet_symbols:
        lines.extend(["\t(lib_symbols", *sheet_symbols, "\t)"])
    else:
        lines.append("\t(lib_symbols)")
    lines.extend(text_item(sheet["title"].upper(), 20, 20, 3.0, f"{sheet_key}/heading", True))
    notes = "\n".join(f"- {note}" for note in sheet["notes"])
    lines.extend(text_item(notes, 20, 55, 1.4, f"{sheet_key}/notes"))
    for unit, x, y in sheet["units"]:
        lines.extend(symbol_instance(rows, sheet_key, unit, x, y))
        lines.extend(fpga_power_connections(rows, sheet_key, unit, x, y))
        lines.extend(fpga_signal_connections(rows, sheet_key, unit, x, y))
    if sheet_key == "serdes_sfp":
        lines.extend(serdes_power_filters(sheet_key))
    elif sheet_key == "sfp":
        lines.extend(sfp_interface(sheet_key))
    elif sheet_key == "clocks":
        lines.extend(serdes_reference_clock(sheet_key))
    elif sheet_key == "config_debug":
        lines.extend(configuration_and_jtag(sheet_key))
    elif sheet_key == "debug_bridge":
        lines.extend(ft2232_debug_bridge(sheet_key))
    elif sheet_key == "usb_power":
        lines.extend(usb_c_pd_power_input(sheet_key))
    elif sheet_key == "io_connectors":
        lines.extend(hdmi_video_output(sheet_key))
        lines.extend(microsd_spi(sheet_key))
        lines.extend(ps2_keyboard_port(sheet_key))
        lines.extend(local_user_interface(sheet_key))
        lines.extend(pmod_expansion(sheet_key))
    lines.extend(["\t(embedded_fonts no)", ")", ""])
    (ROOT / sheet["filename"]).write_text("\n".join(lines), encoding="ascii")


def main() -> None:
    rows = read_rows()
    if len(rows) != 554:
        raise ValueError(f"expected 554 FPGA balls, found {len(rows)}")
    ensure_additional_root_sheets()
    generate_power_symbol_library()
    generate_usb_power_symbol_library()
    fpga_symbol = embedded_symbol(SYMBOL, PART, f"AruviX_ECP5:{PART}")
    support_symbols = [
        embedded_symbol(POWER_SYMBOL, TPS_PART, f"AruviX_Power:{TPS_PART}"),
        embedded_symbol(DEVICE_SYMBOLS, "R", "Device:R"),
        embedded_symbol(DEVICE_SYMBOLS, "C", "Device:C"),
        embedded_symbol(DEVICE_SYMBOLS, "L", "Device:L"),
        embedded_symbol(CONNECTOR_SYMBOLS, "TestPoint", "Connector:TestPoint"),
        embedded_symbol(POWER_KICAD_SYMBOLS, "PWR_FLAG", "power:PWR_FLAG"),
    ]
    placed_units = []
    for sheet_key in SHEETS:
        if sheet_key == "power":
            generate_power_sheet(rows, fpga_symbol, support_symbols)
        else:
            generate_sheet(sheet_key, rows, fpga_symbol)
        placed_units.extend(unit for unit, _, _ in SHEETS[sheet_key]["units"])
    if sorted(placed_units) != list(range(1, 13)):
        raise ValueError(f"U1 unit coverage mismatch: {sorted(placed_units)}")
    print(f"PASS: generated {len(SHEETS)} hierarchical sheets with U1 units 1-12 placed exactly once")


if __name__ == "__main__":
    main()
