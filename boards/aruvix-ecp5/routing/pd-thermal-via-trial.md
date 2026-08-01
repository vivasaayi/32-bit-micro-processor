# TPS25751A exposed-pad thermal-via trial

Status: generated geometry feasibility trial; not fabrication approved.

- U9 GND exposed-pad vias: 9
- U9 DRAIN exposed-pad vias: 6
- Via geometry: 0.45/0.25 mm
- Bottom copper regions: separate GND and PD_INTERNAL_DRAIN
- Different-net bottom-pad clearance: 0.15 mm PASS

All via lands remain inside their corresponding U9 exposed-pad
boundary. DRAIN stays electrically separate from GND and receives
its own bottom copper region, as required by TI's layout guidance.

## Blocking review

- Confirm paste-window and tenting strategy with the assembler.
- Expand and thermally review the bottom DRAIN copper region.
- Complete the PPHV plane and C140/C141/C142 connections.
- Run KiCad DRC and inspect filled copper before promotion.

Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf
