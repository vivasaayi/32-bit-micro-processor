#!/usr/bin/env python3
"""Lightweight transient simulator for the USB-C 5 V breakout power path.

This is a transparent board-level behavioral model. It is not a replacement for
the TPS259470A datasheet, a vendor macromodel, or prototype measurements.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import csv
import json
import math


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


@dataclass(frozen=True)
class Params:
    vsrc: float = 5.0
    rcable: float = 0.150
    lcable: float = 500e-9
    cin: float = 4.7e-6
    esr_in: float = 30e-3
    cout: float = 10e-6
    esr_out: float = 20e-3
    efuse_ron: float = 35e-3
    efuse_ilim: float = 3.42
    efuse_irev: float = 1e-6
    efuse_delay: float = 500e-6
    efuse_ramp: float = 1e-3
    iload1: float = 0.0
    iload2: float = 3.0
    tload: float = 2e-3
    tshort: float = 1e9
    rshort: float = 20e-3
    vback: float = 0.0
    rback: float = 1e9
    tback: float = 1e9
    tstop: float = 25e-3
    dt: float = 50e-9
    save_dt: float = 5e-6


@dataclass
class State:
    icable: float = 0.0
    vbus: float = 0.0
    vout: float = 0.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def safe_tanh(value: float) -> float:
    if value > 30:
        return 1.0
    if value < -30:
        return -1.0
    return math.tanh(value)


def source_voltage(t: float, p: Params) -> float:
    start = 100e-6
    rise = 1e-6
    if t < start:
        return 0.0
    if t < start + rise:
        return p.vsrc * (t - start) / rise
    return p.vsrc


def ramp_value(t: float, p: Params) -> float:
    if t < p.efuse_delay:
        return 0.0
    if t < p.efuse_delay + p.efuse_ramp:
        return (t - p.efuse_delay) / p.efuse_ramp
    return 1.0


def efuse_current(vbus: float, vout: float, t: float, p: Params) -> float:
    ramp = ramp_value(t, p)
    vdrop = vbus - vout
    if vdrop >= 0:
        ohmic = vdrop / p.efuse_ron
        smooth = 10e-3
        limited = 0.5 * (
            ohmic + p.efuse_ilim - math.sqrt((ohmic - p.efuse_ilim) ** 2 + smooth**2)
        )
        return ramp * max(0.0, limited)
    reverse_ohmic = -vdrop / p.efuse_ron
    smooth = p.efuse_irev / 10
    limited = 0.5 * (
        reverse_ohmic
        + p.efuse_irev
        - math.sqrt((reverse_ohmic - p.efuse_irev) ** 2 + smooth**2)
    )
    return -ramp * max(0.0, limited)


def load_current(vout: float, t: float, p: Params) -> float:
    requested = p.iload1 if t < p.tload else p.iload2
    return requested * safe_tanh(vout / 0.100)


def short_current(vout: float, t: float, p: Params) -> float:
    if t < p.tshort:
        return 0.0
    return vout / p.rshort


def backfeed_current(vout: float, t: float, p: Params) -> float:
    if t < p.tback:
        return 0.0
    return (p.vback - vout) / p.rback


def tvs_current(vbus: float) -> float:
    # Positive clamp approximation matching the SPICE D_TVS placeholder.
    bv = 6.4
    rs = 80e-3
    if vbus <= bv:
        return 0.0
    return (vbus - bv) / rs


def derivatives(s: State, t: float, p: Params) -> State:
    i_efuse = efuse_current(s.vbus, s.vout, t, p)
    i_load = load_current(s.vout, t, p)
    i_short = short_current(s.vout, t, p)
    i_back = backfeed_current(s.vout, t, p)
    i_tvs = tvs_current(s.vbus)
    vs = source_voltage(t, p)

    dicable = (vs - p.rcable * s.icable - s.vbus) / p.lcable
    dvbus = (s.icable - i_efuse - i_tvs) / p.cin
    dvout = (i_efuse + i_back - i_load - i_short) / p.cout
    return State(dicable, dvbus, dvout)


def add_scaled(s: State, d: State, scale: float) -> State:
    return State(
        s.icable + d.icable * scale,
        s.vbus + d.vbus * scale,
        s.vout + d.vout * scale,
    )


def rk4_step(s: State, t: float, p: Params) -> State:
    dt = p.dt
    k1 = derivatives(s, t, p)
    k2 = derivatives(add_scaled(s, k1, dt / 2), t + dt / 2, p)
    k3 = derivatives(add_scaled(s, k2, dt / 2), t + dt / 2, p)
    k4 = derivatives(add_scaled(s, k3, dt), t + dt, p)
    return State(
        s.icable + dt * (k1.icable + 2 * k2.icable + 2 * k3.icable + k4.icable) / 6,
        s.vbus + dt * (k1.vbus + 2 * k2.vbus + 2 * k3.vbus + k4.vbus) / 6,
        s.vout + dt * (k1.vout + 2 * k2.vout + 2 * k3.vout + k4.vout) / 6,
    )


def run_case(name: str, p: Params) -> dict[str, float]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    s = State()
    t = 0.0
    next_save = 0.0

    rows: list[dict[str, float]] = []
    measures = {
        "vbus_min": float("inf"),
        "vbus_max": float("-inf"),
        "vout_min": float("inf"),
        "vout_max": float("-inf"),
        "i_usb_peak": 0.0,
        "i_efuse_peak": 0.0,
        "i_efuse_min": 0.0,
        "p_efuse_peak": 0.0,
    }

    steps = int(p.tstop / p.dt)
    for step in range(steps + 1):
        i_efuse = efuse_current(s.vbus, s.vout, t, p)
        p_efuse = max(0.0, (s.vbus - s.vout) * i_efuse)

        measures["vbus_min"] = min(measures["vbus_min"], s.vbus)
        measures["vbus_max"] = max(measures["vbus_max"], s.vbus)
        measures["vout_min"] = min(measures["vout_min"], s.vout)
        measures["vout_max"] = max(measures["vout_max"], s.vout)
        measures["i_usb_peak"] = max(measures["i_usb_peak"], s.icable)
        measures["i_efuse_peak"] = max(measures["i_efuse_peak"], i_efuse)
        measures["i_efuse_min"] = min(measures["i_efuse_min"], i_efuse)
        measures["p_efuse_peak"] = max(measures["p_efuse_peak"], p_efuse)

        if t + p.dt / 2 >= next_save:
            rows.append(
                {
                    "time_s": t,
                    "vbus_v": s.vbus,
                    "vout_v": s.vout,
                    "i_usb_a": s.icable,
                    "i_efuse_a": i_efuse,
                    "i_load_a": load_current(s.vout, t, p),
                    "i_short_a": short_current(s.vout, t, p),
                    "i_backfeed_a": backfeed_current(s.vout, t, p),
                    "p_efuse_w": p_efuse,
                }
            )
            next_save += p.save_dt

        if step < steps:
            s = rk4_step(s, t, p)
            # Avoid tiny negative rail artifacts after discontinuities.
            if s.vbus < -0.050:
                s.vbus = -0.050
            if s.vout < -0.050:
                s.vout = -0.050
            t += p.dt

    measures["vout_final"] = s.vout
    measures["vbus_final"] = s.vbus

    out = RESULTS / f"{name}.csv"
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return measures


def format_measure(value: float, unit: str) -> str:
    return f"{value:.4g} {unit}"


def main() -> None:
    cases: dict[str, Params] = {
        "hotplug_3a_load_py": Params(iload1=0.0, iload2=3.0, tload=2e-3, tstop=25e-3),
        "load_step_0p1_to_3a_py": Params(iload1=0.1, iload2=3.0, tload=8e-3, tstop=25e-3),
        "short_circuit_py": Params(iload1=0.1, iload2=0.1, tload=1e9, tshort=10e-3, tstop=25e-3),
        "reverse_backfeed_py": Params(vsrc=0.0, iload1=0.0, iload2=0.0, tload=1e9, vback=5.0, rback=100e-3, tback=2e-3, tstop=15e-3),
    }

    summary_lines = [
        "# USB-C 5 V breakout behavioral simulation summary",
        "",
        "Generated by `simulate_power_path.py`.",
        "",
        "| Case | VOUT final | VBUS final | USB peak current | eFuse peak current | eFuse min current | eFuse peak dissipation |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    all_measures: dict[str, dict[str, float]] = {}
    for name, params in cases.items():
        measures = run_case(name, params)
        all_measures[name] = measures
        summary_lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    format_measure(measures["vout_final"], "V"),
                    format_measure(measures["vbus_final"], "V"),
                    format_measure(measures["i_usb_peak"], "A"),
                    format_measure(measures["i_efuse_peak"], "A"),
                    format_measure(measures["i_efuse_min"], "A"),
                    format_measure(measures["p_efuse_peak"], "W"),
                ]
            )
            + " |"
        )

    summary_lines.extend(
        [
            "",
            "Interpretation notes:",
            "",
            "- These numbers are for the behavioral model only.",
            "- Peak eFuse dissipation is useful for identifying stressful cases, not for final thermal qualification.",
            "- Reverse-backfeed current is limited by the model's `EFUSE_IREV` parameter.",
            "- Replace `EFUSE_RON`, `EFUSE_ILIM`, ramp timing, and cable/source parasitics with measured or datasheet-backed values before using the results for design limits.",
            "",
        ]
    )

    summary = RESULTS / "summary.md"
    summary.write_text("\n".join(summary_lines))
    (RESULTS / "python-measures.json").write_text(
        json.dumps(all_measures, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(summary.read_text())


if __name__ == "__main__":
    main()
