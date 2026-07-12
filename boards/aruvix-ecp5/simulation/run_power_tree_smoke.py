#!/usr/bin/env python3
"""Run and verify the abstract Prototype-0 power-tree simulation."""

from __future__ import annotations

import csv
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
NETLIST = ROOT / "power-tree-smoke.cir"
RESULTS = ROOT / "results" / "power-tree-smoke.csv"
REPORT = ROOT / "power-tree-smoke-report.md"
RAILS = {"p5": 5.0, "v3": 3.3, "v12": 1.2, "v25": 2.5}


def crossing_time(samples: list[dict[str, float]], name: str, threshold: float) -> float:
    for sample in samples:
        if sample[name] >= threshold:
            return sample["time"]
    raise ValueError(f"{name} never crossed {threshold}")


def main() -> None:
    ngspice = shutil.which("ngspice")
    if not ngspice:
        raise SystemExit("ngspice not found")
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    netlist = NETLIST.read_text(encoding="ascii").replace("__RESULTS__", str(RESULTS))
    with tempfile.TemporaryDirectory(prefix="aruvix-power-") as directory:
        runtime = Path(directory) / "power-tree-smoke.cir"
        runtime.write_text(netlist, encoding="ascii")
        result = subprocess.run(
            [ngspice, "-b", str(runtime)],
            check=False,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        raise SystemExit(result.stdout + result.stderr)

    with RESULTS.open(newline="", encoding="ascii") as source:
        reader = csv.DictReader(source, delimiter=" ", skipinitialspace=True)
        raw = [row for row in reader if row]
    if not raw:
        raise ValueError("ngspice produced no samples")

    # wrdata may repeat the scale column for each requested vector. Select the
    # named voltage columns and retain the first time column.
    samples = []
    for row in raw:
        compact = {key: value for key, value in row.items() if key and value not in {None, ""}}
        voltage_keys = [key for key in compact if key.startswith("v(")]
        time_keys = [key for key in compact if key.startswith("time")]
        if not voltage_keys or not time_keys:
            continue
        samples.append(
            {
                "time": float(compact[time_keys[0]]),
                "p5": float(compact["v(p5)"]),
                "v3": float(compact["v(v3)"]),
                "seq": float(compact["v(seq)"]),
                "v12": float(compact["v(v12)"]),
                "v25": float(compact["v(v25)"]),
            }
        )
    if len(samples) < 100:
        raise ValueError(f"expected at least 100 samples, found {len(samples)}")

    failures = []
    for name, nominal in RAILS.items():
        final = samples[-1][name]
        if not 0.95 * nominal <= final <= 1.05 * nominal:
            failures.append(f"{name} final voltage {final:.4f} V")
        previous = samples[0][name]
        for sample in samples[1:]:
            current = sample[name]
            if current + 1e-5 < previous:
                failures.append(f"{name} is not monotonic at {sample['time']:.6g} s")
                break
            previous = current

    crossings = {
        name: crossing_time(samples, name, nominal * 0.9)
        for name, nominal in RAILS.items()
    }
    if not crossings["v3"] < crossings["v12"]:
        failures.append("1.2 V started before 3.3 V reached 90%")
    if not crossings["v3"] < crossings["v25"]:
        failures.append("2.5 V started before 3.3 V reached 90%")

    static_watts = 5.0 / 25.0 * 5.0 + 3.3 / 3.3 * 3.3 + 1.2 / 0.6 * 1.2 + 2.5 / 5.0 * 2.5
    assumed_efficiency = 0.88
    input_watts = 5.0 / 25.0 * 5.0 + (static_watts - 1.0) / assumed_efficiency
    input_amps = input_watts / 5.0
    if input_amps >= 3.0:
        failures.append(f"abstract static input load is {input_amps:.3f} A")

    status = "PASS" if not failures else "FAIL"
    lines = [
        "# P0 power-tree smoke-test report",
        "",
        f"Result: **{status}**.",
        "",
        "| Node | Final voltage | 90% crossing |",
        "| --- | ---: | ---: |",
    ]
    for name in ("p5", "v3", "v12", "v25"):
        lines.append(
            f"| {name} | {samples[-1][name]:.4f} V | {crossings[name] * 1e3:.3f} ms |"
        )
    lines.extend(
        [
            "",
            f"Abstract P0-B static input estimate: {input_amps:.3f} A at 5 V,",
            f"using {assumed_efficiency * 100:.0f}% conversion efficiency.",
            "",
            "This behavioral simulation verifies only rail ordering and static-budget",
            "sanity. It is not TPS62A03 stability, ripple, EMI, fault, or thermal evidence.",
            "",
        ]
    )
    if failures:
        lines.extend(["## Failures", "", *[f"- {failure}" for failure in failures], ""])
    REPORT.write_text("\n".join(lines), encoding="ascii")
    if failures:
        raise SystemExit("FAIL: " + "; ".join(failures))
    print(f"PASS: power-tree sequence; estimated input {input_amps:.3f} A at 5 V")


if __name__ == "__main__":
    main()
