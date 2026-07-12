#!/usr/bin/env python3
"""Estimate DC loss in the provisional protected-5 V distribution trial."""

from __future__ import annotations

import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROUTES = ROOT / "routing" / "regulator-distribution-trial.csv"
REPORT = ROOT / "routing" / "regulator-distribution-dc-loss.md"

COPPER_RESISTIVITY_20C = 1.724e-8
COPPER_TEMP_COEFFICIENT = 0.00393
COPPER_THICKNESS_M = 35e-6
VIA_PLATING_M = 25e-6
VIA_DRILL_M = 0.40e-3
BOARD_THICKNESS_M = 1.60e-3
HOT_TEMPERATURE_C = 85.0
REFERENCE_TEMPERATURE_C = 20.0
ASSUMED_EFFICIENCY = 0.88

OUTPUT_LOADS = {
    "3.3 V regulator": (3.3, 1.0),
    "1.2 V regulator": (1.2, 2.0),
    "2.5 V regulator": (2.5, 0.5),
}
VERTICAL_SEGMENTS_MM = (
    (10.75, ("3.3 V regulator", "1.2 V regulator", "2.5 V regulator")),
    (10.00, ("1.2 V regulator", "2.5 V regulator")),
    (10.00, ("2.5 V regulator",)),
)
COMMON_TRUNK_MM = 4.662 + 72.500


def resistivity(temperature_c: float) -> float:
    return COPPER_RESISTIVITY_20C * (
        1 + COPPER_TEMP_COEFFICIENT * (temperature_c - REFERENCE_TEMPERATURE_C)
    )


def trace_resistance(length_mm: float, width_mm: float, temperature_c: float) -> float:
    return resistivity(temperature_c) * (length_mm * 1e-3) / (
        width_mm * 1e-3 * COPPER_THICKNESS_M
    )


def via_resistance(temperature_c: float) -> float:
    barrel_area = math.pi * VIA_DRILL_M * VIA_PLATING_M
    return resistivity(temperature_c) * BOARD_THICKNESS_M / barrel_area


def load_routes() -> tuple[dict[str, float], dict[str, float]]:
    with ROUTES.open(newline="", encoding="ascii") as source:
        rows = list(csv.DictReader(source))
    lengths = {
        row["Section"].removeprefix("Branch "): float(row["Length mm"])
        for row in rows
        if row["Section"].startswith("Branch ")
    }
    local = {
        row["Section"].removeprefix("Local "): float(row["Length mm"])
        for row in rows
        if row["Section"].startswith("Local ")
    }
    reference_by_channel = {
        "3.3 V regulator": "C1",
        "1.2 V regulator": "C4",
        "2.5 V regulator": "C7",
    }
    if set(lengths) != set(reference_by_channel):
        raise ValueError("distribution branch set drifted")
    return lengths, {
        channel: local[reference]
        for channel, reference in reference_by_channel.items()
    }


def abstract_input_currents() -> dict[str, float]:
    return {
        channel: voltage * output_current / (5.0 * ASSUMED_EFFICIENCY)
        for channel, (voltage, output_current) in OUTPUT_LOADS.items()
    }


def analyze_temperature(temperature_c: float) -> list[dict]:
    branch_lengths, local_lengths = load_routes()
    currents = abstract_input_currents()
    common_current = sum(currents.values())
    common_drop = common_current * trace_resistance(
        COMMON_TRUNK_MM, 2.50, temperature_c
    )
    common_drop += common_current * via_resistance(temperature_c) / 6

    rows = []
    vertical_drop = 0.0
    for length_mm, downstream in VERTICAL_SEGMENTS_MM:
        segment_current = sum(currents[channel] for channel in downstream)
        vertical_drop += segment_current * trace_resistance(
            length_mm, 2.50, temperature_c
        )
        channel = downstream[0]
        current = currents[channel]
        branch_resistance = trace_resistance(
            branch_lengths[channel], 1.00, temperature_c
        )
        branch_resistance += trace_resistance(
            local_lengths[channel] / 9, 0.80, temperature_c
        )
        branch_resistance += via_resistance(temperature_c) / 3
        total_drop = common_drop + vertical_drop + current * branch_resistance
        total_loss = common_current * common_drop
        total_loss += sum(
            sum(currents[name] for name in segment_downstream) ** 2
            * trace_resistance(segment_length, 2.50, temperature_c)
            for segment_length, segment_downstream in VERTICAL_SEGMENTS_MM[: len(rows) + 1]
        )
        total_loss += current * current * branch_resistance
        rows.append(
            {
                "Channel": channel,
                "Input current A": current,
                "Drop V": total_drop,
                "Input at regulator V": 5.0 - total_drop,
                "Path loss W": total_loss,
            }
        )
    return rows


def worst_case_far_branch(temperature_c: float) -> dict[str, float]:
    current = 3.0
    branch_lengths, local_lengths = load_routes()
    far_channel = "2.5 V regulator"
    trunk_resistance = trace_resistance(
        COMMON_TRUNK_MM + sum(length for length, _ in VERTICAL_SEGMENTS_MM),
        2.50,
        temperature_c,
    )
    branch_resistance = trace_resistance(
        branch_lengths[far_channel], 1.00, temperature_c
    )
    local_resistance = trace_resistance(
        local_lengths[far_channel] / 9, 0.80, temperature_c
    )
    vias_resistance = via_resistance(temperature_c) / 6
    vias_resistance += via_resistance(temperature_c) / 3
    total_resistance = (
        trunk_resistance + branch_resistance + local_resistance + vias_resistance
    )
    return {
        "Resistance Ohm": total_resistance,
        "Drop V": current * total_resistance,
        "Loss W": current * current * total_resistance,
        "Input at regulator V": 5.0 - current * total_resistance,
    }


def main() -> None:
    branch_lengths, local_lengths = load_routes()
    if any(length <= 0 for length in branch_lengths.values()):
        raise ValueError("distribution route contains a non-positive length")
    if any(length <= 0 for length in local_lengths.values()):
        raise ValueError("distribution local feed contains a non-positive length")
    rows_20 = analyze_temperature(20.0)
    rows_85 = analyze_temperature(HOT_TEMPERATURE_C)
    worst_20 = worst_case_far_branch(20.0)
    worst_85 = worst_case_far_branch(HOT_TEMPERATURE_C)

    lines = [
        "# Regulator distribution DC-loss estimate",
        "",
        "Status: resistance/voltage-drop estimate only; not thermal or current-density proof.",
        "",
        "Assumptions: 35 um copper, 1.6 mm board, 25 um via-barrel plating,",
        "0.40 mm via drill, six parallel PPHV handoff vias, three parallel vias",
        "per regulator transition, and 88% regulator",
        "efficiency for the abstract loads. Parallel local traces are treated as",
        "equal-current paths using their average length.",
        "",
        "| Channel | Abstract input current | Drop at 20 C | Drop at 85 C | Regulator input at 85 C |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for cold, hot in zip(rows_20, rows_85):
        lines.append(
            f"| {cold['Channel']} | {cold['Input current A']:.3f} A | "
            f"{cold['Drop V'] * 1e3:.1f} mV | {hot['Drop V'] * 1e3:.1f} mV | "
            f"{hot['Input at regulator V']:.3f} V |"
        )
    lines.extend(
        [
            "",
            "## Conservative far-branch case",
            "",
            "This case sends the full 3 A contract current through the complete trunk",
            "and the longest branch. It is intentionally more severe than the current",
            "abstract load split.",
            "",
            "| Copper temperature | Path resistance | Drop | I2R loss | Regulator input |",
            "| --- | ---: | ---: | ---: | ---: |",
            f"| 20 C | {worst_20['Resistance Ohm'] * 1e3:.1f} mOhm | "
            f"{worst_20['Drop V'] * 1e3:.1f} mV | {worst_20['Loss W']:.3f} W | "
            f"{worst_20['Input at regulator V']:.3f} V |",
            f"| 85 C | {worst_85['Resistance Ohm'] * 1e3:.1f} mOhm | "
            f"{worst_85['Drop V'] * 1e3:.1f} mV | {worst_85['Loss W']:.3f} W | "
            f"{worst_85['Input at regulator V']:.3f} V |",
            "",
            "## Interpretation",
            "",
            "The assumed geometry has modest DC drop, but this calculation does not",
            "predict trace temperature, connector heating, plane spreading, transient",
            "droop, EMI, or regulator stability. Fabricator copper data, a completed",
            "Lattice load estimate, and thermal/current-density review remain required.",
            "",
        ]
    )
    REPORT.write_text("\n".join(lines), encoding="ascii")
    print(
        "PASS: distribution DC-loss estimate; 3 A far-branch drop "
        f"{worst_85['Drop V'] * 1e3:.1f} mV at {HOT_TEMPERATURE_C:.0f} C"
    )


if __name__ == "__main__":
    main()
