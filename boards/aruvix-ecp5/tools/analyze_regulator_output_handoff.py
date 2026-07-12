#!/usr/bin/env python3
"""Estimate DC loss in the provisional regulator-output handoff routes."""

from __future__ import annotations

import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROUTES = ROOT / "routing" / "regulator-output-handoff-trial.csv"
REPORT = ROOT / "routing" / "regulator-output-handoff-dc-loss.md"

COPPER_RESISTIVITY_20C = 1.724e-8
COPPER_TEMP_COEFFICIENT = 0.00393
COPPER_THICKNESS_M = 35e-6
VIA_PLATING_M = 25e-6
VIA_DRILL_M = 0.40e-3
BOARD_THICKNESS_M = 1.60e-3
HOT_TEMPERATURE_C = 85.0
REFERENCE_TEMPERATURE_C = 20.0
DROP_BUDGET_FRACTION = 0.02
LOADS = {
    "+3V3": (3.3, 1.0),
    "+1V2": (1.2, 2.0),
    "+2V5": (2.5, 0.5),
}


def resistivity(temperature_c: float) -> float:
    return COPPER_RESISTIVITY_20C * (
        1 + COPPER_TEMP_COEFFICIENT * (temperature_c - REFERENCE_TEMPERATURE_C)
    )


def trace_resistance(
    length_mm: float,
    width_mm: float,
    temperature_c: float,
) -> float:
    return resistivity(temperature_c) * (length_mm * 1e-3) / (
        width_mm * 1e-3 * COPPER_THICKNESS_M
    )


def via_resistance(temperature_c: float) -> float:
    barrel_area = math.pi * VIA_DRILL_M * VIA_PLATING_M
    return resistivity(temperature_c) * BOARD_THICKNESS_M / barrel_area


def routes() -> list[dict[str, str]]:
    with ROUTES.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    if {row["Rail"] for row in rows} != set(LOADS):
        raise ValueError("output-handoff rail set drifted")
    if any(int(row["Vias"]) != 3 for row in rows):
        raise ValueError("each output handoff must retain three parallel source vias")
    return rows


def analyze(temperature_c: float) -> list[dict[str, float | str | bool]]:
    results = []
    for row in routes():
        rail = row["Rail"]
        nominal, current = LOADS[rail]
        transition_vias = int(row["Series vias"])
        local_resistance = trace_resistance(
            float(row["Local length mm"]), 1.00, temperature_c
        )
        handoff_resistance = trace_resistance(
            float(row["Handoff length mm"]),
            float(row["Handoff width mm"]),
            temperature_c,
        )
        neck_resistance = trace_resistance(
            float(row["Neck length mm"]), 0.20, temperature_c
        )
        vertical_resistance = via_resistance(temperature_c) / 3
        vertical_resistance += transition_vias * via_resistance(temperature_c)
        resistance = (
            local_resistance
            + handoff_resistance
            + neck_resistance
            + vertical_resistance
        )
        drop = current * resistance
        budget = nominal * DROP_BUDGET_FRACTION
        results.append(
            {
                "Rail": rail,
                "Nominal V": nominal,
                "Load A": current,
                "Resistance Ohm": resistance,
                "Drop V": drop,
                "Budget V": budget,
                "Within budget": drop <= budget,
                "Loss W": current * current * resistance,
            }
        )
    return results


def main() -> None:
    cold = analyze(20.0)
    hot = analyze(HOT_TEMPERATURE_C)
    blocked = [row["Rail"] for row in hot if not row["Within budget"]]
    status = "BLOCKED" if blocked else "PASS"
    lines = [
        "# Regulator output-handoff DC-loss estimate",
        "",
        f"Status: **{status}** against a {DROP_BUDGET_FRACTION * 100:.0f}% route-drop allocation.",
        "",
        "Assumptions: 35 um copper, 25 um via-barrel plating, 0.40 mm drill,",
        "1.6 mm conservative full-barrel via length, three parallel source vias,",
        "and any series transition vias listed by the route generator.",
        "via-field constrictions are excluded; +1V2 uses a conservative 2.4 mm",
        "effective width inside its larger filled In2.Cu corridor. Plane spreading and",
        "the existing +2V5 tree are excluded, so this is handoff-only evidence.",
        "",
        "| Rail | Abstract load | Drop at 20 C | Drop at 85 C | 2% budget | 85 C loss | Result |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for cold_row, hot_row in zip(cold, hot):
        lines.append(
            f"| {cold_row['Rail']} | {cold_row['Load A']:.3f} A | "
            f"{cold_row['Drop V'] * 1e3:.1f} mV | "
            f"{hot_row['Drop V'] * 1e3:.1f} mV | "
            f"{hot_row['Budget V'] * 1e3:.1f} mV | "
            f"{hot_row['Loss W']:.3f} W | "
            f"{'PASS' if hot_row['Within budget'] else 'BLOCKED'} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This calculation does not predict transient droop, plane spreading,",
            "connector heating, regulator stability, EMI, or trace temperature.",
        ]
    )
    if blocked:
        lines.extend(
            [
                "",
                "The blocked rail geometry must be shortened, widened, or replaced",
                "with a more direct plane handoff before canonical promotion.",
                f"Blocked rails: {', '.join(blocked)}.",
            ]
        )
    lines.append("")
    REPORT.write_text("\n".join(lines), encoding="ascii")
    print(
        f"{status}: output-handoff DC loss; "
        + (f"blocked rails {', '.join(blocked)}" if blocked else "all rails within budget")
    )


if __name__ == "__main__":
    main()
