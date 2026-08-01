# TPS25751A PPHV escape feasibility

Result: **PASS**.

- Legal off-pad candidates: 63
- Non-overlapping selected candidates: 6/6
- Candidate via: 0.45/0.25 mm
- Candidate trace width: 0.30 mm
- Different-net clearance: 0.15 mm
- Minimum selected center spacing: 0.80 mm

The search uses the current C140/C141/C142 placement and excludes
the new U9 GND and PD_INTERNAL_DRAIN thermal regions. Candidates are
off-pad through vias with a direct B.Cu path to a protected-output
capacitor pad and no detected pad/via collision.

Passing this search only proves local escape-site geometry. TI still
requires a PPHV plane, at least six vias per layer change, close
decoupling, filled-copper inspection, and fabricator review.
