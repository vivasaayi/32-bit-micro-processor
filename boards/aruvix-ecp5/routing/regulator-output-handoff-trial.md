# Prototype-0 regulator output-handoff trial

Status: generated load-current routing trial; not fabrication approved.

- +3V3/+2V5 routed handoff width: 1.00 mm
- +1V2 modeled effective corridor width: 2.40 mm
- Plane/tree entry neck width: 0.20 mm
- Via geometry: 0.80/0.40 mm
- Parallel output vias per regulator: 3
- +1V2 corridor target vias: 1
- +1V2 direct corridor: In2.Cu, 33.0 x 19.5 mm L-shaped outline
- Unfilled-zone ratsnest: 539 -> 535
- Ratsnest edges closed: 4
- End-to-end rails: +3V3, +1V2, +2V5 PASS
- FPGA decoupling references: +3V3 24/24, +1V2 24/24, +2V5 9/9

Each post-inductor output node now has a dedicated three-via load
handoff. The routes do not use the existing 0.20 mm feedback-sense
traces as board-current paths.

## Blocking review

- The 1.00/0.20 mm geometry is not a current-density proof.
- Filled connectivity passes; return paths still need PDN review.
- Via-in-track assembly, thermal, transient, and PDN review remain open.
- Canonical promotion and KiCad DRC remain release gates.
