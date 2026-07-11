# CABGA554 provisional escape-trial report

Status: **assigned-signal fanout experiment; not a fabrication route**.

- Assigned U1 balls exercised: 71
- Dogbone escape tracks and through vias: 56
- Direct top-layer controlled-path stubs: 5
- Controlled-path balls preserved unrouted on F.Cu: 10
- Dogbone geometry: 0.10 mm trace, 0.50/0.20 mm via
- Calculated minimum circular-land/via copper gap: 0.116 mm
- Bottom-pad conflicts: 0
- Duplicate via sites: 0

## Deliberate limits

- HDMI, SFP+/DCU, reference-clock, and 25 MHz clock balls remain on F.Cu.
- The direct stubs only prove package egress; destination routing is not drawn.
- Power and ground balls are not included in this assigned-signal trial.
- Dogbone vias are through vias; layer transitions are not yet assigned.
- Re-run against the fabricator-approved via pad, drill, and trace/space rules.

Per-ball geometry is recorded in `bga-escape-trial.csv`.
