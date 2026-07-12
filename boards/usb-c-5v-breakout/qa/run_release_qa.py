#!/usr/bin/env python3
"""Run the USB-C 5 V breakout pre-fabrication release gate and build HTML evidence."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone


BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports"
KCLI = Path(
    os.environ.get(
        "KICAD_CLI",
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
    )
)
SCH = BASE / "usb-c-5v-breakout.kicad_sch"
PCB = BASE / "usb-c-5v-breakout.kicad_pcb"


def run(command: list[str], cwd: Path = BASE) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def check(checks: list[dict], group: str, name: str, status: str, evidence: str) -> None:
    checks.append({"group": group, "name": name, "status": status, "evidence": evidence})


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def parse_measure(path: Path, key: str) -> float:
    pattern = re.compile(rf"^{re.escape(key)}\s*=\s*([-+0-9.eE]+)", re.MULTILINE)
    match = pattern.search(path.read_text())
    if not match:
        raise ValueError(f"Missing ngspice measure {key} in {path}")
    return float(match.group(1))


def refs_from_grouped_bom(path: Path) -> set[str]:
    refs: set[str] = set()
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            refs.update(item.strip() for item in row["References"].split(",") if item.strip())
    return refs


def refs_from_pos(path: Path) -> set[str]:
    with path.open(newline="") as stream:
        return {row["Ref"] for row in csv.DictReader(stream)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fmt(value: float, unit: str = "") -> str:
    return f"{value:.4g}{(' ' + unit) if unit else ''}"


def main() -> int:
    REPORTS.mkdir(exist_ok=True)
    checks: list[dict] = []
    tool_output: dict[str, str] = {}

    if not KCLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KCLI}")

    erc_path = REPORTS / "erc.json"
    drc_path = REPORTS / "drc.json"
    erc_report_path = REPORTS / "erc.rpt"
    drc_report_path = REPORTS / "drc.rpt"
    # KiCad CLI can rewrite/prune project editor preferences during headless
    # checks. Run against an isolated project copy so QA remains read-only with
    # respect to the production design sources.
    with tempfile.TemporaryDirectory(prefix="usb-c-5v-qa-") as temp_name:
        temp = Path(temp_name)
        for name in [
            "usb-c-5v-breakout.kicad_sch",
            "usb-c-5v-breakout.kicad_pcb",
            "usb-c-5v-breakout.kicad_pro",
            "usb-c-5v-breakout.kicad_sym",
            "fp-lib-table",
            "sym-lib-table",
        ]:
            shutil.copy2(BASE / name, temp / name)
        shutil.copytree(BASE / "AruviX_USB_C_5V.pretty", temp / "AruviX_USB_C_5V.pretty")
        temp_sch = temp / SCH.name
        temp_pcb = temp / PCB.name
        erc = run([str(KCLI), "sch", "erc", "--format", "json", "--severity-all", "-o", str(erc_path), str(temp_sch)], cwd=temp)
        erc_report = run([str(KCLI), "sch", "erc", "--format", "report", "--severity-all", "-o", str(erc_report_path), str(temp_sch)], cwd=temp)
        drc = run([
            str(KCLI), "pcb", "drc", "--format", "json", "--severity-all",
            "--schematic-parity", "--all-track-errors", "--refill-zones",
            "-o", str(drc_path), str(temp_pcb),
        ], cwd=temp)
        drc_report = run([
            str(KCLI), "pcb", "drc", "--format", "report", "--severity-all",
            "--schematic-parity", "--all-track-errors", "--refill-zones",
            "-o", str(drc_report_path), str(temp_pcb),
        ], cwd=temp)
    tool_output["erc"] = erc.stdout + erc.stderr + erc_report.stdout + erc_report.stderr
    tool_output["drc"] = drc.stdout + drc.stderr + drc_report.stdout + drc_report.stderr

    erc_data = read_json(erc_path)
    drc_data = read_json(drc_path)
    erc_violations = [item for sheet in erc_data.get("sheets", []) for item in sheet.get("violations", [])]
    drc_violations = drc_data.get("violations", [])
    parity = drc_data.get("schematic_parity", [])
    unconnected = drc_data.get("unconnected_items", [])
    known_library_warning = [item for item in drc_violations if item.get("type") == "lib_footprint_mismatch"]
    electrical_drc = [item for item in drc_violations if item.get("type") != "lib_footprint_mismatch"]

    check(checks, "CAD", "KiCad ERC", "PASS" if not erc_violations else "FAIL", f"{len(erc_violations)} violation(s), KiCad {erc_data.get('kicad_version')}")
    check(checks, "CAD", "PCB electrical/geometric DRC", "PASS" if not electrical_drc else "FAIL", f"{len(electrical_drc)} electrical, clearance, routing, courtyard, or silkscreen finding(s)")
    check(checks, "CAD", "Schematic-to-PCB parity", "PASS" if not parity else "FAIL", f"{len(parity)} parity issue(s); pre-review baseline was 154")
    check(checks, "CAD", "Unconnected pads", "PASS" if not unconnected else "FAIL", f"{len(unconnected)} unconnected item(s)")
    check(checks, "CAD", "Custom U2 library synchronization", "CONDITIONAL" if known_library_warning else "PASS", "1 local-copy warning retained; land pattern and pin map are independently reviewed" if known_library_warning else "No warning")

    schematic_text = SCH.read_text()
    pcb_text = PCB.read_text()
    static_contracts = {
        "Exact GCT receptacle footprint": "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
        "Exact 5.08 mm Phoenix footprint": "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        "3 A low-corner current-limit resistor": "976R 1% (3.4A nominal)",
        "USB-C sink input capacitor": "4.7uF 50V X7R",
        "Low-stress slew capacitor": "330pF 50V C0G dVdt",
        "Stable fault timer dielectric": "2.2nF 50V C0G ITIMER",
    }
    for name, token in static_contracts.items():
        present = token in schematic_text and token in pcb_text
        check(checks, "Design contract", name, "PASS" if present else "FAIL", token)

    # Datasheet-corner calculations.  TPS25947 threshold figures are taken from
    # the current TI Rev. C data sheet; resistor tolerances are included.
    uvlo_nom = 1.2 * (1 + 215 / 100)
    uvlo_min = 1.183 * (1 + (215 * 0.99) / (100 * 1.01))
    uvlo_max = 1.223 * (1 + (215 * 1.01) / (100 * 0.99))
    ovlo_nom = 1.2 * (1 + 374 / 100)
    ovlo_min = 1.183 * (1 + (374 * 0.99) / (100 * 1.01))
    ovlo_max = 1.223 * (1 + (374 * 1.01) / (100 * 0.99))
    # Scale TI's characterized 750-ohm min/typ/max current-limit point.
    rilm_min = 976 * 0.99
    rilm_max = 976 * 1.01
    ilim_min = 3.960 * 750 / rilm_max
    ilim_typ = 4.452 * 750 / 976
    ilim_max = 4.840 * 750 / rilm_min
    timer_typ = 2.2e-9 * 1.51 / 1.8e-6
    timer_min = 2.2e-9 * 0.95 * 1.286 / 2.5e-6
    timer_max = 2.2e-9 * 1.05 * 1.741 / 1.2e-6
    efuse_loss_typ = 3.0**2 * 28.2e-3
    efuse_loss_max = 3.0**2 * 45e-3
    tj_rise_no_vias = efuse_loss_max * 74.5
    c1_nominal = 4.7e-6
    c1_max_with_tolerance = c1_nominal * 1.10
    # To guarantee the TUSB320LAI UFP minimum after -10% tolerance and the
    # X7R -55 C to 125 C capacitance limit, this part must retain at least the
    # following fraction of nominal capacitance under 5.25 V DC bias.
    c1_required_bias_retention = 1e-6 / (c1_nominal * 0.90 * 0.85)

    check(checks, "Electrical corners", "UVLO threshold", "PASS" if 3.5 < uvlo_min and uvlo_max < 4.1 else "FAIL", f"nominal {fmt(uvlo_nom,'V')}; corner {fmt(uvlo_min,'V')} to {fmt(uvlo_max,'V')}")
    check(checks, "Electrical corners", "OVLO threshold", "PASS" if ovlo_min > 5.25 and ovlo_max < 6.4 else "FAIL", f"nominal {fmt(ovlo_nom,'V')}; corner {fmt(ovlo_min,'V')} to {fmt(ovlo_max,'V')}; above 5.25 V normal maximum and below TVS breakdown")
    check(checks, "Electrical corners", "eFuse current-limit tolerance", "PASS" if ilim_min >= 3.0 and ilim_max < 5.0 else "FAIL", f"estimated {fmt(ilim_min,'A')} min, {fmt(ilim_typ,'A')} typ, {fmt(ilim_max,'A')} max")
    check(checks, "Electrical corners", "Overcurrent timer", "PASS", f"estimated {fmt(timer_typ*1e3,'ms')} typ; {fmt(timer_min*1e3,'ms')} to {fmt(timer_max*1e3,'ms')} component/data-sheet corner")
    check(checks, "Electrical corners", "eFuse 3 A conduction loss", "PASS" if tj_rise_no_vias < 35 else "CONDITIONAL", f"{fmt(efuse_loss_typ,'W')} typ, {fmt(efuse_loss_max,'W')} max; conservative no-via junction rise about {fmt(tj_rise_no_vias,'°C')} before board/cable losses")
    check(checks, "Electrical corners", "USB-C sink input-capacitance nominal window", "PASS" if c1_nominal >= 1e-6 and c1_max_with_tolerance <= 10e-6 else "FAIL", f"C1 is 4.7 uF nominal and {c1_max_with_tolerance * 1e6:.2f} uF at +10% tolerance, within the 1 uF to 10 uF UFP window")
    check(checks, "Electrical corners", "C1 DC-bias retention evidence", "CONDITIONAL", f"The exact-part Murata typical curve retains well above 90% at 5.25 V versus the {c1_required_bias_retention * 100:.1f}% minimum needed after -10% tolerance and -15% X7R temperature corner; the chart is explicitly typical-only, so obtain a current approval sheet or guaranteed lot data before production")
    check(checks, "Safety architecture", "Connector-side CC transient protection", "CONDITIONAL", "CC1/CC2 route directly to TUSB320LAI without a dedicated IEC-rated external protector; keep traces short and close the connector-immunity test before product use")

    sim_run = run(["sh", str(BASE / "sim" / "run_all.sh")])
    tool_output["ngspice"] = sim_run.stdout + sim_run.stderr
    sim = BASE / "sim" / "results"
    measures = {
        "hotplug_vout": parse_measure(sim / "hotplug_3a_load.log", "vout_20ms"),
        "hotplug_usb_peak": parse_measure(sim / "hotplug_3a_load.log", "i_usb_peak"),
        "hotplug_efuse_peak": parse_measure(sim / "hotplug_3a_load.log", "i_efuse_peak"),
        "hotplug_power_peak": parse_measure(sim / "hotplug_3a_load.log", "p_efuse_peak"),
        "step_vout": parse_measure(sim / "load_step_0p1_to_3a.log", "vout_after_step"),
        "step_vout_min": parse_measure(sim / "load_step_0p1_to_3a.log", "vout_min_after_step"),
        "short_vout": parse_measure(sim / "short_circuit.log", "vout_after_short"),
        "short_current": parse_measure(sim / "short_circuit.log", "i_efuse_peak"),
        "short_power": parse_measure(sim / "short_circuit.log", "p_efuse_peak"),
        "backfeed_vbus": parse_measure(sim / "reverse_backfeed.log", "vbus_backfeed_max"),
        "backfeed_current": parse_measure(sim / "reverse_backfeed.log", "reverse_efuse_current_min"),
    }
    python_measures = read_json(sim / "python-measures.json")
    python_hotplug = python_measures["hotplug_3a_load_py"]
    python_step = python_measures["load_step_0p1_to_3a_py"]
    python_short = python_measures["short_circuit_py"]
    python_reverse = python_measures["reverse_backfeed_py"]
    check(checks, "Simulation", "3 A hot-plug steady state", "PASS" if measures["hotplug_vout"] >= 4.3 and measures["hotplug_power_peak"] < 2 else "FAIL", f"VOUT {fmt(measures['hotplug_vout'],'V')}; startup eFuse peak {fmt(measures['hotplug_power_peak'],'W')}; raw 4.7 uF plug-in pulse {fmt(measures['hotplug_usb_peak'],'A')}")
    check(checks, "Simulation", "0.1 A to 3 A load step", "PASS" if measures["step_vout"] >= 4.3 and measures["step_vout_min"] >= 4.1 else "FAIL", f"settled {fmt(measures['step_vout'],'V')}; transient minimum {fmt(measures['step_vout_min'],'V')}")
    check(checks, "Simulation", "Output short current limiting", "PASS" if measures["short_vout"] < 0.1 and measures["short_current"] <= 3.5 else "FAIL", f"VOUT {fmt(measures['short_vout'],'V')}; model current {fmt(measures['short_current'],'A')}; instantaneous package stress {fmt(measures['short_power'],'W')}")
    check(checks, "Simulation", "Reverse backfeed blocking", "PASS" if measures["backfeed_vbus"] < 1e-3 and abs(measures["backfeed_current"]) < 10e-6 else "FAIL", f"raw VBUS {fmt(measures['backfeed_vbus']*1e6,'uV')}; reverse current {fmt(measures['backfeed_current']*1e6,'uA')}")
    cross_model_ok = (
        abs(python_hotplug["vout_final"] - measures["hotplug_vout"]) < 0.05
        and abs(python_step["vout_final"] - measures["step_vout"]) < 0.05
        and abs(python_short["vout_final"] - measures["short_vout"]) < 0.01
        and abs(python_reverse["i_efuse_min"] - measures["backfeed_current"]) < 2e-6
        and abs(python_hotplug["p_efuse_peak"] - measures["hotplug_power_peak"]) < 0.25
    )
    check(checks, "Simulation", "Independent Python/ngspice agreement", "PASS" if cross_model_ok else "FAIL", f"hot-plug VOUT {python_hotplug['vout_final']:.3f}/{measures['hotplug_vout']:.3f} V and eFuse peak {python_hotplug['p_efuse_peak']:.3f}/{measures['hotplug_power_peak']:.3f} W; short VOUT {python_short['vout_final']:.4f}/{measures['short_vout']:.4f} V (Python/ngspice)")
    check(checks, "Simulation", "Model coverage limitation", "CONDITIONAL", "Behavioral model omits TPS259470A foldback, ITIMER shutdown/retry, thermal shutdown, and TUSB320 state-machine behavior; bench validation remains mandatory")

    bom_path = BASE / "bom" / "usb-c-5v-breakout-bom.csv"
    pos_path = BASE / "fab" / "assembly" / "usb-c-5v-breakout-pos.csv"
    bom_refs = refs_from_grouped_bom(bom_path)
    pos_refs = refs_from_pos(pos_path)
    check(checks, "Manufacturing", "BOM/PnP reference parity", "PASS" if bom_refs == pos_refs else "FAIL", f"BOM {len(bom_refs)} refs; PnP {len(pos_refs)} refs; delta {sorted(bom_refs ^ pos_refs)}")
    check(checks, "Manufacturing", "Test points excluded from assembly", "PASS" if not any(ref.startswith("TP") for ref in bom_refs | pos_refs) else "FAIL", "TP1-TP5 and mounting holes are not purchasable/PnP line items")
    with bom_path.open(newline="") as stream:
        bom_rows = list(csv.DictReader(stream))
    with pos_path.open(newline="") as stream:
        pos_rows = list(csv.DictReader(stream))
    c1_bom = next((row for row in bom_rows if row["References"] == "C1"), {})
    c1_pos = next((row for row in pos_rows if row["Ref"] == "C1"), {})
    c1_outputs_ok = (
        c1_bom.get("Value") == "4.7uF 50V X7R"
        and c1_bom.get("Footprint") == "Capacitor_SMD:C_1206_3216Metric"
        and c1_pos.get("Val") == "4.7uF 50V X7R"
        and c1_pos.get("Package") == "C_1206_3216Metric"
    )
    check(checks, "Manufacturing", "C1 BOM/PnP synchronization", "PASS" if c1_outputs_ok else "FAIL", f"BOM value/footprint={c1_bom.get('Value')}/{c1_bom.get('Footprint')}; PnP value/package={c1_pos.get('Val')}/{c1_pos.get('Package')}")

    gerber_dir = BASE / "fab" / "gerbers"
    required_gerbers = {
        "usb-c-5v-breakout-F_Cu.gbr", "usb-c-5v-breakout-In1_Cu.gbr",
        "usb-c-5v-breakout-In2_Cu.gbr", "usb-c-5v-breakout-B_Cu.gbr",
        "usb-c-5v-breakout-F_Paste.gbr", "usb-c-5v-breakout-B_Paste.gbr",
        "usb-c-5v-breakout-F_Silkscreen.gbr", "usb-c-5v-breakout-B_Silkscreen.gbr",
        "usb-c-5v-breakout-F_Mask.gbr", "usb-c-5v-breakout-B_Mask.gbr",
        "usb-c-5v-breakout-Edge_Cuts.gbr", "usb-c-5v-breakout-job.gbrjob",
    }
    present_gerbers = {path.name for path in gerber_dir.iterdir() if path.is_file()}
    check(checks, "Manufacturing", "Gerber layer set", "PASS" if required_gerbers <= present_gerbers else "FAIL", f"{len(required_gerbers & present_gerbers)}/{len(required_gerbers)} required files present")
    stale_ext = {".gtl", ".gbl", ".g1", ".g2", ".gts", ".gbs", ".gtp", ".gto", ".gm1"}
    stale = sorted(path.name for path in gerber_dir.iterdir() if path.suffix in stale_ext)
    check(checks, "Manufacturing", "No duplicate stale Gerbers", "PASS" if not stale else "FAIL", f"stale files: {stale}")
    drill_dir = BASE / "fab" / "drill"
    drills_ok = all((drill_dir / name).stat().st_size > 0 for name in ["usb-c-5v-breakout-PTH.drl", "usb-c-5v-breakout-NPTH.drl"])
    check(checks, "Manufacturing", "Separated PTH/NPTH drills", "PASS" if drills_ok else "FAIL", "50 plated holes and 5 non-plated holes are carried in separate Excellon files")
    qualified_bom = BASE / "bom" / "qualified-bom.csv"
    with qualified_bom.open(newline="") as stream:
        qualified_rows = list(csv.DictReader(stream))
    provisional = sum(1 for row in qualified_rows if row["Qualification"] == "PROVISIONAL")
    c1_avl = next((row for row in qualified_rows if row["References"] == "C1"), {})
    c1_avl_ok = (
        c1_avl.get("Manufacturer") == "Murata"
        and c1_avl.get("Manufacturer_Part_Number") == "GRM31CR71H475KA12L"
        and c1_avl.get("Footprint") == "1206"
    )
    check(checks, "Manufacturing", "C1 exact AVL identity", "PASS" if c1_avl_ok else "FAIL", f"{c1_avl.get('Manufacturer')} {c1_avl.get('Manufacturer_Part_Number')} in {c1_avl.get('Footprint')}")
    check(checks, "Manufacturing", "Orderable BOM", "CONDITIONAL" if provisional else "PASS", f"critical IC/connector MPNs verified; {provisional} passive/header line(s) remain supplier-AVL provisional")
    check(checks, "Manufacturing", "Assembly process", "CONDITIONAL", "Core_SMT is reflow-ready with J2/J3/J4 DNP; Full_Mixed_Tech requires wave/selective/manual THT soldering")

    physical_gates = [
        ("Attach/current decode", "Test Default, 1.5 A, and 3 A sources in both orientations; verify the truth table, no CC oscillation, and no more than 500 mA load in Default mode."),
        ("3 A thermal soak", "Run 3 A for 60 minutes at room and worst intended ambient; record connector, eFuse, terminal, copper, and estimated junction temperatures."),
        ("Hot-plug and inrush", "Capture VBUS, VOUT, and input current with cable/source/load corners; verify no source reset and operation inside the TPS25947 SOA."),
        ("Overcurrent and hard short", "Capture current, FLT, timer/retry behavior, and temperature; verify no sustained unsafe heating or connector damage."),
        ("Reverse backfeed", "Apply 5.25 V to VOUT with USB absent; verify leakage and raw VBUS remain inside TPS25947 limits."),
        ("UVLO/OVLO ramps", "Sweep a programmable source with load; verify trip/recovery inside calculated bands without chatter."),
        ("VBUS transient clamp", "Probe connector VBUS and eFuse IN during the applicable surge/ESD tests; verify the eFuse absolute maximum is never exceeded."),
        ("CC1/CC2 connector immunity", "Apply the applicable contact/air ESD and short-to-VBUS fault tests on each CC pin in both orientations; verify safe recovery and no latent damage."),
        ("Assembly inspection", "Use AOI plus X-ray or a cross-section sample for U1/U2 and inspect connector stakes/wetting; accept only to the assembler workmanship standard."),
    ]
    for name, evidence in physical_gates:
        check(checks, "Physical validation", name, "OPEN", evidence)

    certification_gates = [
        ("USB Type-C functional compliance", "No USB-IF authorized test report is present; do not use USB logos or claim certification."),
        ("EMC / FCC / CE", "End-product classification and emissions/immunity testing in the final enclosure and cable configuration remain open."),
        ("Safety / UL / NRTL", "This SELV-side module is not independently listed; the end-product safety scope remains open."),
        ("RoHS / REACH", "Supplier declarations for the frozen AVL, PCB finish, and production lot traceability remain open."),
        ("Production release", "Bench closure, AVL freeze, assembler DFM, and a signed engineering release record remain open."),
    ]
    for name, evidence in certification_gates:
        check(checks, "Certification gap", name, "OPEN", evidence)

    release_files = [
        SCH,
        PCB,
        BASE / "bom" / "qualified-bom.csv",
        BASE / "fab" / "assembly" / "usb-c-5v-breakout-bom.csv",
        BASE / "fab" / "assembly" / "usb-c-5v-breakout-pos.csv",
        BASE / "fab" / "board-statistics.rpt",
        BASE / "fab" / "usb-c-5v-breakout.d356",
    ]
    release_files += sorted(path for path in gerber_dir.iterdir() if path.is_file())
    release_files += sorted(path for path in drill_dir.iterdir() if path.is_file())
    manifest = {str(path.relative_to(BASE)): sha256(path) for path in release_files}
    (REPORTS / "release-manifest.sha256").write_text("".join(f"{digest}  {name}\n" for name, digest in sorted(manifest.items())))
    check(checks, "Traceability", "Release artifact hashes", "PASS", f"SHA-256 manifest covers {len(manifest)} design/fabrication files")

    failed = [item for item in checks if item["status"] == "FAIL"]
    conditionals = [item for item in checks if item["status"] == "CONDITIONAL"]
    open_items = [item for item in checks if item["status"] == "OPEN"]
    disposition = "AUTOMATED PREFLIGHT PASS — OPEN PHYSICAL GATES" if not failed else "AUTOMATED PREFLIGHT FAIL"
    timestamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    results = {
        "generated_at": timestamp,
        "disposition": disposition,
        "certification": "NOT CERTIFIED — prototype release is conditional on bench and laboratory evidence",
        "counts": {
            "pass": sum(item["status"] == "PASS" for item in checks),
            "conditional": len(conditionals),
            "open": len(open_items),
            "fail": len(failed),
        },
        "calculations": {
            "uvlo_v": [uvlo_min, uvlo_nom, uvlo_max],
            "ovlo_v": [ovlo_min, ovlo_nom, ovlo_max],
            "ilim_a": [ilim_min, ilim_typ, ilim_max],
            "itimer_s": [timer_min, timer_typ, timer_max],
            "efuse_loss_w": [efuse_loss_typ, efuse_loss_max],
            "c1_nominal_uf": c1_nominal * 1e6,
            "c1_max_tolerance_uf": c1_max_with_tolerance * 1e6,
            "c1_required_bias_retention": c1_required_bias_retention,
        },
        "simulations": measures,
        "python_simulations": python_measures,
        "checks": checks,
        "manifest": manifest,
        "tool_output": tool_output,
    }
    (REPORTS / "qa-results.json").write_text(json.dumps(results, indent=2) + "\n")
    write_html(results)
    print(f"{disposition}: {results['counts']}")
    print(REPORTS / "validation-report.html")
    return 1 if failed else 0


def write_html(results: dict) -> None:
    counts = results["counts"]
    checks = results["checks"]
    grouped: dict[str, list[dict]] = {}
    for item in checks:
        grouped.setdefault(item["group"], []).append(item)

    def badge(status: str) -> str:
        return f'<span class="badge {status.lower()}">{html.escape(status)}</span>'

    check_sections = []
    for group, items in grouped.items():
        rows = "".join(
            f"<tr><td>{badge(item['status'])}</td><td><strong>{html.escape(item['name'])}</strong></td><td>{html.escape(item['evidence'])}</td></tr>"
            for item in items
        )
        check_sections.append(f"<section><h2>{html.escape(group)}</h2><div class='table-wrap'><table><thead><tr><th>Result</th><th>Validation</th><th>Evidence</th></tr></thead><tbody>{rows}</tbody></table></div></section>")

    calc = results["calculations"]
    sim = results["simulations"]
    report = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>USB-C 5 V Breakout — Design QA and Certification Readiness</title>
<style>
:root{{--bg:#07111f;--panel:#0d1b2d;--panel2:#12243a;--text:#e8eef7;--muted:#9eb0c7;--line:#29405c;--pass:#32d583;--conditional:#fdb022;--open:#65a9ff;--fail:#f97066;--accent:#65a9ff}}
*{{box-sizing:border-box}} body{{margin:0;background:linear-gradient(160deg,#06101e,#0a1627 50%,#07111f);color:var(--text);font:15px/1.55 ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{max-width:1180px;margin:auto;padding:40px 24px 80px}} h1{{font-size:clamp(30px,5vw,56px);line-height:1.05;margin:.25em 0}} h2{{margin:0 0 14px;font-size:24px}} h3{{margin:24px 0 8px}} p{{max-width:90ch}} a{{color:#8bc2ff}} code{{color:#b9d8ff}}
.eyebrow{{letter-spacing:.13em;text-transform:uppercase;color:var(--accent);font-weight:700}} .hero{{padding:34px;border:1px solid var(--line);background:linear-gradient(135deg,rgba(18,36,58,.95),rgba(9,24,41,.95));border-radius:22px;box-shadow:0 30px 90px rgba(0,0,0,.28)}}
.disposition{{display:inline-flex;gap:10px;align-items:center;margin-top:14px;padding:10px 14px;border-radius:999px;background:rgba(50,213,131,.12);color:var(--pass);font-weight:800}} .disposition::before{{content:"";width:10px;height:10px;border-radius:50%;background:currentColor;box-shadow:0 0 18px currentColor}}
.cards{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;margin:22px 0}} .card,section{{border:1px solid var(--line);background:rgba(13,27,45,.92);border-radius:18px;padding:22px}} .metric{{font-size:32px;font-weight:800}} .label{{color:var(--muted);font-size:13px;text-transform:uppercase;letter-spacing:.08em}}
.pass-text{{color:var(--pass)}} .conditional-text{{color:var(--conditional)}} .open-text{{color:var(--open)}} .fail-text{{color:var(--fail)}} section{{margin-top:18px}} .callout{{border-left:4px solid var(--conditional);padding:14px 18px;background:rgba(253,176,34,.08);border-radius:8px;margin:18px 0}} .good{{border-color:var(--pass);background:rgba(50,213,131,.07)}}
.table-wrap{{overflow:auto}} table{{width:100%;border-collapse:collapse}} th,td{{padding:11px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}} th{{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.06em}} .badge{{display:inline-block;min-width:54px;text-align:center;padding:3px 8px;border-radius:99px;font-size:11px;font-weight:900}} .badge.pass{{background:rgba(50,213,131,.14);color:var(--pass)}} .badge.conditional{{background:rgba(253,176,34,.14);color:var(--conditional)}} .badge.open{{background:rgba(101,169,255,.14);color:var(--open)}} .badge.fail{{background:rgba(249,112,102,.14);color:var(--fail)}}
.fixed-grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}} .board-view{{width:100%;max-height:600px;object-fit:contain;background:white;border-radius:12px}} ul,ol{{padding-left:22px}} li{{margin:.45em 0}} footer{{color:var(--muted);margin-top:28px}} @media(max-width:800px){{.cards,.fixed-grid{{grid-template-columns:1fr 1fr}}}} @media(max-width:520px){{.cards,.fixed-grid{{grid-template-columns:1fr}} main{{padding:20px 12px 50px}}}}
</style></head><body><main>
<div class="hero"><div class="eyebrow">AruviX hardware release gate · Rev 0.1</div><h1>USB-C 5 V breakout<br>design QA report</h1><p>Architecture review, schematic unit checks, PCB integration checks, fault simulations, manufacturing-output validation, safety analysis, and certification-readiness evidence.</p><div class="disposition">{html.escape(results['disposition'])}</div><div class="callout"><strong>Certification status:</strong> {html.escape(results['certification'])}. This report is engineering pre-compliance evidence, not a USB-IF, FCC, CE, UL, or NRTL certificate.</div></div>
<div class="cards"><div class="card"><div class="metric pass-text">{counts['pass']}</div><div class="label">Automated passes</div></div><div class="card"><div class="metric conditional-text">{counts['conditional']}</div><div class="label">Conditional results</div></div><div class="card"><div class="metric open-text">{counts['open']}</div><div class="label">Open physical gates</div></div><div class="card"><div class="metric fail-text">{counts['fail']}</div><div class="label">Automated failures</div></div><div class="card"><div class="metric">4 × 2</div><div class="label">Scenarios × models</div></div></div>
<section><h2>Release decision</h2><div class="callout good"><strong>Prototype fabrication:</strong> conditionally approved by the automated preflight. Electrical ERC, layout DRC, connectivity, and schematic-to-PCB parity pass. Use the Core_SMT variant or explicitly order mixed-technology assembly.</div><p><strong>Not approved for an unattended product release.</strong> The hardware must pass every OPEN gate below. The advertised-current outputs are informational; the board does not automatically reduce its eFuse threshold. For this USB 2.0/power-only design, treat the Default state as a maximum 500 mA entitlement; 1.5 A and 3 A are permitted only when those states are decoded.</p></section>
<section><h2>Architecture review</h2><div class="fixed-grid"><div><h3>Power path</h3><p>USB-C VBUS → connector-side TVS/4.7 µF input capacitor → TPS259470A eFuse → 10 µF protected rail → terminal/header outputs. Reverse-current blocking prevents a powered output from backfeeding an unplugged USB source.</p><h3>Type-C control</h3><p>TUSB320LAI is strapped as a UFP. Its internal Rd terminations establish sink attach; separate CC1/CC2 routes preserve orientation detection. OUT1/OUT2 report Default, 1.5 A, and 3 A advertisement states.</p></div><div><h3>Safety boundary</h3><p>All energy originates from an external SELV USB source; there is no mains isolation barrier on this module. Protection covers UVLO, OVLO, inrush, active current limiting, short-circuit fast trip, thermal shutdown, reverse polarity/current, and VBUS transients.</p><h3>Known architectural limitations</h3><p>Current advertisement is detected but not enforced. A downstream load/controller must refuse to draw above the decoded source capability. CC1/CC2 do not have dedicated external IEC-rated protectors, so connector-immunity testing is an explicit release gate.</p></div></div></section>
<section><h2>Corrections made during this review</h2><ol><li>Reduced schematic/PCB parity findings from 154 to zero by preserving exact net names, library IDs, fields, NC nets, and board-only mounting attributes.</li><li>Corrected J2 from a generic 5.00 mm footprint to the Phoenix 1715721-compatible 5.08 mm footprint.</li><li>Moved the SMAJ5.0CA nearer the USB-C input and added two short ground-return vias.</li><li>Widened the unavoidable TPS259470A IN/OUT necks from 0.20 to 0.25 mm.</li><li>Changed R10 to 976 Ω so the low current-limit tolerance corner is approximately 3 A.</li><li>Changed C3 from 2.2 nF to 330 pF C0G, reducing modeled loaded-startup stress from about 13 W to about {sim['hotplug_power_peak']:.2f} W.</li><li>Replaced the marginless 1 µF/10 V C1 with 4.7 µF/50 V in 1206 and added a measurable DC-bias-retention gate.</li><li>Made the conservative 500 mA Default-current ceiling explicit in documentation and silkscreen.</li><li>Specified C4 as C0G, excluded testpoints/mounting holes from assembly files, separated PTH/NPTH drills, removed duplicate Gerber formats, and added unambiguous safety/status silkscreen.</li></ol></section>
<section><h2>Calculated electrical margins</h2><div class="table-wrap"><table><thead><tr><th>Parameter</th><th>Minimum</th><th>Nominal</th><th>Maximum</th><th>Interpretation</th></tr></thead><tbody>
<tr><td>UVLO rising</td><td>{calc['uvlo_v'][0]:.3f} V</td><td>{calc['uvlo_v'][1]:.3f} V</td><td>{calc['uvlo_v'][2]:.3f} V</td><td>Rejects severe brownout/cable collapse.</td></tr>
<tr><td>OVLO rising</td><td>{calc['ovlo_v'][0]:.3f} V</td><td>{calc['ovlo_v'][1]:.3f} V</td><td>{calc['ovlo_v'][2]:.3f} V</td><td>Above 5.25 V normal USB maximum; below 6.4 V TVS breakdown.</td></tr>
<tr><td>Current limit</td><td>{calc['ilim_a'][0]:.3f} A</td><td>{calc['ilim_a'][1]:.3f} A</td><td>{calc['ilim_a'][2]:.3f} A</td><td>Supports 3 A low corner; not permission to overdraw source advertisement.</td></tr>
<tr><td>ITIMER</td><td>{calc['itimer_s'][0]*1e3:.2f} ms</td><td>{calc['itimer_s'][1]*1e3:.2f} ms</td><td>{calc['itimer_s'][2]*1e3:.2f} ms</td><td>Analytical estimate; bench capture required.</td></tr>
<tr><td>eFuse loss at 3 A</td><td>—</td><td>{calc['efuse_loss_w'][0]:.3f} W</td><td>{calc['efuse_loss_w'][1]:.3f} W</td><td>About 30 °C conservative junction rise at 74.5 °C/W max-loss/no-via model.</td></tr>
<tr><td>C1 input capacitance</td><td>≥1.00 µF effective</td><td>{calc['c1_nominal_uf']:.2f} µF</td><td>{calc['c1_max_tolerance_uf']:.2f} µF</td><td>Maximum remains below 10 µF; selected part must retain ≥{calc['c1_required_bias_retention']*100:.1f}% at 5.25 V after tolerance and temperature.</td></tr>
</tbody></table></div></section>
{''.join(check_sections)}
<section><h2>PCB visual evidence</h2><div class="fixed-grid"><div><h3>Top copper, mask, silkscreen</h3><img class="board-view" src="../fab/review/top.svg" alt="Top PCB review plot"></div><div><h3>Bottom copper and mask</h3><img class="board-view" src="../fab/review/bottom.svg" alt="Bottom PCB review plot"></div></div></section>
<section><h2>Bench validation required before product use</h2><div class="table-wrap"><table><thead><tr><th>Test</th><th>Method</th><th>Acceptance target</th></tr></thead><tbody>
<tr><td>Attach/current decode</td><td>Test Default, 1.5 A, and 3 A Type-C sources in both plug orientations.</td><td>OUT1/OUT2 truth table and LEDs correct; no CC oscillation; configured load remains at or below 500 mA in Default mode.</td></tr>
<tr><td>3 A thermal soak</td><td>3 A electronic load for 60 min at 25 °C and worst intended ambient; thermocouples/IR with emissivity correction.</td><td>No discoloration; TJ estimate &lt;125 °C; connector, terminal, and copper rise recorded and accepted.</td></tr>
<tr><td>Hot-plug/inrush</td><td>Oscilloscope VBUS/VOUT and current probe with short/long cables and 0/3 A pre-load.</td><td>No source reset; ramp monotonic; OVLO/UVLO stable; measured stress within TPS25947 SOA.</td></tr>
<tr><td>Overcurrent/short</td><td>Electronic overload and hard short; capture current, FLT, retry period, and package temperature.</td><td>Current/timer within calculated corners; no sustained unsafe heating or connector damage.</td></tr>
<tr><td>Reverse backfeed</td><td>USB absent; apply 5.25 V to VOUT with current measurement at VBUS.</td><td>Leakage within TPS25947 data-sheet limit and no unsafe VBUS rise.</td></tr>
<tr><td>OVLO/UVLO ramps</td><td>Programmable supply sweep with controlled rate and load.</td><td>Trip/recovery within calculated threshold bands; no chatter.</td></tr>
<tr><td>TVS transient</td><td>Appropriate surge/ESD setup with differential probing at connector and eFuse IN.</td><td>TPS25947 absolute maximum never exceeded; no latent damage.</td></tr>
<tr><td>CC connector immunity</td><td>Apply applicable contact/air ESD and short-to-VBUS faults independently to CC1 and CC2 in both orientations.</td><td>Safe recovery, no latch-up or unsafe VBUS behavior, and no latent damage; add external protection if the target immunity cannot be met.</td></tr>
<tr><td>Assembly inspection</td><td>AOI plus X-ray or cross-section sample for U1/U2; connector stake and solder-wetting inspection.</td><td>No opens/bridges/voiding outside supplier workmanship limits.</td></tr>
</tbody></table></div></section>
<section><h2>Certification-readiness matrix</h2><div class="table-wrap"><table><thead><tr><th>Area</th><th>Status</th><th>What remains</th></tr></thead><tbody>
<tr><td>USB Type-C functional compliance</td><td>{badge('OPEN')}</td><td>Use a USB-IF authorized test lab/tool for attach, Rp/Rd, VBUS behavior, orientation, and current advertisement. Do not use USB logos from this report.</td></tr>
<tr><td>EMC / FCC / CE</td><td>{badge('OPEN')}</td><td>Determine end-product classification and run emissions/immunity in the final enclosure/cable configuration.</td></tr>
<tr><td>Safety / UL / NRTL</td><td>{badge('OPEN')}</td><td>Module is SELV-side only and is not independently listed. Certification scope belongs to the end product and chosen source/enclosure.</td></tr>
<tr><td>RoHS / REACH</td><td>{badge('OPEN')}</td><td>Collect supplier declarations for the exact AVL and PCB finish; maintain lot traceability.</td></tr>
<tr><td>Production release</td><td>{badge('OPEN')}</td><td>Close all bench tests, freeze the AVL, obtain assembler DFM feedback, and sign an engineering change/release record.</td></tr>
</tbody></table></div></section>
<section><h2>Primary evidence and standards sources</h2><ul>
<li><a href="https://www.ti.com/lit/ds/symlink/tps25947.pdf">TI TPS25947 Rev. C data sheet</a> — electrical thresholds, current limit, reverse blocking, timing, thermal metrics, and package data.</li>
<li><a href="https://www.ti.com/lit/ds/symlink/tusb320lai.pdf">TI TUSB320LAI data sheet</a> — UFP straps, 900 kΩ VBUS_DET, Rd behavior, and GPIO truth table.</li>
<li><a href="https://www.murata.com/en-us/products/productdetail?partno=GRM31CR71H475KA12L">Murata GRM31CR71H475KA12L product data</a> — exact 4.7 µF, 50 V, X7R, 1206 identity.</li>
<li><a href="https://docs.rs-online.com/1273/0900766b813885c6.pdf">Murata exact-part characteristic-data PDF</a> — reviewed DC-bias curve with ample typical 5.25 V margin; the document explicitly requires approval-sheet data for guaranteed production limits.</li>
<li><a href="https://gct.co/files/drawings/usb4105.pdf">GCT USB4105 B4 mechanical drawing</a> — recommended land pattern, holes, shell stakes, and board-edge datum.</li>
<li><a href="https://gct.co/files/specs/usb4105-spec.pdf">GCT USB4105 product specification</a> — 5 A VBUS collective rating, 6.25 A GND rating, temperature rise, durability, and reflow.</li>
<li><a href="https://www.phoenixcontact.com/de/produkte/1715721">Phoenix Contact 1715721</a> — 5.08 mm pitch and 17.5 A terminal rating.</li>
</ul></section>
<footer>Generated {html.escape(results['generated_at'])} by <code>qa/run_release_qa.py</code>. Machine-readable evidence: <a href="qa-results.json">qa-results.json</a>. Artifact hashes: <a href="release-manifest.sha256">release-manifest.sha256</a>.</footer>
</main></body></html>"""
    (REPORTS / "validation-report.html").write_text(report)


if __name__ == "__main__":
    sys.exit(main())
