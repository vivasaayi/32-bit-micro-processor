# Prototype-0 regulator layout trial

Status: generated and geometry-validated layout trial; not fabrication approved.

## Result

- Regulator channels placed: 3
- Local power/feedback parts placed: 24
- Recorded route groups: 43
- 3.3 V SW length: 2.102 mm
- 1.2 V SW length: 2.102 mm
- 2.5 V SW length: 2.102 mm
- Power trace width: 0.80 mm
- Feedback trace width: 0.20 mm
- Local via geometry: 0.60/0.30 mm
- SOT-563 pin neck width: 0.20 mm
- Unfilled-zone ratsnest: 916 -> 887
- Ratsnest edges closed by local routing: 29
- Different-net copper audit clearance: 0.10 mm

Each TPS62A03A is rotated so SW faces the inductor. CIN is adjacent
to VIN, both output capacitors are adjacent to the inductor output,
and the divider is on the FB side of the IC. The VOUT sense path uses
a short B.Cu transfer so it does not cross the F.Cu switching node.
Short 0.20 mm necks escape the 0.5 mm-pitch converter pins before the
power and ground paths widen.

## Remaining gates

- Compare the generated placement visually with TI Figure 8-10.
- Add the board-level +5V_PROTECTED feed and rail-plane necks.
- Refill zones and run KiCad DRC when the local CLI crash is resolved.
- Run loop-stability and PDN analysis before fabrication release.
- Obtain layout review for thermal and EMI behavior.
