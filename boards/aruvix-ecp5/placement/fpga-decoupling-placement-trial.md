# FPGA decoupling placement candidate trial

Status: **blocked: no global 0402/no-via-in-pad placement found; canonical placement unchanged**.

- Associated 100 nF bypass capacitors: 57
- References with at least one candidate: 57
- References with no candidate: 0
- Globally compatible selected placements: 0
- Global search nodes: 500023
- Blocked diagnostic: no global bypass placement found within 500023 candidate nodes; maximum depth 24/57; blocked reference C25
- Unique GND dogbones proposed for consolidation: 0
- GND vias retained after proposed consolidation: 162/162
- Search radius: 3.0 mm around the assigned rail via
- Maximum direct connection: 2.5 mm per pad
- Maximum removable GND dogbones per candidate: 3
- Via-in-pad and component-over-via placements: rejected

This file does not approve removal of any GND dogbone. It only proves
whether a globally compatible bypass placement exists before bulk
capacitor placement, actual copper generation, and quadrant-level
retained-ground-coverage review.
