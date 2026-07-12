#!/usr/bin/env python3
"""Run and report the rev-0.1 USB-C PD-trigger prototype release checks.

The report deliberately separates evidence that can be obtained from CAD,
calculation, and behavioral simulation from evidence that requires assembled
hardware or an accredited laboratory.  A green automated gate is not a product
certification.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


QA = Path(__file__).resolve().parent
ROOT = QA.parent
MANUFACTURING = ROOT / "manufacturing"
PROJECT = "usb-c-pd-trigger"
BOARD = ROOT / f"{PROJECT}.kicad_pcb"
SCHEMATIC = ROOT / f"{PROJECT}.kicad_sch"
PROJECT_FILE = ROOT / f"{PROJECT}.kicad_pro"
KICAD = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
KICAD_PYTHON = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/bin/python3"
)
NGSPICE = Path("/opt/homebrew/bin/ngspice")
EVIDENCE = QA / "evidence"
REPORT = QA / "report.html"


SOURCES = {
    "husb": (
        "Hynetek HUSB238A Rev. 0.1 data sheet",
        "https://www.hynetek.com/uploadfiles/site/219/news/"
        "24322c00-2276-4d74-98db-c74432318210.pdf",
    ),
    "husb_product": (
        "Hynetek HUSB238A product record",
        "https://en.hynetek.com/2643.html",
    ),
    "efuse": (
        "Texas Instruments TPS25947 Rev. C data sheet",
        "https://www.ti.com/lit/ds/symlink/tps25947.pdf",
    ),
    "tvs": (
        "Texas Instruments TVS2200 data sheet",
        "https://www.ti.com/lit/ds/symlink/tvs2200.pdf",
    ),
    "pmos": (
        "Diodes Incorporated DMP4015SSS data sheet",
        "https://www.diodes.com/datasheet/download/DMP4015SSS.pdf",
    ),
    "usb": (
        "GCT USB4105 B4 mechanical drawing",
        "https://gct.co/files/drawings/usb4105.pdf",
    ),
    "usb_product": (
        "GCT USB4105 product record",
        "https://gct.co/connector/usb4105",
    ),
    "pin_in_paste": (
        "GCT pin-in-paste process note",
        "https://gct.co/news/pin-in-paste",
    ),
    "selector": (
        "Grayhill 56A36-01-2-05N product record",
        "https://grayhill.com/products/rotational-controls/rotary-switches/"
        "56/56a36-01-2-05n/",
    ),
    "jst": (
        "JST SH connector data",
        "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf",
    ),
    "molex": (
        "Molex 43650-0210 product record",
        "https://www.molex.com/en-us/products/part-detail/436500210",
    ),
    "d2": (
        "Diodes Incorporated B340A data sheet",
        "https://www.diodes.com/datasheet/download/B340A.pdf",
    ),
    "d3": (
        "Nexperia BZT52H series data sheet",
        "https://assets.nexperia.com/documents/data-sheet/BZT52H_SER.pdf",
    ),
    "d5": (
        "Nexperia PMEG4010EH product record",
        "https://www.nexperia.com/product/PMEG4010EH",
    ),
}


@dataclass
class TestResult:
    test_id: str
    category: str
    title: str
    status: str
    requirement: str
    evidence: str
    interpretation: str
    sources: list[str]


@dataclass
class BenchProcedure:
    test_id: str
    title: str
    equipment: str
    procedure: str
    acceptance: str


def run_command(command: list[str], *, cwd: Path = ROOT) -> str:
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    transcript = (
        f"$ {' '.join(command)}\n"
        f"exit={completed.returncode}\n"
        f"{completed.stdout}{completed.stderr}\n"
    )
    if completed.returncode:
        raise RuntimeError(transcript)
    return transcript


def refresh_evidence() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    required = [KICAD, KICAD_PYTHON, NGSPICE]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise RuntimeError(f"Required release tools are missing: {', '.join(missing)}")

    commands = [
        [
            str(KICAD), "sch", "erc", "--format", "json", "--output",
            str(QA / "erc.json"), "--severity-all", "--exit-code-violations",
            str(SCHEMATIC),
        ],
        [
            str(KICAD), "pcb", "drc", "--format", "json", "--output",
            str(QA / "drc.json"), "--severity-all", "--exit-code-violations",
            "--schematic-parity", "--refill-zones", str(BOARD),
        ],
        [
            str(NGSPICE), "-b", "-o", str(QA / "ngspice.log"),
            str(QA / "simulation" / "pd_trigger_behavioral.cir"),
        ],
        [
            str(KICAD_PYTHON), str(QA / "inspect_board.py"), str(BOARD),
            "--output", str(QA / "board-manifest.json"),
        ],
        [
            str(KICAD), "pcb", "render", "--width", "1800", "--height", "1200",
            "--side", "top", "--perspective", "--rotate", "325,0,35",
            "--background", "opaque", "--quality", "high", "--floor",
            "--output", str(EVIDENCE / "board-3d-isometric.png"), str(BOARD),
        ],
        [sys.executable, str(MANUFACTURING / "generate_outputs.py")],
    ]
    transcripts = [run_command(command) for command in commands]
    (EVIDENCE / "tool-runs.log").write_text("\n".join(transcripts), encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ngspice_measurements(path: Path) -> dict[str, float]:
    pattern = re.compile(
        r"^\s*([a-zA-Z][a-zA-Z0-9_]*)\s*=\s*"
        r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",
        re.IGNORECASE,
    )
    values: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = pattern.match(line)
        if match:
            values[match.group(1)] = float(match.group(2))
    return values


def close(actual: float, expected: float, tolerance: float) -> bool:
    return math.isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance)


def h(value: object) -> str:
    return html.escape(str(value), quote=True)


def source_links(keys: Iterable[str]) -> str:
    links = []
    for key in keys:
        title, url = SOURCES[key]
        links.append(f'<a href="{h(url)}">{h(title)}</a>')
    return ", ".join(links)


def build_results() -> tuple[list[TestResult], list[BenchProcedure], dict]:
    erc = load_json(QA / "erc.json")
    drc = load_json(QA / "drc.json")
    manifest = load_json(QA / "board-manifest.json")
    project = load_json(PROJECT_FILE)
    bom = load_csv(MANUFACTURING / "bom-core-smt.csv")
    positions = load_csv(MANUFACTURING / "positions-core-smt.csv")
    spice = ngspice_measurements(QA / "ngspice.log")
    board = manifest["board"]
    metrics = manifest["metrics"]
    footprints = {fp["reference"]: fp for fp in board["footprints"]}
    bom_by_ref = {row["Reference"]: row for row in bom}
    results: list[TestResult] = []

    def add(
        test_id: str,
        category: str,
        title: str,
        passed: bool,
        requirement: str,
        evidence: str,
        interpretation: str,
        sources: Iterable[str] = (),
    ) -> None:
        results.append(TestResult(
            test_id, category, title, "PASS" if passed else "FAIL", requirement,
            evidence, interpretation, list(sources),
        ))

    def fixed(
        test_id: str,
        category: str,
        title: str,
        status: str,
        requirement: str,
        evidence: str,
        interpretation: str,
        sources: Iterable[str] = (),
    ) -> None:
        results.append(TestResult(
            test_id, category, title, status, requirement, evidence,
            interpretation, list(sources),
        ))

    def fp_value(reference: str) -> str:
        return footprints[reference]["value"]

    def fp_field(reference: str, field: str) -> str:
        return footprints[reference]["fields"].get(field, "")

    def pad_nets(reference: str) -> dict[str, set[str]]:
        answer: dict[str, set[str]] = defaultdict(set)
        for pad in footprints[reference]["pads"]:
            answer[pad["number"]].add(pad["net"])
        return answer

    def pads_are(reference: str, expected: dict[str, str]) -> bool:
        actual = pad_nets(reference)
        return all(actual.get(number) == {net} for number, net in expected.items())

    # Architecture and explicit safety contracts.
    frozen = {
        "J1": "USB4105-GF-A-120",
        "U1": "HUSB238A-BB001",
        "U2": "TPS259470ARPWR",
        "Q1": "DMP4015SSS-13",
        "D1": "TVS2200DRVR",
        "J4": "43650-0210",
    }
    add(
        "ARC-001", "Architecture", "Critical devices are frozen to orderable parts",
        all(fp_field(ref, "MPN") == mpn for ref, mpn in frozen.items()),
        "Every safety- or power-critical device has an exact manufacturer part number.",
        "; ".join(f"{ref}={fp_field(ref, 'MPN')}" for ref in frozen),
        "Avoids designing around a generic symbol whose package or behavior can change.",
        ("husb", "efuse", "tvs", "pmos", "usb", "molex"),
    )
    selector_expected = {
        "1": "/SNK_VSET", "2": "/HUSB_EN_N", "3": "/VSET_5", "4": "/GND",
        "5": "/VSET_9", "6": "/GND", "7": "/VSET_12", "8": "/GND",
        "9": "/VSET_15", "10": "/GND", "11": "/VSET_20", "12": "/GND",
    }
    add(
        "ARC-002", "Architecture", "Selector connector implements dual-pole interlock",
        pads_are("J2", selector_expected),
        "One pole selects VSET while a second pole enables the controller only at detents.",
        "J2 semantic pad/net matrix matches the 12-wire harness specification.",
        "The selected Grayhill part is non-shorting, so transition gaps release EN_N before "
        "an open VSET can be sampled.", ("husb", "selector", "jst"),
    )
    add(
        "ARC-003", "Architecture", "PD contract switch precedes protected output",
        pads_are("Q1", {
            "1": "/VBUS_RAW", "2": "/VBUS_RAW", "3": "/VBUS_RAW",
            "4": "/PMOS_GATE", "5": "/PD_VBUS", "6": "/PD_VBUS",
            "7": "/PD_VBUS", "8": "/PD_VBUS",
        }) and pads_are("U2", {"5": "/PD_VBUS", "6": "/VOUT"}),
        "Raw VBUS must not reach VOUT before a valid PD contract and eFuse enable.",
        "J1/VBUS_RAW → Q1/PD_VBUS → U2/VOUT is present in the PCB netlist.",
        "The HUSB gate-controlled PMOS is the contract boundary; the eFuse is a second "
        "independent protection layer.", ("husb", "pmos", "efuse"),
    )
    add(
        "ARC-004", "Architecture", "Output interfaces enforce full-load versus breadboard use",
        pads_are("J4", {"1": "/VOUT", "2": "/GND"})
        and footprints["J5"]["dnp"]
        and "BREADBOARD" in fp_value("J5"),
        "The 3 A connection is populated; the breadboard header is optional and limited to 0.5 A.",
        f"J4={fp_field('J4', 'MPN')} populated; J5 DNP={footprints['J5']['dnp']}.",
        "A solderless breadboard is not part of the 3 A qualification path.", ("molex",),
    )
    add(
        "ARC-005", "Architecture", "Unsupported high-voltage USB-PD modes are excluded",
        "HUSB238A-BB001" == fp_value("U1") and "20V" in project["text_variables"]["PD_SELECTION"],
        "Limit the module to fixed SPR PDOs at 5/9/12/15/20 V and 3 A preferred.",
        "The frozen BB001 controller and project status intentionally exclude PPS, AVS, EPR, and 5 A.",
        "Keeping scope explicit prevents selector labels from being interpreted as arbitrary-PD support.",
        ("husb", "husb_product"),
    )

    # CAD gates.
    erc_violations = sum(len(sheet["violations"]) for sheet in erc["sheets"])
    add(
        "CAD-001", "CAD integrity", "Electrical rules check",
        erc_violations == 0, "KiCad ERC reports no error, warning, or exclusion result.",
        f"KiCad {erc['kicad_version']}: {erc_violations} ERC violations.",
        "Comparable to a compiler/static-analysis gate for the schematic.",
    )
    add(
        "CAD-002", "CAD integrity", "Physical design rules check",
        len(drc["violations"]) == 0, "KiCad DRC reports no error, warning, or exclusion result.",
        f"KiCad {drc['kicad_version']}: {len(drc['violations'])} DRC violations.",
        "Checks clearance, shorts, outline, courtyard, silkscreen, mask, thermal, and routing rules.",
    )
    add(
        "CAD-003", "CAD integrity", "PCB connectivity is complete",
        len(drc["unconnected_items"]) == 0, "No unrouted or dangling PCB net item remains.",
        f"Unconnected items: {len(drc['unconnected_items'])}.",
        "Comparable to a connectivity/integration test for the routed netlist.",
    )
    add(
        "CAD-004", "CAD integrity", "Schematic/PCB parity",
        len(drc["schematic_parity"]) == 0, "Every PCB component field and net agrees with the schematic.",
        f"Schematic parity issues: {len(drc['schematic_parity'])}.",
        "Prevents a routed PCB from silently diverging from the reviewed schematic and BOM.",
    )
    exclusions = (
        project["board"]["design_settings"].get("drc_exclusions", [])
        + project["erc"].get("erc_exclusions", [])
    )
    add(
        "CAD-005", "CAD integrity", "No item-specific ERC/DRC waiver",
        not exclusions, "Release data must contain no hidden per-item exclusions.",
        f"Project exclusions: {len(exclusions)}.",
        "Every reported finding had to be fixed instead of waived.",
    )
    ignored_drc = {item["key"] for item in drc["ignored_checks"]}
    expected_ignored_drc = {
        "tuning_profile_track_geometries", "footprint_filters_mismatch",
        "footprint_type_mismatch",
    }
    add(
        "CAD-006", "CAD integrity", "Ignored-rule policy is narrow and audited",
        ignored_drc == expected_ignored_drc
        and "missing_courtyard" not in ignored_drc
        and "track_not_centered_on_via" not in ignored_drc,
        "Only inapplicable footprint-filter/type and tuning-profile classes may be ignored.",
        "Ignored DRC classes: " + ", ".join(sorted(ignored_drc)) + ".",
        "Courtyard and via-centering checks were explicitly re-enabled and now pass. The two "
        "footprint metadata classes are inapplicable to custom mixed-pad thermal footprints; "
        "tuning profiles are not used.",
    )

    dimensions = board["dimensions"]
    add(
        "PCB-001", "PCB and footprint review", "Board outline and layer stack",
        dimensions["width_mm"] == 105.0 and dimensions["height_mm"] == 75.0
        and dimensions["edge_segments"] == 4 and board["copper_layers"] == 4,
        "The released outline is a closed 105 x 75 mm rectangle on a four-copper-layer stack.",
        f"{dimensions['width_mm']} x {dimensions['height_mm']} mm; "
        f"{dimensions['edge_segments']} edge segments; {board['copper_layers']} copper layers.",
        "Matches the fabrication notes and plane architecture.",
    )
    required_zones = {
        ("/GND", "F.Cu"), ("/GND", "In1.Cu"), ("/GND", "B.Cu"),
        ("/VBUS_RAW", "F.Cu"), ("/VBUS_RAW", "In2.Cu"),
        ("/PD_VBUS", "F.Cu"), ("/PD_VBUS", "In2.Cu"),
        ("/VOUT", "F.Cu"), ("/VOUT", "In2.Cu"),
        ("/USB_SHIELD", "B.Cu"),
    }
    actual_zones = {(zone["net"], zone["layer"]) for zone in board["zones"]}
    add(
        "PCB-002", "PCB and footprint review", "Power and ground plane topology",
        required_zones == actual_zones,
        "Ground owns In1; raw, contracted, and output power use distinct F.Cu/In2 regions.",
        f"Verified {len(actual_zones)} named zones: "
        + ", ".join(f"{net}@{layer}" for net, layer in sorted(actual_zones)) + ".",
        "Distinct power islands prevent raw VBUS from bypassing Q1 or the eFuse.",
    )
    via_counts = Counter(
        via["net"] for via in board["vias"]
        if via["net"] in {"/GND", "/VBUS_RAW", "/PD_VBUS", "/VOUT"}
    )
    add(
        "PCB-003", "PCB and footprint review", "Power-plane transfer vias",
        via_counts["/GND"] >= 40 and via_counts["/VBUS_RAW"] >= 8
        and via_counts["/PD_VBUS"] >= 10 and via_counts["/VOUT"] >= 15,
        "Each high-current island has multiple plane-transfer vias; ground has distributed stitching.",
        ", ".join(f"{net}={via_counts[net]}" for net in sorted(via_counts)) + ".",
        "This is a topology check, not a substitute for temperature and voltage-drop measurement.",
    )
    j1 = footprints["J1"]
    j1_library = manifest["library_footprints"]["USB4105"]

    def relative_pad_signature(fp: dict, relative: bool) -> list[tuple]:
        ox, oy = (0.0, 0.0) if relative else fp["position_mm"]
        return sorted((
            pad["number"], round(pad["position_mm"][0] - ox, 4),
            round(pad["position_mm"][1] - oy, 4), tuple(pad["size_mm"]),
            tuple(pad["drill_mm"]), pad["shape"],
        ) for pad in fp["pads"])

    add(
        "PCB-004", "PCB and footprint review", "USB4105 land pattern matches KiCad library geometry",
        j1["rotation_deg"] == 0.0
        and relative_pad_signature(j1, False) == relative_pad_signature(j1_library, True),
        "The board copy must match the reviewed GCT USB4105 KiCad land pattern.",
        f"Board pads={len(j1['pads'])}; library pads={len(j1_library['pads'])}; exact semantic match.",
        "Includes 16 signal/power contacts, four shield stakes, and two locating holes.",
        ("usb",),
    )
    edge_datum = dimensions["bottom_mm"] - j1["position_mm"][1]
    add(
        "PCB-005", "PCB and footprint review", "USB-C connector edge datum",
        close(edge_datum, 3.675, 0.001),
        "The USB4105 footprint origin is 3.675 mm inside the mating board edge.",
        f"Edge datum = {edge_datum:.3f} mm.",
        "Places the receptacle shell and mating face at the intended board edge.", ("usb",),
    )
    u2 = footprints["U2"]
    u2_library = manifest["library_footprints"]["TPS259470_RPW"]
    add(
        "PCB-006", "PCB and footprint review", "TPS259470 RPW land pattern is synchronized",
        u2["rotation_deg"] == 0.0
        and relative_pad_signature(u2, False) == relative_pad_signature(u2_library, True),
        "The routed board copy must exactly match the qualified local RPW footprint.",
        f"Board pad objects={len(u2['pads'])}; library pad objects={len(u2_library['pads'])}.",
        "Split rectangles reproduce TI's L-shaped RPW pads while retaining correct pad numbers.",
        ("efuse",),
    )
    add(
        "PCB-007", "PCB and footprint review", "Full-load output footprint and polarity",
        footprints["J4"]["fpid"].endswith("43650-0210_1x02-1MP_P3.00mm_Horizontal_PnP")
        and pads_are("J4", {"1": "/VOUT", "2": "/GND"})
        and len([p for p in footprints["J4"]["pads"] if p["number"] == "MP"]) == 2,
        "J4 uses the PnP-capable Molex footprint, correct polarity, and both retention holes.",
        "Pin 1=VOUT; pin 2=GND; two 2.54 mm mechanical retention holes.",
        "Connector pinout must also be verified on the first harness.", ("molex",),
    )
    add(
        "PCB-008", "PCB and footprint review", "Clamp packages match exact orderable parts",
        fp_value("D2") == "B340A" and fp_field("D2", "MPN") == "B340A-13-F"
        and footprints["D2"]["fpid"] == "Diode_SMD:D_SMA"
        and fp_value("D5") == "PMEG4010EH"
        and fp_field("D5", "MPN") == "PMEG4010EH,115"
        and footprints["D5"]["fpid"] == "Diode_SMD:D_SOD-123F",
        "The input and output negative clamps must have orderable numbers matching their land patterns.",
        "D2=B340A-13-F/SMA; D5=PMEG4010EH,115/SOD123F.",
        "Closes the package mismatch and unsubstantiated-order-code findings from review.",
        ("d2", "d5"),
    )

    # Electrical corner analysis.
    values = {ref: fp_value(ref) for ref in footprints}
    strap_expected = {
        "R7": "0R 1%", "R8": "3.00k 1%", "R9": "6.04k 1%",
        "R10": "11.0k 1%", "R11": "19.1k 1%", "R3": "21.0k 1%",
    }
    add(
        "ELE-001", "Electrical analysis", "PD voltage and current straps",
        all(values[ref] == value for ref, value in strap_expected.items()),
        "VSET implements 5/9/12/15/20 V; ISET requests 3 A preferred.",
        "; ".join(f"{ref}={values[ref]}" for ref in strap_expected) + ".",
        "All six strap components are 1% parts and match the controller table.", ("husb",),
    )
    add(
        "ELE-002", "Electrical analysis", "High-voltage eFuse enable method",
        values["R12"] == "470k 1%" and "R13" not in footprints
        and 470_000 * 0.99 >= 350_000,
        "Use TI's high-voltage pull-up method: R12(min) >= 350 kΩ and no lower divider leg.",
        f"R12(min)={470_000 * 0.99 / 1000:.1f} kΩ; R13 absent; internal UVP=2.44–2.64 V.",
        "Avoids exceeding the 6.5 V absolute maximum of EN/UVLO at a 20 V contract.", ("efuse",),
    )
    rtop, rbottom = 1.74e6, 100e3
    ovlo_min = 1.183 * (1 + rtop * 0.99 / (rbottom * 1.01))
    ovlo_typ = 1.200 * (1 + rtop / rbottom)
    ovlo_max = 1.223 * (1 + rtop * 1.01 / (rbottom * 0.99))
    ov_pin_21_worst = 21 * (rbottom * 1.01) / (rtop * 0.99 + rbottom * 1.01)
    add(
        "ELE-003", "Electrical analysis", "OVLO tolerance window",
        ovlo_min > 21.0 and ovlo_max < 23.0 and ov_pin_21_worst < 1.183,
        "Pass the USB-PD 20 V +5% high line and trip below the eFuse's 23 V recommended maximum.",
        f"Trip window={ovlo_min:.3f}–{ovlo_max:.3f} V; nominal={ovlo_typ:.3f} V; "
        f"worst OVLO pin at 21 V={ov_pin_21_worst:.3f} V.",
        "Includes resistor tolerance and TI threshold limits at the specified data-sheet conditions; "
        "bench overshoot remains an open test.", ("efuse",),
    )
    r_ilim = 976.0
    ilim_min = 3.960 * 750 / (r_ilim * 1.01)
    ilim_typ = 4.452 * 750 / r_ilim
    ilim_max = 4.840 * 750 / (r_ilim * 0.99)
    add(
        "ELE-004", "Electrical analysis", "eFuse current-limit tolerance",
        ilim_min >= 3.0 and ilim_max < 3.8,
        "The low limit corner must pass 3 A; the high corner must remain bounded for protection testing.",
        f"Calculated ILIM={ilim_min:.3f}/{ilim_typ:.3f}/{ilim_max:.3f} A min/typ/max.",
        "The nominal margin avoids nuisance limiting, but connector/cable drop and temperature are bench items.",
        ("efuse",),
    )
    timer_min_ms = 2.2e-9 * 0.95 * 1.286 / 2.5e-6 * 1000
    timer_typ_ms = 2.2e-9 * 1.510 / 1.8e-6 * 1000
    timer_max_ms = 2.2e-9 * 1.05 * 1.741 / 1.2e-6 * 1000
    add(
        "ELE-005", "Electrical analysis", "Overcurrent timer range",
        timer_min_ms > 1.0 and timer_max_ms < 3.5,
        "The 2.2 nF timer must produce a bounded millisecond-scale transient-current window.",
        f"Calculated timer={timer_min_ms:.3f}/{timer_typ_ms:.3f}/{timer_max_ms:.3f} ms min/typ/max.",
        "Limits energy during sustained overload while tolerating short benign transients.", ("efuse",),
    )
    slew_v_per_ms = 2.0 / 0.330
    rise_20_ms = 20.0 / slew_v_per_ms
    cap_inrush_a = 10e-6 * slew_v_per_ms * 1000
    add(
        "ELE-006", "Electrical analysis", "Programmed output slew and capacitive inrush",
        5.9 < slew_v_per_ms < 6.2 and cap_inrush_a < 0.07,
        "The 330 pF dVdt capacitor must limit charging of the fitted 10 µF output capacitor.",
        f"Slew={slew_v_per_ms:.3f} V/ms; 20 V rise≈{rise_20_ms:.3f} ms; "
        f"ideal C·dV/dt={cap_inrush_a * 1000:.1f} mA.",
        "External load capacitance and cable behavior are not included and require oscilloscope validation.",
        ("efuse",),
    )
    sense_max = 21 * (33e3 * 1.01) / (187e3 * 0.99 + 33e3 * 1.01)
    add(
        "ELE-007", "Electrical analysis", "Output-sense ADC ceiling",
        sense_max < 3.3 and values["R18"] == "187k 1%" and values["R19"] == "33.0k 1%",
        "VOUT_SENSE must remain below 3.3 V at 21 V with 1% divider tolerances.",
        f"Worst calculated VOUT_SENSE={sense_max:.3f} V at 21 V.",
        "The receiving ADC still needs a 3.3 V-tolerant input and common board ground.",
    )
    efuse_typ_w = 3.0**2 * 0.0282
    efuse_max_w = 3.0**2 * 0.045
    # DMP4015SSS is specified at 15 mOhm max for VGS=-4.5 V. That is the
    # applicable worst case at a 5 V contract because R6=100 kOhm and R5=10
    # kOhm divide the open-drain gate drive to about -4.5 V. The lower 11 mOhm
    # limit applies at VGS=-10 V, reached only at higher contracts after D3
    # clamps the gate-source voltage.
    pmos_max_w = 3.0**2 * 0.015
    fixed(
        "ELE-008", "Electrical analysis", "3 A conduction-loss estimate",
        "CONDITIONAL", "Estimate room-temperature switch dissipation and reserve physical thermal closure.",
        f"eFuse={efuse_typ_w:.3f} W typ/{efuse_max_w:.3f} W max; "
        f"PMOS≤{pmos_max_w:.3f} W at the 5 V / approximately -4.5 V VGS corner; "
        f"combined maximum estimate={efuse_max_w + pmos_max_w:.3f} W.",
        "The arithmetic passes plausibility review, but hot RDS(on), enclosure, airflow, copper, and "
        "ambient require a 3 A thermal soak before product use.", ("efuse", "pmos"),
    )
    add(
        "ELE-009", "Electrical analysis", "PMOS gate-source protection",
        values["R5"] == "10k" and values["R6"] == "100k"
        and fp_value("D3") == "BZT52H-C10"
        and fp_field("D3", "MPN") == "BZT52H-C10,115",
        "Gate drive is current-limited, defaults off, and is clamped to approximately 10 V VGS.",
        "R5=10 kΩ series; R6=100 kΩ source-to-gate; D3=BZT52H-C10,115.",
        "Protects the ±20 V PMOS gate while preserving the HUSB open-drain gate function.",
        ("husb", "pmos", "d3"),
    )
    fixed(
        "ELE-010", "Electrical analysis", "TVS-to-eFuse surge margin",
        "CONDITIONAL", "A downstream absolute-maximum rating needs guaranteed margin above the clamp waveform.",
        "TVS2200 maximum clamp is 28.4 V at the cited 40 A condition; TPS25947 IN absolute maximum is 28 V.",
        "Normal USB-PD high line is covered, but the worst cited surge point has no guaranteed 0.4 V "
        "margin. IEC surge/ESD testing and, if necessary, a revised clamp architecture remain open.",
        ("tvs", "efuse"),
    )
    add(
        "ELE-011", "Electrical analysis", "Power connectors exceed the 3 A target",
        fp_field("J1", "MPN") == "USB4105-GF-A-120"
        and fp_field("J4", "MPN") == "43650-0210",
        "The input and full-load output connector families must be manufacturer-rated above 3 A.",
        "GCT lists 5 A collective VBUS for USB4105; Molex lists 8.5 A per contact for 43650-0210.",
        "Ratings assume correct PCB process, mating parts, crimps, wire, and temperature rise.",
        ("usb_product", "molex"),
    )
    add(
        "ELE-012", "Electrical analysis", "eFuse fault pin is isolated from high voltage",
        all(footprints[ref]["dnp"] for ref in ("R16", "R21", "D7"))
        and footprints["J6"]["dnp"]
        and pads_are("U2", {"4": "/EFUSE_FLT_N"})
        and pads_are("J6", {"3": "/EFUSE_FLT_N"}),
        "The 5 V recommended / 6.5 V absolute-maximum FLT pin must not be pulled toward 20 V.",
        "R16, R21, D7, and J6 are DNP in the core build; FLT remains an open-drain debug net.",
        "Use J6 only in a debug build with an external pull-up of 5 V or less. The legacy "
        "VOUT-powered pull-up/LED footprints must never be populated.", ("efuse",),
    )

    # Behavioral simulation.
    expected_spice = {
        "vset_5": (0.0, 1e-5), "vset_9": (0.300, 1e-4),
        "vset_12": (0.604, 1e-4), "vset_15": (1.100, 1e-4),
        "vset_20": (1.910, 1e-4),
    }
    add(
        "SIM-001", "Behavioral simulation", "VSET strap voltages",
        all(name in spice and close(spice[name], target, tol)
            for name, (target, tol) in expected_spice.items()),
        "A nominal 100 µA strap source must create the five intended analog codes.",
        "; ".join(f"{name}={spice.get(name, float('nan')):.6g} V" for name in expected_spice) + ".",
        "Confirms value encoding and simulator/netlist arithmetic.", ("husb",),
    )
    add(
        "SIM-002", "Behavioral simulation", "Break-before-make output interlock",
        spice.get("gap_5_to_9_max", 1.0) < 1e-6
        and spice.get("gap_9_to_20_max", 1.0) < 1e-6
        and close(spice.get("contract_5", -1), 5.0, 1e-4)
        and close(spice.get("contract_9", -1), 9.0, 1e-4)
        and close(spice.get("contract_20", -1), 20.0, 1e-4),
        "Contract output must be zero in both modeled transition gaps and correct at detents.",
        f"Contracts={spice.get('contract_5')}/{spice.get('contract_9')}/"
        f"{spice.get('contract_20')} V; gaps={spice.get('gap_5_to_9_max')}/"
        f"{spice.get('gap_9_to_20_max')} V.",
        "Confirms the intended interlock state sequence; physical switch timing remains a bench test.",
        ("selector",),
    )
    add(
        "SIM-003", "Behavioral simulation", "High-line dividers",
        close(spice.get("ov_at_21v", -1), 1.14130, 1e-4)
        and close(spice.get("sense_at_21v", -1), 3.15, 1e-4),
        "At 21 V nominal components produce the expected OVLO and output-sense voltages.",
        f"OVLO={spice.get('ov_at_21v'):.5f} V; SENSE={spice.get('sense_at_21v'):.5f} V.",
        "Cross-checks the independent Python corner calculations.", ("efuse",),
    )
    add(
        "SIM-004", "Behavioral simulation", "Programmed-ramp capacitor current",
        close(abs(spice.get("ramp_current_min", 0.0)), 0.0606061, 0.0001),
        "The ideal 20 V/3.3 ms ramp into 10 µF should draw about 60.6 mA.",
        f"Measured minimum source current={spice.get('ramp_current_min'):.7f} A.",
        "Confirms the sign and magnitude of C·dV/dt in the behavioral model.",
    )
    fixed(
        "SIM-005", "Behavioral simulation", "Vendor-model coverage",
        "CONDITIONAL", "Simulation must not be represented as transistor-level controller/eFuse validation.",
        "The ngspice deck models straps, ideal interlock switching, resistor dividers, and an ideal dVdt ramp.",
        "HUSB238A negotiation state machines, TPS25947 analog dynamics, parasitics, thermal behavior, "
        "cable/source behavior, and component statistical distributions are not vendor-modeled.",
        ("husb", "efuse"),
    )

    # Manufacturing integration.
    required_gerbers = {
        f"{PROJECT}-F_Cu.gtl", f"{PROJECT}-In1_Cu.g1", f"{PROJECT}-In2_Cu.g2",
        f"{PROJECT}-B_Cu.gbl", f"{PROJECT}-F_Paste.gtp", f"{PROJECT}-B_Paste.gbp",
        f"{PROJECT}-F_Mask.gts", f"{PROJECT}-B_Mask.gbs",
        f"{PROJECT}-F_Silkscreen.gto", f"{PROJECT}-B_Silkscreen.gbo",
        f"{PROJECT}-Edge_Cuts.gm1", f"{PROJECT}-job.gbrjob",
    }
    actual_gerbers = {path.name for path in (MANUFACTURING / "gerbers").iterdir() if path.is_file()}
    add(
        "MFG-001", "Manufacturing package", "Complete four-layer Gerber set",
        required_gerbers == actual_gerbers,
        "All copper, mask, paste, silkscreen, outline, and job files must be present.",
        f"Expected and found {len(actual_gerbers)} Gerber artifacts.",
        "Package contents are exact, not inferred from editor state.",
    )
    required_drills = {
        f"{PROJECT}-PTH.drl", f"{PROJECT}-NPTH.drl",
        f"{PROJECT}-PTH-drl_map.pdf", f"{PROJECT}-NPTH-drl_map.pdf", "drill-report.txt",
    }
    actual_drills = {path.name for path in (MANUFACTURING / "drills").iterdir() if path.is_file()}
    add(
        "MFG-002", "Manufacturing package", "Separated plated/non-plated drill data",
        required_drills == actual_drills,
        "PTH and NPTH Excellon files, maps, and drill report must be present.",
        f"Expected and found {len(actual_drills)} drill artifacts.",
        "Protects connector retention holes and locating holes from plating ambiguity.",
    )
    bom_refs = set(bom_by_ref)
    position_refs = {row["Ref"] for row in positions}
    add(
        "MFG-003", "Manufacturing package", "BOM and placement parity",
        bom_refs == position_refs and len(bom_refs) == 38,
        "Every populated SMT BOM reference appears exactly once in the placement file and vice versa.",
        f"Core BOM references={len(bom_refs)}; placement references={len(position_refs)}; set delta="
        f"{sorted(bom_refs ^ position_refs)}.",
        "Comparable to a manufacturing integration test between schematic and PCB exports.",
    )
    missing_order_fields = [
        row["Reference"] for row in bom
        if not row["Manufacturer"] or not row["MPN"] or not row["Qualification"]
    ]
    provisional = [
        row["Reference"] for row in bom
        if row["Qualification"].startswith("PROVISIONAL")
    ]
    add(
        "MFG-004", "Manufacturing package", "Core BOM has resolved orderable fields",
        not missing_order_fields and not provisional,
        "Every populated row needs manufacturer, exact MPN, and a non-provisional qualification state.",
        f"Missing fields={missing_order_fields}; provisional rows={provisional}.",
        "Passives remain a proposed AVL and must be availability-checked at purchase time.",
    )
    dnp_refs = {ref for ref, fp in footprints.items() if fp["dnp"]}
    add(
        "MFG-005", "Manufacturing package", "DNP items excluded from core placement",
        not (dnp_refs & position_refs) and len(dnp_refs) == metrics["dnp_footprints"],
        "Test points, optional headers, and build options must not enter the core SMT placement list.",
        f"DNP footprints={len(dnp_refs)}; DNP/placement intersection={sorted(dnp_refs & position_refs)}.",
        "Prevents automated assembly from populating breadboard/debug options by accident.",
    )
    add(
        "MFG-006", "Manufacturing package", "Critical automated-placement parts present",
        {"J1", "J2", "J4", "U1", "U2", "D1", "Q1"}.issubset(position_refs),
        "All core connectors and protection devices must be in the SMT position file.",
        "Verified J1, J2, J4, U1, U2, D1, and Q1 in positions-core-smt.csv.",
        "The external rotary switch and harness remain a separate mechanical BOM.",
    )
    checksum_failures: list[str] = []
    checksum_entries = 0
    for line in (MANUFACTURING / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        expected, relative = line.split("  ", 1)
        target = MANUFACTURING / relative
        checksum_entries += 1
        if not target.is_file() or sha256(target) != expected:
            checksum_failures.append(relative)
    add(
        "MFG-007", "Manufacturing package", "Fabrication evidence hashes verify",
        not checksum_failures and checksum_entries >= 20,
        "Every file enumerated in SHA256SUMS must exist and match its digest.",
        f"Verified {checksum_entries} artifacts; failures={checksum_failures}.",
        "Detects accidental edits or partial package copies after release generation.",
    )
    archive = MANUFACTURING / f"{PROJECT}-rev0.1-prototype-fab.zip"
    with zipfile.ZipFile(archive) as bundle:
        archive_names = set(bundle.namelist())
    add(
        "MFG-008", "Manufacturing package", "Prototype archive is readable and self-describing",
        "SHA256SUMS" in archive_names
        and "fabrication-notes.md" in archive_names
        and "selector-harness-spec.md" in archive_names
        and any(name.endswith(".d356") for name in archive_names),
        "The fabrication ZIP must open and include checksums, notes, harness spec, and IPC-D-356 data.",
        f"Archive entries={len(archive_names)}; size={archive.stat().st_size / 1024:.1f} KiB.",
        "The ZIP is suitable for prototype quotation, subject to the explicit first-article conditions.",
    )
    fixed(
        "MFG-009", "Manufacturing package", "USB-C shell-stake solder process",
        "CONDITIONAL", "J1's four pin-in-paste stakes require assembler-defined paste volume and first-article proof.",
        "Standard F.Paste contains the SMT tails; fabrication notes require stencil overprint or controlled jet "
        "dispensing for the four shell stakes plus X-ray/retention acceptance.",
        "Do not release volume assembly until solder fill, voiding, coplanarity, and connector retention pass.",
        ("usb", "pin_in_paste"),
    )
    proposed_avl = [row["Reference"] for row in bom if row["Qualification"] == "PROPOSED_AVL"]
    fixed(
        "MFG-010", "Manufacturing package", "Purchase-time AVL and lifecycle check",
        "CONDITIONAL", "Supplier stock, lifecycle, date code, authorized channel, and alternates are time-sensitive.",
        f"Proposed-AVL rows={len(proposed_avl)} ({', '.join(proposed_avl)}). Critical exact MPNs are frozen.",
        "Re-run an authorized-distributor/lifecycle review immediately before ordering; do not substitute "
        "package, voltage, dielectric, tolerance, or thermal ratings without design review.",
    )

    bench = [
        BenchProcedure(
            "BEN-001", "First-article assembly inspection",
            "AOI/microscope, X-ray, calipers, continuity meter",
            "Inspect polarity and pin 1; X-ray U1/U2/D1 and J1 shell stakes; measure connector coplanarity; "
            "check shorts before applying power.",
            "No bridges, opens, tombstones, voiding outside assembler criteria, wrong DNPs, or insufficient "
            "stake fill; connector dimensions and retention accepted.",
        ),
        BenchProcedure(
            "BEN-002", "Selector-harness continuity and interlock",
            "4-wire meter or continuity fixture; exact production switch/harness lot",
            "Test all five detents and every adjacent transition slowly in both directions. Verify the matrix "
            "in selector-harness-spec.md and monitor both common poles.",
            "Exactly one VSET throw and EN-to-GND close at a detent; both commons are open between detents; "
            "no two throws ever overlap. Test 100% of prototype harnesses.",
        ),
        BenchProcedure(
            "BEN-003", "USB-C orientation and all selector positions",
            "Programmable USB-PD source/analyzer, oscilloscope, DMM, electronic load",
            "Attach in both plug orientations at 0 A, select 5/9/12/15/20 V one at a time, and record source "
            "PDO, VBUS_RAW, PD_VBUS, VOUT, status pins, and LEDs.",
            "No uncontracted voltage reaches VOUT; achieved PDO follows documented ceiling/fallback behavior; "
            "steady VOUT and status are correct in both orientations.",
        ),
        BenchProcedure(
            "BEN-004", "Unsupported-PDO and capability-mismatch behavior",
            "At least three PD supplies with deliberately different PDO sets; analyzer",
            "Request each selector voltage from sources missing that exact PDO and from sources unable to provide 3 A.",
            "Controller chooses only a documented lower acceptable PDO or reports mismatch; no voltage above the "
            "selector ceiling appears at VOUT.",
        ),
        BenchProcedure(
            "BEN-005", "Hot selector rotation",
            "PD analyzer, ≥100 MHz oscilloscope, differential probes, light resistive load",
            "While attached, rotate through every adjacent transition in both directions and across the end stops. "
            "Capture EN_N, PMOS gate, raw/contracted VBUS, and VOUT.",
            "The contract switch turns off during every gap; no overshoot above the new target, no overlap request, "
            "no destructive oscillation, and clean renegotiation at the next detent.",
        ),
        BenchProcedure(
            "BEN-006", "3 A load regulation and thermal soak",
            "Electronic load, 4-wire DMM, thermocouples/thermal camera, ambient sensor",
            "At each achieved PDO, step 0→0.5→1→2→3 A. At worst dissipation, soak 60 minutes at the maximum "
            "intended ambient with the intended enclosure and 18–20 AWG output harness.",
            "No current-limit nuisance trip at 3 A; acceptable output drop; U2, Q1, J1, J4, vias, and copper stay "
            "within component/process temperature limits with documented margin.",
        ),
        BenchProcedure(
            "BEN-007", "Overload, hard-short, timer, and retry",
            "Current-limited PD source, electronic load/short fixture, current probe, oscilloscope, thermal camera",
            "Sweep through ILIM, apply controlled overloads and a hard short at each PDO, and capture current, timer, "
            "fault, thermal response, output discharge, and recovery/retry behavior.",
            "Measured limits agree with the data-sheet range; no component damage, unsafe temperature, latched "
            "unexpected state, or excessive cable/connector stress.",
        ),
        BenchProcedure(
            "BEN-008", "Reverse-backfeed blocking",
            "Isolated bench supply, ammeter, PD source disconnected and attached cases",
            "Drive J4 from 0 to each intended VOUT while USB-C is absent, then repeat with a source attached but "
            "the contract path off. Respect all absolute maximums.",
            "Reverse current into PD_VBUS/VBUS_RAW and the USB-C port stays within the documented eFuse behavior; "
            "no source contention, false power-up, or damage.",
        ),
        BenchProcedure(
            "BEN-009", "Inrush and output-capacitance envelope",
            "Oscilloscope, current probe, selectable external capacitors, representative cables/sources",
            "Capture attach and re-enable ramps at each PDO with fitted 10 µF and with defined external-load "
            "capacitance steps. Repeat after hot rotation and rapid detach/reattach.",
            "Rise is monotonic, source does not collapse, PMOS/eFuse SOA is respected, and measured inrush/overshoot "
            "supports a documented maximum external capacitance.",
        ),
        BenchProcedure(
            "BEN-010", "Sense output and indicator semantics",
            "Calibrated DMM, 3.3 V ADC fixture, loads",
            "With an external <=5 V pull-up on EFUSE_FLT_N, measure VOUT_SENSE and all populated LEDs/status "
            "pins across PDOs, no-load/full-load, fault, and disabled states.",
            "Sense stays below 3.3 V and meets the calibrated divider error budget; green LED means output present "
            "only; PD fault indication and the externally pulled-up eFuse fault signal behave as documented.",
        ),
        BenchProcedure(
            "BEN-011", "ESD and surge immunity",
            "Qualified ESD/surge lab or calibrated generators; differential probes",
            "Test applicable IEC 61000-4-2 contact/air points and the agreed VBUS surge profile in positive and "
            "negative polarities while monitoring the TVS and downstream eFuse input.",
            "No unsafe condition or permanent damage; downstream absolute maximums are not exceeded, functional "
            "recovery meets the product requirement, and the TVS/eFuse 28.4 V versus 28 V concern is closed.",
        ),
        BenchProcedure(
            "BEN-012", "PD source/cable interoperability matrix",
            "Representative compliant chargers, power banks, hubs, electronically marked/unmarked cables, analyzer",
            "Run cold attach, warm attach, detach, every PDO, and 3 A load where supported across the matrix.",
            "No orientation-, source-, or cable-specific unsafe voltage; capability mismatch and cable-current limits "
            "are handled predictably; results are recorded by source/cable ID.",
        ),
        BenchProcedure(
            "BEN-013", "Brownout and attach/detach endurance",
            "Programmable PD source, relay/USB-C endurance fixture, oscilloscope",
            "Apply source brownouts and at least the defined prototype attach/detach cycle count at no load and "
            "representative load.",
            "No stuck contract/output state, unexpected high-voltage pulse, connector damage, or loss of protection.",
        ),
        BenchProcedure(
            "BEN-014", "Harness polarity, crimp, and connector retention",
            "Crimp pull tester, milliohm meter, mating-cycle fixture",
            "Verify 100% polarity/continuity, crimp height and pull force; measure contact resistance; perform the "
            "defined mating/retention cycles on J1/J4 and the selector harness.",
            "Polarity is correct; resistance and pull/retention results meet manufacturer/tooling requirements; "
            "no intermittent output at 3 A.",
        ),
    ]
    for item in bench:
        fixed(
            item.test_id, "Physical validation", item.title, "OPEN",
            item.acceptance, "No assembled rev-0.1 result is recorded in this repository.",
            "Must be executed and signed with equipment IDs, calibration dates, raw captures, sample count, "
            "ambient, operator, and disposition before product release.",
        )

    for test_id, title, requirement, interpretation in (
        (
            "CERT-001", "USB-IF compliance and interoperability",
            "Complete the applicable USB Type-C/USB-PD compliance program with authorized tools and current specifications.",
            "A custom trigger board must not carry a USB logo or compliance claim solely because negotiation works.",
        ),
        (
            "CERT-002", "EMC regulatory evaluation",
            "Determine the marketed product configuration and complete applicable FCC/ICES/CE/UKCA emissions and immunity work.",
            "The bare module's passive/low-frequency behavior does not automatically exempt the final product.",
        ),
        (
            "CERT-003", "Product safety and enclosure review",
            "Perform a documented standards-applicability, SELV, fire/enclosure, temperature, wiring, and misuse review.",
            "The module has no mains isolation and must only be used downstream of a certified isolated USB-PD source.",
        ),
        (
            "CERT-004", "Environmental and production compliance",
            "Collect supplier declarations and complete applicable RoHS, REACH, WEEE, conflict-mineral, and traceability records.",
            "Part-level web records and prototype BOM metadata are not a finished declaration of conformity.",
        ),
    ):
        fixed(
            test_id, "Certification gap", title, "OPEN", requirement,
            "No accredited-lab report, compliance certificate, or signed applicability file is present.",
            interpretation,
        )

    calculations = {
        "ovlo_trip_min_v": ovlo_min,
        "ovlo_trip_typ_v": ovlo_typ,
        "ovlo_trip_max_v": ovlo_max,
        "ovlo_pin_worst_at_21v_v": ov_pin_21_worst,
        "ilim_min_a": ilim_min,
        "ilim_typ_a": ilim_typ,
        "ilim_max_a": ilim_max,
        "timer_min_ms": timer_min_ms,
        "timer_typ_ms": timer_typ_ms,
        "timer_max_ms": timer_max_ms,
        "slew_v_per_ms": slew_v_per_ms,
        "rise_20v_ms": rise_20_ms,
        "fitted_cap_inrush_a": cap_inrush_a,
        "sense_max_at_21v_v": sense_max,
        "efuse_loss_typ_at_3a_w": efuse_typ_w,
        "efuse_loss_max_at_3a_w": efuse_max_w,
        "pmos_loss_max_at_3a_w": pmos_max_w,
    }
    metadata = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "kicad_version": erc["kicad_version"],
        "board_revision": "0.1",
        "metrics": metrics,
        "calculations": calculations,
        "spice_measurements": spice,
        "ignored_erc_checks": [item["key"] for item in erc["ignored_checks"]],
        "ignored_drc_checks": [item["key"] for item in drc["ignored_checks"]],
        "design_sha256": {
            BOARD.name: sha256(BOARD),
            SCHEMATIC.name: sha256(SCHEMATIC),
            PROJECT_FILE.name: sha256(PROJECT_FILE),
        },
    }
    return results, bench, metadata


def render_report(results: list[TestResult], bench: list[BenchProcedure], metadata: dict) -> str:
    counts = Counter(item.status for item in results)
    fail_count = counts["FAIL"]
    automated_gate = "PASS" if fail_count == 0 else "FAIL"
    prototype_gate = "PASS WITH CONDITIONS" if fail_count == 0 else "BLOCKED"
    categories: dict[str, list[TestResult]] = defaultdict(list)
    for result in results:
        categories[result.category].append(result)

    rows_by_category = []
    for category, category_results in categories.items():
        rows = []
        for result in category_results:
            sources = source_links(result.sources) if result.sources else "—"
            rows.append(f"""
                <tr>
                  <td class="test-id">{h(result.test_id)}</td>
                  <td><span class="status {h(result.status.lower())}">{h(result.status)}</span></td>
                  <td><strong>{h(result.title)}</strong><div class="requirement">{h(result.requirement)}</div></td>
                  <td>{h(result.evidence)}</td>
                  <td>{h(result.interpretation)}</td>
                  <td class="sources">{sources}</td>
                </tr>""")
        rows_by_category.append(f"""
          <section id="{h(category.lower().replace(' ', '-'))}">
            <h2>{h(category)}</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>ID</th><th>Status</th><th>Test / requirement</th><th>Evidence</th><th>QA interpretation</th><th>Source</th></tr></thead>
              <tbody>{''.join(rows)}</tbody>
            </table></div>
          </section>""")

    bench_rows = "".join(f"""
      <tr><td class="test-id">{h(item.test_id)}</td><td><strong>{h(item.title)}</strong></td>
      <td>{h(item.equipment)}</td><td>{h(item.procedure)}</td><td>{h(item.acceptance)}</td></tr>"""
      for item in bench)

    source_rows = "".join(
        f'<li><a href="{h(url)}">{h(title)}</a></li>'
        for title, url in SOURCES.values()
    )
    design_hashes = "".join(
        f"<tr><td>{h(name)}</td><td><code>{h(digest)}</code></td></tr>"
        for name, digest in metadata["design_sha256"].items()
    )
    calc_rows = "".join(
        f"<tr><td>{h(name)}</td><td>{value:.8g}</td></tr>"
        for name, value in metadata["calculations"].items()
    )
    ignored_erc = ", ".join(metadata["ignored_erc_checks"])
    ignored_drc = ", ".join(metadata["ignored_drc_checks"])

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>USB-C PD Trigger rev 0.1 — Design Verification Report</title>
  <style>
    :root {{ --ink:#18212f; --muted:#5e6b7c; --line:#d9e0e8; --paper:#fff;
      --wash:#f4f7fa; --pass:#137a47; --pass-bg:#e8f7ef; --conditional:#8a5b00;
      --conditional-bg:#fff5d8; --open:#9b3d10; --open-bg:#fff0e8; --fail:#b42318;
      --fail-bg:#feeceb; --navy:#102a43; --blue:#1665a7; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--wash); color:var(--ink); font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1440px; margin:0 auto; padding:28px; }}
    header {{ background:linear-gradient(135deg,#102a43,#174f78); color:#fff; padding:34px; border-radius:16px; box-shadow:0 10px 30px #102a4322; }}
    header h1 {{ margin:0 0 8px; font-size:32px; line-height:1.15; }}
    header p {{ max-width:950px; margin:6px 0; color:#dcecf7; }}
    .warning {{ margin:18px 0 0; padding:14px 16px; background:#7b231c; border:1px solid #ffb4ab; border-radius:9px; color:#fff; font-weight:700; }}
    .cards {{ display:grid; grid-template-columns:repeat(6,minmax(135px,1fr)); gap:12px; margin:18px 0; }}
    .card {{ background:var(--paper); border:1px solid var(--line); border-radius:12px; padding:16px; }}
    .card .label {{ color:var(--muted); text-transform:uppercase; letter-spacing:.05em; font-size:11px; }}
    .card .value {{ margin-top:5px; font-size:22px; font-weight:750; }}
    .pass-text {{ color:var(--pass); }} .open-text {{ color:var(--open); }} .fail-text {{ color:var(--fail); }}
    section {{ background:var(--paper); border:1px solid var(--line); border-radius:12px; margin:16px 0; padding:20px; }}
    h2 {{ margin:0 0 14px; font-size:21px; color:var(--navy); }}
    h3 {{ color:var(--navy); }}
    .lead {{ font-size:16px; }}
    .grid-2 {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .table-wrap {{ overflow:auto; border:1px solid var(--line); border-radius:9px; }}
    table {{ border-collapse:collapse; width:100%; min-width:980px; }}
    th {{ background:#eef3f7; text-align:left; color:#334e68; font-size:12px; text-transform:uppercase; letter-spacing:.035em; }}
    th,td {{ border-bottom:1px solid var(--line); padding:10px 11px; vertical-align:top; }}
    tbody tr:last-child td {{ border-bottom:0; }}
    .test-id {{ white-space:nowrap; font:600 12px ui-monospace,SFMono-Regular,Menlo,monospace; }}
    .requirement {{ color:var(--muted); margin-top:4px; }}
    .status {{ display:inline-block; border-radius:999px; padding:3px 8px; font-size:11px; font-weight:800; letter-spacing:.04em; }}
    .status.pass {{ color:var(--pass); background:var(--pass-bg); }}
    .status.conditional {{ color:var(--conditional); background:var(--conditional-bg); }}
    .status.open {{ color:var(--open); background:var(--open-bg); }}
    .status.fail {{ color:var(--fail); background:var(--fail-bg); }}
    .sources {{ min-width:170px; }} a {{ color:var(--blue); }}
    code {{ font:12px ui-monospace,SFMono-Regular,Menlo,monospace; word-break:break-all; }}
    .analogy {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }}
    .analogy div {{ background:#f7fafc; border-left:4px solid #4f86b2; padding:12px; }}
    figure {{ margin:0; }} figure img {{ display:block; width:100%; max-height:560px; object-fit:contain; background:#17202a; border-radius:8px; }}
    figcaption {{ margin-top:8px; color:var(--muted); }}
    footer {{ color:var(--muted); text-align:center; padding:22px; }}
    @media (max-width:1000px) {{ .cards {{ grid-template-columns:repeat(2,1fr); }} .grid-2,.analogy {{ grid-template-columns:1fr; }} main {{ padding:12px; }} }}
    @media print {{ body {{ background:#fff; }} main {{ max-width:none; padding:0; }} section,header,.card {{ break-inside:avoid; box-shadow:none; }} a {{ color:inherit; }} }}
  </style>
</head>
<body><main>
  <header>
    <h1>USB-C PD Trigger rev 0.1</h1>
    <p>Design review, architecture review, CAD verification, electrical corner analysis, behavioral simulation, manufacturing integration, physical validation plan, and certification gap assessment.</p>
    <p>Generated {h(metadata['generated_utc'])} from the exact KiCad sources whose hashes appear below. KiCad {h(metadata['kicad_version'])}.</p>
    <div class="warning">NOT CERTIFIED. The automated prototype gate is {h(automated_gate)}, but all OPEN physical and regulatory items must be closed before this design is sold, represented as compliant, or used as a safety-critical power source.</div>
  </header>

  <div class="cards">
    <div class="card"><div class="label">Automated gate</div><div class="value {'pass-text' if automated_gate == 'PASS' else 'fail-text'}">{h(automated_gate)}</div></div>
    <div class="card"><div class="label">Prototype package</div><div class="value {'pass-text' if fail_count == 0 else 'fail-text'}">{h(prototype_gate)}</div></div>
    <div class="card"><div class="label">Passed</div><div class="value pass-text">{counts['PASS']}</div></div>
    <div class="card"><div class="label">Conditional</div><div class="value">{counts['CONDITIONAL']}</div></div>
    <div class="card"><div class="label">Open</div><div class="value open-text">{counts['OPEN']}</div></div>
    <div class="card"><div class="label">Failed</div><div class="value {'pass-text' if not fail_count else 'fail-text'}">{fail_count}</div></div>
  </div>

  <section>
    <h2>Executive decision</h2>
    <p class="lead"><strong>Rev 0.1 is internally consistent and suitable for prototype fabrication/first articles, subject to the stated assembly conditions.</strong> ERC, DRC, unrouted connectivity, schematic parity, footprint/package checks, analytical limits, behavioral simulation, BOM/PnP parity, file integrity, and manufacturing exports pass without an automated failure.</p>
    <p>It is not ready for product release. Thermal performance, hard-short behavior, reverse backfeed, real PD interoperability, selector transition timing, external-capacitance inrush, connector process quality, ESD/surge margin, and applicable certification are intentionally OPEN. “PASS” below means only that the named requirement was supported by the stated evidence.</p>
  </section>

  <section>
    <h2>How this maps to software QA</h2>
    <div class="analogy">
      <div><strong>ERC ≈ compile/static analysis</strong><br>Pin types, driven power, missing connections, labels, and schematic consistency.</div>
      <div><strong>DRC ≈ unit tests</strong><br>Clearances, shorts, masks, outline, unrouted items, courtyards, and geometry.</div>
      <div><strong>Corner math + ngspice ≈ component tests</strong><br>Checks equations, encodings, interlock states, and idealized analog behavior.</div>
      <div><strong>BOM/PnP/Gerbers ≈ integration/build tests</strong><br>Proves that manufacturing views agree and the release bundle is complete.</div>
      <div><strong>Bench tests ≈ system/end-to-end tests</strong><br>Exercises actual sources, cables, loads, heat, faults, timing, and assembly variation.</div>
      <div><strong>Compliance lab ≈ independent certification</strong><br>Uses controlled equipment, current specifications, traceable records, and formal criteria.</div>
    </div>
  </section>

  <section>
    <h2>Design views and release artifacts</h2>
    <div class="grid-2">
      <figure><img src="evidence/board-3d-isometric.png" alt="Isometric PCB render"><figcaption>Isometric render of the exact released PCB. Optional DNP headers/test points remain visible as bare pads; J4 has no bundled 3D body model.</figcaption></figure>
      <figure><img src="../manufacturing/previews/board-top.svg" alt="Top PCB fabrication preview"><figcaption>Top copper/mask/silkscreen fabrication export from the released PCB.</figcaption></figure>
    </div>
    <div>
        <p><a href="../manufacturing/previews/schematic.pdf">Schematic PDF</a></p>
        <p><a href="../manufacturing/previews/assembly-front.pdf">Front assembly drawing</a></p>
        <p><a href="../manufacturing/usb-c-pd-trigger-rev0.1-prototype-fab.zip">Prototype fabrication archive</a></p>
        <p><a href="../manufacturing/bom-core-smt.csv">Core SMT BOM</a> · <a href="../manufacturing/positions-core-smt.csv">Placement CSV</a> · <a href="board-manifest.json">Semantic PCB manifest</a></p>
        <p><a href="ngspice.log">ngspice log</a> · <a href="erc.json">ERC JSON</a> · <a href="drc.json">DRC JSON</a> · <a href="evidence/test-results.json">Machine-readable results</a></p>
    </div>
  </section>

  {''.join(rows_by_category).strip()}

  <section>
    <h2>Bench execution procedures</h2>
    <p>Every item is OPEN until a signed result and raw evidence are attached. Record board serial number/revision, sample count, operator, date, ambient, equipment asset IDs and calibration dates, source/cable/load IDs, firmware/tool versions, oscilloscope captures, thermal images, measured values, deviations, and disposition.</p>
    <div class="table-wrap"><table>
      <thead><tr><th>ID</th><th>Test</th><th>Equipment</th><th>Procedure</th><th>Acceptance</th></tr></thead>
      <tbody>{bench_rows}</tbody>
    </table></div>
  </section>

  <section>
    <h2>Analytical evidence</h2>
    <div class="grid-2">
      <div><h3>Calculated values</h3><div class="table-wrap"><table style="min-width:0"><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>{calc_rows}</tbody></table></div></div>
      <div><h3>Rule-policy disclosure</h3><p><strong>ERC ignored classes:</strong> {h(ignored_erc)}</p><p><strong>DRC ignored classes:</strong> {h(ignored_drc)}</p><p>There are zero item-specific exclusions. ERC ignores stylistic/global-label and unavailable integrated-SPICE-model classes. DRC ignores tuning-profile geometry (no tuning profile is used) and footprint filter/type metadata needed for custom mixed-pad thermal footprints. Missing courtyards and off-center via endpoints are enabled and pass.</p></div>
    </div>
  </section>

  <section>
    <h2>Design-source fingerprints</h2>
    <div class="table-wrap"><table style="min-width:0"><thead><tr><th>File</th><th>SHA-256</th></tr></thead><tbody>{design_hashes}</tbody></table></div>
  </section>

  <section>
    <h2>Primary manufacturer references</h2>
    <ul>{source_rows}</ul>
    <p>References establish design inputs, not product certification. Confirm current revisions, lifecycle, and authorized-channel availability at purchase and certification time.</p>
  </section>

  <footer>Generated by qa/run_release_qa.py · USB-C PD trigger rev 0.1 · Prototype evidence only</footer>
</main></body></html>
"""


def write_evidence(results: list[TestResult], metadata: dict) -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    payload = {
        "metadata": metadata,
        "counts": dict(Counter(item.status for item in results)),
        "results": [asdict(item) for item in results],
    }
    (EVIDENCE / "test-results.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (EVIDENCE / "calculations.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["Metric", "Value"])
        writer.writerows(metadata["calculations"].items())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh", action="store_true",
        help="rerun KiCad ERC/DRC, ngspice, semantic inspection, and manufacturing exports",
    )
    parser.add_argument(
        "--strict", action="store_true",
        help="return nonzero if any automated result is FAIL",
    )
    args = parser.parse_args()
    if args.refresh:
        refresh_evidence()

    required = [
        QA / "erc.json", QA / "drc.json", QA / "ngspice.log",
        QA / "board-manifest.json", MANUFACTURING / "bom-core-smt.csv",
        MANUFACTURING / "positions-core-smt.csv", MANUFACTURING / "SHA256SUMS",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("Missing QA evidence; rerun with --refresh: " + ", ".join(missing))

    results, bench, metadata = build_results()
    write_evidence(results, metadata)
    REPORT.write_text(render_report(results, bench, metadata), encoding="utf-8")
    counts = Counter(item.status for item in results)
    print(
        f"Generated {REPORT}: PASS={counts['PASS']} "
        f"CONDITIONAL={counts['CONDITIONAL']} OPEN={counts['OPEN']} FAIL={counts['FAIL']}"
    )
    return 1 if args.strict and counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
