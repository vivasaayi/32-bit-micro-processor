#!/usr/bin/env python3
"""Generate and validate the LFE5UM5G-85F CABGA554 ECAD baseline."""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "ecp5um5g-85-cabga554-pins.csv"
ASSIGNMENTS = ROOT / "pinout" / "assignments.csv"
BALL_MAP = ROOT / "pinout" / "u1-ball-map.csv"
LPF = ROOT / "pinout" / "aruvix-ecp5.lpf"
SYMBOL = ROOT / "AruviX_ECP5.kicad_sym"
FOOTPRINT = (
    ROOT
    / "AruviX_ECP5.pretty"
    / "Lattice_caBGA-554_23x23mm_Layout26x24_P0.8mm.kicad_mod"
)

PART = "LFE5UM5G-85F-8BG554I"
BOARD_TOP = ROOT.parents[1] / "fpga" / "board_top.v"
ROWS = [
    "A", "B", "C", "D", "E", "F", "H", "J", "K", "L", "M", "N",
    "P", "R", "T", "U", "V", "W", "AA", "AB", "AC", "AD", "AE", "AF",
]
ROW_INDEX = {name: index for index, name in enumerate(ROWS)}
UNIT_NAMES = {
    1: "BANK 0",
    2: "BANK 1",
    3: "BANK 2",
    4: "BANK 3",
    5: "BANK 4",
    6: "BANK 6",
    7: "BANK 7",
    8: "BANK 8 / CONFIG",
    9: "JTAG",
    10: "DCU0 SERDES",
    11: "DCU1 SERDES",
    12: "POWER / GROUND / NC",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="ascii") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def normalize_vendor_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        lines = handle.readlines()
    header = next(index for index, line in enumerate(lines) if line.startswith("PAD,"))
    vendor_rows = list(csv.DictReader(lines[header:]))
    rows = []
    for row in vendor_rows:
        ball = row.get("CABGA554", "").strip()
        if not ball or ball == "-":
            continue
        rows.append(
            {
                "Ball": ball,
                "Function": row["Pin/Ball Function"].strip(),
                "Bank": row["Bank"].strip(),
                "Dual Function": row["Dual Function"].strip(),
                "Differential": row["Differential"].strip(),
                "High Speed": row["High Speed"].strip(),
                "DQS": row["DQS"].strip(),
            }
        )
    validate_source(rows)
    write_csv(SOURCE, rows, list(rows[0]))
    return rows


def ball_key(ball: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Z]+)(\d+)", ball)
    if not match:
        raise ValueError(f"invalid ball name: {ball}")
    row, column = match.groups()
    if row not in ROW_INDEX or not 1 <= int(column) <= 26:
        raise ValueError(f"ball outside CABGA554 grid: {ball}")
    return ROW_INDEX[row], int(column)


def validate_source(rows: list[dict[str, str]]) -> None:
    balls = [row["Ball"] for row in rows]
    if len(rows) != 554:
        raise ValueError(f"expected 554 CABGA554 balls, found {len(rows)}")
    duplicates = [ball for ball, count in Counter(balls).items() if count != 1]
    if duplicates:
        raise ValueError(f"duplicate balls: {duplicates}")
    for ball in balls:
        ball_key(ball)
    functions = Counter(row["Function"] for row in rows)
    for required in ("VCC", "VCCAUX", "VCCIO8", "TCK", "TMS", "TDI", "TDO"):
        if functions[required] == 0:
            raise ValueError(f"pin source is missing required function {required}")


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


def pin_name(row: dict[str, str]) -> str:
    primary = row["Function"].replace(" ", "_")
    dual = row["Dual Function"].replace(" ", "_")
    return primary if not dual or dual == "-" or dual == primary else f"{primary}/{dual}"


def pin_type(row: dict[str, str]) -> str:
    name = row["Function"]
    if name.startswith(("VCC", "GND")):
        return "W"
    if name in {"TCK", "TMS", "TDI"} or "HDRX" in name or "REFCLK" in name:
        return "I"
    if name == "TDO" or "HDTX" in name:
        return "O"
    if name in {"NC", "RESERVED"}:
        return "N"
    return "B"


def generate_legacy_symbol(rows: list[dict[str, str]], path: Path) -> None:
    lines = [
        "EESchema-LIBRARY Version 2.4",
        "#encoding utf-8",
        "#",
        f"# {PART}",
        "#",
        f"DEF {PART} U 0 20 Y Y 12 F N",
        'F0 "U" 0 200 60 H V C CNN',
        f'F1 "{PART}" 0 100 60 H V C CNN',
        'F2 "AruviX_ECP5:Lattice_caBGA-554_23x23mm_Layout26x24_P0.8mm" 0 0 50 H I C CNN',
        'F3 "https://www.latticesemi.com/view_document?document_id=50461" 0 0 50 H I C CNN',
        "$FPLIST",
        " Lattice_caBGA-554*",
        "$ENDFPLIST",
        "DRAW",
    ]
    for unit in range(1, 13):
        pins = sorted((row for row in rows if unit_for(row) == unit), key=lambda row: ball_key(row["Ball"]))
        per_side = (len(pins) + 1) // 2
        half_height = max(900, per_side * 50 + 250)
        lines.append(f"S -1350 {half_height} 1350 {-half_height} {unit} 1 10 f")
        lines.append(f'T 0 {half_height - 120} 0 60 0 {unit} 1 "{UNIT_NAMES[unit]}" Normal 0 C C')
        for index, row in enumerate(pins):
            if index < per_side:
                x, orientation = -1650, "R"
                y = half_height - 250 - index * 100
            else:
                x, orientation = 1650, "L"
                y = half_height - 250 - (index - per_side) * 100
            lines.append(
                f'X {pin_name(row)} {row["Ball"]} {x} {y} 300 {orientation} 35 35 {unit} 1 {pin_type(row)}'
            )
    lines.extend(["ENDDRAW", "ENDDEF", "#", "#End Library", ""])
    path.write_text("\n".join(lines), encoding="ascii")


def generate_symbol(rows: list[dict[str, str]]) -> None:
    kicad = shutil.which("kicad-cli")
    if not kicad:
        mac_path = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
        if mac_path.exists():
            kicad = str(mac_path)
    if not kicad:
        raise RuntimeError("kicad-cli is required to generate and validate the symbol")
    with tempfile.TemporaryDirectory(prefix="aruvix-ecp5-") as tmp_name:
        legacy = Path(tmp_name) / "AruviX_ECP5.lib"
        converted = Path(tmp_name) / "AruviX_ECP5.kicad_sym"
        generate_legacy_symbol(rows, legacy)
        subprocess.run([kicad, "sym", "upgrade", "-o", str(converted), str(legacy)], check=True)
        shutil.copy2(converted, SYMBOL)


def generate_footprint(rows: list[dict[str, str]]) -> None:
    FOOTPRINT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '(footprint "Lattice_caBGA-554_23x23mm_Layout26x24_P0.8mm"',
        '  (version 20240108)',
        '  (generator "aruvix-generate-device")',
        '  (layer "F.Cu")',
        '  (descr "Lattice ECP5/ECP5-5G caBGA554; 23x23 mm; 26x24 depopulated grid; 0.8 mm pitch; 0.4 mm circular lands")',
        '  (tags "Lattice ECP5 ECP5-5G caBGA554 BGA 0.8mm")',
        '  (attr smd)',
        '  (fp_text reference "REF**" (at 0 -12.5) (layer "F.SilkS")',
        '    (effects (font (size 1 1) (thickness 0.15))))',
        f'  (fp_text value "{PART}" (at 0 12.5) (layer "F.Fab")',
        '    (effects (font (size 1 1) (thickness 0.15))))',
        '  (fp_rect (start -11.65 -11.65) (end 11.65 11.65)',
        '    (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS"))',
        '  (fp_rect (start -11.5 -11.5) (end 11.5 11.5)',
        '    (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
        '  (fp_rect (start -12 -12) (end 12 12)',
        '    (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
        '  (fp_poly (pts (xy -11.5 -11.5) (xy -10.3 -11.5) (xy -11.5 -10.3))',
        '    (stroke (width 0.1) (type default)) (fill solid) (layer "F.Fab"))',
        '  (fp_circle (center -11.8 -11.8) (end -11.5 -11.8)',
        '    (stroke (width 0.15) (type default)) (fill none) (layer "F.SilkS"))',
    ]
    for row in sorted(rows, key=lambda item: ball_key(item["Ball"])):
        row_index, column = ball_key(row["Ball"])
        x = (column - 13.5) * 0.8
        y = (row_index - 11.5) * 0.8
        lines.append(
            f'  (pad "{row["Ball"]}" smd circle (at {x:.3f} {y:.3f}) (size 0.4 0.4)'
            f' (layers "F.Cu" "F.Paste" "F.Mask"))'
        )
    lines.extend(
        [
            '  (model "${KICAD10_3DMODEL_DIR}/Package_BGA.3dshapes/FCPBGA-780_23x23mm_Layout28x28_P0.8mm.step"',
            '    (offset (xyz 0 0 0))',
            '    (scale (xyz 1 1 1))',
            '    (rotate (xyz 0 0 0)))',
        ]
    )
    lines.extend([")", ""])
    FOOTPRINT.write_text("\n".join(lines), encoding="ascii")


def board_top_ports(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"module\s+board_top\b.*?\)\s*\((.*?)\);", text, flags=re.DOTALL)
    if not match:
        raise ValueError(f"cannot find board_top port list in {path}")
    ports: set[str] = set()
    declaration = re.compile(
        r"\b(?:input|output|inout)\s+wire\s*(?:\[(\d+)\s*:\s*(\d+)\])?\s*([A-Za-z_][A-Za-z0-9_]*)"
    )
    for item in declaration.finditer(match.group(1)):
        msb, lsb, name = item.groups()
        if msb is None:
            ports.add(name)
            continue
        low, high = sorted((int(msb), int(lsb)))
        ports.update(f"{name}[{index}]" for index in range(low, high + 1))
    return ports


def validate_assignments(
    rows: list[dict[str, str]], assignments: list[dict[str, str]]
) -> dict[str, dict[str, str]]:
    by_ball = {row["Ball"]: row for row in rows}
    used = Counter(row["Ball"] for row in assignments)
    duplicates = [ball for ball, count in used.items() if count != 1]
    if duplicates:
        raise ValueError(f"duplicate assigned balls: {duplicates}")
    for assignment in assignments:
        ball = assignment["Ball"]
        if ball not in by_ball:
            raise ValueError(f"assignment {assignment['Net']} uses unknown ball {ball}")
        function = by_ball[ball]["Function"]
        if function.startswith(("VCC", "GND")) or function in {"NC", "RESERVED"}:
            raise ValueError(f"assignment {assignment['Net']} uses non-I/O ball {ball}/{function}")

    active_ports = {row["HdlPort"] for row in assignments if row["Status"] == "active"}
    hdl_ports = board_top_ports(BOARD_TOP)
    if active_ports != hdl_ports:
        raise ValueError(
            f"LPF/board_top mismatch; missing={sorted(hdl_ports - active_ports)}, "
            f"extra={sorted(active_ports - hdl_ports)}"
        )

    clock = next(row for row in assignments if row["HdlPort"] == "clk_25mhz")
    clock_pin = by_ball[clock["Ball"]]
    if not any(token in clock_pin["Dual Function"] for token in ("GPLL", "PCLKT")):
        raise ValueError("clk_25mhz is not on a clock-capable true input")

    for index in range(4):
        p = next(row for row in assignments if row["HdlPort"] == f"gpdi_dp[{index}]")
        n = next(row for row in assignments if row["HdlPort"] == f"gpdi_dn[{index}]")
        p_func = by_ball[p["Ball"]]["Function"]
        n_func = by_ball[n["Ball"]]["Function"]
        if not p_func.endswith("A") or not n_func.endswith("B") or p_func[:-1] != n_func[:-1]:
            raise ValueError(f"HDMI pair {index} is not an A/B pair: {p_func}/{n_func}")

    fixed_functions = {
        "CFG_MCLK": "MCLK",
        "CFG_CS_N": "SN/CSN",
        "CFG_MCS_N": "CSSPIN",
        "CFG_MOSI": "MOSI",
        "CFG_MISO": "MISO",
        "CFG_IO2": "D2/IO2",
        "CFG_PROGRAM_N": "PROGRAMN",
        "CFG_INIT_N": "INITN",
        "CFG_DONE": "DONE",
        "JTAG_TCK": "TCK",
        "JTAG_TMS": "TMS",
        "JTAG_TDI": "TDI",
        "JTAG_TDO": "TDO",
    }
    for net, token in fixed_functions.items():
        assignment = next(row for row in assignments if row["Net"] == net)
        pin = by_ball[assignment["Ball"]]
        if token not in f"{pin['Function']}/{pin['Dual Function']}":
            raise ValueError(f"{net} expected {token}, found {pin['Function']}/{pin['Dual Function']}")

    routed_serdes = {
        "SFP_TX_P": "HDTXP0_D0CH0",
        "SFP_TX_N": "HDTXN0_D0CH0",
        "SFP_RX_P": "HDRXP0_D0CH0",
        "SFP_RX_N": "HDRXN0_D0CH0",
        "SERDES_REFCLK_P": "REFCLKP_D0",
        "SERDES_REFCLK_N": "REFCLKN_D0",
    }
    for net, function in routed_serdes.items():
        assignment = next(row for row in assignments if row["Net"] == net)
        actual = by_ball[assignment["Ball"]]["Function"]
        if actual != function or assignment["Status"] != "routed":
            raise ValueError(f"{net} expected routed {function}, found {actual}/{assignment['Status']}")
    return by_ball


def disposition(
    row: dict[str, str], assignment: dict[str, str] | None
) -> tuple[str, str]:
    if assignment:
        return assignment["Net"], assignment["Status"].upper()
    name = row["Function"]
    bank = row["Bank"]
    if name == "GND":
        return "GND", "CONNECT"
    if name == "VCC":
        return "+1V2", "CONNECT"
    if name == "VCCAUX":
        return "+2V5", "CONNECT"
    if name.startswith("VCCIO"):
        return "+3V3", "CONNECT"
    if name == "VCCAUXA0":
        return "DCU0_VCCAUXA_2V5_FILT", "CONNECT DCU0"
    if name == "VCCA0":
        return "DCU0_VCCA_1V2_FILT", "CONNECT DCU0"
    if name == "VCCHTX0_D0CH0":
        return "DCU0_CH0_TX_1V2_FILT", "CONNECT DCU0"
    if name == "VCCHRX0_D0CH0":
        return "DCU0_CH0_RX_1V2_FILT", "CONNECT DCU0"
    if name == "VCCHTX1_D0CH1":
        return "DCU0_CH1_TX_OPTION", "OPEN / STRAP OPTION"
    if name == "VCCHRX1_D0CH1":
        return "DCU0_CH1_RX_OPTION", "OPEN / STRAP OPTION"
    if name == "VCCA1":
        return "DCU1_VCCA_OPTION", "POWER / GND OPTION"
    if name == "VCCAUXA1":
        return "DCU1_VCCAUXA_OPTION", "POWER / GND OPTION"
    dcu1_channel_options = {
        "VCCHTX0_D1CH0": "DCU1_CH0_TX_OPTION",
        "VCCHRX0_D1CH0": "DCU1_CH0_RX_OPTION",
        "VCCHTX1_D1CH1": "DCU1_CH1_TX_OPTION",
        "VCCHRX1_D1CH1": "DCU1_CH1_RX_OPTION",
    }
    if name in dcu1_channel_options:
        return dcu1_channel_options[name], "OPEN / STRAP OPTION"
    if name == "NC":
        return "NC", "LEAVE OPEN"
    if name == "RESERVED":
        return "RESERVED", "LEAVE OPEN"
    if bank == "40":
        return f"JTAG_{name}", "CONNECT"
    if bank == "50" and "D0CH1" in name:
        if "HDTX" in name:
            return "NC_UNUSED_DCU0_CH1_TX", "LEAVE OPEN"
        if "HDRX" in name:
            return "DNI_UNUSED_DCU0_CH1_RX", "OPEN / GND OPTION"
    if bank == "51":
        if "HDTX" in name:
            return "NC_UNUSED_DCU1_TX", "LEAVE OPEN"
        if "HDRX" in name or "REFCLK" in name:
            return "DNI_UNUSED_DCU1", "OPEN / GND OPTION"
    if bank in {"50", "51"}:
        return f"SERDES_{name}", "REVIEW"
    if bank == "8" or name in {"INITN", "CCLK", "PROGRAMN", "DONE", "CFG_0", "CFG_1", "CFG_2"}:
        return f"CONFIG_{name}", "REVIEW CONFIGURATION MODE"
    return "UNASSIGNED", "AVAILABLE IO"


def generate_ball_map(rows: list[dict[str, str]], assignments: list[dict[str, str]]) -> None:
    assigned = {row["Ball"]: row for row in assignments}
    output = []
    for row in sorted(rows, key=lambda item: ball_key(item["Ball"])):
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


def generate_lpf(assignments: list[dict[str, str]]) -> None:
    active = [row for row in assignments if row["Status"] == "active"]
    lines = [
        "# Generated from pinout/assignments.csv. Do not edit by hand.",
        f"# Target: {PART}",
        "",
    ]
    current_subsystem = None
    for row in active:
        if row["Subsystem"] != current_subsystem:
            current_subsystem = row["Subsystem"]
            lines.extend(["", f"# ---- {current_subsystem} ----"])
        port = row["HdlPort"]
        lines.append(f'LOCATE COMP "{port}" SITE "{row["Ball"]}";')
        attrs = [f'IO_TYPE={row["IOStandard"]}']
        if row["PullMode"]:
            attrs.append(f'PULLMODE={row["PullMode"]}')
        if row["Drive"]:
            attrs.append(f'DRIVE={row["Drive"]}')
        lines.append(f'IOBUF PORT "{port}" {" ".join(attrs)};')
        if port == "clk_25mhz":
            lines.append('FREQUENCY PORT "clk_25mhz" 25 MHZ;')
    lines.extend(["", "# SoC divided core clock (clk_pix/8).", 'FREQUENCY NET "soc.core_clk" 3.2 MHZ;', ""])
    LPF.write_text("\n".join(lines), encoding="ascii")


def validate_generated(rows: list[dict[str, str]]) -> None:
    expected = {row["Ball"] for row in rows}
    footprint_text = FOOTPRINT.read_text(encoding="ascii")
    footprint_balls = re.findall(r'^\s*\(pad "([A-Z]+\d+)"', footprint_text, flags=re.MULTILINE)
    if len(footprint_balls) != 554 or set(footprint_balls) != expected:
        raise ValueError("generated footprint does not contain the exact 554 populated balls")
    if len(re.findall(r'^\s*\(pad "[A-Z]+\d+" smd circle\b', footprint_text, flags=re.MULTILINE)) != 554:
        raise ValueError("generated footprint must use 554 circular BGA lands")
    expected_model = (
        "${KICAD10_3DMODEL_DIR}/Package_BGA.3dshapes/"
        "FCPBGA-780_23x23mm_Layout28x28_P0.8mm.step"
    )
    if footprint_text.count(expected_model) != 1:
        raise ValueError("generated footprint must contain the U1 envelope 3D model")
    symbol_text = SYMBOL.read_text(encoding="utf-8")
    symbol_balls = re.findall(r'^\s*\(number "([A-Z]+\d+)"', symbol_text, flags=re.MULTILINE)
    if len(symbol_balls) != 554 or set(symbol_balls) != expected:
        raise ValueError("generated symbol does not contain the exact 554 populated balls")
    map_rows = read_csv(BALL_MAP)
    if len(map_rows) != 554 or {row["Ball"] for row in map_rows} != expected:
        raise ValueError("generated ball map does not contain the exact 554 populated balls")
    treatments = Counter(row["Treatment"] for row in map_rows)
    for required in ("ACTIVE", "FIXED", "ROUTED", "CONNECT", "LEAVE OPEN", "CONNECT DCU0", "POWER / GND OPTION", "OPEN / STRAP OPTION", "OPEN / GND OPTION"):
        if treatments[required] == 0:
            raise ValueError(f"ball map is missing {required} treatments")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vendor-csv", type=Path, help="Lattice ECP5UM5G-85 pinout CSV")
    parser.add_argument("--check", action="store_true", help="regenerate from committed normalized source")
    args = parser.parse_args()

    if args.vendor_csv:
        rows = normalize_vendor_csv(args.vendor_csv)
    elif SOURCE.exists():
        rows = read_csv(SOURCE)
        validate_source(rows)
    else:
        parser.error("provide --vendor-csv for the first generation")

    assignments = read_csv(ASSIGNMENTS)
    validate_assignments(rows, assignments)
    generate_ball_map(rows, assignments)
    generate_lpf(assignments)
    generate_footprint(rows)
    generate_symbol(rows)
    validate_generated(rows)
    units = Counter(unit_for(row) for row in rows)
    if set(units) != set(UNIT_NAMES):
        raise ValueError(f"symbol unit coverage mismatch: {sorted(units)}")
    print(f"PASS: {len(rows)} balls; {len(units)} symbol units; CABGA554 ECAD assets valid")


if __name__ == "__main__":
    main()
