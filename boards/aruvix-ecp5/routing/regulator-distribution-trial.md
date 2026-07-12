# Prototype-0 regulator distribution trial

Status: generated corridor and connectivity trial; not fabrication approved.

- L4 trunk width: 2.50 mm
- L4 branch width: 1.00 mm
- Local F.Cu feed width: 0.80 mm
- Via geometry: 0.80/0.40 mm
- Reused parallel U9 PPHV handoff vias: 6
- Parallel vias per regulator transition: 3
- Longest regulator branch: 15.078 mm
- Unfilled-zone ratsnest: 547 -> 544
- Ratsnest edges closed: 3
- End-to-end references: U9, C140, C141, C142, C1, C4, C7 PASS
- Total connected protected-output references: 10

The trial reuses the filled local PPHV plane and its six U9
handoff vias,
runs around the top and right perimeter, and feeds C1/C4/C7 through
obstacle-routed branches with three vias at each destination. Both
solid ground planes remain untouched.
The handoff count follows TI's May-2026 TPS25751A requirement for
at least six PPHV vias per layer change. The three-via regulator
arrays follow the general approximately-1 A-per-via guidance, subject
to confirmation with the PCB fabricator.

## Blocking review

- The local PPHV and thermal geometry remains trial-only and unpromoted.
- The 2.50/1.00 mm geometry is an assumption, not a 3 A current-density proof.
- Output-rail plane necks and PG/SEQ_EN routing remain open.
- KiCad DRC, filled-zone review, and human power-layout review remain required.

Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf
