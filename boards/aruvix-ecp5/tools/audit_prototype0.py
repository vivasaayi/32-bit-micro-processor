#!/usr/bin/env python3
"""Audit the reproducible Prototype-0 digital-twin baseline."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import pcbnew


ROOT = Path(__file__).resolve().parents[1]
SCHEMATIC = ROOT / "aruvix-ecp5.kicad_sch"
BOARD = ROOT / "layout" / "aruvix-ecp5-reva-working.kicad_pcb"
REPORT = ROOT / "prototype-0" / "readiness-report.md"
U1_MODEL = (
    "${KICAD10_3DMODEL_DIR}/Package_BGA.3dshapes/"
    "FCPBGA-780_23x23mm_Layout28x28_P0.8mm.step"
)
EXPECTED_OPEN_POWER_BALLS = {"W12", "W14", "W15", "W16", "W17", "AC22"}
ALLOWED_MODELLESS = {"TP1", "TP2", "TP3", "TP4", "TP5"}
REQUIRED_REFERENCES = {
    "U1", "U2", "U3", "U4", "U5", "U6", "U9", "U10",
    "Y1", "Y2", "Y3", "J2", "J3", "J9",
    "TP1", "TP2", "TP3", "TP4", "TP5",
}
KICAD_3D_MODELS = Path(
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
)


def kicad_cli() -> str:
    found = shutil.which("kicad-cli")
    if found:
        return found
    mac_path = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
    if mac_path.exists():
        return str(mac_path)
    raise RuntimeError("kicad-cli not found")


def erc_violations() -> tuple[Counter[str], set[str]]:
    with tempfile.TemporaryDirectory(prefix="aruvix-p0-") as directory:
        report = Path(directory) / "erc.rpt"
        result = subprocess.run(
            [
                kicad_cli(), "sch", "erc", "--severity-all",
                "-o", str(report), str(SCHEMATIC),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stdout + result.stderr)
        text = report.read_text(encoding="utf-8")
    kinds = Counter(re.findall(r"^\[([^]]+)\]", text, flags=re.MULTILINE))
    balls = set(re.findall(r"Symbol U1 Pin ([A-Z]+\d+) ", text))
    return kinds, balls


def check(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def resolved_model_path(filename: str) -> Path:
    expanded = filename.replace("${KICAD10_3DMODEL_DIR}", str(KICAD_3D_MODELS))
    expanded = expanded.replace("${KIPRJMOD}", str(BOARD.parent))
    return Path(expanded).resolve()


def main() -> None:
    failures: list[str] = []
    kinds, erc_balls = erc_violations()
    check(
        kinds == Counter({"power_pin_not_driven": 6}),
        f"unexpected ERC violation set: {dict(kinds)}",
        failures,
    )
    check(
        erc_balls == EXPECTED_OPEN_POWER_BALLS,
        f"unexpected open SERDES supply balls: {sorted(erc_balls)}",
        failures,
    )

    board = pcbnew.LoadBoard(str(BOARD))
    footprints = {item.GetReference(): item for item in board.GetFootprints()}
    check(len(footprints) == 296, f"expected 296 footprints, found {len(footprints)}", failures)
    check(
        REQUIRED_REFERENCES <= footprints.keys(),
        f"missing required references: {sorted(REQUIRED_REFERENCES - footprints.keys())}",
        failures,
    )

    u1 = footprints.get("U1")
    if u1 is not None:
        check(len(list(u1.Pads())) == 554, "U1 does not have 554 pads", failures)
        check(
            [model.m_Filename for model in u1.Models()] == [U1_MODEL],
            "U1 envelope 3D model is missing or duplicated",
            failures,
        )

    missing_models = {
        reference for reference, footprint in footprints.items()
        if len(footprint.Models()) == 0
    }
    check(
        missing_models == ALLOWED_MODELLESS,
        f"unexpected model-less footprints: {sorted(missing_models)}",
        failures,
    )
    unresolved_models = {
        reference: [
            str(resolved_model_path(model.m_Filename))
            for model in footprint.Models()
            if not resolved_model_path(model.m_Filename).exists()
        ]
        for reference, footprint in footprints.items()
        if any(
            not resolved_model_path(model.m_Filename).exists()
            for model in footprint.Models()
        )
    }
    check(
        not unresolved_models,
        f"unresolved 3D model files: {unresolved_models}",
        failures,
    )

    for reference in ("R8", "R12"):
        check(
            reference in footprints and not footprints[reference].IsDNP(),
            f"{reference} must be populated for P0",
            failures,
        )
    for number in list(range(9, 12)) + list(range(13, 24)):
        reference = f"R{number}"
        check(
            reference in footprints and footprints[reference].IsDNP(),
            f"{reference} must remain DNP for P0",
            failures,
        )

    connectivity = board.GetConnectivity()
    connectivity.RecalculateRatsnest()
    unconnected = connectivity.GetUnconnectedCount(False)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    connectivity.RecalculateRatsnest()
    filled_unconnected = connectivity.GetUnconnectedCount(False)
    check(
        filled_unconnected <= unconnected,
        "filled zones increased the unconnected ratsnest count",
        failures,
    )
    tracks = list(board.GetTracks())
    vias = sum(isinstance(item, pcbnew.PCB_VIA) for item in tracks)
    segments = len(tracks) - vias
    modeled = len(footprints) - len(missing_models)

    status = "PASS" if not failures else "FAIL"
    lines = [
        "# Prototype-0 readiness report",
        "",
        f"Digital-twin baseline: **{status}**.",
        "",
        "This is a reproducibility audit, not a fabrication release. The board",
        "remains blocked until minimum-boot/power routing, DRC, simulation, vendor",
        "stackup, BOM, and human review gates in `../prototype-0-plan.md` close.",
        "",
        "## Baseline invariants",
        "",
        f"- ERC: {sum(kinds.values())} reviewed open-SERDES-supply waivers on "
        f"{', '.join(sorted(erc_balls))}.",
        f"- Footprints: {len(footprints)} total; {modeled} with resolved 3D models.",
        f"- Model-less items: {', '.join(sorted(missing_models))} (bare test pads).",
        "- U1: 554-pad CABGA554 ECAD footprint plus envelope-only 23 x 23 mm 3D body.",
        "- Unused DCU: R8/R12 populated; R9-R11 and R13-R23 DNP.",
        f"- Current copper: {segments} track segments, {vias} vias, "
        f"{unconnected} unfilled / {filled_unconnected} filled-zone ratsnest connections.",
        "",
        "## Audit result",
        "",
    ]
    if failures:
        lines.extend(f"- FAIL: {failure}" for failure in failures)
    else:
        lines.append("- PASS: generated schematic, assembly options, footprint, and 3D baseline agree.")
    lines.extend(
        [
            "",
            "## Next blocking work",
            "",
            "1. Complete PDN/current-density review of the 57 connected P0 bypass sites.",
            "2. Route USB-C/PD, regulator distribution/sequencing, and the minimum FPGA boot path.",
            "3. Run PCB DRC, add the FPGA logic testbench, and add TI-model power cases.",
            "4. Obtain and enter a fabricator-reviewed stackup before impedance routing is released.",
            "",
        ]
    )
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="ascii")
    if failures:
        raise SystemExit("FAIL: " + "; ".join(failures))
    print(
        f"PASS: P0 baseline; {len(footprints)} footprints; {modeled} models; "
        f"{unconnected} connections remain"
    )


if __name__ == "__main__":
    main()
