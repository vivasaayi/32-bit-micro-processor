# P0 FPGA decoupling plane coverage

Status: **PASS**.

| Rail | Profile vias | Plane-covered | L4-routed | Connected |
| --- | ---: | ---: | ---: | ---: |
| +1V2 | 24 | 24 | 0 | 24 |
| +2V5 | 9 | 0 | 9 | 9 |
| +3V3 | 24 | 24 | 0 | 24 |

Total matching rail connectivity: 57/57 (48 plane-covered, 9 L4-routed).
All 57 GND vias are inside both solid GND reference-plane outlines,
and no rail via overlaps a wrong-rail L4 region.

Local B.Cu stubs and vias are materialized. Fabrication release still
requires filled-zone inspection, +2V5 tree continuity after refill,
and PDN/current-density review.
