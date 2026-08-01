#!/usr/bin/env python3
"""Generate and validate the LFCPNX-100 BBG484 ECAD baseline."""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
import tempfile
import uuid
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "lfcpnx-100-bbg484-pins.csv"
ASSIGNMENTS = ROOT / "pinout" / "assignments.csv"
BALL_MAP = ROOT / "pinout" / "u1-ball-map.csv"
PDC = ROOT / "pinout" / "aruvix-certuspro-nx.pdc"
SDC = ROOT / "pinout" / "aruvix-certuspro-nx.sdc"
SYMBOL = ROOT / "AruviX_CPNX.kicad_sym"
FOOTPRINT = (
    ROOT
    / "AruviX_CPNX.pretty"
    / "Lattice_BBG484_19x19mm_Layout22x22_P0.8mm.kicad_mod"
)
SCHEMATIC = ROOT / "aruvix-certuspro-nx.kicad_sch"
BOARD_TOP = ROOT.parents[1] / "fpga" / "board_top.v"
ROWS = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M", "N", "P", "R", "T", "U", "V", "W", "Y", "AA", "AB"]
UNIT_NAMES = {
    1: "BANK 0 / CONFIG",
    2: "BANK 1 / JTAG",
    3: "BANK 2",
    4: "BANK 3 HP",
    5: "BANK 4 HP",
    6: "BANK 5 HP",
    7: "BANK 6",
    8: "BANK 7",
    9: "ADC",
    10: "SERDES",
    11: "POWER / GROUND",
}
EXPECTED_BALLS = {f"{row}{column}" for row in ROWS for column in range(1, 23)}
WIDE_BANKS = {"0", "1", "2", "6", "7"}
HIGH_PERFORMANCE_BANKS = {"3", "4", "5"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def normalize_vendor_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        lines = handle.readlines()[10:]
    vendor_rows = list(csv.DictReader(lines))
    rows = []
    for row in vendor_rows:
        ball = row.get("BBG484", "").strip()
        if not ball or ball == "-":
            continue
        rows.append(
            {
                "Ball": ball,
                "Function": row["Pin/Ball Funcion"].strip(),
                "Bank": row["BANK"].strip(),
                "Dual Function": row[" Dual Function"].strip(),
                "LVDS": row["LVDS"].strip(),
                "High Speed": row["HIGHSPEED"].strip(),
                "DQS": row["DQS"].strip(),
            }
        )
    validate_source(rows)
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    write_csv(SOURCE, rows, list(rows[0]))
    return rows


def validate_source(rows: list[dict[str, str]]) -> None:
    balls = [row["Ball"] for row in rows]
    if len(rows) != 484:
        raise ValueError(f"expected 484 BBG484 rows, found {len(rows)}")
    duplicates = [ball for ball, count in Counter(balls).items() if count != 1]
    if duplicates:
        raise ValueError(f"duplicate balls: {duplicates}")
    missing = sorted(EXPECTED_BALLS - set(balls))
    extra = sorted(set(balls) - EXPECTED_BALLS)
    if missing or extra:
        raise ValueError(f"invalid 22x22 grid; missing={missing}, extra={extra}")


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="ascii") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def unit_for(row: dict[str, str]) -> int:
    bank = row["Bank"]
    if bank in {str(value) for value in range(8)}:
        return int(bank) + 1
    if bank == "70":
        return 9
    if bank in {"80", "81", "83"}:
        return 10
    return 11


def pin_name(row: dict[str, str]) -> str:
    primary = row["Function"].replace(" ", "_")
    dual = row["Dual Function"].replace(" ", "_")
    return primary if not dual or dual == "-" else f"{primary}/{dual}"


def pin_type(row: dict[str, str]) -> str:
    name = row["Function"]
    if name.startswith("VCC") or name.startswith("VSS"):
        return "W"
    if name.startswith("ADC_") or "RXD" in name or "REFCLK" in name or name.endswith("REXT") or name.endswith("REFRET"):
        return "I"
    if "TXD" in name:
        return "O"
    if name == "JTAG_EN":
        return "I"
    return "B"


def generate_legacy_symbol(rows: list[dict[str, str]], path: Path) -> None:
    lines = [
        "EESchema-LIBRARY Version 2.4",
        "#encoding utf-8",
        "#",
        "# LFCPNX-100-9BBG484C",
        "#",
        "DEF LFCPNX-100-9BBG484C U 0 20 Y Y 11 F N",
        'F0 "U" 0 200 60 H V C CNN',
        'F1 "LFCPNX-100-9BBG484C" 0 100 60 H V C CNN',
        'F2 "AruviX_CPNX:Lattice_BBG484_19x19mm_Layout22x22_P0.8mm" 0 0 50 H I C CNN',
        'F3 "https://www.latticesemi.com/view_document?document_id=53126" 0 0 50 H I C CNN',
        "$FPLIST",
        " Lattice_BBG484*",
        "$ENDFPLIST",
        "DRAW",
    ]
    for unit in range(1, 12):
        pins = sorted(
            (row for row in rows if unit_for(row) == unit),
            key=lambda row: (ROWS.index(re.match(r"[A-Z]+", row["Ball"]).group()), int(re.search(r"\d+", row["Ball"]).group())),
        )
        per_side = (len(pins) + 1) // 2
        half_height = max(900, per_side * 55 + 250)
        lines.append(f"S -1250 {half_height} 1250 {-half_height} {unit} 1 10 f")
        lines.append(f'T 0 {half_height - 120} 0 60 0 {unit} 1 "{UNIT_NAMES[unit]}" Normal 0 C C')
        for index, row in enumerate(pins):
            if index < per_side:
                x, orientation = -1550, "R"
                y = half_height - 250 - index * 110
            else:
                x, orientation = 1550, "L"
                y = half_height - 250 - (index - per_side) * 110
            lines.append(
                f'X {pin_name(row)} {row["Ball"]} {x} {y} 300 {orientation} 35 35 {unit} 1 {pin_type(row)}'
            )
    lines.extend(["ENDDRAW", "ENDDEF", "#", "#End Library", ""])
    path.write_text("\n".join(lines), encoding="ascii")


def generate_footprint(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '(footprint "Lattice_BBG484_19x19mm_Layout22x22_P0.8mm"',
        '  (version 20240108)',
        '  (generator "aruvix-generate-device")',
        '  (layer "F.Cu")',
        '  (descr "Lattice CertusPro-NX BBG484 option 2; 19x19 mm; 22x22; 0.8 mm pitch; SMD land pattern")',
        '  (tags "Lattice CertusPro-NX BBG484 BGA 0.8mm")',
        '  (attr smd)',
        '  (fp_text reference "REF**" (at 0 -10.4 0) (layer "F.SilkS")',
        '    (effects (font (size 1 1) (thickness 0.15))))',
        '  (fp_text value "LFCPNX-100-9BBG484C" (at 0 10.4 0) (layer "F.Fab")',
        '    (effects (font (size 1 1) (thickness 0.15))))',
        '  (fp_rect (start -9.65 -9.65) (end 9.65 9.65)',
        '    (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS"))',
        '  (fp_rect (start -9.5 -9.5) (end 9.5 9.5)',
        '    (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
        '  (fp_rect (start -10 -10) (end 10 10)',
        '    (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
        '  (fp_poly (pts (xy -9.5 -9.5) (xy -8.3 -9.5) (xy -9.5 -8.3))',
        '    (stroke (width 0.1) (type default)) (fill solid) (layer "F.Fab"))',
        '  (fp_circle (center -9.3 -9.3) (end -9.0 -9.3)',
        '    (stroke (width 0.15) (type default)) (fill none) (layer "F.SilkS"))',
    ]
    for row_index, row_name in enumerate(ROWS):
        y = (row_index - 10.5) * 0.8
        for column in range(1, 23):
            x = (column - 11.5) * 0.8
            shape = "circle" if row_name == "A" and column == 1 else "roundrect"
            suffix = " (roundrect_rratio 0.25)" if shape == "roundrect" else ""
            lines.append(
                f'  (pad "{row_name}{column}" smd {shape} (at {x:.3f} {y:.3f}) (size 0.45 0.45)'
                f' (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin -0.025)'
                f' (solder_paste_margin -0.025){suffix})'
            )
    lines.extend([")", ""])
    path.write_text("\n".join(lines), encoding="ascii")


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"aruvix-certuspro-nx/{name}"))


def schematic_text(text: str, x: float, y: float, size: float, name: str, bold: bool = False) -> list[str]:
    bold_line = "\n\t\t\t\t(bold yes)" if bold else ""
    return [
        f'\t(text "{text}"',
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


def generate_native_schematic(rows: list[dict[str, str]], path: Path) -> None:
    root_uuid = stable_uuid("schematic-root")
    lines = [
        "(kicad_sch",
        "\t(version 20260306)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{root_uuid}")',
        '\t(paper "A3")',
        "\t(title_block",
        '\t\t(title "AruviX CertusPro-NX FPGA Device Review")',
        '\t\t(date "2026-07-10")',
        '\t\t(rev "0.1-device-capture")',
        '\t\t(company "AruviX Platform")',
        '\t\t(comment 1 "Generated from Lattice FPGA-SC-02022")',
        '\t\t(comment 2 "Open AruviX_CPNX.kicad_sym to inspect all pins")',
        '\t\t(comment 3 "Subsystem wiring not captured")',
        '\t\t(comment 4 "NOT FOR FABRICATION")',
        "\t)",
        "\t(lib_symbols)",
    ]
    lines.extend(schematic_text("DEVICE REVIEW COVER - NOT FOR FABRICATION", 20, 25, 3.5, "heading", True))
    lines.extend(schematic_text("LFCPNX-100-9BBG484C", 20, 35, 3.0, "opn", True))
    lines.extend(
        schematic_text(
            "The generated symbol contains 11 units and exactly 484 pins. Open the local symbol library in KiCad's Symbol Editor for ball-by-ball review.",
            20,
            45,
            1.5,
            "instructions",
        )
    )
    for unit in range(1, 12):
        count = sum(unit_for(row) == unit for row in rows)
        column = 0 if unit <= 6 else 1
        row_number = unit - 1 if unit <= 6 else unit - 7
        x = 25 + column * 120
        y = 65 + row_number * 28
        lines.extend(schematic_text(f"UNIT {unit}: {UNIT_NAMES[unit]}", x, y, 1.8, f"unit-{unit}-name", True))
        lines.extend(schematic_text(f"{count} balls", x, y + 7, 1.4, f"unit-{unit}-count"))
    lines.extend(
        [
            "\t(sheet_instances",
            '\t\t(path "/"',
            '\t\t\t(page "1")',
            "\t\t)",
            "\t)",
            "\t(embedded_fonts no)",
            ")",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="ascii")


def generate_kicad_assets(rows: list[dict[str, str]]) -> None:
    generate_footprint(FOOTPRINT)
    kicad = shutil.which("kicad-cli")
    if not kicad:
        mac_path = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
        if mac_path.exists():
            kicad = str(mac_path)
    if not kicad:
        raise RuntimeError("kicad-cli is required to convert and validate the generated legacy symbol")

    with tempfile.TemporaryDirectory(prefix="aruvix-cpnx-") as tmp_name:
        tmp = Path(tmp_name)
        legacy_symbol = tmp / "AruviX_CPNX.lib"
        converted_symbol = tmp / "AruviX_CPNX.kicad_sym"
        generate_legacy_symbol(rows, legacy_symbol)
        subprocess.run([kicad, "sym", "upgrade", "-o", str(converted_symbol), str(legacy_symbol)], check=True)
        shutil.copy2(converted_symbol, SYMBOL)
        generate_native_schematic(rows, SCHEMATIC)
        subprocess.run(
            [kicad, "sch", "export", "pdf", "-o", str(tmp / "device-review.pdf"), str(SCHEMATIC)],
            check=True,
        )


def validate_assignments(rows: list[dict[str, str]], assignments: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    by_ball = {row["Ball"]: row for row in rows}
    used = Counter(row["Ball"] for row in assignments)
    duplicates = [ball for ball, count in used.items() if count != 1]
    if duplicates:
        raise ValueError(f"duplicate assigned balls: {duplicates}")
    for assignment in assignments:
        ball = assignment["Ball"]
        if ball not in by_ball:
            raise ValueError(f"assignment {assignment['Net']} uses unknown ball {ball}")
        bank = by_ball[ball]["Bank"]
        io_standard = assignment["IOStandard"]
        if io_standard == "LVCMOS33" and bank not in WIDE_BANKS:
            raise ValueError(f"{assignment['Net']} uses LVCMOS33 in incompatible bank {bank}")
        function = by_ball[ball]["Function"]
        if function.startswith("VCC") or function.startswith("VSS"):
            raise ValueError(f"{assignment['Net']} is assigned to power ball {ball}/{function}")
    expected_dual = {
        "CFG_MCLK": "MCLK",
        "CFG_MCS_N": "MCSN",
        "CFG_MOSI": "MOSI",
        "CFG_MISO": "MISO",
        "CFG_PROGRAM_N": "PROGRAMN",
        "CFG_INIT_N": "INITN",
        "CFG_DONE": "DONE",
        "JTAG_TCK": "TCK",
        "JTAG_TMS": "TMS",
        "JTAG_TDI": "TDI",
        "JTAG_TDO": "TDO",
        "JTAG_EN": "JTAG_EN",
    }
    for net, token in expected_dual.items():
        assignment = next(row for row in assignments if row["Net"] == net)
        pin = by_ball[assignment["Ball"]]
        functions = f"{pin['Function']}/{pin['Dual Function']}"
        if token not in functions:
            raise ValueError(f"{net} expected {token}, found {functions}")
    for index in range(4):
        p = next(row for row in assignments if row["HdlPort"] == f"gpdi_dp[{index}]")
        n = next(row for row in assignments if row["HdlPort"] == f"gpdi_dn[{index}]")
        p_func = by_ball[p["Ball"]]["Function"]
        n_func = by_ball[n["Ball"]]["Function"]
        if not p_func.endswith("A") or not n_func.endswith("B") or p_func[:-1] != n_func[:-1]:
            raise ValueError(f"HDMI pair {index} is not an A/B PIO pair: {p_func}/{n_func}")
    return by_ball


def board_top_ports(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    module_match = re.search(r"module\s+board_top\b.*?\)\s*\((.*?)\);", text, flags=re.DOTALL)
    if not module_match:
        raise ValueError(f"cannot find board_top port list in {path}")
    ports: set[str] = set()
    declaration = re.compile(
        r"\b(?:input|output|inout)\s+wire\s*(?:\[(\d+)\s*:\s*(\d+)\])?\s*([A-Za-z_][A-Za-z0-9_]*)"
    )
    for match in declaration.finditer(module_match.group(1)):
        msb, lsb, name = match.groups()
        if msb is None:
            ports.add(name)
            continue
        low, high = sorted((int(msb), int(lsb)))
        ports.update(f"{name}[{index}]" for index in range(low, high + 1))
    return ports


def validate_active_ports(assignments: list[dict[str, str]]) -> None:
    hdl_ports = board_top_ports(BOARD_TOP)
    active_ports = {row["HdlPort"] for row in assignments if row["Status"] == "active"}
    missing = sorted(active_ports - hdl_ports)
    unconstrained = sorted(hdl_ports - active_ports)
    if missing or unconstrained:
        raise ValueError(
            f"PDC/board_top port mismatch; missing in HDL={missing}, unconstrained HDL ports={unconstrained}"
        )


def disposition(row: dict[str, str], assignment: dict[str, str] | None) -> tuple[str, str]:
    if assignment:
        return assignment["Net"], assignment["Status"].upper()
    name = row["Function"]
    if name in {"VSS", "VSSSDQ", "VSSADC"}:
        return "GND", "CONNECT"
    if name in {"VCC", "VCCECLK"}:
        return "VCC_1V0", "CONNECT"
    if name == "VCCAUX":
        return "VCCAUX_1V8_FILTERED", "CONNECT"
    if name == "VCCAUXA":
        return "VCCAUXA_1V8_FILTERED", "CONNECT"
    if name.startswith("VCCAUXH"):
        return f"{name}_1V8_FILTERED", "CONNECT"
    if name.startswith("VCCIO"):
        bank = name.removeprefix("VCCIO")
        return ("VCC_3V3" if bank in WIDE_BANKS else "VCC_1V8"), "CONNECT"
    if name == "VCCADC18":
        return "NC_UNUSED_ADC", "LEAVE OPEN"
    if name.startswith(("ADC_REFP", "ADC_DP", "ADC_DN")):
        return "GND_UNUSED_ADC", "CONNECT"
    if name.startswith(("VCCSD", "VCCPLLSD", "VCCAUXSDQ")):
        return "NC_UNUSED_SERDES", "LEAVE OPEN"
    if re.match(r"SD\d_TXD[PN]", name):
        return "NC_UNUSED_SERDES_TX", "LEAVE OPEN"
    if name.startswith("SD") and any(token in name for token in ("RXD", "REFCLK", "REFRET", "REXT")):
        return "GND_UNUSED_SERDES", "CONNECT"
    return "RESERVED_NC", "NO CONNECT IN REV A"


def generate_ball_map(rows: list[dict[str, str]], assignments: list[dict[str, str]]) -> None:
    assigned = {row["Ball"]: row for row in assignments}
    output = []
    for row in sorted(rows, key=lambda item: (ROWS.index(re.match(r"[A-Z]+", item["Ball"]).group()), int(re.search(r"\d+", item["Ball"]).group()))):
        net, treatment = disposition(row, assigned.get(row["Ball"]))
        output.append(
            {
                "Ball": row["Ball"],
                "Function": row["Function"],
                "Bank": row["Bank"],
                "Dual Function": row["Dual Function"],
                "Board Net": net,
                "Treatment": treatment,
            }
        )
    write_csv(BALL_MAP, output, list(output[0]))


def generate_constraints(assignments: list[dict[str, str]]) -> None:
    active = [row for row in assignments if row["Status"] == "active"]
    lines = [
        "# Generated from pinout/assignments.csv. Do not edit by hand.",
        "# Target: LFCPNX-100-9BBG484C",
        "",
    ]
    for row in active:
        port = row["HdlPort"]
        attrs = f"IO_TYPE={row['IOStandard']}"
        if row["Direction"] == "output":
            attrs += " DRIVE=4"
        lines.append(f"ldc_set_location -site {{{row['Ball']}}} [get_ports {{{port}}}]")
        lines.append(f"ldc_set_port -iobuf {{{attrs}}} [get_ports {{{port}}}]")
    PDC.write_text("\n".join(lines) + "\n", encoding="ascii")
    SDC.write_text(
        "# Primary clock constraint for the AruviX CertusPro-NX top.\n"
        "create_clock -name clk_25mhz -period 40.000 [get_ports {clk_25mhz}]\n",
        encoding="ascii",
    )


def validate_generated(rows: list[dict[str, str]]) -> None:
    footprint_text = FOOTPRINT.read_text(encoding="ascii")
    footprint_pads = re.findall(r'^\s*\(pad "([A-Z]+\d+)"', footprint_text, flags=re.MULTILINE)
    if len(footprint_pads) != 484 or set(footprint_pads) != EXPECTED_BALLS:
        raise ValueError("generated footprint does not contain the exact 484-ball grid")
    if not SYMBOL.exists() or "LFCPNX-100-9BBG484C" not in SYMBOL.read_text(encoding="utf-8"):
        raise ValueError("generated KiCad symbol is missing or invalid")
    symbol_text = SYMBOL.read_text(encoding="utf-8")
    symbol_balls = re.findall(r'^\s*\(number "([A-Z]+\d+)"', symbol_text, flags=re.MULTILINE)
    if len(symbol_balls) != 484 or set(symbol_balls) != EXPECTED_BALLS:
        raise ValueError("generated symbol does not contain the exact 484-ball grid")
    ball_map_rows = read_csv(BALL_MAP)
    if len(ball_map_rows) != 484:
        raise ValueError("ball map does not contain 484 rows")
    treatment_counts = Counter(row["Treatment"] for row in ball_map_rows)
    if treatment_counts["CONNECT"] == 0 or treatment_counts["LEAVE OPEN"] == 0:
        raise ValueError("ball map is missing required connect/open treatments")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vendor-csv", type=Path, help="official FPGA-SC-02022 CSV")
    parser.add_argument("--check", action="store_true", help="validate and reproduce from committed normalized data")
    args = parser.parse_args()

    if args.vendor_csv:
        rows = normalize_vendor_csv(args.vendor_csv)
    elif SOURCE.exists():
        rows = read_csv(SOURCE)
        validate_source(rows)
    else:
        parser.error("provide --vendor-csv the first time so normalized source data can be generated")

    assignments = read_csv(ASSIGNMENTS)
    validate_assignments(rows, assignments)
    validate_active_ports(assignments)
    generate_ball_map(rows, assignments)
    generate_constraints(assignments)
    generate_kicad_assets(rows)
    validate_generated(rows)

    active = sum(row["Status"] == "active" for row in assignments)
    reserved = sum(row["Status"] == "reserved" for row in assignments)
    print(f"PASS: 484 balls; {active} active ports; {reserved} reserved signals; KiCad assets valid")


if __name__ == "__main__":
    main()
