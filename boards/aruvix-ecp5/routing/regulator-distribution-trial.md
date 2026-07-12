# Prototype-0 regulator distribution trial

Status: generated corridor and connectivity trial; not fabrication approved.

- L4 trunk width: 2.50 mm
- L4 branch width: 1.00 mm
- Local F.Cu feed width: 0.80 mm
- Via geometry: 0.80/0.40 mm
- Parallel U9 PPHV handoff vias: 6
- Parallel vias per regulator transition: 3
- Longest regulator branch: 15.078 mm
- Unfilled-zone ratsnest: 887 -> 884
- Ratsnest edges closed: 3

The provisional handoff leaves U9 pad 20 on F.Cu, uses six
parallel vias to move to L4,
runs around the top and right perimeter, and feeds C1/C4/C7 through
obstacle-routed branches with three vias at each destination. Both
solid ground planes remain untouched.
The handoff count follows TI's May-2026 TPS25751A requirement for
at least six PPHV vias per layer change. The three-via regulator
arrays follow the general approximately-1 A-per-via guidance, subject
to confirmation with the PCB fabricator.

## Blocking review

- This does not close the TPS25751A PPHV capacitor or thermal-via layout.
- The U9 escape uses traces for corridor testing; TI requires a PPHV plane.
- C140/C141/C142 remain unrouted in this trial.
- The 2.50/1.00 mm geometry is an assumption, not a 3 A current-density proof.
- Output-rail plane necks and PG/SEQ_EN routing remain open.
- KiCad DRC, filled-zone review, and human power-layout review remain required.

Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf
