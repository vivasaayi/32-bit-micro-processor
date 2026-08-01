# TPS25751A local PPHV-plane trial

Status: generated and filled connectivity trial; not fabrication approved.

- Bottom capacitor escape vias: 6
- U9 PPHV handoff vias: 6
- Via geometry: 0.45/0.25 mm
- Bottom capacitor copper islands: 3
- Local L4 PPHV region: 1
- Top U9 handoff region: 1
- Required connected references: U9, C140, C141, C142 PASS
- Total connected protected-output references: 4

The trial joins U9 pad 20 and the three protected-output capacitors
through filled copper regions and six vias at each PPHV layer change.
The existing GND and PD_INTERNAL_DRAIN thermal regions remain separate.

## Blocking review

- Compare all copper shapes visually against TI Figures 9-17 through 9-22.
- Confirm that the local L4 plane can join the board-level trunk without a bottleneck.
- Obtain fabricator/assembler approval for via tenting and paste windows.
- Run KiCad DRC and thermal/current-density review before promotion.

Primary reference: https://www.ti.com/lit/ds/symlink/tps25751a.pdf
