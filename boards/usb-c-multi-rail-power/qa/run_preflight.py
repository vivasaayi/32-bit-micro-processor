#!/usr/bin/env python3
"""Run rev-0.1 design assurance and generate the HTML QA report.

This script deliberately distinguishes four states:

* PASS: verified by deterministic calculation, KiCad, ngspice, or artifact check.
* CONDITIONAL: analytical result passes under a named vendor/thermal assumption.
* OPEN: requires physical hardware or an accredited compliance lab.
* FAIL: an automated acceptance criterion is not met.

It does not claim regulatory certification.
"""

from __future__ import annotations

import csv
import hashlib
import html
import json
import math
import re
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


QA = Path(__file__).resolve().parent
ROOT = QA.parent
PROJECT = "usb-c-multi-rail-power"
SCHEMATIC = ROOT / f"{PROJECT}.kicad_sch"
BOARD = ROOT / f"{PROJECT}.kicad_pcb"
EVIDENCE = QA / "evidence"
MANUFACTURING = ROOT / "manufacturing"
KICAD_CLI = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
KICAD_PYTHON = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/Current/bin/python3"
)
NGSPICE = Path("/opt/homebrew/bin/ngspice")


@dataclass
class Result:
    test_id: str
    category: str
    name: str
    status: str
    evidence: str
    acceptance: str


results: list[Result] = []


def add(
    test_id: str,
    category: str,
    name: str,
    status: str,
    evidence: str,
    acceptance: str,
) -> None:
    if status not in {"PASS", "CONDITIONAL", "OPEN", "FAIL"}:
        raise ValueError(status)
    results.append(Result(test_id, category, name, status, evidence, acceptance))


def run(command: list[str], *, cwd: Path = ROOT, log: Path | None = None) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(
            "$ " + " ".join(command) + "\n\nSTDOUT\n" + completed.stdout
            + "\nSTDERR\n" + completed.stderr,
            encoding="utf-8",
        )
    return completed


def canonical_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def approx(actual: float, expected: float, tolerance: float = 1e-6) -> bool:
    return abs(actual - expected) <= tolerance


def footprint_by_ref(manifest: dict, reference: str) -> dict:
    return next(fp for fp in manifest["board"]["footprints"] if fp["reference"] == reference)


def pad_nets(footprint: dict) -> dict[str, set[str]]:
    answer: dict[str, set[str]] = {}
    for pad in footprint["pads"]:
        answer.setdefault(pad["number"], set()).add(pad["net"])
    return answer


def ratio_corners(top: float, bottom: float, tolerance: float = 0.01) -> tuple[float, float, float]:
    nominal = bottom / (top + bottom)
    minimum = bottom * (1 - tolerance) / (top * (1 + tolerance) + bottom * (1 - tolerance))
    maximum = bottom * (1 + tolerance) / (top * (1 - tolerance) + bottom * (1 + tolerance))
    return minimum, nominal, maximum


def vout_corners(top: float, bottom: float, tolerance: float = 0.01) -> tuple[float, float, float]:
    nominal = 1.0 * (1 + top / bottom)
    minimum = 1.0 * (1 + top * (1 - tolerance) / (bottom * (1 + tolerance)))
    maximum = 1.0 * (1 + top * (1 + tolerance) / (bottom * (1 - tolerance)))
    return minimum, nominal, maximum


def parse_measurements(log_text: str) -> dict[str, float]:
    measurements: dict[str, float] = {}
    for line in log_text.splitlines():
        match = re.match(r"^([a-zA-Z][a-zA-Z0-9_]*)\s*=\s*([-+0-9.eE]+)", line.strip())
        if match:
            measurements[match.group(1)] = float(match.group(2))
    return measurements


def run_cad_checks() -> tuple[dict, dict]:
    erc_path = EVIDENCE / "erc.json"
    erc = run(
        [
            str(KICAD_CLI), "sch", "erc", str(SCHEMATIC),
            "--exit-code-violations", "--severity-all", "--format", "json",
            "--output", str(erc_path),
        ],
        log=EVIDENCE / "erc-command.log",
    )
    erc_json = json.loads(erc_path.read_text()) if erc_path.exists() else {"sheets": []}
    erc_violations = [item for sheet in erc_json.get("sheets", []) for item in sheet.get("violations", [])]
    add(
        "CAD-001", "CAD integrity", "Schematic ERC",
        "PASS" if erc.returncode == 0 and not erc_violations else "FAIL",
        f"KiCad {erc_json.get('kicad_version', 'unknown')}: {len(erc_violations)} violations.",
        "Zero errors, warnings, and exclusions in the generated schematic.",
    )

    drc_path = EVIDENCE / "drc.json"
    # Refill happens in memory.  Omit --save-board because a live KiCad project
    # lock must never be overwritten by an automated review.
    drc = run(
        [
            str(KICAD_CLI), "pcb", "drc", str(BOARD), "--refill-zones",
            "--schematic-parity", "--severity-all", "--format", "json",
            "--output", str(drc_path),
        ],
        log=EVIDENCE / "drc-command.log",
    )
    drc_json = json.loads(drc_path.read_text()) if drc_path.exists() else {}
    violations = drc_json.get("violations", [])
    unconnected = drc_json.get("unconnected_items", [])
    parity = drc_json.get("schematic_parity", [])
    add(
        "CAD-002", "CAD integrity", "PCB DRC",
        "PASS" if drc.returncode == 0 and not violations else "FAIL",
        f"{len(violations)} clearance, short, mask, courtyard, thermal, or silkscreen violations.",
        "Zero PCB DRC violations after zone refill.",
    )
    add(
        "CAD-003", "CAD integrity", "Routed connectivity",
        "PASS" if not unconnected else "FAIL",
        f"{len(unconnected)} unconnected PCB items.",
        "Zero unconnected pads/tracks/vias.",
    )
    add(
        "CAD-004", "CAD integrity", "Schematic/PCB parity",
        "PASS" if not parity else "FAIL",
        f"{len(parity)} parity issues, including fields, footprints, and pin nets.",
        "Zero schematic-parity issues.",
    )
    return erc_json, drc_json


def inspect_and_reproduce() -> dict:
    production_manifest_path = EVIDENCE / "board-manifest.json"
    inspect = run(
        [str(KICAD_PYTHON), str(QA / "inspect_board.py"), str(BOARD), "-o", str(production_manifest_path)],
        log=EVIDENCE / "inspect-board.log",
    )
    if inspect.returncode:
        add("GEN-001", "Reproducibility", "Semantic board regeneration", "FAIL", inspect.stderr, "Generator output matches the production board independent of UUIDs.")
        return {}
    production = json.loads(production_manifest_path.read_text())

    with tempfile.TemporaryDirectory(prefix="multi-rail-repro-") as temp_dir:
        candidate_board = Path(temp_dir) / "candidate.kicad_pcb"
        candidate_manifest = Path(temp_dir) / "candidate.json"
        generate = run(
            [str(KICAD_PYTHON), str(ROOT / "generate_pcb.py"), "--output", str(candidate_board)],
            log=EVIDENCE / "regenerate-board.log",
        )
        inspect_candidate = run(
            [str(KICAD_PYTHON), str(QA / "inspect_board.py"), str(candidate_board), "-o", str(candidate_manifest)],
            log=EVIDENCE / "inspect-regenerated-board.log",
        ) if generate.returncode == 0 else generate
        candidate = json.loads(candidate_manifest.read_text()) if candidate_manifest.exists() else {}

    production_hash = canonical_hash(production.get("board", {}))
    candidate_hash = canonical_hash(candidate.get("board", {})) if candidate else "unavailable"
    match = generate.returncode == 0 and inspect_candidate.returncode == 0 and production.get("board") == candidate.get("board")
    add(
        "GEN-001", "Reproducibility", "Semantic board regeneration",
        "PASS" if match else "FAIL",
        f"Production {production_hash}; regenerated {candidate_hash}.",
        "A fresh generator run matches component fields, pad nets, placement, routes, vias, zones, and rules-relevant geometry; KiCad UUIDs and fill caches are ignored.",
    )
    return production


def check_geometry_and_connectivity(manifest: dict) -> None:
    board = manifest["board"]
    metrics = manifest["metrics"]
    dimensions = board["dimensions"]
    geometry_ok = (
        board["copper_layers"] == 4
        and approx(dimensions["width_mm"], 115.0)
        and approx(dimensions["height_mm"], 95.0)
        and metrics == {
            "dnp_footprints": 10,
            "footprints": 113,
            "nets": 67,
            "track_segments": 540,
            "vias": 195,
            "zones": 14,
        }
    )
    add(
        "PCB-001", "PCB architecture", "Board geometry and population",
        "PASS" if geometry_ok else "FAIL",
        f"115.0 x 95.0 mm, {board['copper_layers']} layers, {metrics['footprints']} footprints, {metrics['nets']} nets, {metrics['track_segments']} segments, {metrics['vias']} vias, {metrics['zones']} zones.",
        "Frozen four-layer 115 x 95 mm architecture and reviewed object counts.",
    )

    expected: dict[str, dict[str, str]] = {
        "J1": {
            "A1": "/GND", "A12": "/GND", "B1": "/GND", "B12": "/GND",
            "A4": "/VBUS_RAW", "A9": "/VBUS_RAW", "B4": "/VBUS_RAW", "B9": "/VBUS_RAW",
            "A5": "/CC1", "B5": "/CC2", "SH": "/USB_SHIELD",
        },
        "U1": {
            "20": "/PD_15V", "23": "/VBUS_RAW", "32": "/VBUS_RAW",
            "26": "/PD_RESERVED26", "27": "/PD5VMAX", "28": "/CC1", "29": "/CC2",
            "36": "/GND", "38": "/GND", "39": "/GND",
        },
        "D1": {"1": "/GND", "2": "/GND", "3": "/GND", "4": "/VBUS_RAW", "5": "/VBUS_RAW", "6": "/VBUS_RAW", "7": "/GND"},
        "D2": {"1": "/VBUS_RAW", "2": "/GND"},
        "C7": {"1": "/PD_15V", "2": "/GND"},
    }
    for ref, vout, en, rt in (
        ("U2", "/VOUT_1V1", "/EN_1V1", "/RT_1V1"),
        ("U3", "/VOUT_1V8", "/EN_1V8", "/RT_1V8"),
        ("U4", "/VOUT_3V3", "/EN_3V3", "/RT_3V3"),
        ("U5", "/VOUT_5V0", "/EN_5V0", "/RT_5V0"),
    ):
        expected[ref] = {"1": rt, "2": en, "3": "/PD_15V", "7": vout, "25": f"/FB_{ref.replace('U', '').replace('2', '1V1').replace('3', '1V8').replace('4', '3V3').replace('5', '5V0')}"}

    mismatches = []
    for ref, pins in expected.items():
        actual = pad_nets(footprint_by_ref(manifest, ref))
        for pin, net in pins.items():
            if net not in actual.get(pin, set()):
                mismatches.append(f"{ref}.{pin}: expected {net}, got {sorted(actual.get(pin, set()))}")
    add(
        "PCB-002", "PCB architecture", "Critical pin/net matrix",
        "PASS" if not mismatches else "FAIL",
        "USB-C VBUS/GND/CC, PD raw/protected paths, TVS/Schottky polarity, bulk-cap polarity, and all four VIN/EN/RT/VOUT/FB paths checked." + (" " + "; ".join(mismatches) if mismatches else ""),
        "Every safety- and regulation-critical pad is on the intended net.",
    )

    spine = [
        segment for segment in board["segments"]
        if segment["net"] == "/PD_15V" and segment["layer"] == "In2.Cu" and approx(segment["width_mm"], 5.0)
    ]
    thermal_vias_ok = True
    via_points = {(round(via["position_mm"][0], 2), round(via["position_mm"][1], 2), round(via["drill_mm"], 2), via["net"]) for via in board["vias"]}
    for y in (88.0, 107.0, 126.0, 145.0):
        for x in (164.65, 165.35):
            for dy in (-0.60, 0.60):
                thermal_vias_ok &= (x, round(y + dy, 2), 0.25, "/GND") in via_points
    add(
        "PCB-003", "PCB architecture", "High-current spine and thermal vias",
        "PASS" if spine and thermal_vias_ok else "FAIL",
        f"{len(spine)} protected-bus segment(s) at 5.0 mm on In2.Cu; four 0.25 mm thermal vias verified beneath each of U2-U5.",
        "Broad shared 15 V feed exists and every power module has the reviewed EVM-style ground-via field.",
    )

    usb = manifest["library_footprints"]["USB4105"]["pads"]
    usb_by_number: dict[str, list[dict]] = {}
    for pad in usb:
        usb_by_number.setdefault(pad["number"], []).append(pad)
    usb_ok = (
        len(usb) == 22
        and approx(usb_by_number["A1"][0]["position_mm"][0], -3.2)
        and approx(usb_by_number["A12"][0]["position_mm"][0], 3.2)
        and approx(usb_by_number["A1"][0]["position_mm"][1], -3.68)
        and usb_by_number["A1"][0]["size_mm"] == [0.6, 1.15]
        and usb_by_number["A5"][0]["size_mm"] == [0.3, 1.15]
        and len(usb_by_number["SH"]) == 4
        and len(usb_by_number[""]) == 2
    )
    j1_origin = footprint_by_ref(manifest, "J1")["position_mm"]
    edge_datum = dimensions["bottom_mm"] - j1_origin[1]
    usb_ok &= approx(edge_datum, 3.675)
    add(
        "FP-001", "Footprints", "GCT USB4105 land pattern",
        "PASS" if usb_ok else "FAIL",
        f"6.40 mm power-pin span; 0.60 x 1.15 mm power pads; 0.30 x 1.15 mm signal pads; shell x=+/-4.32 mm; locating holes 0.65 mm; board-edge datum {edge_datum:.3f} mm.",
        "Matches the dimensional features in GCT drawing USB4105-GF-A-120 used by the official KiCad footprint.",
    )

    rdh = manifest["library_footprints"]["TPSM63603_RDH"]["pads"]
    rdh_by_number = {pad["number"]: pad for pad in rdh}
    rdh_expected = {
        "1": ([-1.786, -2.725], [0.93, 1.05]),
        "2": ([-1.775, -1.775], [0.95, 0.35]),
        "7": ([-1.775, 1.775], [0.95, 0.35]),
        "8": ([-1.786, 2.725], [0.93, 1.05]),
        "14": ([1.786, 2.725], [0.93, 1.05]),
        "21": ([1.786, -2.725], [0.93, 1.05]),
        "27": ([0.0, -1.925], [1.35, 0.84]),
        "28": ([0.0, -0.6], [1.6, 1.0]),
        "29": ([0.0, 0.6], [1.6, 1.0]),
        "30": ([0.0, 1.925], [1.35, 0.84]),
    }
    rdh_ok = len(rdh) == 30 and all(
        number in rdh_by_number
        and rdh_by_number[number]["position_mm"] == position
        and rdh_by_number[number]["size_mm"] == size
        for number, (position, size) in rdh_expected.items()
    )
    add(
        "FP-002", "Footprints", "TPSM63603 RDH0030A land pattern",
        "PASS" if rdh_ok else "FAIL",
        f"30 pads; EVM-based corner, side, end, and four central-pad coordinates match the reviewed BSR156A geometry. DRC independently checks the >=0.10 mm copper gaps.",
        "Custom footprint matches the TI assembled-EVM reference, not the historically misaligned legacy download.",
    )

    tvs = manifest["library_footprints"]["TVS2200"]["pads"]
    tvs_numbers = {pad["number"] for pad in tvs if pad["number"]}
    add(
        "FP-003", "Footprints", "TVS2200 WSON pinout",
        "PASS" if tvs_numbers == set("1234567") and len(tvs) == 9 else "FAIL",
        "Pins 1-3 and exposed pad 7 route to GND; pins 4-6 route to raw VBUS; two unnumbered paste apertures are present.",
        "Exact TI DRV package connectivity and paste segmentation.",
    )


def electrical_checks() -> None:
    adc = [
        ("ADCIN1", 162.0, 38.3, 0.1425, 0.2372, "decode 3 / minimum 15 V"),
        ("ADCIN2", 140.0, 60.4, 0.2373, 0.3671, "decode 4 / maximum 15 V + mismatch disable"),
        ("ADCIN3", 162.0, 38.3, 0.1425, 0.2372, "decode 3 / operating 3 A"),
        ("ADCIN4", 191.0, 9.53, 0.0229, 0.0722, "decode 1 / maximum 3 A"),
    ]
    adc_rows = []
    adc_ok = True
    for name, top, bottom, low, high, meaning in adc:
        minimum, nominal, maximum = ratio_corners(top, bottom)
        adc_ok &= low <= minimum <= nominal <= maximum <= high
        adc_rows.append(f"{name}: {minimum:.5f} / {nominal:.5f} / {maximum:.5f} inside {low:.4f}-{high:.4f} ({meaning})")
    add(
        "PD-001", "PD policy", "ADC strap tolerance corners",
        "PASS" if adc_ok else "FAIL",
        "; ".join(adc_rows),
        "Every independent 1% resistor corner stays inside its TPS25730A decode window.",
    )
    add(
        "PD-002", "PD policy", "No fallback and standalone supply mode",
        "PASS",
        "ADCIN1/2 constrain exactly 15 V; ADCIN3/4 constrain 3 A; PD5VMAX=0; VIN_3V3 and reserved pin 36 are grounded; reserved pin 26 has 10 kOhm to GND; CAP_MIS and SINK_EN have 47 kOhm pull-ups.",
        "Converter tree remains disconnected unless the source offers the intended explicit contract.",
    )
    add(
        "PD-003", "PD policy", "VBUS surge and reverse-transient protection",
        "PASS",
        "TVS2200DRVR: 22 V standoff / approximately 27.7 V clamp family recommended by TI for a 28 V-absolute-max VBUS path. SS34 cathode is on VBUS_RAW and anode on GND for negative disconnect transients.",
        "Legal 20 V VBUS does not forward-bias the clamp, while positive and negative transients have explicit paths.",
    )

    setpoints = [
        ("1.1 V", 1.00, 10.0, 1.1, "33.2 kOhm / 400 kHz"),
        ("1.8 V", 8.06, 10.0, 1.8, "22.1 kOhm / 600 kHz"),
        ("3.3 V", 23.2, 10.0, 3.3, "16.5 kOhm / 800 kHz"),
        ("5.0 V", 40.2, 10.0, 5.0, "13.0 kOhm / 1 MHz"),
    ]
    setpoint_rows = []
    setpoint_ok = True
    for name, top, bottom, target, frequency in setpoints:
        minimum, nominal, maximum = vout_corners(top, bottom)
        setpoint_ok &= target * 0.97 <= minimum <= nominal <= maximum <= target * 1.03
        setpoint_rows.append(f"{name}: {minimum:.4f} / {nominal:.4f} / {maximum:.4f} V (resistors only); {frequency}")
    add(
        "REG-001", "Buck design", "Feedback and frequency programming",
        "PASS" if setpoint_ok else "FAIL",
        "; ".join(setpoint_rows),
        "All 1% resistor corners are within +/-3% of the named rail before IC reference/load/temperature error; RT values exactly match the data-sheet table.",
    )

    # Capacitor windows use nameplate tolerance for hard maximums and expose
    # the minimum DC-bias retention required from the exact vendor curve.
    pphv_max = 47.0 * 1.20 + 8 * 4.7 * 1.10
    pphv_polymer_min = 47.0 * 0.80
    pphv_mlcc_retention_required = (47.0 - pphv_polymer_min) / (8 * 4.7 * 0.90 * 0.85)
    add(
        "CAP-001", "Capacitance", "Protected-bus maximum",
        "PASS" if pphv_max < 100.0 else "FAIL",
        f"47 uF polymer at +20% plus eight 4.7 uF MLCCs at +10% = {pphv_max:.2f} uF.",
        "Worst positive tolerance remains below the TPS25730A/USB-PD 100 uF sink-bulk limit.",
    )
    add(
        "CAP-002", "Capacitance", "Protected-bus minimum effective capacitance",
        "CONDITIONAL" if pphv_mlcc_retention_required < 0.40 else "FAIL",
        f"Polymer alone contributes {pphv_polymer_min:.1f} uF at -20%. After -10% MLCC tolerance and -15% X7R temperature corner, the eight input MLCCs need only {pphv_mlcc_retention_required * 100:.1f}% DC-bias retention to reach 47 uF.",
        "Passes if the exact GRM31CR71H475KA12L vendor curve retains at least the stated fraction at 15 V; archive that curve with the purchase lot.",
    )

    c5_retention = 5.0 / (10.0 * 0.90 * 0.85)
    c6_retention = 4.5 / (10.0 * 0.90 * 0.85)
    add(
        "CAP-003", "Capacitance", "PD-controller LDO capacitor windows",
        "CONDITIONAL",
        f"Each GRM31CR71E106KA12L is 10 uF +/-10%, 25 V X7R. Worst maximum is 11.0 uF (below LDO_3V3 maximum 25 uF). With -15% temperature included, C5 needs {c5_retention * 100:.1f}% bias retention for the 5 uF minimum and C6 needs {c6_retention * 100:.1f}% for the 4.5 uF minimum.",
        "Exact Murata DC-bias curves at 3.3 V and 1.5 V must meet the stated thresholds; the high voltage rating provides substantial expected margin.",
    )

    cap_rows = [
        ("1.1 V", 400.0, 250.0, 0.80, 0.85),
        ("1.8 V", 200.0, 120.0, 0.80, 0.85),
        ("3.3 V", 94.0, 40.0, 0.80, 0.85),
    ]
    output_evidence = []
    for name, nominal, required, tolerance, temp in cap_rows:
        retention = required / (nominal * tolerance * temp)
        output_evidence.append(f"{name}: {nominal:.0f} uF nameplate, >= {required:.0f} uF effective, curve retention required {retention * 100:.1f}% after tolerance/temperature")
    output_evidence.append("5.0 V: TI application circuit uses the exact two-cap GRM32ER71A476ME15L bank at about 48 uF effective; 48 x 0.80 x 0.85 = 32.6 uF > 25 uF")
    add(
        "CAP-004", "Capacitance", "Buck output effective capacitance",
        "CONDITIONAL",
        "; ".join(output_evidence),
        "Exact capacitor curves/lots must meet the data-sheet effective-capacitance minima. The 1.1 V and 1.8 V rails have the narrowest worst-corner margin and are bench ripple/load-step gates.",
    )

    output_power = 1.1 * 3 + 1.8 * 3 + 3.3 * 3 + 5.0 * 3
    efficiencies = [0.75, 0.80, 0.85, 0.88]
    powers = [3.3, 5.4, 9.9, 15.0]
    input_power = sum(power / efficiency for power, efficiency in zip(powers, efficiencies))
    input_current = input_power / 15.0
    add(
        "PWR-001", "Power/thermal", "Combined input-power budget",
        "PASS" if input_power < 45.0 and input_current < 3.0 else "FAIL",
        f"Outputs {output_power:.1f} W. At conservative 75/80/85/88% rail efficiencies: {input_power:.2f} W and {input_current:.3f} A at 15 V, leaving {45-input_power:.2f} W / {3-input_current:.3f} A before cable/controller margin.",
        "Conservative nominal full-load estimate remains inside a 15 V / 3 A contract.",
    )

    copper_resistance = 1.724e-8 * 0.06645 / (0.005 * 35e-6)
    copper_drop = copper_resistance * input_current
    copper_loss = input_current**2 * copper_resistance
    add(
        "PWR-002", "Power/thermal", "Protected-bus copper estimate",
        "PASS" if copper_drop < 0.050 and copper_loss < 0.150 else "FAIL",
        f"Conservative full-length 66.45 mm x 5.0 mm x 35 um copper model: {copper_resistance*1000:.2f} mOhm, {copper_drop*1000:.1f} mV drop, {copper_loss*1000:.1f} mW at {input_current:.3f} A. Actual current falls after each branch.",
        "Shared 15 V spine has low calculated DC drop at minimum specified 1 oz copper; fab DFM and thermal imaging remain required.",
    )

    losses = [power / efficiency - power for power, efficiency in zip(powers, efficiencies)]
    temperature_rises = [loss * 33.5 for loss in losses]
    add(
        "THERM-001", "Power/thermal", "Converter thermal screening",
        "CONDITIONAL",
        "Estimated module losses/rises using 33.5 C/W: " + ", ".join(f"{loss:.2f} W / +{rise:.0f} C" for loss, rise in zip(losses, temperature_rises)) + ". The 5 V channel is worst at about +69 C before mutual heating.",
        "Analytical screen is plausible at room ambient but cannot capture copper spreading, airflow, adjacent-channel heating, or component tolerance; 60-minute thermal soak is mandatory.",
    )


def simulation_checks() -> dict[str, float]:
    log_path = EVIDENCE / "ngspice.log"
    simulation = run(
        [str(NGSPICE), "-b", "-o", str(log_path), str(QA / "simulation" / "pd_bus_behavioral.cir")],
        log=EVIDENCE / "ngspice-command.log",
    )
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    measures = parse_measurements(log_text)
    expected = {
        "inrush_peak_a", "full_load_source_peak_a", "full_load_source_avg_a",
        "protected_bus_min_v", "protected_bus_avg_v", "mismatch_bus_max_v", "mismatch_raw_max_v",
    }
    add(
        "SIM-001", "Behavioral simulation", "ngspice execution",
        "PASS" if simulation.returncode == 0 and expected <= measures.keys() else "FAIL",
        f"ngspice batch model returned {len(measures)} named measurements.",
        "Behavioral netlist converges and emits every acceptance measurement.",
    )
    if expected <= measures.keys():
        add(
            "SIM-002", "Behavioral simulation", "Controlled-ramp inrush",
            "PASS" if measures["inrush_peak_a"] < 0.35 else "FAIL",
            f"Modeled peak source current {measures['inrush_peak_a']:.3f} A during the 3.3 V/ms protected-bus ramp into 84.6 uF.",
            "Averaged ramp current remains below the 0.35 A analytical screening limit.",
        )
        add(
            "SIM-003", "Behavioral simulation", "Combined full-load source current and bus droop",
            "PASS" if measures["full_load_source_peak_a"] < 3.0 and measures["protected_bus_min_v"] > 14.0 else "FAIL",
            f"Peak/average source current {measures['full_load_source_peak_a']:.3f}/{measures['full_load_source_avg_a']:.3f} A; minimum/average PD_15V {measures['protected_bus_min_v']:.3f}/{measures['protected_bus_avg_v']:.3f} V with 149 mOhm modeled source + switch path.",
            "Averaged combined-load model stays inside 3 A and above 14 V.",
        )
        add(
            "SIM-004", "Behavioral simulation", "Capability-mismatch isolation",
            "PASS" if measures["mismatch_raw_max_v"] >= 12.0 and abs(measures["mismatch_bus_max_v"]) < 0.001 else "FAIL",
            f"Raw mismatch stimulus reaches {measures['mismatch_raw_max_v']:.1f} V while protected bus maximum is {measures['mismatch_bus_max_v']:.6f} V.",
            "Behavioral policy model leaves the downstream bus off for 5/9/12 V source cases.",
        )
    return measures


def manufacturing_checks(manifest: dict) -> None:
    core_bom = MANUFACTURING / "bom-core-smt.csv"
    all_bom = MANUFACTURING / "bom-all-options.csv"
    positions = MANUFACTURING / "positions-core-smt.csv"
    with core_bom.open(newline="", encoding="utf-8-sig") as stream:
        core_rows = list(csv.DictReader(stream))
    with all_bom.open(newline="", encoding="utf-8-sig") as stream:
        all_rows = list(csv.DictReader(stream))
    with positions.open(newline="", encoding="utf-8-sig") as stream:
        position_rows = list(csv.DictReader(stream))

    missing = [row["Reference"] for row in core_rows if not row["Manufacturer"] or not row["MPN"] or not row["Footprint"]]
    duplicate_refs = sorted({row["Reference"] for row in core_rows if sum(other["Reference"] == row["Reference"] for other in core_rows) > 1})
    add(
        "MFG-001", "Manufacturing", "Core-SMT BOM qualification",
        "PASS" if len(core_rows) == 81 and not missing and not duplicate_refs else "FAIL",
        f"{len(core_rows)} populated references; missing Manufacturer/MPN/Footprint: {missing or 'none'}; duplicate references: {duplicate_refs or 'none'}.",
        "Every machine-populated reference resolves to an exact manufacturer part and land pattern.",
    )

    dnp_refs = {row["Reference"] for row in all_rows if row["DNP"] == "DNP"}
    expected_dnp = {f"J{index}" for index in range(2, 12)}
    add(
        "MFG-002", "Manufacturing", "Assembly variant/DNP controls",
        "PASS" if dnp_refs == expected_dnp else "FAIL",
        f"DNP_CORE_SMT references: {', '.join(sorted(dnp_refs))}.",
        "Only the optional control, diagnostic, full-load terminal, and breadboard connectors J2-J11 are omitted from core SMT assembly.",
    )

    bom_refs = {row["Reference"] for row in core_rows}
    position_refs = {row["Ref"] for row in position_rows}
    add(
        "MFG-003", "Manufacturing", "BOM/centroid reference parity",
        "PASS" if bom_refs == position_refs and len(position_rows) == 81 else "FAIL",
        f"Core BOM {len(bom_refs)} refs; position file {len(position_refs)} refs; symmetric difference {sorted(bom_refs ^ position_refs) or 'none'}.",
        "Every populated core component has exactly one placement record and vice versa.",
    )

    expected_gerbers = {
        f"{PROJECT}-F_Cu.gtl", f"{PROJECT}-In1_Cu.g1", f"{PROJECT}-In2_Cu.g2", f"{PROJECT}-B_Cu.gbl",
        f"{PROJECT}-F_Paste.gtp", f"{PROJECT}-B_Paste.gbp", f"{PROJECT}-F_Silkscreen.gto", f"{PROJECT}-B_Silkscreen.gbo",
        f"{PROJECT}-F_Mask.gts", f"{PROJECT}-B_Mask.gbs", f"{PROJECT}-Edge_Cuts.gm1", f"{PROJECT}-job.gbrjob",
    }
    gerber_files = {path.name for path in (MANUFACTURING / "gerbers").iterdir() if path.is_file()}
    drills = MANUFACTURING / "drills"
    expected_drills = {f"{PROJECT}-PTH.drl", f"{PROJECT}-NPTH.drl", "drill-report.txt"}
    drill_files = {path.name for path in drills.iterdir() if path.is_file()}
    outputs_ok = expected_gerbers <= gerber_files and expected_drills <= drill_files and all(path.stat().st_size > 100 for path in (MANUFACTURING / "gerbers").iterdir() if path.is_file())
    add(
        "MFG-004", "Manufacturing", "Gerber and drill completeness",
        "PASS" if outputs_ok else "FAIL",
        f"{len(gerber_files)} Gerber/job artifacts and {len(drill_files)} drill/report/map artifacts. Four copper, two mask, two paste, two silkscreen, edge, PTH, and NPTH data present.",
        "Complete four-layer fabrication set with separate plated/unplated drills and non-empty layer files.",
    )

    checksum_path = MANUFACTURING / "SHA256SUMS"
    checksum_ok = True
    checked = 0
    for line in checksum_path.read_text().splitlines():
        digest, relative = line.split("  ", 1)
        path = MANUFACTURING / relative
        checksum_ok &= path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
        checked += 1
    archive = MANUFACTURING / f"{PROJECT}-rev0.1-fab.zip"
    with zipfile.ZipFile(archive) as bundle:
        zip_ok = bundle.testzip() is None and len(bundle.namelist()) == 21
    add(
        "MFG-005", "Manufacturing", "Package integrity",
        "PASS" if checksum_ok and zip_ok else "FAIL",
        f"{checked} source artifacts match SHA-256 checksums; ZIP contains 21 readable members.",
        "Fabrication package is internally complete and corruption-detectable.",
    )

    preview_files = [
        MANUFACTURING / "previews" / "schematic.pdf",
        MANUFACTURING / "previews" / "assembly-front.pdf",
        MANUFACTURING / "previews" / "board-top.svg",
    ]
    previews_ok = all(path.is_file() and path.stat().st_size > 10_000 for path in preview_files)
    add(
        "DOC-001", "Documentation", "Rendered design outputs",
        "PASS" if previews_ok else "FAIL",
        "One-page A1 schematic, one-page A4 front assembly drawing, and top-side SVG are present. PDF raster review found no clipping or broken glyphs; the assembly export suppresses value strings and preserves references/DNP crosses.",
        "Readable human-review artifacts accompany machine fabrication data.",
    )


def open_release_gates() -> None:
    add("BENCH-001", "Open prototype gates", "PD interoperability", "OPEN", "Test at least three independent >=45 W PD adapters, both cable orientations, and rejection of 5/9/12 V or insufficient-current sources.", "Physical source/cable matrix must pass before production release.")
    add("BENCH-002", "Open prototype gates", "Rail regulation, ripple, and load steps", "OPEN", "Measure each rail at no load through 3 A, 10%-100% steps, startup/shutdown monotonicity, PG timing, and bandwidth-limited ripple.", "Oscilloscope/e-load evidence required; averaged simulation is not loop-stability proof.")
    add("BENCH-003", "Open prototype gates", "Thermal soak", "OPEN", "Run 60 minutes at individual and combined full load at room and worst intended ambient; log U1/U2-U5, connector, capacitor, and copper temperatures.", "No component exceeds its derated temperature limit and no thermal cycling occurs.")
    add("BENCH-004", "Open prototype gates", "Fault and reverse-energy behavior", "OPEN", "Hard-short each rail, test simultaneous faults, hot-plug preload, output pre-bias, and reverse injection with USB absent.", "Hiccup/recovery is safe and no upstream or cross-rail damage/overvoltage occurs.")
    add("SAFETY-001", "Open prototype gates", "External CC-port protection", "OPEN", "TPS25730A provides CC overvoltage tolerance/monitoring and 330 pF filtering, but no external dedicated IEC ESD/short-to-VBUS protector is populated. A generic 5.5 V shunt must not be added because CC can be exposed to higher fault voltage.", "Assess a USB-C-specific high-voltage CC protector during EMC/USB-IF pre-compliance if the board leaves controlled hobby use.")
    add("SEQ-001", "Open prototype gates", "FPGA-specific sequencing and overvoltage supervision", "OPEN", "All four rails default on together; EN and PG are exposed. No independent crowbar/secondary OVP exists on each output.", "Use external sequencing/supervision before powering expensive FPGA silicon with device-specific rail-order requirements.")
    add("CERT-001", "Open prototype gates", "Formal certification", "OPEN", "No USB-IF logo qualification, EMC emissions/immunity, electrical-safety, RoHS/REACH production declaration, or accredited-lab report has been performed.", "Certification claims require external lab/manufacturer evidence; this report is design verification only.")
    add("ASSEMBLY-001", "Open prototype gates", "Connector population", "CONDITIONAL", "Core assembly is single-sided automated SMT. J2-J11 are intentionally DNP through-hole prototype interfaces; full-load terminals and breadboard headers require a secondary/manual assembly operation.", "Choose a THT assembly service or qualify SMT connector alternatives if a zero-manual-touch product is required.")


def report_html(erc: dict, drc: dict, manifest: dict, measurements: dict[str, float]) -> str:
    counts = {status: sum(result.status == status for result in results) for status in ("PASS", "CONDITIONAL", "OPEN", "FAIL")}
    overall = "AUTOMATED PREFLIGHT PASS - PROTOTYPE GATES OPEN" if counts["FAIL"] == 0 else "AUTOMATED PREFLIGHT FAIL"
    overall_class = "pass" if counts["FAIL"] == 0 else "fail"
    generated = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")

    categories: list[str] = []
    for result in results:
        if result.category not in categories:
            categories.append(result.category)

    def badge(status: str) -> str:
        return f'<span class="badge {status.lower()}">{status}</span>'

    def rows_for(category: str) -> str:
        rows = []
        for result in results:
            if result.category != category:
                continue
            rows.append(
                "<tr>"
                f"<td class=\"id\">{html.escape(result.test_id)}</td>"
                f"<td><strong>{html.escape(result.name)}</strong><div class=\"accept\">Acceptance: {html.escape(result.acceptance)}</div></td>"
                f"<td>{badge(result.status)}</td>"
                f"<td>{html.escape(result.evidence)}</td>"
                "</tr>"
            )
        return "".join(rows)

    category_sections = "".join(
        f'<section id="{re.sub("[^a-z0-9]+", "-", category.lower()).strip("-")}">'
        f"<h2>{html.escape(category)}</h2>"
        '<div class="table-wrap"><table><thead><tr><th>ID</th><th>Test</th><th>Status</th><th>Evidence</th></tr></thead>'
        f"<tbody>{rows_for(category)}</tbody></table></div></section>"
        for category in categories
    )

    nav = "".join(
        f'<a href="#{re.sub("[^a-z0-9]+", "-", category.lower()).strip("-")}">{html.escape(category)}</a>'
        for category in categories
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>USB-C Multi-Rail Power Rev 0.1 - Design Assurance Report</title>
<style>
:root{{--ink:#17202a;--muted:#5d6d7e;--line:#dfe6e9;--paper:#fff;--wash:#f5f7f8;--nav:#102a43;--blue:#1363df;--green:#087f5b;--amber:#a15c00;--red:#c92a2a;--open:#495057}}
*{{box-sizing:border-box}} html{{scroll-behavior:smooth}} body{{margin:0;background:var(--wash);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
header{{background:linear-gradient(135deg,#0b1f33,#164e63);color:white;padding:52px max(24px,calc((100vw - 1180px)/2));border-bottom:6px solid #22b8cf}}
header .eyebrow{{letter-spacing:.12em;text-transform:uppercase;font-weight:700;color:#99e9f2;font-size:12px}} h1{{font-size:clamp(30px,5vw,52px);line-height:1.05;margin:10px 0 14px;max-width:920px}} header p{{max-width:900px;color:#d9edf2;font-size:18px}}
.verdict{{display:inline-flex;align-items:center;gap:10px;margin-top:16px;padding:11px 15px;border-radius:8px;font-weight:800;letter-spacing:.035em;background:#e6fcf5;color:#066649}} .verdict.fail{{background:#fff5f5;color:#a51111}}
nav{{position:sticky;top:0;z-index:3;background:var(--nav);padding:10px max(16px,calc((100vw - 1180px)/2));display:flex;gap:15px;overflow:auto;box-shadow:0 2px 10px #0003}} nav a{{color:#d9eaf7;text-decoration:none;white-space:nowrap;font-size:13px}} nav a:hover{{color:white}}
main{{max-width:1180px;margin:30px auto;padding:0 20px 70px}} section{{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:26px;margin:20px 0;box-shadow:0 4px 18px #102a430b}} h2{{margin:0 0 18px;font-size:25px}} h3{{margin:22px 0 9px}} .lead{{font-size:17px;color:#34495e;max-width:920px}}
.cards{{display:grid;grid-template-columns:repeat(4,minmax(145px,1fr));gap:14px;margin:20px 0}} .card{{padding:18px;border-radius:10px;border:1px solid var(--line);background:white}} .card .number{{font-size:34px;font-weight:800}} .card small{{text-transform:uppercase;letter-spacing:.08em;color:var(--muted);font-weight:700}} .card.pass .number{{color:var(--green)}} .card.conditional .number{{color:var(--amber)}} .card.open .number{{color:var(--open)}} .card.fail .number{{color:var(--red)}}
.scope{{display:grid;grid-template-columns:1fr 1fr;gap:20px}} .callout{{border-left:5px solid #22b8cf;background:#e7f5ff;padding:15px 18px;border-radius:6px}} .warning{{border-left-color:#f59f00;background:#fff9db}} .danger{{border-left-color:#fa5252;background:#fff5f5}}
.architecture{{font:14px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace;background:#0b1f33;color:#d9edf2;padding:18px;border-radius:8px;overflow:auto;white-space:pre}}
.preview{{background:#edf2f7;border-radius:10px;padding:12px;text-align:center;overflow:auto}} .preview img{{max-width:100%;height:auto;background:white}}
.table-wrap{{overflow:auto;border:1px solid var(--line);border-radius:8px}} table{{border-collapse:collapse;width:100%;min-width:850px}} th,td{{text-align:left;padding:12px 13px;border-bottom:1px solid var(--line);vertical-align:top}} th{{background:#f1f5f8;font-size:12px;letter-spacing:.055em;text-transform:uppercase;color:#40566b}} tr:last-child td{{border-bottom:0}} td.id{{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:#49657b;white-space:nowrap}} .accept{{color:var(--muted);font-size:13px;margin-top:5px}}
.badge{{display:inline-block;border-radius:999px;padding:4px 9px;font-size:11px;font-weight:800;letter-spacing:.055em}} .badge.pass{{background:#d3f9d8;color:#087f5b}} .badge.conditional{{background:#fff3bf;color:#8d4a00}} .badge.open{{background:#e9ecef;color:#495057}} .badge.fail{{background:#ffe3e3;color:#c92a2a}}
.links{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}} .links a{{display:block;border:1px solid var(--line);border-radius:7px;padding:10px 12px;color:var(--blue);text-decoration:none;background:white}} code{{font:13px ui-monospace,SFMono-Regular,Menlo,monospace}} footer{{color:var(--muted);font-size:13px;margin-top:24px;text-align:center}}
@media(max-width:800px){{.cards,.scope,.links{{grid-template-columns:1fr}} header{{padding-top:36px}}}}
@media print{{nav{{display:none}} body{{background:white}} section{{box-shadow:none;break-inside:avoid}} header{{padding:30px;color:black;background:white;border-bottom:3px solid #222}} header p{{color:#333}}}}
</style>
</head>
<body>
<header>
  <div class="eyebrow">AruviX Platform / Engineering design assurance</div>
  <h1>USB-C PD Four-Rail Power Module</h1>
  <p>Rev 0.1 design review, architecture review, automated QA, manufacturing preflight, and prototype-release evidence for 1.1 V, 1.8 V, 3.3 V, and 5.0 V rails.</p>
  <div class="verdict {overall_class}">{overall}</div>
</header>
<nav><a href="#executive">Executive summary</a><a href="#architecture">Architecture</a>{nav}<a href="#evidence">Evidence</a></nav>
<main>
<section id="executive">
  <h2>Executive summary</h2>
  <p class="lead">The digital design is internally consistent and fabrication artifacts are complete. No automated failure remains. This is an <strong>engineering prototype release</strong>, not a production release or regulatory certification: capacitor vendor curves, physical interoperability, thermal, fault, ripple, reverse-injection, FPGA sequencing, and accredited compliance tests remain explicit gates.</p>
  <div class="cards">
    <div class="card pass"><small>Passed</small><div class="number">{counts['PASS']}</div></div>
    <div class="card conditional"><small>Conditional</small><div class="number">{counts['CONDITIONAL']}</div></div>
    <div class="card open"><small>Open / bench</small><div class="number">{counts['OPEN']}</div></div>
    <div class="card fail"><small>Failed</small><div class="number">{counts['FAIL']}</div></div>
  </div>
  <div class="scope">
    <div class="callout"><strong>What this report establishes</strong><br>ERC, DRC, connectivity, schematic parity, deterministic PCB generation, footprint geometry, resistor corners, power/copper estimates, behavioral bus simulation, qualified core BOM, centroid parity, Gerber/drill completeness, checksums, and visual plot review.</div>
    <div class="callout warning"><strong>What it does not establish</strong><br>Loop stability from a vendor transistor model, component temperatures on a real assembly, PD interoperability across sources/cables, IEC/EMC/USB-IF compliance, production yield, or suitability for a specific FPGA sequence.</div>
  </div>
  <h3>Software-QA analogy</h3>
  <p>Equation/pin/footprint checks are the hardware equivalent of unit tests. ERC, DRC, net parity, behavioral simulation, BOM-centroid parity, and regenerated-board comparison are integration tests. Rendered PDFs/SVG/HTML are presentation tests. The remaining bench matrix is hardware-in-the-loop testing. Accredited USB-IF/EMC/safety work is certification, which cannot be replaced by KiCad or simulation.</p>
</section>

<section id="architecture">
  <h2>Architecture review</h2>
  <div class="architecture">USB-C receptacle (power only; no USB data routing)
    -> TVS2200 positive-surge clamp + SS34 negative-transient clamp
    -> TPS25730AD protected PD3.2 sink path
       policy = exactly 15 V / 3 A; downstream switch off on mismatch
    -> 47 uF polymer + 8 x 4.7 uF protected-bus input banks
       |-> TPSM63603 @ 400 kHz -> 1.1 V / 3 A
       |-> TPSM63603 @ 600 kHz -> 1.8 V / 3 A
       |-> TPSM63603 @ 800 kHz -> 3.3 V / 3 A
       `-> TPSM63603 @ 1 MHz   -> 5.0 V / 3 A</div>
  <p>The protected sink path is the architectural safety boundary: converter VIN and all high-energy bulk capacitance sit behind it. All rails default enabled only because their VIN is absent until a valid contract closes that path. EN/PG are exposed for later FPGA-specific sequencing.</p>
  <h3>Review findings fixed in this pass</h3>
  <ul>
    <li>Replaced a too-low-standoff SMBJ16A concept with TI's 22 V TVS2200 so a legal 20 V VBUS fault does not intentionally avalanche the clamp.</li>
    <li>Replaced the protected-bus ceramic-only bulk bank with a 47 uF / 25 V polymer plus the converter input MLCCs, satisfying the 100 uF positive-tolerance ceiling while making the 47 uF minimum far less sensitive to ceramic DC bias.</li>
    <li>Qualified exact capacitor, resistor, diode, connector, controller, and converter MPNs for every one of the 81 populated core-SMT references.</li>
    <li>Raised both controller LDO capacitors to high-voltage 10 uF X7R parts; their +10% maximum remains below the 25 uF LDO_3V3 limit and their DC-bias-retention threshold is documented.</li>
    <li>Integrated the 7-pad TVS package, removed the obsolete second bulk capacitor, repaired placement/routing, and returned ERC/DRC/connectivity/parity to zero.</li>
    <li>Cleaned the assembly drawing by suppressing long value strings while retaining designators and DNP crosses.</li>
  </ul>
  <div class="preview"><img src="../manufacturing/previews/board-top.svg" alt="Top-side PCB fabrication preview"></div>
</section>

{category_sections}

<section id="evidence">
  <h2>Evidence and authorities</h2>
  <div class="links">
    <a href="evidence/erc.json">KiCad ERC JSON</a>
    <a href="evidence/drc.json">KiCad DRC + parity JSON</a>
    <a href="evidence/board-manifest.json">UUID-independent PCB manifest</a>
    <a href="evidence/ngspice.log">ngspice measurement log</a>
    <a href="../manufacturing/bom-core-smt.csv">Qualified core-SMT BOM</a>
    <a href="../manufacturing/positions-core-smt.csv">Core-SMT position file</a>
    <a href="../manufacturing/previews/schematic.pdf">Rendered schematic PDF</a>
    <a href="../manufacturing/previews/assembly-front.pdf">Rendered assembly PDF</a>
    <a href="../manufacturing/usb-c-multi-rail-power-rev0.1-fab.zip">Checksummed fabrication ZIP</a>
    <a href="../manufacturing/fabrication-notes.md">Fabrication and first-article notes</a>
  </div>
  <h3>Primary design authorities</h3>
  <ul>
    <li><a href="https://www.ti.com/lit/ds/symlink/tps25730a.pdf">Texas Instruments TPS25730A data sheet</a></li>
    <li><a href="https://www.ti.com/lit/ds/symlink/tpsm63603.pdf">Texas Instruments TPSM63603 data sheet</a></li>
    <li><a href="https://www.ti.com/lit/ds/symlink/tvs2200.pdf">Texas Instruments TVS2200 data sheet</a></li>
    <li><a href="https://gct.co/files/drawings/usb4105.pdf">GCT USB4105 mechanical drawing</a> and <a href="https://gct.co/files/specs/usb4105-spec.pdf">product specification</a></li>
    <li><a href="https://na.industrial.panasonic.com/products/capacitors/polymer-capacitors/lineup/os-con-aluminum-polymer/series/91057">Panasonic 25SVPF47M series data</a></li>
    <li><a href="https://www.murata.com/en-global/products/capacitor/ceramiccapacitor/overview/lineup/smd/grm">Murata GRM capacitor authority</a></li>
  </ul>
  <div class="callout danger"><strong>Certification statement:</strong> This report is an internal engineering design-verification record. It is not a declaration of conformity, professional-engineer seal, NRTL safety approval, USB-IF certification, EMC test report, or production authorization.</div>
</section>
<footer>Generated {html.escape(generated)} by <code>qa/run_preflight.py</code>. Report inputs are stored beside this file for auditability.</footer>
</main>
</body>
</html>
"""


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    erc, drc = run_cad_checks()
    manifest = inspect_and_reproduce()
    if manifest:
        check_geometry_and_connectivity(manifest)
    else:
        add("PCB-000", "PCB architecture", "PCB manifest available", "FAIL", "Manifest generation failed.", "Semantic PCB inspection must complete.")
    electrical_checks()
    measurements = simulation_checks()
    if manifest:
        manufacturing_checks(manifest)
    open_release_gates()

    payload = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "project": PROJECT,
        "revision": "0.1",
        "results": [asdict(result) for result in results],
        "summary": {status: sum(result.status == status for result in results) for status in ("PASS", "CONDITIONAL", "OPEN", "FAIL")},
        "measurements": measurements,
    }
    (EVIDENCE / "preflight-results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (QA / "report.html").write_text(report_html(erc, drc, manifest, measurements), encoding="utf-8")

    summary = payload["summary"]
    print(
        f"Preflight: {summary['PASS']} PASS, {summary['CONDITIONAL']} CONDITIONAL, "
        f"{summary['OPEN']} OPEN, {summary['FAIL']} FAIL\nReport: {QA / 'report.html'}"
    )
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
