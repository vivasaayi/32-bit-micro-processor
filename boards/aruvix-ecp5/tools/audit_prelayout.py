#!/usr/bin/env python3
"""Audit the rev-A ball map against the generated schematic netlist."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSIGNMENTS = ROOT / "pinout" / "assignments.csv"
BALL_MAP = ROOT / "pinout" / "u1-ball-map.csv"
SCHEMATIC = ROOT / "aruvix-ecp5.kicad_sch"
GENERATOR = ROOT / "tools" / "generate_schematic_skeleton.py"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="ascii") as handle:
        return list(csv.DictReader(handle))


def net_blocks(text: str) -> dict[str, str]:
    """Return each top-level net S-expression without needing an s-expression dependency."""
    blocks: dict[str, str] = {}
    marker = "\n\t\t(net\n"
    start = 0
    while True:
        index = text.find(marker, start)
        if index < 0:
            return blocks
        depth = 0
        end = None
        for offset in range(index + 3, len(text)):
            char = text[offset]
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    end = offset + 1
                    break
        if end is None:
            raise ValueError("unterminated net block")
        block = text[index:end]
        name_marker = '(name "'
        name_start = block.index(name_marker) + len(name_marker)
        name_end = block.index('")', name_start)
        blocks[block[name_start:name_end]] = block
        start = end


def node_exists(block: str, reference: str, pin: str) -> bool:
    return f'(ref "{reference}")' in block and f'(pin "{pin}")' in block


def schematic_mapping() -> dict[str, str]:
    spec = importlib.util.spec_from_file_location("aruvix_schematic", GENERATOR)
    if spec is None or spec.loader is None:
        raise ValueError("could not load schematic generator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FPGA_SIGNAL_NETS


def export_netlist(output: Path) -> None:
    cli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    if not Path(cli).exists() and shutil.which("kicad-cli") is None:
        raise FileNotFoundError("kicad-cli not found; pass --netlist from a prior export")
    subprocess.run([cli, "sch", "export", "netlist", str(SCHEMATIC), "-o", str(output)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--netlist", type=Path, help="existing KiCad netlist to audit")
    args = parser.parse_args()

    assignments = read_csv(ASSIGNMENTS)
    ball_map = {row["Ball"]: row for row in read_csv(BALL_MAP)}
    mapping = schematic_mapping()
    assigned_balls = {row["Ball"] for row in assignments}
    missing_mapping = sorted(assigned_balls - mapping.keys())
    extra_mapping = sorted(set(mapping) - assigned_balls)
    if missing_mapping or extra_mapping:
        raise ValueError(f"FPGA mapping mismatch: missing={missing_mapping}, extra={extra_mapping}")

    for row in assignments:
        ball_row = ball_map[row["Ball"]]
        if ball_row["Board Net"] != row["Net"] or ball_row["Treatment"] != row["Status"].upper():
            raise ValueError(f"ball map mismatch for {row['Ball']}: {ball_row}")

    if args.netlist:
        netlist_path = args.netlist
        net_text = netlist_path.read_text(encoding="utf-8")
    else:
        with tempfile.TemporaryDirectory(prefix="aruvix-prelayout-") as directory:
            netlist_path = Path(directory) / "aruvix-ecp5.net"
            export_netlist(netlist_path)
            net_text = netlist_path.read_text(encoding="utf-8")
    nets = net_blocks(net_text)
    for row in assignments:
        schematic_net = mapping[row["Ball"]]
        block = nets.get(schematic_net)
        if block is None or not node_exists(block, "U1", row["Ball"]):
            raise ValueError(f"schematic net {schematic_net} does not reach U1 ball {row['Ball']}")

    status_counts: dict[str, int] = {}
    for row in assignments:
        status_counts[row["Status"]] = status_counts.get(row["Status"], 0) + 1
    summary = ", ".join(f"{status}={count}" for status, count in sorted(status_counts.items()))
    print(f"PASS: {len(assignments)} assigned balls audited against schematic netlist ({summary})")


if __name__ == "__main__":
    main()
