# Prototype-0 regulator output-handoff trial

Status: generated load-current routing trial; not fabrication approved.

- In2.Cu/In3.Cu handoff width: 1.00 mm
- Plane/tree entry neck width: 0.20 mm
- Via geometry: 0.80/0.40 mm
- Parallel output vias per regulator: 3; +1V2 layer-transition vias: 1
- Unfilled-zone ratsnest: 539 -> 536
- Ratsnest edges closed: 3
- End-to-end rails: +3V3, +1V2, +2V5 PASS

Each post-inductor output node now has a dedicated three-via load
handoff. The routes do not use the existing 0.20 mm feedback-sense
traces as board-current paths.

## Blocking review

- The 1.00/0.20 mm geometry is not a current-density proof.
- +1V2/+3V3 zone refill and +2V5 tree continuity need visual review.
- Via-in-track assembly, thermal, transient, and PDN review remain open.
- Canonical promotion and KiCad DRC remain release gates.
