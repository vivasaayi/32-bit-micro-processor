# CABGA554 provisional power/ground escape report

Status: **one-via-per-required-ball plane-entry experiment; not a
fabrication route**.

- Power/ground/DCU0 balls exercised: 229
- Ground dogbones: 162
- 1.2 V core dogbones: 24
- 2.5 V dogbones: 9
- 3.3 V dogbones: 24
- Filtered DCU0 dogbones: 10
- Combined signal and power through vias: 285
- Geometry: 0.10 mm trace, 0.50/0.20 mm via
- Bottom-pad conflicts: 0
- Shared via sites: 0

## Interpretation

- Each required GND, core, bank, and used-DCU supply ball has a unique
  through-via candidate suitable for connection to the intended plane.
- The board still needs plane zones, return-path review, and decoupling
  connection routing; this trial only proves local BGA plane entry.
- One via per ball is intentionally conservative and may be reduced only
  after PDN and fabricator review.
- Optional unused-DCU strap balls are excluded from this trial.

Per-ball geometry is recorded in `power-escape-trial.csv`.
